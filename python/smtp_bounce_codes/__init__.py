"""Offline SMTP reply and enhanced status-code lookup."""
import copy
import json
import re
from importlib.resources import files

__all__ = ['parse', 'lookup', 'explain']

_DATA = json.loads(files(__package__).joinpath('smtp-bounce-codes.json').read_text(encoding='utf-8'))
_ENHANCED = {row['code']: row for row in _DATA['enhanced']}
_REPLIES = {row['code']: row for row in _DATA['replies']}
_ENHANCED_SYNTAX = r'[245]\.(?:0|[1-9][0-9]{0,2})\.(?:0|[1-9][0-9]{0,2})'
_ENHANCED_RE = re.compile(_ENHANCED_SYNTAX)
# A quoted SMTP reply or DSN Status field starts a logical reply line.
_EMBEDDED_RE = re.compile(
    r'(?<![A-Za-z0-9_.])(?:[2345][0-9]{2}(?:[ \t]+|-[ \t]*)|status:[ \t]*)'
    + _ENHANCED_SYNTAX + r'(?![A-Za-z0-9_.])', re.IGNORECASE | re.ASCII)
_REPLY_RE = re.compile(r'^([2345][0-9]{2})(?:[ \t-]|$)')
_STATUS_RE = re.compile(r'^status:[ \t]*', re.IGNORECASE | re.ASCII)
_CANDIDATE_RE = re.compile(r'^[0-9]+\.')


def _scan(text):
    if not isinstance(text, str):
        raise TypeError('text must be a string')
    reply = enhanced = None
    warnings = []
    messages = []

    def warn(message):
        if message not in warnings:
            warnings.append(message)

    text = _EMBEDDED_RE.sub(r'\n\g<0> ', text)
    for raw in re.split(r'\r\n|\r|\n', text):
        line = raw.strip(' \t')
        if not line:
            continue
        status = _STATUS_RE.match(line)
        match = _REPLY_RE.match(line) if not status else None
        if status:
            rest = line[status.end():]
        elif match:
            current = match[1]
            if reply is None:
                reply = current
            elif current != reply:
                warn('multiple-reply-codes')
                continue
            rest = line[match.end():].lstrip(' \t')
        elif re.match(r'^[0-9]\.', line):
            rest = line
        else:
            continue
        # A DSN Status field may have a parenthesized comment immediately after the code.
        separators = r'[ \t(]' if status else r'[ \t]'
        token = re.split(separators, rest, maxsplit=1)[0]
        if _ENHANCED_RE.fullmatch(token):
            if enhanced is None:
                enhanced = token
            elif enhanced != token:
                warn('multiple-enhanced-codes')
                continue
            rest = rest[len(token):].lstrip(' \t')
        elif status or _CANDIDATE_RE.match(token):
            warn('invalid-enhanced-code')
            continue
        if not status and rest:
            messages.append(rest)
    if reply and enhanced and reply[0] != enhanced[0]:
        warn('class-mismatch')
    return {'reply': reply, 'enhanced': enhanced, 'warnings': warnings}, messages


def parse(text):
    """Extract the first reply and enhanced code from SMTP replies and DSN status fields."""
    return _scan(text)[0]


def lookup(code):
    """Resolve a registered reply or enhanced code, or a class/subject fallback."""
    if not isinstance(code, str):
        return None
    if code in _REPLIES:
        return {**copy.deepcopy(_REPLIES[code]), 'fallback': False}
    if not _ENHANCED_RE.fullmatch(code):
        return None
    cls, subject, detail = code.split('.')
    group = _DATA['classes'][cls]
    registry_code = f'X.{subject}.{detail}'
    entry = _ENHANCED.get(registry_code)
    common = {'code': code, 'kind': 'enhanced', 'class': int(cls),
              'class_meaning': group['title'].lower(), 'retry': group['retry']}
    if entry is not None:
        return {**copy.deepcopy(entry), **common, 'registry_code': registry_code, 'fallback': False}
    category = _DATA['subjects'].get(subject)
    if category is None:
        return None
    return {**common, 'subject': category['title'], 'title': f'{cls}.{subject}.x {category["title"]}',
            'summary': None, 'source': 'iana', 'fallback': True,
            'references': list(dict.fromkeys(group['references'] + category['references']))}


def explain(text, provider_entries=()):
    """Return separate standardized results and optional provider interpretations.

    Provider entries are supplied by the caller from reviewed data files. Nothing
    in the reply alone establishes the identity of its provider. Every supplied
    match condition must match; text_prefix compares the start of a reply's text.
    Entries retain their verified flag and are never merged into standards data.
    """
    parsed, messages = _scan(text)
    interpretations = []
    for entry in provider_entries:
        criteria = entry.get('match', {})
        if not criteria or set(criteria) - {'reply', 'enhanced', 'text_prefix'}:
            continue
        if not all(isinstance(value, str) and value for value in criteria.values()):
            continue
        if any(criteria[key] != parsed[key] for key in ('reply', 'enhanced') if key in criteria):
            continue
        if 'text_prefix' in criteria and not any(s.startswith(criteria['text_prefix']) for s in messages):
            continue
        interpretations.append({**copy.deepcopy(entry), 'kind': 'provider_interpretation'})
    return {**parsed, 'reply_result': lookup(parsed['reply']),
            'enhanced_result': lookup(parsed['enhanced']), 'provider_interpretations': interpretations}
