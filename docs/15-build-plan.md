# 15 — Build Plan

**Status:** active · **Date:** 2026-08-16
**Audience:** the coding agent. One task per branch, one task per PR.

This plan is written to be executed task by task. Each task is self-contained: it states
the goal, the files, the spec it must satisfy, and a command that proves it works. Do not
start a task whose dependencies are unmet. Do not batch tasks.

---

## Standing rules

Read [`CLAUDE.md`](../CLAUDE.md) before every task. The constraint table there overrides
anything in this plan.

**The gate.** Every task ends with this passing. If it does not pass, the task is not done.

```bash
python -m pytest tests/ -q
ruff check engine/ backend/ channels/ tools/
mypy --strict engine/
```

From Milestone 2 onward, add:

```bash
python tools/eval/run.py --report          # must not regress recall or FP rate
```

**Branch/PR.** `feat/<task-id>-<slug>` off `develop`. One task per PR. The PR description
states which ADRs the change touches.

**When a task conflicts with an ADR:** stop and say so. Do not work around it. A
superseding ADR is cheap; a silently broken constraint is not.

---

## Current state (2026-08-16)

| Component | Status |
|---|---|
| `engine/envelope.py`, `registry.py`, `analyze.py` | ✅ done |
| `engine/scoring/fusion.py`, `banding.py` | ✅ mechanism done, **numbers untuned** |
| `engine/reasons/` + registry | ✅ done, FR + EN |
| `engine/normalize.py`, `signals/lexicons.py`, `signals/text.py` | ✅ 7 TXT families |
| `engine/fixtures/` + harness | ✅ 42 fixtures, 58 tests green |
| `engine/redact.py` | ❌ **missing — security-critical** |
| `tools/eval/` | ❌ missing — blocks all tuning |
| `channels/`, `backend/`, `android/` | ❌ not started |

**Known defect:** `Source.WHATSAPP` is mapped to the *forward* band profile in
`scoring/banding.py`. Passive WhatsApp capture will inherit over-sensitive thresholds.
Fixed by T0.1.

**Known limitation:** a textbook `mm_refund` scam currently scores 49 → `prudence`.
The fusion constants (`K=6.0`, `THETA=0.35`) are placeholders and the renormaliser grows
with the catalogue, so scores fall as signals are added. This is ADR-0015 working as
designed; it is fixed by calibration in T2.4, **not** by inflating weights.

---

# Milestone 0 — Close the gaps in what exists

Small, do them first, they unblock everything else.

### T0.1 — Add `Source.WHATSAPP_FORWARD`

- **Files:** `engine/envelope.py`, `engine/scoring/banding.py`, `tests/`
- **Spec:** [ADR-0015](adr/0015-channel-capability-profiles.md) rule 3, [doc 12](12-whatsapp-forward-to-check.md)
- **Do:** add `WHATSAPP_FORWARD = "whatsapp_forward"` to `Source`. Remap `PROFILES` so
  `WHATSAPP` → `_DEFAULT` (passive capture, full inputs) and `WHATSAPP_FORWARD` → `_FORWARD`.
- **Accept:** a test asserts the two sources resolve to different profiles, and that the
  same text yields a stricter band on `WHATSAPP` than on `WHATSAPP_FORWARD`.

### T0.2 — Toolchain and CI gate

- **Files:** `pyproject.toml`, `.github/workflows/ci.yml`, `Makefile`
- **Do:** pin `pytest`, `ruff`, `mypy` as dev deps. Configure `mypy --strict` for `engine/`
  only. Add `make gate` running the three commands above. CI runs `make gate` on every PR.
- **Accept:** `make gate` passes locally and in CI on a clean checkout.

### T0.3 — `engine/redact.py`

- **Files:** `engine/redact.py`, `tests/test_redact.py`
- **Spec:** [ADR-0002](adr/0002-on-device-first-analysis.md), [doc 04 §4](04-data-model.md), [doc 07](07-privacy-and-compliance.md)
- **Do:** replace PII with typed placeholders — `<PHONE>`, `<AMOUNT>`, `<NAME>`, `<EMAIL>`,
  `<ACCOUNT>`, `<CODE>`. Must handle Togolese formats: `+228 90 12 34 56`, `90121234`,
  `9X XX XX XX`, amounts as `75 000 F`, `75000 FCFA`, `75.000F`, and 4–8 digit OTP codes.
- **Accept:** adversarial test suite — spaced digits, mixed separators, amounts adjacent to
  phone numbers, codes inside words. **A single leak is a failing test, not a warning.**
  Include a property test: no output contains 6+ consecutive digits outside a placeholder.
- **Note:** treat a redaction bug as P0 forever. This file gets the most hostile tests in
  the repo.

### T0.4 — Privacy lint

- **Files:** `tools/lint_privacy.py`, wired into `make gate`
- **Spec:** CLAUDE.md "Privacy in code"
- **Do:** fail the build if any `log*`/`print` call takes `msg.content.text`,
  `sender.raw`, or a variable derived from them. AST-based, not grep. Allowlist file for
  reviewed exceptions, empty by default.
- **Accept:** a deliberately added `logger.info(msg.content.text)` fails the gate.

---

# Milestone 1 — Complete the signal catalogue

Depends on M0. Each task follows the same shape: signals + reason templates FR/EN + ≥3
positive and ≥3 hard-negative fixtures + mutation coverage.

### T1.1 — `STR.*` structural signals

- **Files:** `engine/signals/structural.py`, `engine/reasons/structural_reasons.py`, fixtures
- **Spec:** [doc 03 §2.4](03-detection-engine.md)
- **Signals:** `STR.AMOUNT` (currency amount present), `STR.WALLET_ID` (mobile-money
  number in a money-request context), `STR.PHONE_IN_TEXT`, `STR.LANG_MIX` (code-switching
  typical of bulk templates — see [doc 14 §4](14-multilingual.md)).
- **Note:** reuse the amount/phone matchers from `redact.py`. Do not write them twice.
- **Hard negatives:** a real Flooz balance SMS contains an amount and a number and must
  not become suspicious on that basis alone.

### T1.2 — `SND.*` sender signals

- **Files:** `engine/signals/sender.py`, reasons, fixtures
- **Spec:** [doc 03 §2.2](03-detection-engine.md), [ADR-0015](adr/0015-channel-capability-profiles.md)
- **Signals:** `SND.UNKNOWN`, `SND.FIRST_CONTACT`, `SND.FOREIGN_CC`, `SND.NAME_MISMATCH`.
- **Critical:** every one declares `requires=["sender.…"]` so it is *unavailable* — not
  non-firing — on the forward channel. Add a fixture proving a forwarded message and an
  Android-captured message with identical text produce different `available` sets and that
  the forwarded one is **not** scored as safer.
- `SND.SHARED_INDICATOR` waits for M4 (needs the indicator store).

### T1.3 — Remaining `TXT.*` families

- **Files:** extend `engine/signals/text.py`, `lexicons.py`, reasons, fixtures
- **Signals:** `TXT.JOB_LURE`, `TXT.INVEST_PROMISE`, `TXT.SECRECY`, `TXT.CHANNEL_SHIFT`,
  `TXT.SEXTORTION`, `TXT.ROMANCE_ESCALATION` (thread-level — may defer to T1.6).
- **Keep the discipline** documented at the top of `lexicons.py`: no bare high-frequency
  words. Every addition needs a hard negative that proves it stays narrow.

### T1.4 — Interaction bonuses

- **Files:** `engine/scoring/interactions.py`, fixtures
- **Spec:** [doc 03 §3](03-detection-engine.md), [ADR-0015](adr/0015-channel-capability-profiles.md) rule 2
- **Do:** declare the combinations that matter — `AUTHORITY × MM_REFUND × STR.WALLET_ID`,
  `PRIZE × ADVANCE_FEE`, `IMPERSONATE_CONTACT × STR.AMOUNT`, `OTP_REQUEST × SND.UNKNOWN`.
- **Accept:** a fixture proves a bonus does **not** fire when one participating signal was
  unavailable on that channel.

### T1.5 — Trust credits

- **Files:** `engine/scoring/trust.py`, fixtures
- **Spec:** [doc 03 §6](03-detection-engine.md)
- **Do:** known contact, long thread, previously-marked-safe sender subtract from the raw
  score. Declared as `requires` inputs like signals, so they are skipped when unavailable.
- **Accept:** the `IMPERSONATE_CONTACT` false-positive case — a real friend who genuinely
  changed number, in a long-running thread — drops below the alert band.

### T1.6 — `BHV.*` thread-level signals *(optional, defer if behind)*

`BHV.THREAD_ESCALATION`, `BHV.MASS_TEMPLATE` (SimHash). Needs thread history, so it is
Android-only for now. Strategic value is high — Meta's stated gap is contact scams
([doc 09 §0](09-competitive-analysis.md)).

---

# Milestone 2 — `tools/eval` — the unblocker

**Nothing after this ships without a green eval.** Until it exists, every threshold in the
repo is a guess, including the ones currently there.

### T2.1 — Corpus store and loader

- **Files:** `tools/corpus/`, `engine/corpus/schema.py`
- **Spec:** [doc 04 §2](04-data-model.md) `corpus_samples`, [doc 10 §2](10-metrics-and-evaluation.md)
- **Do:** on-disk corpus format (JSONL) with `text_redacted`, `lang` (`fr|en|ee|mixed`),
  `label`, `scam_family`, `source`, `donated_at`, `consent_ref`. Loader with
  train/val/held-out splitting **by family and by month, never randomly** — random splits
  leak templates and produce a flattering, meaningless number.
- **Also:** reserve a future-month slice never used in training, to measure decay.

### T2.2 — Evaluation harness

- **Files:** `tools/eval/run.py`
- **Spec:** [doc 10 §2](10-metrics-and-evaluation.md)
- **Report:** overall recall/precision, **per scam family**, **per language**, and **per
  channel capability mask**. A blended number hides that Ewe recall is near zero and that
  the forward channel has a lower ceiling.
- **Accept:** `python tools/eval/run.py --report` emits a table plus machine-readable JSON;
  `--baseline <path>` diffs against a previous run and exits non-zero on regression.

### T2.3 — Mutation harness

- **Files:** `tools/eval/mutate.py`
- **Spec:** [doc 03 §7](03-detection-engine.md), [doc 10 §2](10-metrics-and-evaluation.md)
- **Mutations:** homoglyph substitution, diacritic stripping, spacing insertion, leetspeak,
  synonym swap, French↔Ewe code-switch, word-order permutation.
- **Report clean vs mutated recall separately.** The gap is the evasion headroom and it
  predicts how fast the ruleset decays.
- **Accept:** a rule that dies under trivial mutation fails the gate.

### T2.4 — Threshold and curve calibration

- **Files:** `tools/eval/calibrate.py`, updates to `scoring/fusion.py` + `banding.py`
- **Do:** fit `K`, `THETA` and the per-channel band thresholds against the corpus to hit
  the doc 01 §7 target — **recall ≥ 85% at ≤ 2% FP**. Emit the fitted constants as data,
  not hand-edited literals.
- **Accept:** the `mm_refund` demo message reaches `arnaque`, and the hard-negative ham set
  stays below `prudence`.
- **Document** that thresholds are version-coupled to the signal catalogue: adding signals
  changes the renormaliser and requires re-calibration.

### T2.5 — Wire eval into the gate

CI comments the recall/FP delta on every PR touching `engine/`.

---

# Milestone 3 — WhatsApp forward-to-check

Depends on M0 and M2 (do not ship detection you have not measured). This is the first
surface real users touch — [ADR-0014](adr/0014-forward-to-check-ships-first.md).

Full spec: [doc 12](12-whatsapp-forward-to-check.md). Build it in this order.

### T3.1 — Adapter

`channels/whatsapp/adapter.py` — Cloud API payload → `Message(source=WHATSAPP_FORWARD)`.
Sender is absent by design; do not invent it. Unit tests from recorded fixture payloads.

### T3.2 — Webhook

`channels/whatsapp/webhook.py` — verify `X-Hub-Signature-256` over the **raw** body before
parsing, reject silently on mismatch, respond `200` immediately, process asynchronously,
idempotent on Meta's message ID. Meta retries aggressively.

### T3.3 — Renderer

`channels/whatsapp/render.py` — the four band headers from doc 12, max three reasons, plain
FR/EN. The `safe` reply must not read as a guarantee. **No user-facing string in this file**
— everything comes from `engine/reasons/` (CLAUDE.md).

### T3.4 — Interactive buttons

`[ C'était une arnaque ] [ Non, c'était vrai ] [ Quel numéro ? ]` → feedback, FP channel,
and sender recovery. The recovered number is the only way this channel contributes `SND.*`
evidence and indicator data.

### T3.5 — OCR path

Screenshots are the common habit here, not forwards. Image payload → OCR → same pipeline.
Budget for it now; it is not a v2 feature.

### T3.6 — Onboarding, STOP, rate limits

First-contact disclosure per doc 12 (including that analysis is **server-side** on this
channel — a different posture from the app, and it must not be blurred). Per-sender rate
limits; assume scammers probe (doc 06 §4).

### T3.7 — Privacy notice

Published and linked from onboarding. Must match actual behaviour exactly.

---

# Milestone 4 — Backend

Depends on M3. Contract is [doc 05](05-api-spec.md); schema is [doc 04](04-data-model.md).

- **T4.1** Migrations for the doc 04 schema. **No message-body column** — ADR-0005.
- **T4.2** `POST /v1/analyze` — reject unredacted payloads with `422`; idempotent on
  `message_id`; never return the numeric score (ADR-0009).
- **T4.3** `POST /v1/feedback` — reputation-weighted, per-sample donation consent.
- **T4.4** Indicator store — promotion after N independent confirmations, decay,
  **protected-entity allowlist** (operators, banks, emergency numbers) that can never be
  auto-promoted. Then add `SND.SHARED_INDICATOR`.
- **T4.5** Device tokens, rate limits, structured logging with a field allowlist.

---

# Milestone 5+ — Sketch

| Milestone | Contents | Notes |
|---|---|---|
| **5 — URL/file signals** | VirusTotal, RDAP domain age, typosquat, shortener expansion, redirect chain, `FILE.APK` | VT is one input, never decisive ([ADR-0004](adr/0004-virustotal-is-one-signal-not-the-engine.md)). Cache globally by URL/hash; circuit-break on spend |
| **6 — Telegram bot** | Same engine, forward-to-check + group scanning | Thin adapter ([ADR-0008](adr/0008-bots-are-thin-adapters.md)) |
| **7 — Android** | `NotificationListenerService`, Room + SQLCipher, Kotlin rules port, verdict UI | Kotlin port runs the **same** `engine/fixtures/` — disagreement fails the build ([ADR-0012](adr/0012-monorepo-with-shared-engine-package.md)) |
| **8 — Model v1** | GBM over signal features + distilled classifier, TFLite | Behind a flag, rules fallback always present ([ADR-0003](adr/0003-hybrid-rules-plus-ml-detection.md)) |
| **9 — Email** | Gmail API / MS Graph read-only, `EML.*` auth signals | [ADR-0011](adr/0011-email-via-readonly-oauth.md) |

---

## Non-code work that blocks shipping

The agent cannot do these. They are on the critical path anyway
([doc 08](08-roadmap.md), [doc 07](07-privacy-and-compliance.md)).

| Item | Owner | Blocks |
|---|---|---|
| Play notification-access declaration | founder | Milestone 7 release |
| IPDCP registration enquiry | founder | any real-user launch |
| WhatsApp Cloud API number + Business verification | founder | Milestone 3 |
| **Corpus: 300 → 2 000 labelled samples** | founder | **M2 calibration, and the entire product** |
| Confirm *Dodzi* name with Ewe speakers + trademark | founder | branding, Play listing |
| Verify Cloud API pricing before launch | founder | M3 cost model |

The corpus is the one that actually matters. Everything in Milestone 2 produces numbers,
and the numbers are only as good as the corpus behind them. 42 hand-written fixtures prove
the mechanism works; they prove nothing about real recall.

---

## Suggested first three prompts

```
Read CLAUDE.md and docs/15-build-plan.md. Execute Milestone 0 (T0.1–T0.4),
one commit per task. Run `make gate` after each.
```

```
Read CLAUDE.md and docs/15-build-plan.md. Execute T1.1 and T1.2. Pay particular
attention to the ADR-0015 fixture requirement in T1.2 — a forwarded message must not
score safer than the same text captured on-device.
```

```
Read CLAUDE.md and docs/15-build-plan.md. Execute Milestone 2. Start with T2.1;
do not skip the by-family-and-month split rule.
```
