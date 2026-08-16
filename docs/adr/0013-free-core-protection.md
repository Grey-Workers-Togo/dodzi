# ADR-0013 — Core protection stays free and uncrippled

**Status:** accepted
**Date:** 2026-08-15

## Context

The obvious monetisation is to limit detection on the free tier: N checks per day, or
warnings without reasons unless you pay. It converts well in some categories.

It fails here for three reasons:

1. **The users most likely to be defrauded are the least likely to pay.** First-smartphone
   users, older users, users reading in a second language. A paywall excludes exactly the
   population the product exists to protect.
2. **The corpus depends on volume** (ADR-0010). Every free user who reports a scam
   improves detection for everyone. Restricting the free tier shrinks the moat.
3. **It is indefensible in the market.** "We saw the scam but you hadn't paid, so we let
   it through" is not a position any anti-fraud product survives publicly.

There is also a cost fact that makes free viable: on-device analysis (ADR-0002) costs us
nothing per message. The marginal cost of a free user is the escalation rate, which is
already capped and monitored.

## Decision

Core protection — full detection, all channels the user grants, full explanations,
unlimited messages — is **free, permanently, with no message caps**.

Revenue comes from things that are genuinely additional:

- **Family protection:** monitor a consenting relative's device, verdicts only. Subject to
  every anti-stalkerware constraint in doc 06 §6 — if those cannot be met, the feature
  does not ship at any price.
- **Number and wallet lookup:** check a number before transacting with an unknown seller.
- **Human second opinion:** a reviewer looks at a high-stakes message within a set time.
- **Priority intelligence:** faster indicator updates during an active campaign.

Longer term, the real revenue is B2B2C — mobile-money operators and banks carry the
financial loss from successful fraud and have a direct interest in reducing it. That
requires the consumer product to exist at scale first, as proof.

## Consequences

**Positive**

- Maximum reach among the most vulnerable users, which is the product's purpose.
- Maximum corpus growth, which is the moat.
- A clean public story with no perverse incentive to under-protect.
- Free distribution is itself a competitive weapon against subscription suites.

**Negative**

- Revenue is deferred and uncertain. This must be funded — grant, operator partnership, or
  investment — and that funding requirement should be explicit in planning rather than
  wished away.
- Free users still cost money at the escalation tier. Mitigate with the Tier-1 resolution
  rate, aggressive URL/hash caching, and hard per-device quotas (doc 05 §rate limits).
- Abuse risk: free unlimited API-adjacent capability invites scripted probing. Device
  attestation and rate limits are load-bearing here (doc 06 §4).

## Alternatives rejected

| Alternative | Why rejected |
|---|---|
| Freemium with a daily check limit | Excludes the target population; "protection ran out" is an unacceptable failure mode |
| Free detection, paid explanations | Explanations are what make a warning work (ADR-0009). Selling them means selling the product's efficacy |
| Ad-supported | Ads in a trust product, next to fraud warnings, is corrosive — and the ad inventory would be worth very little |
| Paid-only from day one | No corpus, no scale, no moat, and it abandons the users who need it most |
