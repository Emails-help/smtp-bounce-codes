# Contributing to SMTP Bounce Codes

Submit changes through a pull request. Keep standardized meanings separate from provider-specific interpretations.

- Standard entries must trace to the pinned IANA registry or the applicable RFC. Preserve original registry code labels, titles and reference labels; paraphrase summaries.
- Provider interpretations require a first-party source URL, retrieval date and a minimal match. Do not submit full bounce messages, email addresses, credentials or identifying headers. New entries must have `verified: false` until independently reviewed.
- Unknown details must remain unknown. Do not infer a provider identity from an SMTP code.

After changing data, regenerate and run the offline checks from the repository root:

```sh
python3 scripts/build.py
python3 scripts/build.py --check
python3 -m unittest discover -s tests
node --test tests/lookup.test.mjs
```

Use Python 3.10+ and Node 20+. No runtime dependencies or live mail server queries are needed. The Python suite invokes Node for cross-language parity. Include source evidence and test results in the pull request.

The schema tests use an offline validator restricted to the JSON Schema keywords used in this repository; unsupported keywords fail rather than being ignored. A full Draft 2020-12 validator can also be used independently.
