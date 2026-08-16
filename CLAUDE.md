# CLAUDE.md — Working instructions for Dodzi

Read this before writing any code. Then read `docs/README.md` navigation and the ADRs it
points to. The docs are the specification; this file is how to work in the repo.

---

## What Dodzi is, in three lines

Dodzi warns people about fraud in the messages they actually receive — WhatsApp, SMS,
Telegram, later email — in French and local languages, with the reason and what to do.
Its differentiator is detecting **social-engineering scams that contain no link and no
attachment**, which is what most fraud in Francophone West Africa looks like.
The detection engine is the product; everything else is an adapter around it.

## Non-negotiable constraints

These come from ADRs. If a task seems to require breaking one, stop and flag it rather
than working around it.

| Constraint | Source |
|---|---|
| No message body is ever persisted server-side, except explicitly donated corpus samples | ADR-0005 |
| Text leaving the device is redacted (`<PHONE>`, `<AMOUNT>`, `<NAME>`, `<EMAIL>`, `<ACCOUNT>`, `<CODE>`) | ADR-0002, doc 04 §4 |
| Every signal must carry a localised, human-readable reason template, or it does not ship | ADR-0009 |
| The numeric score is never exposed through any API — bands only | ADR-0009, doc 06 §4 |
| Detection logic lives only in `engine/`. Adapters and renderers contain none | ADR-0008, ADR-0012 |
| A missing input means a signal is **skipped and the score renormalised** — never scored as zero | ADR-0015 |
| VirusTotal is one signal among many, never the decision | ADR-0004 |
| Rules engine is never deleted; it is the permanent fallback under any model | ADR-0003 |
| No `READ_SMS` / `RECEIVE_SMS`; no AccessibilityService | ADR-0001 |
| `engine/fixtures/` is the single source of truth for behaviour; Python and Kotlin must agree | ADR-0012 |

## Stack

- **Engine + backend:** Python 3.12, FastAPI, Pydantic v2, PostgreSQL, Redis
- **Android:** Kotlin, native (no Flutter/React Native — ADR-0016), Room + SQLCipher, TFLite
- **Bots:** Python, sharing `engine/` as a local package
- **Tooling:** `uv` or `poetry`, `ruff`, `mypy --strict` on `engine/`, `pytest`
- **Deploy:** Docker Compose on a single VPS behind Caddy. No Kubernetes (ADR-0007)

## Repo layout

```
dodzi/
├── CLAUDE.md              # this file
├── docs/                  # the specification
├── engine/                # THE PRODUCT — shared detection library
│   ├── envelope.py        # canonical Message / Verdict types
│   ├── registry.py        # signal registration + availability resolution
│   ├── signals/           # one module per family: text, sender, url, file, structural, behavioural
│   ├── scoring/           # fusion, renormalisation, banding, per-channel profiles
│   ├── reasons/           # localised reason templates — SOURCE OF TRUTH for user-facing text
│   ├── redact.py          # PII redaction — security-critical, test hard
│   └── fixtures/          # shared behavioural test corpus (Python AND Kotlin run it)
├── backend/               # FastAPI service (doc 05 is the contract)
├── channels/
│   ├── whatsapp/          # forward-to-check — Cloud API webhook (SHIP THIS FIRST)
│   ├── telegram/
│   └── discord/
├── android/               # capture app
├── email/                 # Gmail API / MS Graph, read-only
└── tools/                 # corpus curation, ruleset build+signing, evaluation harness
```

## Build order

Do not jump ahead. Each step is usable on its own.

1. **`engine/` core** — `Message`/`Verdict` types, signal registry with availability
   resolution, fusion + banding, reason templates, fixture harness. No I/O.
2. **Text signals** (`TXT.*`) — the `mm_refund`, `otp_request`, `authority`, `urgency`,
   `prize`, `advance_fee` families first. These carry the product.
3. **`tools/eval`** — recall/FP against the corpus, per scam family, clean and mutated.
   Nothing after this point ships without a green eval.
4. **`channels/whatsapp/`** — the forward-to-check webhook (doc 12). First real users.
5. **`backend/`** — persistence, indicators, feedback, rate limits.
6. **URL/file signals** — VirusTotal, RDAP domain age, typosquat, redirect chain.
7. **`channels/telegram/`**, then Discord.
8. **`android/`** — capture, on-device rules subset, verdict UI.
9. **Model v1**, then `email/`.

## Conventions

**Signals.** One signal per function, declared with what it needs:

```python
@signal("TXT.MM_REFUND", requires=["text"], weight=0.9, families=["mm_refund"])
def mm_refund(msg: Message) -> SignalResult | None:
    ...
```

- Signal codes are `FAMILY.NAME`, uppercase, stable forever. Never rename a shipped code —
  it appears in stored analyses and in Kotlin generated enums.
- A signal returns `None` when it does not fire, never a zero-confidence result.
- Every new signal needs: reason templates in `fr` and `en`, at least 3 positive fixtures,
  at least 3 hard-negative fixtures, and a mutation test.

**Text normalisation.** Always normalise before matching: Unicode NFKC, fold case, strip
diacritics, map homoglyphs, collapse repeated characters, normalise whitespace. Scammers
evade naive matching trivially (doc 03 §7).

**Language.** User-facing strings live only in `engine/reasons/`. Never hardcode a
user-facing string in a channel, a renderer or the Android app. French is primary.

**Privacy in code.**
- Never log message text, sender numbers, or anything derived from them. There is a CI
  lint rule; do not suppress it.
- Never send message text to VirusTotal. URLs and file hashes only.
- The redactor is security-critical. Treat a redaction bug as a P0.

**Testing.**
- `engine/fixtures/` is behaviour. Adding a signal without fixtures fails review.
- `pytest` must pass and the eval harness must not regress recall or FP rate.
- Mutation tests are part of the suite, not an optional extra.

## What not to do

- Do not add a message-body column to the database. Requires a superseding ADR.
- Do not put thresholds, keywords or scoring anywhere outside `engine/`.
- Do not score a missing input as zero — read ADR-0015 before touching fusion.
- Do not build a "WhatsApp bot" that reads a user's chats. It is impossible; see ADR-0001.
  Forward-to-check is the supported direction.
- Do not introduce Kubernetes, a message bus, microservices, or Celery at this stage.
- Do not optimise for bulk spam. Gmail and the carriers already do that (ADR-0011).
- Do not expose the numeric score in an API response.

## Definition of done for a component

- Fixtures pass in CI, Python and (where applicable) Kotlin
- Eval harness shows no regression in recall or false-positive rate
- Reason templates exist in French and English for every new signal
- No new user-facing string outside `engine/reasons/`
- `ruff` clean, `mypy --strict` clean on `engine/`
- Privacy lint clean — nothing logs content
