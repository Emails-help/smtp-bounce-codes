import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { parse, lookup, explain } from '../js/index.js';
const fixtures = JSON.parse(readFileSync(new URL('./fixtures/lookup.json', import.meta.url), 'utf8'));
const data = JSON.parse(readFileSync(new URL('../dist/smtp-bounce-codes.json', import.meta.url), 'utf8'));
const synthetic = {provider: 'synthetic-test', match: {reply:'550', enhanced:'5.7.26', text_prefix:'sample'},
  meaning:'Synthetic meaning', action:'Synthetic action', source_url:'https://example.test/', retrieved:'2026-01-01', verified:false};

test('parse shared fixtures', () => {
  for (const {text, expected} of fixtures.parse) assert.deepEqual(parse(text), expected, JSON.stringify(text));
});
test('lookup shared fixtures', () => {
  for (const {code, fields} of fixtures.lookup) {
    const result = lookup(code);
    if (fields === null) assert.equal(result, null, JSON.stringify(code));
    else assert.deepEqual(Object.fromEntries(Object.keys(fields).map(k => [k, result[k]])), fields, JSON.stringify(code));
  }
});
test('every registry entry and class', () => {
  for (const entry of data.enhanced) for (const [cls, group] of Object.entries(data.classes)) {
    const result = lookup(cls + entry.code.slice(1));
    assert.equal(result.fallback, false);
    assert.equal(result.registry_code, entry.code);
    assert.equal(result.title, entry.title);
    assert.equal(result.summary, entry.summary);
    assert.equal(result.retry, group.retry);
  }
  for (const entry of data.replies) assert.deepEqual(lookup(entry.code), {...entry, fallback:false});
});
test('provider interpretations stay separate', () => {
  const text = '550 5.7.26 sample text';
  const plain = explain(text);
  assert.deepEqual(plain.provider_interpretations, []);
  const matched = explain(text, [synthetic]);
  assert.deepEqual(matched.enhanced_result, plain.enhanced_result);
  assert.deepEqual(matched.reply_result, plain.reply_result);
  assert.deepEqual(matched.provider_interpretations, [{...synthetic, kind:'provider_interpretation'}]);
  assert.deepEqual(explain('550 5.7.26 different text', [synthetic]).provider_interpretations, []);
  assert.deepEqual(explain(text, [{...synthetic, match:{}}]).provider_interpretations, []);
  assert.deepEqual(explain(text, [{...synthetic, match:{unknown:'value'}}]).provider_interpretations, []);
  assert.equal(explain('550 5.7.999 unknown').enhanced_result.summary, null);
});
test('returned data is independent', () => {
  lookup('5.1.1').references.length = 0;
  assert.ok(lookup('5.1.1').references.length);
  explain('550 5.7.26 sample text', [synthetic]).provider_interpretations[0].match.reply = '421';
  assert.equal(synthetic.match.reply, '550');
});
test('invalid input types', () => {
  assert.throws(() => parse(null), TypeError);
  assert.throws(() => explain(550), TypeError);
});
test('bundled data is identical to dist', () => {
  assert.deepEqual(readFileSync(new URL('../js/smtp-bounce-codes.json', import.meta.url)), readFileSync(new URL('../dist/smtp-bounce-codes.json', import.meta.url)));
});
