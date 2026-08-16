# 07 — Privacy & Compliance

**Status:** draft v1 · **Date:** 2026-08-15
**⚠️ This document contains the highest-risk items in the project. Validate in week 1.**

> Not legal advice. Engage a lawyer qualified in Togolese data-protection law and, if
> targeting EU users, an EU adviser, before public launch.

---

## 1. Why this is the critical path

Two things can kill the product outright, and neither is a technical problem:

1. **Google Play rejects the notification-listener permission.** Then there is no
   WhatsApp coverage, and the product loses its main capability.
2. **The data-protection regulator treats passive message interception as unlawful
   processing.** Then there is no product in the home market.

Both are answerable, but both need work started immediately — Play declarations and
regulator registration have latency measured in weeks.

## 2. Togo — Loi n° 2019-014 du 29 octobre 2019

Togo's personal-data law is administered by the **IPDCP** (Instance de protection des
données à caractère personnel). Practical obligations to plan for:

| Obligation | What it means for us |
|---|---|
| Registration / authorisation with the IPDCP before processing | Start the filing early; message content is sensitive by nature |
| Lawful basis | **Explicit, specific, informed consent**, per app, revocable. Not bundled into a general ToS acceptance |
| Purpose limitation | Fraud detection only. Using the corpus for advertising or resale would breach both the law and the product's premise |
| Data minimisation | The on-device-first design *is* our minimisation argument. Document it |
| Cross-border transfer | If the backend sits in the EU, document the transfer basis and the destination |
| Data-subject rights | Access, rectification, erasure, objection — implement as real endpoints, not an email address |
| Security obligation | Encryption at rest and in transit, access control, breach handling |
| Breach notification | Define the internal runbook now: detection → assessment → notify IPDCP and affected users |

**Action:** contact the IPDCP for the current registration procedure and expected
timeline before writing capture code. Their answer may shape the consent UX.

## 3. GDPR (any EU user, including diaspora)

- Lawful basis: consent (Art. 6(1)(a)). Message content will in practice contain Art. 9
  special-category data, which pushes us to **explicit** consent (Art. 9(2)(a)).
- DPIA under Art. 35 is **mandatory** — systematic monitoring plus large-scale sensitive
  data. Write it; it is also a good design review.
- Data minimisation and storage limitation: satisfied by the on-device design; documented
  in [04 — Data model](04-data-model.md) §5.
- Third-country transfers: if data lands outside the EEA, use SCCs plus a transfer
  impact assessment.
- Processor agreements needed with every subprocessor — hosting, VirusTotal, any LLM
  provider used in Tier 3.

**Tier 3 caution:** sending message text to a third-party LLM API makes that provider a
processor over sensitive data. Requirements: a DPA, no-training guarantees, EU or
documented-transfer processing, and redaction before the call. Consider a self-hosted
open-weights model for Tier 3 in the EU region instead — it is slower to build but
removes an entire compliance surface.

## 4. Google Play policy

The relevant hazards, roughly in descending risk:

### 4.1 Notification access (`BIND_NOTIFICATION_LISTENER_SERVICE`)
Play requires that notification access be **core** to the app's function and disclosed;
apps using it complete a declaration in Play Console and are reviewed. Security and
anti-fraud is a plausible core-function case, but it must be argued explicitly.

Preparation:
- A prominent in-app disclosure **before** the system permission dialog, explaining what
  is read, why, and that analysis happens on the device.
- A demo video for review showing the consent flow and the fraud verdict.
- A privacy policy that describes the notification data specifically, not generically.
- Per-app granularity visible in the UI — it materially helps the "minimal scope" case.

### 4.2 SMS permissions
`READ_SMS` / `RECEIVE_SMS` are restricted permissions with a narrow approved-use list and
a separate declaration. **Avoid them entirely for v1** — read SMS via the notification
listener instead. This removes a whole review path.
See [ADR-0001](adr/0001-notification-listener-as-primary-capture.md).

### 4.3 Data safety form
Must accurately declare: messages collected? processed ephemerally? shared with third
parties? Our answers ("processed on device", "not stored", "hashes only when escalated")
are strong — but they must match reality exactly. A mismatch between the form and
observed network traffic is an enforcement trigger.

### 4.4 Stalkerware policy
Any monitoring feature must meet the persistent-notification and consent requirements in
[06 — Threat model](06-threat-model.md) §6. Play removes apps for this aggressively.

### 4.5 Accessibility Service
Do **not** use it as a capture route. Play restricts it hard and it will fail review for
this use case. Notification listener only.

**Action for week 1:** publish a minimal internal-testing build that requests notification
access and submit the declaration. Learn the review outcome while the rest is being built,
not after.

## 5. Consent UX requirements

Consent is per app and revocable, and the UI must make that obvious:

```
┌──────────────────────────────────────────────┐
│  Quelles applications voulez-vous protéger ? │
│                                              │
│  WhatsApp        [ ✓ ]   analysé sur         │
│  SMS             [ ✓ ]   votre téléphone     │
│  Telegram        [   ]                       │
│  Messenger       [   ]                       │
│                                              │
│  Nous lisons uniquement les notifications    │
│  des applications cochées. L'analyse se fait │
│  sur votre téléphone. Aucun message n'est    │
│  envoyé sur nos serveurs, sauf si vous       │
│  demandez une vérification approfondie.      │
│                                              │
│  [ Voir ce qui est envoyé ]  [ Continuer ]   │
└──────────────────────────────────────────────┘
```

Requirements:
- Default state is **nothing granted**.
- "Voir ce qui est envoyé" opens a real, live log of escalations — not a static page.
- Revoking an app deletes its locally stored messages immediately.
- Separate, later, per-sample consent for donating a message to the corpus. Never
  bundled with the app grant.

## 6. Third parties in scope

| Party | Data received | Instrument needed |
|---|---|---|
| Hosting provider | Hashes, features, redacted samples | DPA |
| VirusTotal | URLs and file hashes only — never message text | Review their terms; note that submitted URLs may be shared with their community |
| LLM provider (Tier 3) | Redacted text | DPA, no-training clause, region control |
| Push provider (FCM) | Device token, alert metadata — never message content | DPA |
| Crash/analytics | No message content, ever | DPA; disable session replay |

**VirusTotal note:** submissions to VT are not private. Only submit URLs and hashes.
Never submit a message body or an email file (`.eml`) that could contain personal data.

## 7. Rights implementation

| Right | Endpoint / mechanism | Deadline |
|---|---|---|
| Access | in-app export (JSON) of verdicts, feedback, donated samples | 30 days |
| Rectification | correct a donated sample's label | 30 days |
| Erasure | in-app "supprimer mon compte" → soft delete + 30-day purge | 30 days |
| Objection / withdrawal | revoke any app grant at any time in one tap | immediate |
| Portability | same JSON export | 30 days |

## 8. Compliance checklist before public launch

- [ ] IPDCP registration filed and acknowledged
- [ ] DPIA written and reviewed (do it even if only Togo users, it is good practice)
- [ ] Privacy policy in French and English, notification data described specifically
- [ ] Play notification-access declaration approved
- [ ] Data safety form matches an actual network-traffic audit
- [ ] DPAs signed with all subprocessors
- [ ] Redaction component test suite green, with adversarial cases
- [ ] Breach runbook written, on-call defined
- [ ] Erasure path tested end to end, including backups
- [ ] Legal review by Togolese counsel

## Sources

- [Loi n° 2019-014 du 29 octobre 2019 (Journal Officiel)](https://jo.gouv.tg/sites/default/files/JO/JOS_29_10_2019-64E%20ANNEE-N%C2%B026%20TER.pdf)
- [Loi n° 2019-014 — AFAPDP](https://www.afapdp.org/archives/download-view/togo-loi-n-2019-014-du-29-octobre-2019-relative-a-la-protection-des-donnees-a-caractere-personnel)
- [IPDCP — décret d'organisation et de fonctionnement](https://numerique.gouv.tg/le-gouvernement-adopte-le-decret-portant-organisation-et-fonctionnement-de-linstance-de-protection-des-donnees-a-caractere-personnel-ipdcp/)
- [Protection des données au Togo — cadre et IPDCP](https://www.lqdd.org/protection-des-donnees-au-togo-droit-et-reglementation-ipdcp/)
- [Google Play — Permissions and APIs that Access Sensitive Information](https://support.google.com/googleplay/android-developer/answer/16558241)
- [Google Play Developer Policy Center](https://play.google/developer-content-policy/)
