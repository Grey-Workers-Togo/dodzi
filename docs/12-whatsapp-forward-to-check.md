# 12 — WhatsApp Forward-to-Check

**Status:** accepted, first surface to ship · **Date:** 2026-08-15
**Related:** [ADR-0014](adr/0014-forward-to-check-ships-first.md), [ADR-0015](adr/0015-channel-capability-profiles.md)

---

## What it is

A WhatsApp Business number. A user forwards a suspicious message to it and gets back a
verdict, the reasons, and concrete advice — in seconds, with no app to install.

This is the WhatsApp Business Platform used **in the direction it actually supports**. It
does not read anyone's chats. The user voluntarily sends Dodzi a message; Dodzi replies.
That distinction is what makes it legal, policy-compliant and buildable in a week — and
it is why [ADR-0001](adr/0001-notification-listener-as-primary-capture.md)'s "a WhatsApp
bot is impossible" applies to *passive interception* only.

## Why it ships first

- **No Play Store review.** No app, no notification-access declaration on the critical path.
- **No install friction.** Saving a contact is something every user already knows how to do.
- **Consent is unambiguous.** The user initiated the conversation, which materially
  simplifies the position under Loi 2019-014.
- **It is a corpus engine.** Every forwarded message is a consented, real, labelled sample
  — the moat (ADR-0010) starts filling in week 1 rather than week 6.
- **It validates detection against real messages** before a single line of Android code.

## Flow

```
User receives a scam on WhatsApp
        │
        ├── forwards it to the Dodzi number, or sends a screenshot
        ▼
Meta Cloud API ──POST──► /webhooks/whatsapp
        │
        ├── verify X-Hub-Signature-256
        ├── adapter → Message(source="whatsapp_forward")
        ├── OCR if the payload is an image
        ├── engine.analyze(msg)            # Tier 1 + Tier 2, server-side
        ▼
Reply (within the 24-hour service window)
        │
        └── interactive reply buttons → feedback + corpus donation
```

## The reply

Keep it short. It is read on a phone, often by a second-language reader, often while
someone is pressuring them.

```
⚠️ Probable arnaque — soyez très prudent

• Schéma « transfert par erreur ». Un vrai transfert erroné
  est annulé par l'opérateur, jamais remboursé par vous.
• Le message se présente comme un agent Mobile Money et
  demande un envoi urgent.

➡️ N'envoyez pas d'argent. Appelez le service client officiel
   au numéro inscrit sur votre carte SIM.

[ C'était une arnaque ]  [ Non, c'était vrai ]  [ Quel numéro ? ]
```

Rules:

- **Three reasons maximum** (ADR-0009). Band, not score.
- Advice is concrete and actionable, never "soyez prudent".
- French primary. Match the language of the forwarded message where detected.
- The three buttons are the feedback loop, the false-positive channel, and the sender
  recovery mechanism respectively.

### Band → reply header

| Band | Header |
|---|---|
| `scam` | ⚠️ **Arnaque — n'envoyez rien** |
| `likely_scam` | ⚠️ **Probable arnaque — soyez très prudent** |
| `caution` | 🟡 **Message douteux — vérifiez avant d'agir** |
| `safe` | ✅ **Rien de suspect détecté** — plus a reminder that this is not a guarantee |

The `safe` reply must never read as an all-clear guarantee. Wording: *"Je n'ai rien
détecté de suspect, mais restez prudent — je ne peux pas tout voir."*

## Channel limitations (important)

| Limitation | Consequence | Mitigation |
|---|---|---|
| **Forwarded messages do not carry the original sender's number** | All `SND.*` signals unavailable — this is the single biggest gap | The *"Quel numéro ?"* button; the number then feeds `dodzi-intel` |
| **Many users send screenshots, not forwards** | Text must be extracted from an image | OCR from day one. Plan for it; do not treat it as a v2 feature |
| **No thread history** | `BHV.THREAD_ESCALATION` unavailable | Accept. Users can forward several messages; group by sender within a session |
| **24-hour service window** | Cannot proactively message a user later | All interactions are user-initiated, so this rarely binds |
| **Pull model** | Only reaches users who are already suspicious | Accepted — this surface is validation and corpus, the app is the protection |
| **Cloud API pricing** | Meta has changed the free-conversation allowance more than once | **Verify current pricing before launch.** Do not budget from memory |

Because sender signals are missing, a forwarded scam scores lower than the same text
captured on-device. Do not compensate by inflating weights — compensate with the
per-channel threshold profile in [ADR-0015](adr/0015-channel-capability-profiles.md).
The fact that the user bothered to forward it is itself weak evidence of suspicion, and
the profile encodes that.

## Implementation notes

**Webhook**
- Verify `X-Hub-Signature-256` (HMAC-SHA256 over the raw body) before parsing. Reject
  silently on mismatch.
- Respond `200` immediately, process asynchronously. Meta retries aggressively on timeout.
- Idempotency on Meta's message ID — retries must not double-count in metrics or corpus.

**Privacy**
- This surface analyses text **server-side**; there is no device tier. That is a different
  privacy posture from the Android app and must be stated plainly in the bot's own notice,
  not blurred with the app's on-device story (ADR-0008).
- Store the message body only if the user donates it via the feedback buttons (ADR-0005).
- First-contact auto-reply must disclose: what Dodzi does with the message, that analysis
  happens on our servers, and how to stop.

**Abuse**
- Rate limit per sender number.
- Assume scammers will use it to test their own messages (doc 06 §4). Never return the
  numeric score; keep the reason list to three; randomise thresholds slightly per sender.

**Onboarding message** (first contact, once):

> Bonjour 👋 Je suis Dodzi. Transférez-moi un message suspect (ou une capture d'écran) et
> je vous dirai s'il s'agit probablement d'une arnaque, et pourquoi.
>
> J'analyse le message sur nos serveurs. Je ne le conserve pas, sauf si vous choisissez de
> me le donner pour améliorer la protection des autres.
>
> Envoyez STOP à tout moment.

## Definition of done

- [ ] Cloud API number verified and webhook live
- [ ] Signature verification, idempotency, async processing
- [ ] Adapter producing a valid `Message(source="whatsapp_forward")`
- [ ] OCR path for image payloads
- [ ] Verdict rendering for all four bands, French and English
- [ ] Three interactive buttons wired to feedback + sender recovery + corpus donation
- [ ] Onboarding and STOP handling
- [ ] Rate limiting per sender
- [ ] Privacy notice published and linked from the onboarding message
- [ ] End-to-end test with 20 real corpus messages
