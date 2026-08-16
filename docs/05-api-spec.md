# 05 — API Specification

**Status:** draft v1 · **Date:** 2026-08-15
**Base URL:** `https://api.aispamguard.app/v1`
**Auth:** `Authorization: Bearer <device_token>` (JWT, 24 h, refreshed via `/auth/refresh`)

---

## Design rules

1. The API is an **escalation** endpoint, not the primary path. A healthy client resolves
   most messages without calling it.
2. Requests carry **redacted** text. The server rejects payloads whose redaction check
   fails (a crude PII regex on the server side, returning `422`).
3. Responses never expose raw signal weights or the full reason list to unauthenticated
   or unusual-volume callers — that is a scam-tester's oracle. See
   [06 — Threat model](06-threat-model.md) §4.

---

## `POST /v1/analyze`

Escalate a message for Tier-2/3 analysis.

**Request**

```jsonc
{
  "message_id": "9b1c...-uuid",           // client-generated, idempotency key
  "source": "whatsapp",
  "received_at": "2026-08-15T09:12:04Z",
  "lang_hint": "fr",
  "text_redacted": "Bonjour, je suis agent T-Money. Un transfert de <AMOUNT> a été envoyé par erreur, merci de renvoyer au <PHONE>",
  "urls": ["https://t-money-verify.example/login"],
  "attachments": [
    { "mime": "application/vnd.android.package-archive", "sha256": "3f2a..." }
  ],
  "sender": {
    "hash": "b64:...",                    // sha256(per-user salt ‖ e164)
    "cc": "+234",                         // country code only, not the number
    "is_known_contact": false,
    "first_seen_at": "2026-08-15T09:10:41Z"
  },
  "thread": { "id_hash": "b64:...", "message_count": 1, "age_seconds": 83 },
  "local": {                              // what Tier 1 already found
    "score": 62,
    "signals": ["TXT.AUTHORITY", "TXT.MM_REFUND", "SND.UNKNOWN"],
    "engine_version": "rules-2026.08.1"
  },
  "consent": { "full_text": false, "donate_sample": false }
}
```

**Response `200`**

```jsonc
{
  "analysis_id": "0f3d...-uuid",
  "score": 91,
  "band": "scam",
  "confidence": 0.94,
  "scam_family": "mm_refund",
  "reasons": [
    {
      "code": "TXT.MM_REFUND",
      "severity": "high",
      "text": "Schéma « transfert par erreur » : un vrai transfert erroné est annulé par l'opérateur, jamais remboursé par vous."
    },
    {
      "code": "SND.SHARED_INDICATOR",
      "severity": "high",
      "text": "Ce numéro a été signalé par 37 autres utilisateurs ce mois-ci."
    },
    {
      "code": "URL.DOMAIN_AGE",
      "severity": "high",
      "text": "Le site du lien a été créé il y a 4 jours."
    }
  ],
  "advice": {
    "primary": "Ne renvoyez pas d'argent et n'ouvrez pas le lien.",
    "secondary": "Appelez le service client officiel au numéro figurant sur votre carte SIM."
  },
  "tier_reached": 2,
  "engine_version": "server-2026.08.3",
  "ttl_seconds": 604800
}
```

**Errors**

| Code | Meaning |
|---|---|
| `401` | invalid/expired device token |
| `422` | redaction check failed — payload contained unredacted PII |
| `429` | rate limited (see headers `X-RateLimit-*`) |
| `503` | upstream intel unavailable — client must fall back to its Tier-1 verdict |

**Idempotency:** repeat calls with the same `message_id` within 24 h return the cached
analysis and do not re-bill upstream lookups.

---

## `POST /v1/indicators/lookup`

Bulk check without submitting a message. Used by the device to refresh its local cache
and by bots for cheap pre-filtering.

```jsonc
// request
{ "items": [ {"kind":"phone","hash":"b64:..."}, {"kind":"domain","value":"t-money-verify.example"} ] }

// response
{ "results": [
    {"kind":"phone","hash":"b64:...","score":0.88,"confirmations":37,"last_seen_at":"2026-08-14T18:02:11Z"},
    {"kind":"domain","value":"t-money-verify.example","score":0.95,"first_seen_at":"2026-08-11T00:00:00Z"}
]}
```

---

## `POST /v1/feedback`

```jsonc
{
  "analysis_id": "0f3d...-uuid",
  "user_says": "scam",              // scam | legit | unsure
  "report_indicators": true,        // promote sender/url to the shared list
  "donate_sample": {                // optional, requires explicit consent tap
    "text_redacted": "...",
    "consent_ref": "uuid"
  }
}
```

Response `202`. Feedback is weighted by `user.reputation`; an indicator is promoted only
after N independent confirmations (N starts at 3, tuned per kind).

---

## `GET /v1/ruleset/latest?app_version=1.4.0`

```jsonc
{
  "version": "rules-2026.08.4",
  "url": "https://cdn.aispamguard.app/rulesets/2026.08.4.bin",
  "sha256": "…",
  "signature": "ed25519:…",
  "size_bytes": 184320,
  "rollout_percent": 25
}
```

The device verifies the ed25519 signature against a pinned public key before loading.
An unsigned or mismatched ruleset is discarded and reported.

---

## `GET /v1/model/latest?app_version=1.4.0`

Same shape as ruleset; returns the quantised TFLite artefact metadata.

---

## Bot-facing endpoints

Bots authenticate with a service token, not a device token.

### `POST /v1/bot/analyze`
Same body as `/v1/analyze` but with `source: "telegram" | "discord"` and
`bot_context: { chat_type, guild_id_hash, requester_hash }`. Bots have no on-device
tier, so Tier 1 runs server-side for them.

---

## Rate limits

| Caller | Limit |
|---|---|
| Device, free | 60 escalations/hour, 500/day |
| Device, plus | 300/hour, 3000/day |
| Bot service token | negotiated per deployment |
| `indicators/lookup` | 20 req/min, 500 items each |

Exceeding limits degrades gracefully: the client keeps its Tier-1 verdict and shows
"vérification approfondie indisponible" rather than failing silently.

---

## Webhooks (bots and email module)

`POST {your_endpoint}` with `X-ASG-Signature: sha256=…` (HMAC over the raw body).

```jsonc
{
  "event": "indicator.promoted",
  "data": { "kind": "phone", "hash": "b64:...", "score": 0.91 },
  "sent_at": "2026-08-15T09:20:00Z"
}
```

Events: `indicator.promoted`, `indicator.expired`, `ruleset.published`,
`model.published`.
