# smtp-bounce-codes

Explain SMTP bounce messages offline. Paste a raw bounce, an SMTP reply or a DSN `Status:` field. You get the reply and enhanced status codes, their standard meaning, and whether a retry can help.

- **Standard meanings** come from the IANA SMTP Enhanced Status Codes registry and RFC 5321/7504. All 81 registered enhanced codes and 26 basic reply codes are included.
- **Provider meanings** (Gmail, Microsoft 365 / Outlook.com, Yahoo) are kept in separate files. Each entry links to the provider's own documentation, and none is mixed into the standard data.
- Python 3.10+ and Node 20+, no dependencies, no network access. Both give identical results, and the tests check this.

Maintained by [Emails.help](https://emails.help). Try it in the browser: [Bounce Message Explainer](https://emails.help/tools/bounce-message-explainer).

## Quick start

Python:

```python
from smtp_bounce_codes import explain

result = explain("host gmail-smtp-in.l.google.com[142.250.4.27] said: 550-5.1.1 The email account that you tried to reach does not exist.")
result["reply"], result["enhanced"]           # ('550', '5.1.1')
result["enhanced_result"]["title"]            # 'Bad destination mailbox address'
result["enhanced_result"]["retry"]            # 'no'
```

JavaScript:

```js
import { explain } from 'smtp-bounce-codes';

const result = explain("Diagnostic-Code: smtp; 554 5.7.1 Service unavailable");
result.reply;                     // '554'
result.enhanced_result.title;     // 'Delivery not authorized, message refused'
```

`parse(text)` returns only the codes and any warnings. `lookup(code)` explains a single code such as `"5.7.26"` or `"550"`.

## Provider meanings

Providers attach their own meaning to some codes. Gmail's `550 5.7.26`, for example, names the failed check. The meanings are in `data/providers/*.json`. Pass the ones you want to `explain`:

```python
import json
from pathlib import Path
from smtp_bounce_codes import explain

entries = [e for p in Path("data/providers").glob("*.json") for e in json.loads(p.read_text())]
explain("550-5.7.26 Unauthenticated email from example.com is not accepted due to domain's DMARC policy", entries)["provider_interpretations"]
```

The text of a bounce alone doesn't prove which provider sent it. So each entry only matches on criteria specific to that provider:

| Provider | Entries | Match | Source |
| --- | --- | --- | --- |
| Gmail | 55 | reply + enhanced code + the opening words of Gmail's message | [Gmail SMTP errors and codes](https://knowledge.workspace.google.com/admin/support/troubleshooting/gmail-smtp-errors-and-codes) |
| Microsoft 365 / Outlook.com | 35 | enhanced codes that only Microsoft defines (none are in the IANA registry) | [NDRs and SMTP errors in Exchange Online](https://learn.microsoft.com/en-us/troubleshoot/exchange/email-delivery/ndr/non-delivery-reports-in-exchange-online) |
| Yahoo | 1 | Yahoo's `[TS…]` deferral markers | [Yahoo Sender Hub SMTP error codes](https://senders.yahooinc.com/smtp-error-codes/) |

Every entry records its source URL and retrieval date. Meanings and actions are short paraphrases, not copies of the provider's text. A provider meaning never replaces the standard one, and the results keep the two apart.

## Data

| File | Contents |
| --- | --- |
| `dist/smtp-bounce-codes.json` | Generated bundle of classes, subjects, enhanced codes and reply codes |
| `data/reply-codes.json` | Basic reply codes with their RFC 5321 / RFC 7504 sections |
| `data/enhanced-summaries.json` | One plain-language sentence per registered enhanced code |
| `data/providers/*.json` | Provider meanings (see above) |
| `sources/iana/` | Pinned copies of the IANA registry CSVs and their SHA-256 hashes |
| `schema/` | JSON Schema (draft 2020-12) for every file |

Registry entries are stored the way IANA lists them, as `X.<subject>.<detail>`, and are never expanded per class. Looking up `5.7.26` combines the class meaning (5 = permanent) with the `X.7.26` entry. For an unregistered detail code such as `5.7.999` you get only the subject meaning (`5.7.x`), marked `fallback: true`.

## Updating

- **IANA snapshot:** replace the CSVs in `sources/iana/`, update `SOURCES.md`, run `python scripts/build.py`, then run the tests.
- **Provider entries:** take them from the provider's own documentation only. Include the URL and retrieval date, and keep the match criteria specific (see `tests/test_providers.py`).

```
python -m unittest discover -s tests
node --test tests/lookup.test.mjs
python scripts/build.py --check
```

## License

MIT. See [LICENSE](LICENSE).
