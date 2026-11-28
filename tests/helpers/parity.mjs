import { readFileSync } from 'node:fs';
import { parse, lookup, explain } from '../../js/index.js';
if (process.argv.includes('--stdin')) {
  const { parse: texts, lookup: codes, provider: entries } = JSON.parse(readFileSync(0, 'utf8'));
  process.stdout.write(JSON.stringify({ parse: texts.map(parse), lookup: codes.map(lookup), explain: texts.map(t => explain(t, entries)) }));
}
