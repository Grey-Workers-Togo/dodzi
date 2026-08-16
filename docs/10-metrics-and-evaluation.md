# 10 — Metrics & Evaluation

**Status:** draft v1 · **Date:** 2026-08-15

---

## 1. The only three numbers that decide whether this works

| Metric | Target at beta | Why this one |
|---|---|---|
| **Recall on held-out scam corpus** | ≥ 85% | If we miss scams, the product does nothing |
| **False-positive rate on ham** | ≤ 2% | One wrong warning about a family member destroys trust permanently |
| **Alert→confirm rate** | ≥ 30% of alerted users tap "c'était une arnaque" | Proof the alert landed *before* the money moved |

Downloads, DAU and retention are lagging indicators of these three. Do not optimise them
directly at the MVP stage.

## 2. Offline evaluation

### Corpus splits
- **Train** 70% / **Validation** 15% / **Held-out test** 15%
- Split **by scam family and by month**, not randomly. Random splits leak templates
  between train and test and produce a flattering, meaningless number.
- Reserve a **future-month** slice never used in training, to measure decay honestly.

### Metrics reported per family
Overall recall hides failures. Report per scam family:

| Family | Recall | Precision | Support |
|---|---|---|---|
| `mm_refund` | | | |
| `otp_theft` | | | |
| `prize` | | | |
| `advance_fee` | | | |
| `job_lure` | | | |
| `romance` | | | |
| `invest` | | | |
| `impersonate_contact` | | | |
| `phishing_link` | | | |
| `sextortion` | | | |

A family below 70% recall is a rules gap, and it gets a named owner.

### Ham corpus — build this deliberately
The ham set must be *hard*, not easy. Include:
- Real mobile-money confirmations from operators
- Legitimate bank and operator notifications
- Genuine urgent family messages about money ("envoie-moi 5000 pour le taxi")
- Legitimate delivery and customs notices
- Marketing SMS the user opted into
- Messages from unknown-but-legitimate numbers (new colleague, seller on a marketplace)

If the ham set is only "hello how are you", the FP rate is fiction.

### Mutation testing
Every rule is evaluated against generated variants: homoglyph substitution, diacritic
stripping, spacing insertion, leetspeak, synonym swap, French↔Ewe code-switching,
word-order permutation. **Report recall on mutated corpus separately** — the gap between
clean and mutated recall is the evasion headroom, and it is the number that predicts how
fast the ruleset decays.

## 3. Online metrics (beta)

| Metric | Instrumentation | Alert threshold |
|---|---|---|
| Verdict latency p50 / p95 (on-device) | client timer | p50 > 150 ms |
| Escalation rate | % of messages reaching Tier 2 | > 20% (cost blowout) |
| Tier-3 rate | % reaching LLM | > 2% |
| "Wrong" feedback rate on alerts | feedback endpoint | > 8% |
| Alert→confirm rate | feedback endpoint | < 20% |
| Per-user daily alert count | client | > 5/day median = alarm fatigue |
| Battery drain attributable | Android battery stats | > 2%/day |
| Data used per day | client | > 1 MB/day |
| Crash-free sessions | crash reporter | < 99.5% |
| Indicator promotion rate | backend | anomalous spikes = poisoning attempt |

**Alarm fatigue is the silent killer.** If a user sees more than a handful of warnings a
day, they stop reading them and the product becomes noise. Track median alerts/user/day
as carefully as recall.

## 4. False-positive triage process

Non-negotiable during alpha and beta: **every single FP gets reviewed within 24 hours.**

1. User taps "ce n'est pas une arnaque"
2. Sample is queued with its signal vector (content only if the user donates it)
3. Reviewer classifies: rule too broad · missing trust credit · genuine edge case · model error
4. Fix lands in the next ruleset; the sample enters the ham corpus permanently
5. Suppression is applied locally for that user immediately, without waiting for the fix

## 5. A/B and rollout discipline

- Rulesets and models ship behind staged rollout: 5% → 25% → 100%.
- Automatic rollback triggers: crash rate up, FP feedback rate up > 50% relative, latency
  p95 regression > 2×.
- Never ship a model without the rules fallback path tested in the same build.

## 6. Corpus health

The corpus is the moat, so measure it like an asset:

| Metric | Target |
|---|---|
| Total labelled scam samples | 300 (w1) → 2 000 (beta) → 10 000 (6 mo) |
| Labelled ham samples | ≥ 3× scam count |
| Families with ≥ 100 samples | ≥ 8 |
| Samples from the last 30 days | ≥ 20% of total |
| Languages represented | FR, EN, Ewe/Mina, pidgin |
| Inter-annotator agreement | κ ≥ 0.8 on a 200-sample double-labelled set |

The "last 30 days" figure is the one that predicts decay. A corpus that stops refreshing
is a ruleset that stops working within about two months.

## 7. Reporting cadence

- **Daily** during beta: FP queue depth, alert volume, crash rate
- **Weekly:** the three headline metrics, per-family recall, corpus growth
- **Per release:** full offline evaluation, clean and mutated, versus the previous version
