# ADR-0016 — Native Kotlin for Android, not a cross-platform framework

**Status:** accepted
**Date:** 2026-08-15

## Context

Flutter and React Native are the default choice for a small team building a mobile app,
and the reflex is understandable: one codebase, faster UI work, a larger hiring pool.

Neither advantage applies here.

- iOS is not a target and will not be (ADR-0006), so "one codebase for two platforms"
  delivers nothing — there is only one platform.
- The two hardest components are `NotificationListenerService` and on-device TFLite
  inference. Both are native Android. Under a cross-platform framework they would sit
  behind a platform-channel bridge, which adds latency on the exact path that must stay
  under 150 ms (ADR-0002) and adds a debugging layer on the most failure-prone code.
- Room, SQLCipher, `WorkManager`, battery-optimisation handling and Play Integrity are all
  native concerns for this app.

The UI is genuinely simple — a permission screen, a message list, a verdict banner, a
feedback tap. It is not where the effort goes.

## Decision

Native Kotlin, Jetpack Compose for UI. No Flutter, no React Native, no Capacitor.

- Min SDK 26 (Android 8), targeting current stable.
- Compose for UI; Room + SQLCipher for storage; TFLite for inference.
- APK budget under 25 MB including the model.
- Data budget under 1 MB/day typical.

## Consequences

**Positive**

- No bridge on the latency-critical path; direct access to the notification and inference
  APIs.
- Simpler debugging on the components most likely to break.
- Smaller APK and lower memory, which matters on the mid-range devices this market runs.
- Full access to platform behaviour — notification bundling, battery optimisation
  exemptions, per-OEM quirks — without waiting on a plugin.

**Negative**

- If iOS ever becomes viable, the app is a full rewrite. Accepted: ADR-0006 judges that
  unlikely, and a hypothetical iOS product would need a different design anyway, since it
  could only be a share-sheet tool.
- Smaller hiring pool locally than Flutter. Mitigation: the app is a thin client over the
  engine — the scarce skill on this project is detection and corpus work, not Android UI.
- UI iteration is somewhat slower than Compose-plus-hot-reload advocates claim across a
  whole app. Immaterial at this UI complexity.

## Alternatives rejected

| Alternative | Why rejected |
|---|---|
| Flutter | Bridge on the latency-critical path; no iOS payoff since iOS is not a target; larger APK |
| React Native | Same, plus a heavier runtime on low-end devices |
| Kotlin Multiplatform | Real option if iOS ever mattered, but adds build complexity today for a benefit that never arrives |
| Capacitor / web wrapper | Cannot access the notification listener at all |
