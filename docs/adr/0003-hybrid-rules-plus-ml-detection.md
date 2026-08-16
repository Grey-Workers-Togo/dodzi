# ADR-0003 — Hybrid detection: deterministic rules + ML + LLM tier

**Status:** accepted
**Date:** 2026-08-15

## Context

Three detection approaches were available:

- **Pure rules/lexicons.** Fast, explainable, debuggable, ship in week 2. Brittle against
  paraphrase; decay quickly.
- **Pure ML classifier.** Generalises better. Requires a corpus we do not have yet, and
  produces scores without reasons — which conflicts with ADR-0009.
- **Pure LLM.** Best semantic understanding of intent, handles novel scripts and
  code-switching. Too slow and too expensive per message, and cannot run on-device.

The MVP has an additional constraint: at week 2 we will have ~300 corpus samples. That is
enough to write rules against and nowhere near enough to train a model.

## Decision

All three, layered by cost, with rules as the permanent floor.

1. **Rules and lexicons ship first and are never removed.** They are the fallback whenever
   a model regresses or fails to load, and they are the source of the reason codes.
2. **ML (v1, week 7):** gradient-boosted trees over the *signal feature vector* plus a
   distilled multilingual text classifier. The GBM operating over named signals rather
   than raw text is deliberate — it keeps explanations attributable to signals.
3. **LLM (Tier 3):** adjudication of ambiguous/novel cases, generation of natural-language
   explanations from reason codes, and offline corpus clustering and labelling assistance.

Every model ships behind a flag with automatic fallback to rules, and behind staged
rollout with automatic rollback (doc 10 §5).

## Consequences

**Positive**

- Shippable product in week 2 without waiting for a corpus.
- Explanations come from named signals, so they survive the introduction of ML.
- Regression safety: the rules floor means a bad model cannot make the product worse than
  its baseline.
- The LLM tier gives coverage of novel scam scripts before rules exist for them, and
  those cases feed rule authoring.

**Negative**

- Three systems to maintain, evaluate and keep in agreement.
- The fusion layer becomes the place where subtle bugs hide; it needs its own tests.
- Rules require continuous curation — budget it as an operating cost, not a project
  (doc 03 §7, roughly 8-week decay without refresh).

## Alternatives rejected

| Alternative | Why rejected |
|---|---|
| Rules only, permanently | Decays; loses to paraphrase; ceiling too low |
| ML only | No corpus at week 2; no reasons; no safe fallback |
| LLM on every message | Cost, latency, and it cannot run on-device (violates ADR-0002) |
| Buy a third-party classifier | None are trained on Francophone West African scam patterns — which is the entire differentiator (ADR-0010) |
