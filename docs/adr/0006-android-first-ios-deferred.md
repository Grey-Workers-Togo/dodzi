# ADR-0006 — Android first; iOS deferred indefinitely

**Status:** accepted
**Date:** 2026-08-15

## Context

The capture architecture (ADR-0001) depends on `NotificationListenerService`, which is an
Android API. iOS has no equivalent: apps cannot read other apps' notifications. The
closest available surfaces are:

- **Unwanted Communication Reporting / SMS filter extensions** — SMS/MMS only, sandboxed
  with no network access at filter time, and not applicable to WhatsApp.
- **Share sheet** — user must manually share a message. Pull, not passive. This is the
  Scamio/Genie model, which sits in the quadrant we deliberately are not competing in
  (doc 09 §2).

Market context also favours Android decisively: the target market is overwhelmingly
Android, skewed to mid-range devices.

## Decision

Android only for v1 and for the foreseeable roadmap. iOS is not scheduled.

If iOS is required for a specific partnership, the only honest offering is a share-sheet
"check this message" extension, clearly positioned as a manual tool with different
capabilities — not as the same product.

## Consequences

**Positive**

- Engineering effort concentrates on one platform, which is what makes the 8-week MVP
  possible.
- Matches the actual device distribution of the target market.

**Negative**

- No coverage for iOS users, including a meaningful share of the diaspora segment who are
  targeted by the mirror-image family-emergency scam.
- If a distribution partner (operator, bank) requires cross-platform coverage, we cannot
  meet it. Mitigate by scoping partnership conversations to Android from the start.
- Media and investor conversations will repeatedly ask "why no iOS". Have the one-line
  answer ready: *Apple does not permit any app to read another app's messages; nobody has
  an iOS version of this, including our competitors.*

## Alternatives rejected

| Alternative | Why rejected |
|---|---|
| iOS share-extension MVP alongside Android | Splits scarce effort for a materially weaker product in a smaller local segment |
| Cross-platform framework (Flutter/RN) for both | The core capability is a platform service with no cross-platform equivalent; the framework saves nothing where it matters |
| Wait for Apple to open notification access | No indication it will ever happen |
