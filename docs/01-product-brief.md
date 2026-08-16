# 01 — Product Brief

**Status:** revised v2 · **Date:** 2026-08-15
**Revised after Meta announced WhatsApp Scam Alert (2026-08-14) — see doc 09.**

---

## 1. Problem

A person in Lomé receives, in a normal week:

- A WhatsApp message from an unknown number: *"Bonjour, je suis agent T-Money. Un
  transfert de 75 000 F a été envoyé sur votre compte par erreur. Merci de le renvoyer
  au 9X XX XX XX."*
- An SMS: *"Votre colis est bloqué à la douane. Frais de 2 500 F à régler."*
- A Messenger message from a hijacked friend's account asking for a quick loan.
- A WhatsApp "you won" message, or a fake recruitment offer for work abroad.
- A code request: *"Je t'ai envoyé un code par erreur, renvoie-le moi."* — WhatsApp
  account takeover via OTP.

None of these contain a malicious URL. None contain a file. Every URL-reputation service
in the world returns "clean", because there is nothing to look up.

The victim's only defence is recognising the pattern — and the patterns are localised,
they mutate monthly, and the people most targeted (older users, first-smartphone users,
users reading in a second language) are the least likely to recognise them.

Every one of these scams works the same way: **it removes the victim's patience.**
*Urgent. Maintenant. Ne dis rien à personne.* That is the mechanism, and it is what the
product is named after (doc 13).

## 2. Who it's for

**Primary:** individual consumers in Francophone West Africa. Android, mid-range devices,
data-conscious, WhatsApp as the main communication channel, mobile money as the main
payment rail.

**Secondary:** their diaspora contacts, targeted with the mirror-image scam — *"your
family member is in trouble, send money"*.

**Not v1:** enterprises, security teams, US/EU-only consumers.

## 3. What it does

1. The user grants Dodzi permission to read notifications from the apps **they choose** —
   WhatsApp, SMS, Telegram, Messenger. Per-app, revocable, visible.
2. Each incoming message is analysed on the device, in a few milliseconds.
3. If it looks like fraud, the user gets a plain-language verdict:

   > ⚠️ **Probable arnaque — 87/100**
   > · Numéro inconnu, premier contact il y a 2 minutes
   > · Se présente comme un agent Mobile Money (les agents ne demandent jamais de renvoi)
   > · Demande un transfert d'argent urgent
   >
   > **N'envoyez pas d'argent.** Un vrai transfert erroné est annulé par l'opérateur,
   > jamais par vous.

4. The user marks it correct or wrong. That feedback is the training signal.
5. Confirmed scams feed a shared indicator list — number, wallet, phrasing — protecting
   every other user within minutes.

Before the app exists, the same engine answers on a **WhatsApp number people forward
messages to** (doc 12). That surface ships first (ADR-0014).

## 4. Competitive position — revised

On 14 August 2026 Meta announced **WhatsApp Scam Alert**: an on-device ML model reading
linguistic and conversational signals, for messages from non-contacts, free and native.
That is a substantial part of what this product was going to be, and pretending otherwise
would be planning on a false premise. Full analysis in [doc 09](09-competitive-analysis.md).

What remains, and why it is still a real position:

| # | Differentiator | Why it holds |
|---|---|---|
| 1 | **Cross-channel** | One notification listener covers WhatsApp **and SMS and Messenger and Telegram**. Meta will never protect a Moov Money SMS. Structural |
| 2 | **Compromised-contact scams** | Meta publicly states its feature does not cover contacts. The hijacked-friend scam is a top family here |
| 3 | **Local corpus** | Togolese mobile-money scripts in French, Ewe and Mina will be a rounding error in Meta's global report volume |
| 4 | **Explanation + advice** | A warning tells you to worry. A reason tells you what to do — and teaches the pattern |
| 5 | **Shared indicators** | Number and wallet reputation across every channel, including voice. No platform-native feature offers this |

What we lost: WhatsApp-only passive protection as a standalone claim, and privacy-by-
on-device as a *differentiator* on WhatsApp specifically (it remains true and necessary,
just no longer distinguishing).

**The positioning shift:** stop saying "WhatsApp protection". Say **"protection across
every messaging app on your phone, including from people you already trust."**

## 5. What the local competitor got right

Their capture approach — notification interception with per-app consent — is correct, and
we copy it. It is the only legal, technically viable way to see WhatsApp content on a
consumer device.

Where they are weak: VirusTotal is their analysis layer. Their product answers *"is this
link dangerous"* when the market's question is *"is this person lying to me"*. Meta's
announcement hurts them more than us — their entire WhatsApp value is link scanning, and
Meta now ships free text-level detection inside the same app.

## 6. Business model (sketch)

- **Free tier:** full detection, all granted channels, unlimited, uncrippled (ADR-0013).
  This is a trust product; a paywall on protection is self-defeating and excludes exactly
  the users who lose money.
- **Paid** (~1 500–2 500 F CFA/month): family protection with consent safeguards, number
  and wallet lookup, human second opinion on high-stakes messages, priority indicator
  updates.
- **B2B2C** — the real revenue. Mobile-money operators and banks carry the loss from
  successful fraud and have no visibility into the scripts. Meta's feature does not touch
  that business. Doc 09 §6 recommends starting these conversations earlier than originally
  planned.

## 7. Success criteria for the MVP

Not downloads. Three numbers:

- **Recall ≥ 85%** on the held-out regional corpus at **≤ 2% false positives** on hard ham,
  reported per channel profile (ADR-0015).
- **Median on-device verdict latency ≤ 150 ms**, so the banner arrives with the notification.
- **≥ 30% of alerted users tap "c'était une arnaque"** — confirmation the alert landed
  before the money moved.

See [10 — Metrics & evaluation](10-metrics-and-evaluation.md).

## 8. The honest risk

The hardest part of this project is not the code. It is collecting and continuously
refreshing a few thousand real, labelled, local scam messages — unglamorous work that is
easy to postpone and fatal to skip. After 14 August it is also the **only** part
competitors cannot replicate quickly.

If the corpus does not grow, nothing else matters.
