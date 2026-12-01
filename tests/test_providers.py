"""Provider data files: every entry must match a bounce built from its own criteria."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'python'))
from smtp_bounce_codes import explain  # noqa: E402

FILES = sorted((ROOT/'data/providers').glob('*.json'))
ENTRIES = [entry for path in FILES for entry in json.loads(path.read_text(encoding='utf-8'))]


def sample(entry):
    match = entry['match']
    codes = ' '.join(match[k] for k in ('reply', 'enhanced') if k in match) or '421 4.7.0'
    return f"{codes} {match.get('text_prefix', 'sample text')} - gsmtp"


class ProviderData(unittest.TestCase):
    def test_files_exist(self):
        self.assertEqual([p.name for p in FILES], ['gmail.json', 'microsoft.json', 'yahoo.json'])

    def test_each_entry_matches_its_own_sample(self):
        for entry in ENTRIES:
            with self.subTest(entry=entry['match']):
                found = explain(sample(entry), ENTRIES)['provider_interpretations']
                self.assertIn({**entry, 'kind': 'provider_interpretation'}, found)

    def test_no_entry_without_specific_match(self):
        # A provider meaning must never attach to a bare registered code: either the
        # text is matched, or the code is one the IANA registry leaves undefined.
        registry = {e['code'] for e in json.loads((ROOT/'dist/smtp-bounce-codes.json').read_text())['enhanced']}
        for entry in ENTRIES:
            match = entry['match']
            if 'text_prefix' in match:
                continue
            self.assertNotIn('X.' + match['enhanced'].split('.', 1)[1], registry, entry)

    def test_unrelated_bounce_gets_no_provider_meaning(self):
        for text in ['550 5.1.1 <a@b.example>: Recipient address rejected: User unknown',
                     '421 4.7.0 Try again later', '554 5.7.1 Service unavailable']:
            self.assertEqual(explain(text, ENTRIES)['provider_interpretations'], [], text)

    def test_sources_and_dates(self):
        for entry in ENTRIES:
            self.assertTrue(entry['source_url'].startswith(('https://knowledge.workspace.google.com/',
                                                            'https://learn.microsoft.com/',
                                                            'https://senders.yahooinc.com/')))
            self.assertEqual(entry['retrieved'], '2026-12-01')


if __name__ == '__main__':
    unittest.main()
