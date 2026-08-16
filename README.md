# Dodzi

**Prends le temps.** — Anti-fraud message analysis for messaging apps first, email later.

**Status:** pre-MVP, specification complete, ready to build
**Owner:** Grey
**Last updated:** 2026-08-15

> Building here? Read [`CLAUDE.md`](CLAUDE.md) first — it has the non-negotiable
> constraints, the stack, the repo layout and the build order.

---

## What this is

A consumer anti-fraud assistant that reads the messages a person actually receives —
WhatsApp, SMS, Telegram, Messenger, later email — and tells them, in their own language,
whether a message is trying to defraud them and **why**.

The wedge is deliberate: **most scams in our target market contain no URL and no
attachment.** They are pure social engineering in French, Ewe/Mina and pidgin, usually
ending in a mobile-money transfer or an OTP handover. URL-reputation tools — VirusTotal
and everything built on it — are structurally blind to those.

*Dodzi* is an Ewe name meaning patience. Every scam works by removing it. See
[doc 13](docs/13-naming.md) — the name still needs native-speaker and trademark
confirmation.

## Two things that changed on 2026-08-14

1. **Meta announced WhatsApp Scam Alert** — on-device ML over linguistic and
   conversational signals, non-contacts only, free, native. A substantial part of what
   this product was going to be. Docs 01 and 09 are revised accordingly. The surviving
   position is **cross-channel + compromised-contact scams + local scripts**.
2. **The build order changed.** The WhatsApp forward-to-check number ships *before* the
   Android app ([ADR-0014](docs/adr/0014-forward-to-check-ships-first.md)) — real users
   and a growing corpus in week 3, with nothing blocked on Play review or the IPDCP filing.

## Documentation map

| Doc | What it answers |
|---|---|
| [01 — Product brief](docs/01-product-brief.md) | Who it's for, what it does, why it still wins |
| [02 — Architecture](docs/02-architecture.md) | How the system is put together |
| [03 — Detection engine](docs/03-detection-engine.md) | How a verdict is actually computed |
| [04 — Data model](docs/04-data-model.md) | What we store, and what we deliberately don't |
| [05 — API spec](docs/05-api-spec.md) | Contract between clients and backend |
| [06 — Threat model](docs/06-threat-model.md) | How this gets attacked, including by scammers |
| [07 — Privacy & compliance](docs/07-privacy-and-compliance.md) | Togo Loi 2019-014, GDPR, Google Play policy |
| [08 — Roadmap](docs/08-roadmap.md) | Week-by-week to closed beta |
| [09 — Competitive analysis](docs/09-competitive-analysis.md) | WhatsApp Scam Alert, Scamio, Genie, Truecaller, the local competitor |
| [10 — Metrics & evaluation](docs/10-metrics-and-evaluation.md) | How we know it works |
| [11 — Delivery formats](docs/11-delivery-formats.md) | Android app, bots, what we're not building |
| [12 — WhatsApp forward-to-check](docs/12-whatsapp-forward-to-check.md) | Spec for the first surface to ship |
| [13 — Naming](docs/13-naming.md) | Why *Dodzi*, and what to verify |
| [14 — Multilingual](docs/14-multilingual.md) | Output vs input language, code-switching, Ewe/Mina phasing |
| [ADRs](docs/adr/README.md) | 16 decisions, with the reasoning preserved |

## The four things to read first

1. [ADR-0001](docs/adr/0001-notification-listener-as-primary-capture.md) — why an Android
   notification listener, and why a WhatsApp bot **cannot** read a consumer's chats. This
   is a platform constraint, not a difficulty.
2. [ADR-0014](docs/adr/0014-forward-to-check-ships-first.md) — why forward-to-check ships
   first, and what that means for the corpus.
3. [ADR-0015](docs/adr/0015-channel-capability-profiles.md) — how one engine serves
   channels that expose different amounts of information, without the inverted-safety bug.
4. [07 — Privacy & compliance](docs/07-privacy-and-compliance.md) — the notification
   listener is the highest-risk part of the product, legally and for Play approval. Both
   filings start in week 1.

## Delivery formats, in one table

| Surface | Role | Ships |
|---|---|---|
| **WhatsApp forward-to-check** | Validation + corpus engine, no install | First |
| **Android app** (Kotlin, native) | The real product — passive protection | Weeks 5–6 |
| Telegram bot | Second pull channel, group scanning | Week 5 |
| Web lookup page | "Is this number reported?" | Later |
| Discord bot, email module | Post-beta | Later |

Not building: browser extension, iOS app, desktop app, cross-platform framework.
Reasons in [doc 11](docs/11-delivery-formats.md).

## Repository layout (planned)

```
dodzi/
├── CLAUDE.md              # build instructions — read first
├── docs/                  # this documentation set
├── engine/                # THE PRODUCT — shared detection library
│   ├── envelope.py        # canonical Message / Verdict
│   ├── registry.py        # signal registration + availability resolution
│   ├── signals/           # text, sender, url, file, structural, behavioural
│   ├── scoring/           # fusion, renormalisation, banding, channel profiles
│   ├── reasons/           # localised reason templates — source of truth
│   ├── redact.py          # PII redaction — security-critical
│   └── fixtures/          # shared behavioural corpus (Python AND Kotlin)
├── backend/               # FastAPI, Postgres, Redis
├── channels/{whatsapp,telegram,discord}/
├── android/               # capture app, Kotlin native
├── email/                 # Gmail API / MS Graph, read-only
└── tools/                 # corpus curation, ruleset signing, eval harness
```

## Non-goals (v1)

- Not an antivirus. No device scanning, no file quarantine.
- Not a call blocker. Voice scams are real and large, but out of scope for v1.
- Not enterprise. No admin console, no SSO, no tenancy.
- Not iOS. Apple exposes no equivalent capability ([ADR-0006](docs/adr/0006-android-first-ios-deferred.md)).
- Not bulk spam. Gmail and the carriers already do that ([ADR-0004](docs/adr/0004-virustotal-is-one-signal-not-the-engine.md)).
