# 11 — Delivery Formats

**Status:** accepted · **Date:** 2026-08-15
**Related:** [ADR-0001](adr/0001-notification-listener-as-primary-capture.md), [ADR-0014](adr/0014-forward-to-check-ships-first.md), [ADR-0016](adr/0016-native-android-not-cross-platform.md)

---

## The answer in one line

**Dodzi is an Android native app**, with a set of cheap no-install satellite surfaces
around it. The first thing that ships is not the app — it is the WhatsApp
forward-to-check number.

## Primary surface — Android app (Kotlin, native)

The only format capable of passive protection, because `NotificationListenerService` is
an Android platform service. Not a preference; a constraint (ADR-0001).

| Property | Decision |
|---|---|
| Language | Kotlin, native. Not Flutter, not React Native (ADR-0016) |
| Min SDK | Android 8 (API 26) — the target market runs older mid-range hardware |
| APK size budget | < 25 MB including the on-device model |
| Offline | Full Tier-1 detection works with no network (ADR-0002) |
| Data budget | < 1 MB/day typical — users pay per megabyte |

## Satellite surfaces — no install required

| Surface | What it does | Effort | Ships |
|---|---|---|---|
| **WhatsApp forward-to-check** | User forwards a suspicious message to the Dodzi number, gets a verdict + advice + feedback buttons | ~1 week | **First** (doc 12) |
| **Telegram bot** | Same forward-to-check, plus group scanning for community/vendor groups | ~3 days | Second |
| **Web lookup page** | "Is this number or wallet reported?" — shareable link, no install | ~2 days | Third |
| **Discord bot** | Server channel scanning, moderator reports | ~2 days | Later |

All of these are **thin adapters over the same engine** (ADR-0008). None contains
detection logic.

The satellites are not marketing toys. They serve three purposes the app cannot serve
early: they reach users before the Play declaration clears, they validate detection
quality against real messages, and every forwarded message is a consented corpus sample
(ADR-0010).

## Rejected formats

| Format | Why not |
|---|---|
| **Browser extension** | The target users are on phones. Desktop WhatsApp Web usage in this market is negligible. Wrong device entirely |
| **iOS app** | Apple exposes no equivalent to notification access. No competitor has this on iOS either, including Meta's rivals (ADR-0006) |
| **PWA / web app as the core product** | The web cannot read notifications. Fine for the lookup page, useless as the product |
| **Desktop app** | Wrong device |
| **USSD / SMS shortcode** | Cannot analyse a message the user has to retype. Revisit only if feature-phone coverage becomes a strategic requirement |
| **Cross-platform framework** | The core capability is a native platform service and the model runs natively. The framework saves nothing where the work actually is (ADR-0016) |

## How the surfaces relate

```
                    ┌──────────────────┐
                    │  dodzi-engine    │   ← the product
                    └────────┬─────────┘
        ┌────────────┬───────┴───────┬─────────────┐
        ▼            ▼               ▼             ▼
  WhatsApp      Telegram        Android app     Email
  forward       bot             (passive)       (read-only
  (pull)        (pull+group)                     OAuth)
        │            │               │             │
        └────────────┴───────┬───────┴─────────────┘
                             ▼
                    same verdict, same reasons,
                    channel-specific rendering
```

**Pull surfaces** (forward-to-check, bots) require the user to already be suspicious.
**Passive surfaces** (the Android app) do not — which is why the app remains the goal.
The users who lose money are precisely the ones who never get suspicious enough to ask.

The satellites get you to real users in week 1. The app is what actually protects the
people the product exists for.
