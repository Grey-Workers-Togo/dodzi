# 08 — Roadmap to Closed Beta

**Status:** revised v2 · **Date:** 2026-08-15 · **Target:** closed beta by 2026-10-10
**Revised after ADR-0014** — forward-to-check now ships before the Android app.

---

## What changed from v1

The original plan shipped the Android app first and treated bots as week 5–6 extras. Three
things forced a reorder (ADR-0014):

- Two filings with unknown latency sit on the app's critical path (Play declaration, IPDCP).
- The corpus — the primary moat — did not exist and had no collection mechanism until week 6.
- Meta announced WhatsApp Scam Alert on 2026-08-14, making *validating detection quality on
  local scripts* more urgent than building capture plumbing.

The destination is unchanged: the Android app is the only passive surface and remains the
product. This is a reordering, not a retreat.

## Reality check on "all platforms in 4–8 weeks"

Still achievable, for the same architectural reason: **one Android notification listener
covers WhatsApp, SMS, Telegram, Messenger, Instagram and Signal.** You are building one
capture surface plus thin adapters.

Not achievable, and cut from the MVP:

- A WhatsApp bot that reads chats — impossible at any timescale (ADR-0001)
- iOS — platform forbids it (ADR-0006)
- An ML model with real accuracy — the corpus will be too small. Week 7 gives a first
  model; **the rules engine is what ships**
- A public Play listing — review latency is outside your control. Beta ships on closed
  testing tracks

## Critical path

```
Play declaration + IPDCP filing ──────────────────────────────► (external latency)
Corpus collection ────────────────────────────────────────────► (never stops)
        │
engine ──► forward-to-check ──► REAL USERS ──► backend ──► Android ──► BETA
                                    │
                                    └── corpus + feedback loop running from week 3
```

Both filings still start in **week 1**, even though nothing in weeks 1–4 depends on them.
Started in week 5, they become the launch blocker.

---

## Week 1 — Engine core and the two long-lead items

| Track | Deliverable |
|---|---|
| Compliance | Play Console account live; skeleton app requesting notification access submitted to internal testing; declaration drafted. IPDCP contacted for the registration procedure |
| Corpus | 300+ real scam messages collected from personal networks, community groups, screenshots and operator fraud bulletins; redacted, labelled by family |
| Engine | `Message`/`Verdict` types; signal registry with availability resolution (ADR-0015); fusion + banding; fixture harness. No I/O |
| Naming | Confirm *Dodzi* with Ewe speakers; trademark and domain check (doc 13) |

**Exit:** a labelled corpus to measure against, an engine skeleton that runs it, both
filings in flight.

## Week 2 — Text signals and the eval harness

| Track | Deliverable |
|---|---|
| Engine | `TXT.*` signals: `mm_refund`, `otp_request`, `authority`, `urgency`, `prize`, `advance_fee`, `impersonate_contact`. Reason templates FR + EN for each |
| Tooling | `tools/eval` — recall and FP per scam family, clean and mutated. Nothing ships after this without a green eval |
| Robustness | Normalisation pipeline (NFKC, case fold, diacritic strip, homoglyph map) + mutation harness |

**Exit:** a measurable baseline on the corpus. You now know whether the idea works.

## Week 3 — WhatsApp forward-to-check → first real users

| Track | Deliverable |
|---|---|
| Channel | Cloud API number verified; webhook with signature verification, idempotency, async processing; adapter → `Message(source="whatsapp_forward")`; OCR for screenshots |
| UX | Verdict rendering for all four bands; three interactive buttons (feedback, "not a scam", "quel numéro ?"); onboarding + STOP |
| Compliance | Bot privacy notice published; server-side analysis disclosed plainly |
| Release | **Soft launch to 20–50 people** via personal networks |

**Exit:** real users, real messages, corpus growing daily, feedback loop running.
This is the milestone that matters.

## Week 4 — Backend, indicators, URL intel

| Track | Deliverable |
|---|---|
| Backend | FastAPI + Postgres + Redis; `/v1/analyze`, `/v1/feedback`, `/v1/indicators/lookup` per doc 05 |
| Intel | Shared indicator list with reputation weighting, protected-entity allowlist, decay |
| URL signals | VirusTotal, RDAP domain age, typosquat, shortener expansion, redirect chain |
| Security | Redactor component + adversarial tests; TLS pinning; device tokens |

## Week 5 — Telegram bot and Android capture starts

| Track | Deliverable |
|---|---|
| Channel | Telegram forward-to-check + group scanning, on the same engine |
| Android | `NotificationListenerService` capturing from granted apps; Room + SQLCipher; per-app grant UI |
| Parity | Kotlin rules subset running the shared fixture suite; disagreement fails the build |

## Week 6 — Android verdict UI → alpha

| Track | Deliverable |
|---|---|
| Android | Risk banner with three reasons and advice; message list; feedback tap; escalation audit log |
| Priority signals | `TXT.IMPERSONATE_CONTACT` and `BHV.THREAD_ESCALATION` — the compromised-contact gap Meta stated it does not cover (doc 09 §3) |
| Release | **Android alpha, 10–20 friendly users**, covering WhatsApp + SMS + Telegram + Messenger |

## Week 7 — Model v1 and hardening

| Track | Deliverable |
|---|---|
| ML | GBM over signal features + distilled multilingual classifier; quantised TFLite; behind a flag with automatic rules fallback |
| Robustness | Threshold tuning per channel profile; FP review of every alpha complaint |
| Perf | On-device p50 ≤ 150 ms, p95 ≤ 400 ms; battery and data measurement |

## Week 8 — Closed beta

| Track | Deliverable |
|---|---|
| Release | **Closed beta, 100–300 users** via Play closed testing |
| Metrics | Dashboard for the three headline metrics; daily FP triage |
| Compliance | Data safety form verified against a real traffic capture; privacy policy published; DPIA drafted |
| Support | In-app report path; response SLA |

Email module (doc 02 §5.5, ADR-0011) moves to post-beta. It was the least load-bearing
item and the reorder pushed it out.

---

## Team assumption

**2–3 engineers** plus part-time corpus curation. With one engineer, double every phase
and cut the Discord bot and email module entirely.

Note that weeks 1–4 are almost entirely backend/Python. A solo founder can reach real
users and a running corpus without touching Android at all — which is another argument
for this ordering.

## Ordered kill-list if you fall behind

1. Discord bot
2. Email module
3. ML model v1 — rules alone are a shippable product
4. Telegram bot
5. Everything else is the product

## Definition of done for the beta

- Recall ≥ 85% at ≤ 2% FP on the held-out corpus, reported **per channel profile**
- p50 on-device latency ≤ 150 ms
- Zero incidents of unredacted content reaching the server, verified by traffic audit
- Play notification-access declaration approved, or a documented path to it
- Erasure and export flows working end to end
- ≥ 2 000 labelled corpus samples, ≥ 20% from the last 30 days
