# ADR-0008 — Telegram and Discord bots are thin adapters over the shared engine

**Status:** accepted
**Date:** 2026-08-15

## Context

Telegram and Discord bots are attractive: they are quick to build, they demo well, they
are distributable without an app store, and they let people try the product with no
install. The risk is that each becomes a place where detection logic accumulates —
platform-specific heuristics, its own thresholds, its own copy — and the engine
fragments.

It is also important to be clear about what these bots can and cannot see:

- **Telegram bot:** only messages sent directly to it, or messages in groups it has been
  added to (with privacy mode off). It cannot read a user's private chats. Its real value
  is a **forward-to-check** flow — the user forwards a suspicious message to the bot — and
  group protection for community/vendor groups where a lot of fraud is seeded.
- **Discord bot:** reads server channels with the Message Content Intent. Cannot read
  arbitrary user DMs. Value is community moderation, not personal protection.

Neither is a substitute for the Android app. Passive personal coverage comes only from
ADR-0001.

## Decision

Bots are **adapters**, not products. Each bot may only:

1. Translate a platform event into the canonical `Message` envelope (doc 02 §3),
2. Call the shared engine via `/v1/bot/analyze`,
3. Render the returned verdict and reasons in platform-appropriate formatting,
4. Forward user feedback back to the engine.

No bot contains thresholds, lexicons, scoring or scam-family logic. If a bot needs
different behaviour, that behaviour goes into the engine behind a `source` parameter.

Positioning: bots are an **acquisition and validation channel**, and the Telegram bot is
the fastest way to test detection quality with real users before the Android app is
stable. Ranked in the kill-list (doc 08) below the Android app for exactly this reason.

## Consequences

**Positive**

- One detection implementation to evaluate and improve.
- New platforms cost days, not weeks.
- A cheap public trial surface with no install friction — useful for corpus collection
  and for demos to partners.
- Group scanning on Telegram reaches fraud where it is seeded, not just where it lands.

**Negative**

- Bots have no on-device tier, so Tier 1 runs server-side for them. Higher per-message
  cost and a different latency profile; rate limits must be tighter.
- Server-side bot analysis means message text does reach our servers for bot users. This
  must be disclosed in the bot's own privacy notice — it is a *different* privacy posture
  from the app, and conflating them in marketing would be dishonest.
- Discord's Message Content Intent requires verification once the bot reaches scale.
- Group scanning raises consent questions for other group members: announce the bot's
  presence and purpose on join, and analyse content without retaining it.

## Alternatives rejected

| Alternative | Why rejected |
|---|---|
| Full detection logic inside each bot | Guarantees divergence and triples evaluation work |
| Skip bots entirely | Loses the fastest validation channel and a zero-friction demo |
| Telegram MTProto user-client for passive coverage | ToS grey zone; requires the user's session credentials; unacceptable for a security product |
