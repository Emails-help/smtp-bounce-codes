# smtp-bounce-codes

Offline lookup for SMTP reply codes (`550`, `421`) and enhanced status codes (`5.1.1`, `4.7.0`), built from the IANA registry and the RFCs that define them. It is for reading bounce messages: what the server said, whether it is permanent, and whether retrying makes sense.

```js
import { explain } from 'smtp-bounce-codes';

explain('550 5.1.1 <user@example.com>: Recipient address rejected: User unknown');
// enhanced_result.title   → "Bad destination mailbox address"
// enhanced_result.summary → "The recipient mailbox does not exist."
// enhanced_result.retry   → "no"
```

- **Sourced, not guessed.** Every enhanced code comes from a pinned copy of the IANA SMTP Enhanced Status Codes registry; basic reply codes come from RFC 5321 and RFC 7504. The pinned files and their SHA-256 hashes are listed in [`sources/iana/SOURCES.md`](sources/iana/SOURCES.md).
- **Standard meaning kept apart from provider meaning.** What a code means in the standard and what Gmail or Microsoft mean when they send it are reported separately, so one never overwrites the other.
- **Honest fallbacks.** A code that is not registered (`4.7.999`) resolves to its class and subject, flagged `fallback: true`, instead of an invented title.
- **Offline and dependency-free.** No network calls, no runtime dependencies. The same JSON ships in the JavaScript and Python packages, and CI checks they give identical answers.

Maintained by [Emails.help](https://emails.help). For a hosted version, see the [Bounce Message Explainer](https://emails.help/tools/bounce-message-explainer).

## Install

The packages have not been published to npm or PyPI yet. Until then, install from a checkout:

```sh
git clone https://github.com/Emails-help/smtp-bounce-codes
cd smtp-bounce-codes

# JavaScript (Node 20+)
npm install ./js

# Python (3.10+)
pip install ./python
```

Or use the data directly: [`dist/smtp-bounce-codes.json`](dist/smtp-bounce-codes.json).

## Use

Three functions, the same in both languages.

| Function | What it does |
| --- | --- |
| `parse(text)` | Finds the first reply code and enhanced code in an SMTP reply or a DSN `Status:` field, with warnings for invalid or conflicting codes. |
| `lookup(code)` | Resolves one code (`"550"` or `"5.1.1"`) to its standard meaning, or `null` if it is not a valid code. |
| `explain(text, providerEntries?)` | Runs `parse`, looks up both codes, and attaches any provider interpretations you pass in that match. |

### JavaScript

```js
import { lookup, parse } from 'smtp-bounce-codes';

parse('550 5.1.1 Recipient address rejected');
// { reply: '550', enhanced: '5.1.1', warnings: [] }

lookup('5.1.1');
// {
//   code: '5.1.1', kind: 'enhanced', class: 5,
//   class_meaning: 'permanent failure',
//   subject: 'Addressing Status',
//   title: 'Bad destination mailbox address',
//   summary: 'The recipient mailbox does not exist.',
//   retry: 'no', registry_code: 'X.1.1',
//   typical_reply_codes: '451, 550',
//   references: ['[RFC 3463] (Standards Track)'],
//   source: 'iana', fallback: false
// }
```

TypeScript types are included (`index.d.ts`).

### Python

```python
from smtp_bounce_codes import explain

result = explain("452 4.2.2 Mailbox full")
result["reply_result"]["title"]     # 'Requested action not taken: insufficient system storage'
result["enhanced_result"]["title"]  # 'Mailbox full'
result["enhanced_result"]["retry"]  # 'later'
```

## What a result contains

| Field | Meaning |
| --- | --- |
| `code` | The code as looked up. |
| `kind` | `reply` (three digits) or `enhanced` (`class.subject.detail`). |
| `class`, `class_meaning` | 2 success, 3 intermediate, 4 transient failure, 5 permanent failure. |
| `subject`, `title`, `summary` | The registry subject and title, and a short plain-English summary. Titles are kept as the registry states them; summaries are paraphrased. |
| `retry` | `no`, `later` or `n/a`, from the code's class. |
| `registry_code` | The registry's own label, such as `X.1.1`. |
| `references`, `source` | Where the meaning comes from: `iana`, `rfc5321` or `rfc7504`. |
| `fallback` | `true` when the exact code is unregistered and the answer comes from its class and subject only. |

## Provider interpretations

Providers attach their own meanings to codes. Some use codes the registry never assigned (`5.7.708` resolves only to the general `5.7.x` Security or Policy Status), and others add their own explanation to a registered code. `explain` accepts a list of provider entries and returns the matching ones in `provider_interpretations`, separate from the standard results. Each entry must carry the provider's own documentation URL and the date it was read; see the `ProviderEntry` type and [CONTRIBUTING.md](CONTRIBUTING.md).

A code never identifies a provider. If you know which server sent the bounce, pass only that provider's entries.

## Data

```text
data/reply-codes.json          Basic reply codes (RFC 5321, RFC 7504)
data/enhanced-summaries.json   Plain-English summary per registry code
sources/iana/*.csv             Pinned IANA registry files, byte-for-byte
schema/*.schema.json           JSON Schema (Draft 2020-12) for every file
dist/smtp-bounce-codes.json    The combined file the packages ship
```

`scripts/build.py` regenerates the combined file deterministically; `scripts/build.py --check` fails if the committed copies are out of date. CI runs both, the Python tests on 3.10–3.13, the Node tests on 20 and 22, and a cross-language parity check.

## Contributing

Corrections need a source: the registry, an RFC, or for provider entries the provider's own documentation. See [CONTRIBUTING.md](CONTRIBUTING.md). Report security problems privately as described in [SECURITY.md](SECURITY.md).

## Licence

Code and data: [MIT](LICENSE). The IANA registry files in `sources/iana/` are reproduced unchanged from [iana.org](https://www.iana.org/assignments/smtp-enhanced-status-codes/).
