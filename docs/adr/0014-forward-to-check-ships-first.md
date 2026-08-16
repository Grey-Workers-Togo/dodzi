# ADR-0014 — WhatsApp forward-to-check is the first surface to ship

**Status:** accepted
**Date:** 2026-08-15
**Amends:** ADR-0001 (clarifies what "a WhatsApp bot is impossible" does and does not mean)

## Context

The original plan shipped the Android app first, with bots following in weeks 5–6. Three
things changed that ordering.

1. **Two filings sit on the critical path with unknown latency.** The Play
   notification-access declaration and the IPDCP registration (doc 07) both gate shipping
   the app to real users, and neither timeline is ours to control.
2. **We have no corpus.** ADR-0010 identifies the regional corpus as the primary moat, and
   at week 1 it does not exist. Every week without a collection mechanism is a week the
   moat does not grow.
3. **Meta announced WhatsApp Scam Alert on 2026-08-14** — on-device ML over linguistic and
   conversational signals for messages from non-contacts. Our WhatsApp-passive
   differentiation narrowed sharply overnight (doc 09). Validating detection *quality* on
   local scam scripts is now more urgent than building capture plumbing.

Separately, a distinction in ADR-0001 was being over-applied. "A WhatsApp bot cannot read
a consumer's chats" is true. But a user **forwarding a message to a business number** is
the direction the Cloud API explicitly supports, requires no special approval, and takes
about a week to build.

## Decision

Ship the **WhatsApp forward-to-check number first** (doc 12), before the Android app.

Order becomes:

1. `engine/` core + text signals + eval harness
2. WhatsApp forward-to-check
3. Backend persistence, indicators, feedback
4. Telegram bot
5. Android app (as the filings clear)
6. Model v1, email

The Android app remains the strategic goal. It is the only passive surface, and passive is
what protects users who never become suspicious. This ADR changes the order, not the
destination.

## Consequences

**Positive**

- Real users in week 2–3 instead of week 5.
- Corpus collection starts immediately, and every sample arrives consented and
  user-labelled through the feedback buttons.
- Detection quality is validated against real local messages before any Android
  investment.
- Nothing on the critical path waits for a filing or a store review.
- Word-of-mouth distribution costs nothing: *"envoie-le à Dodzi"* needs no install.
- If detection turns out to be weak, we learn it in week 3 for the price of a webhook
  rather than in week 8 for the price of an app.

**Negative**

- The first surface is **pull, not passive** — it reaches only users who are already
  suspicious, which is not the population the product exists for. Do not mistake early
  traction here for product-market fit on the real problem.
- No sender signals on forwarded messages (doc 12), so early detection accuracy will
  understate what the app can do. Mitigated by ADR-0015's per-channel profiles.
- Server-side analysis on this channel is a different privacy posture from the app's
  on-device story. It must be disclosed separately and must not be blurred in marketing.
- Meta Cloud API costs are real and their pricing has changed before. Verify before
  launch; do not let this channel's cost scale unbounded.
- Delays the Play declaration unless it is submitted in parallel anyway. **It must be.**
  A skeleton app for the declaration is still a week-1 task.

## Alternatives rejected

| Alternative | Why rejected |
|---|---|
| Android app first, as originally planned | Blocks on filings; no corpus for weeks; no validation of detection quality |
| Telegram bot first | Faster to build, but Telegram penetration in the target market is far below WhatsApp. Wrong audience for corpus collection |
| Wait for the filings before shipping anything | Wastes weeks of validation and corpus growth for no benefit |
| Skip the app, be forward-to-check only | Abandons passive protection, which is the actual product thesis and the only defence for users who never get suspicious |
