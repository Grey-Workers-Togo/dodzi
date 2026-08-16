# Architecture Decision Records

Format: lightweight MADR. One decision per file, numbered, never deleted. When a decision
changes, write a new ADR that supersedes the old one and update the status line of both.

**Status values:** `proposed` · `accepted` · `superseded by ADR-XXXX` · `rejected`

| # | Decision | Status |
|---|---|---|
| [0001](0001-notification-listener-as-primary-capture.md) | Android notification listener is the primary capture surface | accepted · amended by 0014 |
| [0002](0002-on-device-first-analysis.md) | Analyse on-device first, escalate to cloud only on demand | accepted |
| [0003](0003-hybrid-rules-plus-ml-detection.md) | Hybrid detection: deterministic rules + ML + LLM tier | accepted |
| [0004](0004-virustotal-is-one-signal-not-the-engine.md) | VirusTotal is one signal, not the detection engine | accepted |
| [0005](0005-no-server-side-message-persistence.md) | Never persist raw message content server-side | accepted |
| [0006](0006-android-first-ios-deferred.md) | Android first; iOS deferred indefinitely | accepted |
| [0007](0007-backend-stack-python-fastapi-postgres.md) | Python/FastAPI + Postgres + Redis for the backend | accepted |
| [0008](0008-bots-are-thin-adapters.md) | Telegram/Discord bots are thin adapters over the shared engine | accepted |
| [0009](0009-explainability-is-a-hard-requirement.md) | Every verdict must ship a human-readable reason | accepted |
| [0010](0010-regional-scam-corpus-is-the-moat.md) | The regional scam corpus is the primary moat | accepted |
| [0011](0011-email-via-readonly-oauth.md) | Email via read-only OAuth APIs, not IMAP passwords | accepted |
| [0012](0012-monorepo-with-shared-engine-package.md) | Monorepo with a shared engine package | accepted |
| [0013](0013-free-core-protection.md) | Core protection stays free and uncrippled | accepted |
| [0014](0014-forward-to-check-ships-first.md) | WhatsApp forward-to-check is the first surface to ship | accepted |
| [0015](0015-channel-capability-profiles.md) | Channel capability profiles and score renormalisation | accepted |
| [0016](0016-native-android-not-cross-platform.md) | Native Kotlin for Android, not a cross-platform framework | accepted |

## Reading order for a new contributor

1. **0001** — the platform constraint that shapes everything
2. **0014** — what ships first and why
3. **0002** — on-device first, and the three tiers
4. **0015** — how one engine serves channels with different information
5. **0004** — why this is not a link scanner
6. **0009** — why every verdict must explain itself
7. **0005** — the data-retention line that must not move
8. **0010** — where the durable advantage actually is
