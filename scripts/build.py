"""Build the standard SMTP dataset offline from pinned registry CSVs."""
import argparse
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_registry(root, number):
    path = root / 'sources/iana' / f'smtp-enhanced-status-codes-{number}.csv'
    with path.open(encoding='utf-8-sig', newline='') as file:
        return list(csv.DictReader(file))


def references(row):
    # Retain reference labels exactly, including non-RFC registrations.
    return [value.strip() for value in row['Reference'].split(';') if value.strip()]


def build(root=ROOT):
    classes = {r['Code'].split('.')[0]: {'title': r['Summary'], 'references': references(r),
                'retry': {'2':'n/a','4':'later','5':'no'}[r['Code'].split('.')[0]]}
               for r in read_registry(root, 1)}
    subjects = {r['Code'].split('.')[1]: {'title': r['Summary'], 'references': references(r)}
                for r in read_registry(root, 2)}
    summaries = json.loads((root/'data/enhanced-summaries.json').read_text(encoding='utf-8'))
    enhanced = []
    seen = set()
    for row in read_registry(root, 3):
        code = row['Code']
        if not re.fullmatch(r'X\.(0|[1-9][0-9]{0,2})\.(0|[1-9][0-9]{0,2})', code) or code in seen:
            raise ValueError(f'Unexpected or duplicate enhanced registry code: {code}')
        seen.add(code)
        subject = code.split('.')[1]
        enhanced.append({'code': code, 'kind': 'enhanced', 'class': None,
                         'subject': subjects[subject]['title'], 'title': row['Sample Text'],
                         'summary': summaries[code], 'retry': None, 'references': references(row),
                         'source': 'iana', 'typical_reply_codes': row['Associated basic status code']})
    if seen != set(summaries):
        raise ValueError('Summary keys do not exactly match the enumerated registry')
    replies = json.loads((root/'data/reply-codes.json').read_text(encoding='utf-8'))
    if len({r['code'] for r in replies}) != len(replies):
        raise ValueError('Duplicate reply code')
    bundle = {'schema_version': 1, 'classes': classes, 'subjects': subjects,
              'enhanced': sorted(enhanced, key=lambda r: tuple(map(int, r['code'].split('.')[1:]))),
              'replies': sorted(replies, key=lambda r: int(r['code']))}
    return (json.dumps(bundle, ensure_ascii=False, indent=2, sort_keys=True)+'\n').encode('utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    outputs = [ROOT/'dist/smtp-bounce-codes.json',
               ROOT/'python/smtp_bounce_codes/smtp-bounce-codes.json',
               ROOT/'js/smtp-bounce-codes.json']
    content = build()
    for output in outputs:
        if args.check:
            if not output.exists() or output.read_bytes() != content:
                parser.exit(1, f'Generated dataset is stale: {output.relative_to(ROOT)}\n')
        else:
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(content)
    data = json.loads(content)
    print(f"Enhanced codes: {len(data['enhanced'])}; basic reply codes: {len(data['replies'])}; classes: {len(data['classes'])}; subjects: {len(data['subjects'])}")


if __name__ == '__main__':
    main()
