import { readFileSync } from 'node:fs';

const data = JSON.parse(readFileSync(new URL('./smtp-bounce-codes.json', import.meta.url), 'utf8'));
const enhancedCodes = new Map(data.enhanced.map(row => [row.code, row]));
const replyCodes = new Map(data.replies.map(row => [row.code, row]));
const enhancedSyntax = /[245]\.(?:0|[1-9][0-9]{0,2})\.(?:0|[1-9][0-9]{0,2})/.source;
const enhancedPattern = new RegExp('^' + enhancedSyntax + '$');
// Start a logical line at a quoted SMTP reply or DSN Status field.
const embeddedPattern = new RegExp(
  /(?<![A-Za-z0-9_.])(?:[2345][0-9]{2}(?:[ \t]+|-[ \t]*)|status:[ \t]*)/.source +
  enhancedSyntax + /(?![A-Za-z0-9_.])/.source, 'gi');
const replyPattern = /^([2345][0-9]{2})(?:[ \t-]|$)/;
const statusPattern = /^status:[ \t]*/i;
const candidatePattern = /^[0-9]+\./;
const exactEnhanced = token => typeof token === 'string' && enhancedPattern.exec(token)?.[0] === token;
const ltrim = s => s.replace(/^[ \t]+/, '');

function scan(text) {
  if (typeof text !== 'string') throw new TypeError('text must be a string');
  let reply = null, enhanced = null;
  const warnings = [], messages = [];
  const warn = message => { if (!warnings.includes(message)) warnings.push(message); };
  for (const raw of text.replace(embeddedPattern, '\n$& ').split(/\r\n|\r|\n/)) {
    const line = raw.replace(/^[ \t]+|[ \t]+$/g, '');
    if (!line) continue;
    const status = statusPattern.exec(line);
    const match = status ? null : replyPattern.exec(line);
    let rest;
    if (status) rest = line.slice(status[0].length);
    else if (match) {
      const current = match[1];
      if (reply === null) reply = current;
      else if (current !== reply) { warn('multiple-reply-codes'); continue; }
      rest = ltrim(line.slice(match[0].length));
    } else if (/^[0-9]\./.test(line)) rest = line;
    else continue;
    const token = rest.split(status ? /[ \t(]/ : /[ \t]/, 1)[0];
    if (exactEnhanced(token)) {
      if (enhanced === null) enhanced = token;
      else if (enhanced !== token) { warn('multiple-enhanced-codes'); continue; }
      rest = ltrim(rest.slice(token.length));
    } else if (status || candidatePattern.test(token)) {
      warn('invalid-enhanced-code'); continue;
    }
    if (!status && rest) messages.push(rest);
  }
  if (reply && enhanced && reply[0] !== enhanced[0]) warn('class-mismatch');
  return [{ reply, enhanced, warnings }, messages];
}

export function parse(text) { return scan(text)[0]; }

export function lookup(code) {
  if (typeof code !== 'string') return null;
  if (replyCodes.has(code)) return { ...structuredClone(replyCodes.get(code)), fallback: false };
  if (!exactEnhanced(code)) return null;
  const [cls, subject, detail] = code.split('.');
  const group = data.classes[cls];
  const registryCode = `X.${subject}.${detail}`;
  const entry = enhancedCodes.get(registryCode);
  const common = { code, kind: 'enhanced', class: Number(cls), class_meaning: group.title.toLowerCase(), retry: group.retry };
  if (entry) return { ...structuredClone(entry), ...common, registry_code: registryCode, fallback: false };
  const category = data.subjects[subject];
  if (!category) return null;
  return { ...common, subject: category.title, title: `${cls}.${subject}.x ${category.title}`, summary: null,
    source: 'iana', fallback: true, references: [...new Set([...group.references, ...category.references])] };
}

export function explain(text, providerEntries = []) {
  const [parsed, messages] = scan(text);
  const interpretations = [];
  for (const entry of providerEntries) {
    const criteria = entry.match ?? {};
    const keys = Object.keys(criteria);
    if (!keys.length || keys.some(key => !['reply', 'enhanced', 'text_prefix'].includes(key))) continue;
    if (keys.some(key => typeof criteria[key] !== 'string' || !criteria[key])) continue;
    if (['reply', 'enhanced'].some(key => Object.hasOwn(criteria, key) && criteria[key] !== parsed[key])) continue;
    if (Object.hasOwn(criteria, 'text_prefix') && !messages.some(s => s.startsWith(criteria.text_prefix))) continue;
    interpretations.push({ ...structuredClone(entry), kind: 'provider_interpretation' });
  }
  return { ...parsed, reply_result: lookup(parsed.reply), enhanced_result: lookup(parsed.enhanced), provider_interpretations: interpretations };
}
