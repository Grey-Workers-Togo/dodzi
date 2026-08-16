# ADR-0010 — The regional scam corpus is the primary moat

**Status:** accepted
**Date:** 2026-08-15

## Context

Nothing in the technical architecture is hard to copy. Notification interception is a
documented Android API. An LLM call is an afternoon's work. Bitdefender and Norton have
better models and vastly more engineers; the local competitor already has the capture
layer shipped.

The one asset that cannot be copied on a short timescale is a **labelled, continuously
refreshed corpus of real scam messages in the languages and payment context of this
market**:

- Mobile-money scripts specific to T-Money, Flooz, Moov Money, Orange Money, MTN MoMo,
  Wave — including the operator-specific phrasing scammers imitate.
- French as written in Lomé, Ewe/Mina, pidgin, and the code-switching between them.
- Local institutional references: douane, the specific ministries and banks used in
  authority impersonation, local recruitment and visa scams.
- Seasonal and event-driven campaigns.

Global vendors are not collecting this and have no commercial reason to. Their models are
trained on IRS refund scams and Amazon account holds.

## Decision

The corpus is treated as the company's primary asset and is resourced accordingly.

- A named owner is responsible for corpus growth and quality from week 1, not week 6.
- Collection channels, in order of yield: user donations in the feedback flow; community
  and vendor WhatsApp/Telegram groups; screenshots from personal networks; operator and
  bank fraud bulletins; a public "forward the scam to our bot" campaign.
- Every sample is redacted before storage, labelled by scam family, and tagged with
  language and date.
- Quality is measured, not assumed: inter-annotator agreement κ ≥ 0.8 on a double-labelled
  set (doc 10 §6).
- Freshness is a tracked metric — **≥ 20% of samples from the last 30 days**. A corpus
  that stops refreshing produces a ruleset that stops working in roughly two months.
- The hard ham set (legitimate operator notifications, real family money requests) is part
  of the corpus and is treated with equal seriousness. It is what keeps the false-positive
  rate defensible.

Constraint from ADR-0005: samples are only stored with per-sample user consent. Corpus
growth is therefore slower than a "collect everything" approach. That trade is accepted
and is not up for revision.

## Consequences

**Positive**

- A compounding asset: every user makes detection better for every other user.
- Defensible against far better-resourced competitors, who cannot buy this.
- Enables per-family accuracy reporting, which is how the product actually improves.
- Directly valuable in partnership conversations with operators and banks — they have the
  fraud problem and no visibility into the scripts.

**Negative**

- Requires sustained human effort indefinitely. This is the least glamorous work in the
  project and the easiest to let slide. Guard against that with a named owner and a
  weekly metric.
- Consent-gated collection is slower (ADR-0005).
- The corpus contains real victim messages, even redacted. It needs access control, audit
  logging and a retention policy of its own (doc 04 §5, doc 06 §5).
- Geographic expansion means rebuilding the corpus per market. The moat protects the home
  market and does not travel — accept it, and treat each new market as a new corpus
  project.

## Alternatives rejected

| Alternative | Why rejected |
|---|---|
| Rely on a general LLM's world knowledge | Generic scam awareness misses local scripts and produces both misses and false positives on legitimate local messages |
| Buy or license a scam dataset | None exist for this region and language mix |
| Synthesise the corpus with an LLM | Useful for augmentation and mutation testing only; synthetic data does not capture how real scammers actually write |
| Scrape public groups without consent | Legally and ethically untenable for a privacy-positioned product |
