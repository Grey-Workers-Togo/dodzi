# ADR-0001 — Android notification listener is the primary capture surface

**Status:** accepted
**Date:** 2026-08-15
**Supersedes:** an earlier working assumption that WhatsApp coverage would come from the Meta Business API

## Context

The product needs to see the messages a consumer receives on WhatsApp, SMS, Telegram and
Messenger. Four routes were considered.

**Platform reality:**

- **WhatsApp Cloud/Business API** delivers only messages sent *to a business number the
  developer controls*. It cannot deliver a consumer's personal incoming messages, which
  are end-to-end encrypted. There is no consumer read API and there will not be one.
- **Unofficial WhatsApp libraries** (web-client reverse engineering) violate the ToS,
  get numbers banned, and would be indefensible in a security product.
- **`READ_SMS`** covers SMS only and is a Play-restricted permission with a narrow
  approved-use list and a separate review path.
- **AccessibilityService** can read on-screen text but Play restricts it severely and it
  would almost certainly fail review for this use case.
- **`NotificationListenerService`** receives the notification content of any app the user
  grants, on-device, with no dependency on the messaging platform's cooperation.

The competitor in this market already uses the notification-listener route, which is
supporting evidence that it is viable in practice.

## Decision

The Android app uses `NotificationListenerService` as the primary and, for v1, the only
consumer message-capture surface. Per-app grants, default-deny, revocable.

We will **not** request `READ_SMS` or `RECEIVE_SMS` in v1 — SMS is captured through the
same notification listener, which removes an entire Play review path.

We will **not** use AccessibilityService.

"A WhatsApp bot" is removed from the roadmap as technically impossible for this use case.

## Consequences

**Positive**

- One integration covers WhatsApp, SMS, Telegram, Messenger, Instagram, Signal and any
  future messaging app, without per-platform work. This is what makes "all platforms"
  feasible in an 8-week MVP.
- No dependency on any platform's API terms, quotas or goodwill.
- Content never leaves the device to be captured — it is already local, which enables
  ADR-0002.

**Negative**

- Android only (see ADR-0006).
- Notification text can be truncated by the OS for long messages, and bundled/summary
  notifications ("3 new messages") may carry no usable content. Mitigation: capture
  what is available; most scam messages are short by design. Measure the loss in beta.
- If the user has the chat open, no notification is posted and the message is not seen.
  Accepted for v1.
- This is the highest-risk item for Play review and for the data-protection regulator.
  See [07 — Privacy & compliance](../07-privacy-and-compliance.md). Both filings start
  in week 1 precisely because of this ADR.
- The permission is spyware-equivalent, which raises the security bar for our own app
  (see [06 — Threat model](../06-threat-model.md)).

## Alternatives rejected

| Alternative | Why rejected |
|---|---|
| WhatsApp Business API | Cannot see consumer inbound messages. Not a difficulty — an impossibility |
| Unofficial WhatsApp client libraries | ToS violation, ban risk, untenable for a security product |
| `READ_SMS` | SMS only; restricted permission; extra review path for no additional coverage |
| AccessibilityService | Play restrictions; near-certain rejection |
| Telegram MTProto user-client | Telegram only; ToS grey zone; requires the user's session credentials |
