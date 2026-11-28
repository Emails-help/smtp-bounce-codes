export type ParseWarning = 'invalid-enhanced-code' | 'multiple-reply-codes' | 'multiple-enhanced-codes' | 'class-mismatch';
export interface Parsed {
  reply: string | null;
  enhanced: string | null;
  warnings: ParseWarning[];
}
export interface StandardResult {
  code: string;
  kind: 'reply' | 'enhanced';
  class: 2 | 3 | 4 | 5;
  class_meaning: string;
  subject: string;
  title: string;
  summary: string | null;
  retry: 'no' | 'later' | 'n/a';
  references: string[];
  source: 'iana' | 'rfc5321' | 'rfc7504';
  fallback: boolean;
  registry_code?: string;
  typical_reply_codes?: string;
}
export interface ProviderEntry {
  provider: string;
  match: { reply?: string; enhanced?: string; text_prefix?: string };
  meaning: string;
  action: string;
  source_url: string;
  retrieved: string;
  verified: boolean;
}
export interface Explanation extends Parsed {
  reply_result: StandardResult | null;
  enhanced_result: StandardResult | null;
  provider_interpretations: (ProviderEntry & { kind: 'provider_interpretation' })[];
}
export function parse(text: string): Parsed;
export function lookup(code: string): StandardResult | null;
export function explain(text: string, providerEntries?: readonly ProviderEntry[]): Explanation;
