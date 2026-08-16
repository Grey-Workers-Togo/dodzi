# 02 — Architecture

**Status:** draft v1 · **Date:** 2026-08-15

---

## 1. Hard platform constraints (read this first)

These are not engineering difficulties. They are properties of the platforms and they
determine the whole architecture.

| Platform | Can a bot/server read a consumer's incoming messages? | Viable route |
|---|---|---|
| WhatsApp | **No.** The Cloud/Business API only delivers messages sent *to a business number you own*. Personal chats are end-to-end encrypted and have no API. Unofficial libraries violate the ToS and get numbers banned. | On-device **NotificationListenerService** for passive capture — **plus forward-to-check**, where the user voluntarily forwards a message to our business number (doc 12). That direction *is* supported, and it ships first (ADR-0014) |
| SMS | Yes, with `READ_SMS` — but that is a Play-restricted permission with a narrow approved-use list | Prefer the notification listener; avoid `READ_SMS` (see ADR-0001) |
| Telegram | Bot API sees only messages sent to the bot or in groups it joined. MTProto user-clients can read everything but are a ToS/security minefield | Notification listener + an opt-in **forward-to-check** bot |
| Messenger / Instagram | No consumer read API | Notification listener |
| Discord | Bot reads server channels with the Message Content Intent; cannot read arbitrary user DMs | Real bot, server-side |
| Email | Yes — Gmail API / Microsoft Graph, read-only OAuth scopes | Real server-side integration |

**Consequence:** "a WhatsApp bot" is not a thing we can build. The Android app *is* the
WhatsApp integration. An earlier plan in this project assumed a Meta Business API route
for consumer protection — that was wrong and is superseded by
[ADR-0001](adr/0001-notification-listener-as-primary-capture.md).

The upside: one notification listener covers WhatsApp, SMS, Telegram, Messenger,
Instagram, Signal and everything else in a single integration. "All platforms at once"
is achievable in the MVP window *because of* this, not despite it.

## 2. System overview

```
┌───────────────────────── CAPTURE ─────────────────────────┐
│  Android app                    Server-side connectors     │
│  ├ NotificationListenerService  ├ Telegram bot (webhook)   │
│  │   → WhatsApp, SMS, TG,       ├ Discord bot (gateway)    │
│  │     Messenger, IG, Signal    └ Email (Gmail API /       │
│  └ Share-sheet "check this"        MS Graph, read-only)    │
└────────────────────────────┬───────────────────────────────┘
                             │  normalise → Message envelope
                             ▼
┌──────────────────── ANALYSIS PIPELINE ─────────────────────┐
│  Stage 0  dedupe (content hash), language ID, tokenise     │
│  Stage 1  ON-DEVICE FAST PATH        ~10–80 ms, offline    │
│           rules · lexicons · local reputation cache        │
│           · TFLite text classifier                         │
│           └─ confident? → verdict, stop. No network.       │
│  Stage 2  CLOUD ESCALATION (ambiguous, or URL/attachment)  │
│           URL intel (VirusTotal, RDAP age, typosquat,      │
│           redirect chain) · server classifier · shared     │
│           indicator lookup                                 │
│  Stage 3  LLM ADJUDICATION (rare, high-stakes only)        │
│           redacted text → reasoning model → structured     │
│           verdict + explanation                            │
│  Stage 4  FUSION → score 0–100, band, reason codes         │
└────────────────────────────┬───────────────────────────────┘
                             ▼
┌──────────────── PRESENTATION & FEEDBACK ───────────────────┐
│  Risk banner · plain-language reasons · recommended action │
│  User feedback (correct / wrong) → labelled corpus         │
│  Confirmed scam → shared indicator list → all users        │
└────────────────────────────────────────────────────────────┘
```

## 3. The canonical Message envelope

Every capture source normalises to this before analysis. The engine never knows or cares
which platform a message came from.

```jsonc
{
  "message_id": "uuid",              // client-generated
  "source": "whatsapp|sms|telegram|discord|email|manual",
  "received_at": "2026-08-15T09:12:04Z",
  "sender": {
    "raw": "+228XXXXXXXX",           // never leaves the device un-hashed
    "display_name": "Agent T-Money",
    "is_known_contact": false,
    "first_seen_at": "2026-08-15T09:10:41Z"
  },
  "content": {
    "text": "...",
    "language_hint": "fr",
    "urls": ["https://..."],
    "attachments": [{ "mime": "application/vnd.android.package-archive", "sha256": "..." }]
  },
  "thread": {
    "thread_id": "hash",
    "message_count": 3,
    "age_seconds": 83
  }
}
```

## 3b. Adapters, renderers, and unequal channels

Channels differ **not in logic, but in how much information they provide**. One engine
serves all of them; each channel contributes an adapter in and a renderer out, and neither
contains detection logic (ADR-0008).

```
WhatsApp forward ─┐
Android notif ────┤
SMS (via notif) ──┼─→ [adapter] → Message → [ENGINE] → Verdict → [renderer] → user
Telegram bot ─────┤
Email ────────────┘
```

### What each channel can actually see

| Input | Android notif | WA forward | Telegram bot | Discord | Email |
|---|:---:|:---:|:---:|:---:|:---:|
| Message text | ✅ | ✅ | ✅ | ✅ | ✅ |
| Sender identifier | ✅ | ❌ | partial | ✅ | ✅ |
| Is known contact | ✅ | ❌ | ❌ | ❌ | ✅ |
| Thread history | ✅ | ❌ | partial | ✅ | ✅ |
| First-contact timing | ✅ | ❌ | ❌ | partial | ✅ |
| SPF/DKIM/DMARC | n/a | n/a | n/a | n/a | ✅ |
| Attachments | ✅ | ✅ | ✅ | ✅ | ✅ |

A forwarded WhatsApp message carries **no original sender**, so every `SND.*` signal is
unevaluable on that channel. Email is the only channel with authentication headers.

### The rule that makes this safe

A missing input means a signal is **skipped and the score renormalised over what was
available** — never scored as zero. Scoring absent inputs as zero produces an
inverted-safety bug: the same scam text would score *lower* when the system knows *less*.

Two consequences follow, both specified in
[ADR-0015](adr/0015-channel-capability-profiles.md):

- **Per-channel threshold profiles**, tuned against corpus samples evaluated under that
  channel's availability mask.
- **Cross-channel deduplication** on `content_hash`, since the same message can arrive
  twice — captured by the app, then forwarded by the user.

## 4. On-device first, and why

Stage 1 resolves the large majority of messages with **zero network calls**. This is not
only a privacy decision (though it is the backbone of the privacy story — see
[ADR-0002](adr/0002-on-device-first-analysis.md)); it is also:

- **Latency.** The verdict must appear with the notification. A 600 ms round trip on a
  3G connection does not.
- **Cost.** Sending every WhatsApp message of every user to a server, and running an LLM
  on it, is economically impossible at free-tier pricing.
- **Data cost to the user.** Our users pay per megabyte. An app that burns their bundle
  in the background gets uninstalled.
- **Availability.** Scams do not stop when the network does.

Escalation to Stage 2 happens only when: the message contains a URL or attachment, or
the Stage 1 score falls in the uncertain band (35–70), or the user explicitly asks for a
deeper check.

## 5. Components

### 5.1 Android app (Kotlin)
- `NotificationListenerService` — capture, per-app grant enforcement
- Room DB — local message index, local reputation cache, pending feedback
- TFLite runtime — quantised text classifier (~2–5 MB)
- Rules engine — compiled ruleset, hot-updatable via signed bundle
- UI — verdict banner, message inbox, per-app permission screen, feedback

### 5.2 Detection engine (Python, shared library)
The same package is used by the backend, the bots and the email module. The Android fast
path is a Kotlin re-implementation of the *rules subset only*, validated against the same
fixture suite so both implementations must agree.

### 5.3 Backend (FastAPI + Postgres + Redis)
- `/v1/analyze` — Stage 2/3 escalation
- Indicator store — numbers, wallets, domains, phrase fingerprints, with decay
- Corpus service — labelled samples, model training data
- Ruleset distribution — signed bundles pushed to devices
- Feedback ingestion

### 5.4 Bots
Thin adapters. They translate a platform event into a Message envelope, call the engine,
and render the verdict. No detection logic lives in a bot.

### 5.5 Email module
Read-only OAuth against Gmail API / Microsoft Graph. Adds signals the messaging channels
cannot provide: SPF/DKIM/DMARC results, header-path analysis, reply-to mismatch,
attachment sandboxing. Runs in parallel from week 6; it is not the MVP's centre of
gravity because Gmail already filters bulk spam competently — our value there is
*targeted* fraud that Gmail passes, not bulk spam.

## 6. Data flow constraints

- Raw message text **never** leaves the device in Stage 1.
- Stage 2 sends a **redacted** payload: URLs in full, text with phone numbers, amounts,
  names and account identifiers replaced by typed placeholders (`<PHONE>`, `<AMOUNT>`,
  `<NAME>`).
- Stage 3 (LLM) requires either the redacted form or an explicit per-message user
  consent tap for full text.
- Server stores **hashes and derived features**, not message bodies — except for samples
  the user explicitly donates to the corpus. See
  [ADR-0005](adr/0005-no-server-side-message-persistence.md).

## 7. Deployment

- Backend: containers on a single small VPS behind Caddy for the MVP; scale later.
  Do not start on managed Kubernetes.
- Postgres managed or single instance with daily encrypted backups.
- Redis for indicator cache and rate limiting.
- Model training offline; artefacts versioned and signed before distribution.
- Region: EU or a provider with an African PoP for latency; document the transfer basis
  (see [07 — Privacy & compliance](07-privacy-and-compliance.md)).
