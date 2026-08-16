# 04 — Data Model

**Status:** draft v1 · **Date:** 2026-08-15

---

## 1. Storage split

| Data | Device (Room/SQLite) | Server (Postgres) |
|---|---|---|
| Raw message text | ✅ (encrypted, TTL 30 d) | ❌ never, except donated samples |
| Sender phone number | ✅ plaintext | ❌ salted hash only |
| Verdicts + reason codes | ✅ | ✅ (no content) |
| Signal feature vectors | ✅ | ✅ |
| Shared indicators | ✅ cached subset | ✅ authoritative |
| Donated corpus samples | ✅ until synced | ✅ with explicit consent flag |
| User feedback | ✅ queued | ✅ |

The rule: **the server can reconstruct statistics, never conversations.**
See [ADR-0005](adr/0005-no-server-side-message-persistence.md).

## 2. Server schema (Postgres)

```sql
-- ─── Identity ────────────────────────────────────────────────────────────
CREATE TABLE users (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  locale          TEXT NOT NULL DEFAULT 'fr-TG',
  country         TEXT,
  tier            TEXT NOT NULL DEFAULT 'free',   -- free | plus
  reputation      REAL NOT NULL DEFAULT 0.5,      -- weights their feedback
  deleted_at      TIMESTAMPTZ                      -- soft delete, purge job at +30 d
);

CREATE TABLE devices (
  id              UUID PRIMARY KEY,
  user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  platform        TEXT NOT NULL,                   -- android
  app_version     TEXT NOT NULL,
  ruleset_version TEXT,
  model_version   TEXT,
  push_token      TEXT,
  last_seen_at    TIMESTAMPTZ
);

-- Per-app consent, mirrored from the device for audit purposes
CREATE TABLE app_grants (
  device_id       UUID NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
  package_name    TEXT NOT NULL,                   -- com.whatsapp
  granted_at      TIMESTAMPTZ NOT NULL,
  revoked_at      TIMESTAMPTZ,
  PRIMARY KEY (device_id, package_name, granted_at)
);

-- ─── Analysis ────────────────────────────────────────────────────────────
-- NOTE: no message body column. Deliberate. Do not add one.
CREATE TABLE analyses (
  id              UUID PRIMARY KEY,
  device_id       UUID REFERENCES devices(id) ON DELETE SET NULL,
  source          TEXT NOT NULL,                   -- whatsapp|sms|telegram|discord|email|manual
  content_hash    BYTEA NOT NULL,                  -- sha256(normalised text + daily salt)
  sender_hash     BYTEA,                           -- sha256(e164 + per-user salt)
  lang            TEXT,
  tier_reached    SMALLINT NOT NULL,               -- 1 | 2 | 3
  score           SMALLINT NOT NULL,
  band            TEXT NOT NULL,                   -- safe|caution|likely_scam|scam
  engine_version  TEXT NOT NULL,
  latency_ms      INTEGER,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ON analyses (created_at DESC);
CREATE INDEX ON analyses (content_hash);

CREATE TABLE analysis_signals (
  analysis_id     UUID NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
  code            TEXT NOT NULL,                   -- TXT.MM_REFUND
  confidence      REAL NOT NULL,
  contribution    REAL NOT NULL,                   -- for post-hoc weight tuning
  PRIMARY KEY (analysis_id, code)
);

-- ─── Shared intelligence ─────────────────────────────────────────────────
CREATE TYPE indicator_kind AS ENUM ('phone','wallet','domain','url','file_sha256','template');

CREATE TABLE indicators (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  kind            indicator_kind NOT NULL,
  value_hash      BYTEA NOT NULL,                  -- hashed; plaintext only for domains/urls
  value_plain     TEXT,                            -- populated only for domain/url/file
  score           REAL NOT NULL DEFAULT 0,         -- 0..1, decays over time
  confirmations   INTEGER NOT NULL DEFAULT 0,
  disputes        INTEGER NOT NULL DEFAULT 0,
  first_seen_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  last_seen_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  expires_at      TIMESTAMPTZ,                     -- decay; numbers get recycled
  UNIQUE (kind, value_hash)
);
CREATE INDEX ON indicators (kind, score DESC);

-- ─── Learning loop ───────────────────────────────────────────────────────
CREATE TABLE feedback (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  analysis_id     UUID REFERENCES analyses(id) ON DELETE SET NULL,
  user_id         UUID REFERENCES users(id) ON DELETE SET NULL,
  verdict_was     TEXT NOT NULL,                   -- band shown
  user_says       TEXT NOT NULL,                   -- scam | legit | unsure
  weight          REAL NOT NULL DEFAULT 1.0,       -- user.reputation at time of vote
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Only rows the user explicitly donated. Consent is per-sample, not blanket.
CREATE TABLE corpus_samples (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  text_redacted   TEXT NOT NULL,                   -- PII replaced with typed placeholders
  lang            TEXT NOT NULL,
  label           TEXT,                            -- scam | ham | unlabelled
  scam_family     TEXT,                            -- mm_refund | otp_theft | prize | ...
  source          TEXT NOT NULL,
  consent_ref     UUID NOT NULL,                   -- proves donation consent
  donated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  reviewed_by     TEXT,
  reviewed_at     TIMESTAMPTZ
);
CREATE INDEX ON corpus_samples (label, scam_family);

-- ─── Distribution ────────────────────────────────────────────────────────
CREATE TABLE rulesets (
  version         TEXT PRIMARY KEY,
  payload_url     TEXT NOT NULL,
  signature       TEXT NOT NULL,                   -- ed25519 over payload
  min_app_version TEXT NOT NULL,
  published_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  rollout_percent SMALLINT NOT NULL DEFAULT 0
);
```

## 3. Device schema (Room, abbreviated)

```kotlin
@Entity data class LocalMessage(
  @PrimaryKey val id: String,
  val packageName: String,
  val senderRaw: String?,      // plaintext, device only
  val senderDisplay: String?,
  val text: String,            // encrypted at rest via SQLCipher
  val receivedAt: Long,
  val threadId: String,
  val purgeAfter: Long         // receivedAt + 30 d
)

@Entity data class LocalVerdict(
  @PrimaryKey val messageId: String,
  val score: Int,
  val band: String,
  val reasonCodes: List<String>,
  val tierReached: Int,
  val engineVersion: String,
  val userFeedback: String?,   // null | scam | legit
  val syncedAt: Long?
)

@Entity data class SenderTrust(
  @PrimaryKey val senderKey: String,
  val isContact: Boolean,
  val firstSeenAt: Long,
  val messageCount: Int,
  val userMarkedSafe: Boolean,
  val localScamScore: Float
)

@Entity data class CachedIndicator(   // subset pushed from server
  @PrimaryKey val valueHash: String,
  val kind: String,
  val score: Float,
  val expiresAt: Long
)
```

## 4. Hashing and salting rules

- `sender_hash = SHA256(per_user_salt ‖ E164)`. The per-user salt lives on the device and
  is never uploaded, so the server cannot correlate the same number across users —
  **except** through the indicator pipeline, which uses a separate *global* salt and only
  after the user reports the message. That separation is the whole privacy design; do not
  collapse the two salts.
- `content_hash` uses a **daily** rotating global salt so bulk-template clustering works
  within a day but the hashes are not a permanent lookup table of message contents.
- Redaction before any text leaves the device: `<PHONE>`, `<AMOUNT>`, `<NAME>`, `<EMAIL>`,
  `<ACCOUNT>`, `<CODE>`. The redactor is tested as a first-class component — a leak here
  is a compliance incident.

## 5. Retention

| Data | Retention |
|---|---|
| Device message text | 30 days, then hard delete |
| `analyses` rows | 18 months (aggregated after 90 days) |
| `feedback` | 18 months |
| `corpus_samples` | until consent withdrawn |
| `indicators` | decay to zero over 180 days without reconfirmation |
| Logs containing any hash | 30 days |

Account deletion: soft-delete immediately, cascade purge within 30 days, corpus samples
removed unless the user separately elected to keep the donation (recorded in
`consent_ref`).
