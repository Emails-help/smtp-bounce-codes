import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'python'))
from smtp_bounce_codes import explain, lookup, parse
sys.path.insert(0, str(ROOT / 'scripts'))
from build import build

FIXTURES = json.loads((ROOT/'tests/fixtures/lookup.json').read_text(encoding='utf-8'))
DATA = json.loads((ROOT/'dist/smtp-bounce-codes.json').read_text(encoding='utf-8'))
# Synthetic match inputs only, not actual provider data or documentation claims.
SYNTHETIC = {'provider': 'synthetic-test', 'match': {'reply': '550', 'enhanced': '5.7.26', 'text_prefix': 'sample'},
             'meaning': 'Synthetic meaning', 'action': 'Synthetic action', 'source_url': 'https://example.test/',
             'retrieved': '2026-01-01', 'verified': False}


class LookupTests(unittest.TestCase):
    def test_parse_shared_fixtures(self):
        for case in FIXTURES['parse']:
            with self.subTest(text=case['text']):
                self.assertEqual(parse(case['text']), case['expected'])

    def test_lookup_shared_fixtures(self):
        for case in FIXTURES['lookup']:
            with self.subTest(code=case['code']):
                result = lookup(case['code'])
                if case['fields'] is None:
                    self.assertIsNone(result)
                else:
                    self.assertEqual({key: result[key] for key in case['fields']}, case['fields'])

    def test_every_registry_entry_and_class(self):
        for entry in DATA['enhanced']:
            for cls, group in DATA['classes'].items():
                code = cls + entry['code'][1:]
                result = lookup(code)
                self.assertFalse(result['fallback'])
                self.assertEqual(result['registry_code'], entry['code'])
                self.assertEqual(result['title'], entry['title'])
                self.assertEqual(result['summary'], entry['summary'])
                self.assertEqual(result['retry'], group['retry'])
        for entry in DATA['replies']:
            self.assertEqual(lookup(entry['code']), {**entry, 'fallback': False})

    def test_explain_and_provider_separation(self):
        text = '550 5.7.26 sample text'
        plain = explain(text)
        self.assertEqual(plain['provider_interpretations'], [])
        matched = explain(text, [SYNTHETIC])
        self.assertEqual(matched['enhanced_result'], plain['enhanced_result'])
        self.assertEqual(matched['reply_result'], plain['reply_result'])
        self.assertEqual(matched['provider_interpretations'], [{**SYNTHETIC, 'kind': 'provider_interpretation'}])
        self.assertEqual(explain('550 5.7.26 different text', [SYNTHETIC])['provider_interpretations'], [])
        self.assertEqual(explain(text, [{**SYNTHETIC, 'match': {}}])['provider_interpretations'], [])
        self.assertEqual(explain(text, [{**SYNTHETIC, 'match': {'unknown': 'value'}}])['provider_interpretations'], [])
        self.assertEqual(explain('550 5.7.999 unknown', [])['enhanced_result']['summary'], None)

    def test_returned_data_is_independent(self):
        result = lookup('5.1.1')
        result['references'].clear()
        self.assertTrue(lookup('5.1.1')['references'])
        result = explain('550 5.7.26 sample text', [SYNTHETIC])
        result['provider_interpretations'][0]['match']['reply'] = '421'
        self.assertEqual(SYNTHETIC['match']['reply'], '550')

    def test_type_errors(self):
        with self.assertRaises(TypeError):
            parse(None)
        with self.assertRaises(TypeError):
            explain(550)

    def test_cross_language_parity(self):
        texts = [case['text'] for case in FIXTURES['parse']]
        codes = [case['code'] for case in FIXTURES['lookup']]
        codes += [cls + entry['code'][1:] for entry in DATA['enhanced'] for cls in DATA['classes']]
        codes += [entry['code'] for entry in DATA['replies']]
        result = subprocess.run(['node', str(ROOT/'tests/helpers/parity.mjs'), '--stdin'], input=json.dumps({'parse': texts, 'lookup': codes, 'provider': [SYNTHETIC]}),
                                capture_output=True, text=True, encoding='utf-8', check=True, timeout=30)
        self.assertEqual(json.loads(result.stdout), {'parse': [parse(t) for t in texts], 'lookup': [lookup(c) for c in codes],
                                                    'explain': [explain(t, [SYNTHETIC]) for t in texts]})


class BuildTests(unittest.TestCase):
    def test_pinned_checksums(self):
        manifest = (ROOT/'sources/iana/SOURCES.md').read_text(encoding='utf-8')
        for source in sorted((ROOT/'sources/iana').glob('*.csv')):
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            self.assertTrue(any(line.startswith(f'| {source.name} |') and f'`{digest}`' in line for line in manifest.splitlines()))
        self.assertEqual(len(list((ROOT/'sources/iana').glob('*.csv'))), 3)

    def test_registry_coverage(self):
        with (ROOT/'sources/iana/smtp-enhanced-status-codes-3.csv').open(encoding='utf-8-sig', newline='') as f:
            rows = {row['Code']: row for row in csv.DictReader(f)}
        self.assertEqual(set(rows), {r['code'] for r in DATA['enhanced']})
        self.assertEqual(len(rows), len(DATA['enhanced']))
        for entry in DATA['enhanced']:
            row = rows[entry['code']]
            self.assertEqual(entry['title'], row['Sample Text'])
            self.assertEqual(entry['typical_reply_codes'], row['Associated basic status code'])
            self.assertIsNone(entry['class'])
            self.assertIsNone(entry['retry'])

    def test_rebuild_and_package_copies(self):
        generated = build(ROOT)
        self.assertEqual(generated, build(ROOT))
        for name in ['dist/smtp-bounce-codes.json','python/smtp_bounce_codes/smtp-bounce-codes.json','js/smtp-bounce-codes.json']:
            self.assertEqual(generated, (ROOT/name).read_bytes())


if __name__ == '__main__':
    unittest.main()
