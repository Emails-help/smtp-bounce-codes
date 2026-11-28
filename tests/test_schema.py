"""Validate the repository's Draft 2020-12 schema subset without dependencies."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DRAFT = 'https://json-schema.org/draft/2020-12/schema'
KEYWORDS = {'$schema', 'type', 'const', 'enum', 'properties', 'required',
            'additionalProperties', 'patternProperties', 'items', 'pattern',
            'minItems', 'uniqueItems', 'minProperties', 'minLength', 'maxLength'}
TYPES = {'object': dict, 'array': list, 'string': str,
         'integer': int, 'boolean': bool, 'null': type(None)}


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def validate(value, schema, path='$'):
    """Fail closed on unsupported keywords; implement only this repository's subset."""
    def require(ok, reason):
        if not ok:
            raise ValueError(f'{path}: {reason}')

    require(not (set(schema) - KEYWORDS), 'unsupported schema keyword')
    if '$schema' in schema:
        require(schema['$schema'] == DRAFT, 'unsupported draft')
    if 'type' in schema:
        require(schema['type'] in TYPES, 'unsupported type')
        require(type(value) is TYPES[schema['type']], 'incorrect type')
    if 'const' in schema:
        require(canonical(value) == canonical(schema['const']), 'incorrect constant')
    if 'enum' in schema:
        require(canonical(value) in map(canonical, schema['enum']), 'not in enum')
    if isinstance(value, str):
        if 'pattern' in schema:
            require(re.search(schema['pattern'], value) is not None, 'pattern mismatch')
        require(len(value) >= schema.get('minLength', 0), 'too short')
        require(len(value) <= schema.get('maxLength', len(value)), 'too long')
    if isinstance(value, list):
        require(len(value) >= schema.get('minItems', 0), 'too few items')
        if schema.get('uniqueItems'):
            require(len({canonical(item) for item in value}) == len(value), 'duplicate item')
        if 'items' in schema:
            for index, item in enumerate(value):
                validate(item, schema['items'], f'{path}[{index}]')
    if isinstance(value, dict):
        require(len(value) >= schema.get('minProperties', 0), 'too few properties')
        require(set(schema.get('required', [])) <= value.keys(), 'missing required property')
        for key, item in value.items():
            matches = []
            if key in schema.get('properties', {}):
                matches.append(schema['properties'][key])
            for pattern, child in schema.get('patternProperties', {}).items():
                if re.search(pattern, key):
                    matches.append(child)
            require(matches or schema.get('additionalProperties', True), f'unknown property {key}')
            for child in matches:
                validate(item, child, f'{path}.{key}')


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


class SchemaTests(unittest.TestCase):
    def test_all_data_files(self):
        pairs = [(ROOT/'data'/name, ROOT/'schema'/name.replace('.json', '.schema.json'))
                 for name in ('reply-codes.json', 'enhanced-summaries.json')]
        self.assertEqual({path for path, _ in pairs}, set((ROOT/'data').glob('*.json')))
        pairs += [(path, ROOT/'schema/provider.schema.json')
                  for path in sorted((ROOT/'data/providers').glob('*.json'))]
        pairs += [(ROOT/path, ROOT/'schema/smtp-bounce-codes.schema.json') for path in (
            'dist/smtp-bounce-codes.json', 'js/smtp-bounce-codes.json',
            'python/smtp_bounce_codes/smtp-bounce-codes.json')]
        for data_path, schema_path in pairs:
            with self.subTest(file=str(data_path.relative_to(ROOT))):
                validate(load(data_path), load(schema_path))

    def test_schema_rejects_invalid_data(self):
        schema = load(ROOT/'schema/smtp-bounce-codes.schema.json')
        for key, value in [('code', '5.1.1'), ('class', 5), ('retry', 'later'),
                           ('source', 'provider'), ('summary', ''), ('extra', True)]:
            data = load(ROOT/'dist/smtp-bounce-codes.json')
            data['enhanced'][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate(data, schema)
        with self.assertRaises(ValueError):
            validate({}, {'unsupported': True})

    def test_provider_schema(self):
        schema = load(ROOT/'schema/provider.schema.json')
        row = {'provider': 'synthetic-test', 'match': {'enhanced': '5.7.26'},
               'meaning': 'Example', 'action': 'Example', 'source_url': 'https://example.test/',
               'retrieved': '2026-01-01', 'verified': False}
        validate([row], schema)
        for match in ({}, {'enhanced': 'X.7.26'}, {'unknown': 'value'}):
            with self.subTest(match=match), self.assertRaises(ValueError):
                validate([{**row, 'match': match}], schema)


if __name__ == '__main__':
    unittest.main()
