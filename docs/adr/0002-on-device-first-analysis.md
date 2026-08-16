# ADR-0002 — Analyse on-device first, escalate to cloud only on demand

**Status:** accepted
**Date:** 2026-08-15

## Context

Once the notification listener is in place, every message could be shipped to a server
and analysed with the best available model. That is the simplest architecture and
produces the best raw accuracy per message.

It is also unworkable here, for four independent reasons:

1. **Privacy.** An app that uploads every WhatsApp message a person receives is
   surveillance infrastructure regardless of intent. It also makes the regulatory
   position (ADR-0005, doc 07) far harder to defend.
2. **Latency.** The verdict must appear with the notification. A round trip on a
   congested 3G link is 400–1500 ms. Too slow to be useful at the moment of decision.
3. **Cost.** Running server-side inference — let alone an LLM — on every message of every
   user is economically impossible at free-tier pricing.
4. **User data cost.** Target users pay per megabyte. Background upload of all message
   traffic gets the app uninstalled, correctly.

## Decision

Three tiers, escalating only when justified:

- **Tier 1 — on device, always.** Rules, lexicons, local reputation cache, quantised
  classifier. No network. Target p50 ≤ 150 ms. Resolves the majority of messages.
- **Tier 2 — cloud.** Triggered only when the message contains a URL or attachment, the
  Tier-1 score is in the uncertain band (35–70), or the user explicitly asks. Payload is
  **redacted**.
- **Tier 3 — LLM adjudication.** High-stakes or novel patterns only. Target < 2% of
  messages. Redacted input, or full text only with a per-message consent tap.

The device is the default; the cloud is the exception. Escalation rate is a monitored
metric with an alert threshold (doc 10 §3).

## Consequences

**Positive**

- The privacy story is architectural, not a policy promise. "Your messages are analysed
  on your phone" is verifiable by watching network traffic.
- Works offline. Scams do not stop when the network does.
- Cost scales with escalations, not with message volume.
- Fast enough to be present at the moment of decision.

**Negative**

- The Kotlin fast path duplicates the Python rules engine. Mitigation: both are validated
  against a single shared fixture suite in CI; any disagreement fails the build.
- On-device model size is constrained (~5 MB quantised) on mid-range hardware, capping
  Tier-1 accuracy.
- Rule updates require a distribution channel with signing and rollback (ADR-0003 and
  doc 06 §3).
- Debugging is harder: we cannot inspect the message that produced a bad verdict unless
  the user donates it.

## Alternatives rejected

| Alternative | Why rejected |
|---|---|
| Cloud-only | Privacy, latency, cost, user data cost — all four fail |
| Device-only, no cloud tier | URL and file intel genuinely requires network lookups; and the shared indicator list is the crowd effect |
| Homomorphic / private-set-intersection lookups | Right idea, wrong decade for this latency and device class. Revisit for indicator lookup specifically |
