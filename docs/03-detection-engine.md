# 03 — Detection Engine

**Status:** draft v1 · **Date:** 2026-08-15

---

## 1. Design principle

A verdict is a **weighted fusion of independent signals**, each of which can explain
itself in one sentence. No signal is allowed into the engine unless it can produce a
reason code a non-technical user understands
([ADR-0009](adr/0009-explainability-is-a-hard-requirement.md)).

Three tiers, in cost order:

| Tier | Where | Latency | Cost | Coverage |
|---|---|---|---|---|
| T1 Rules + lexicons + local classifier | device | 10–80 ms | 0 | ~85% of messages resolved |
| T2 Network intel + server classifier | cloud | 200–800 ms | low | URLs, attachments, ambiguous text |
| T3 LLM adjudication | cloud | 1–4 s | high | high-stakes / novel patterns only |

## 2. Signal catalogue

### 2.1 Text / social-engineering signals (the core — no URL required)

| ID | Signal | Example trigger | Weight |
|---|---|---|---|
| `TXT.URGENCY` | Artificial time pressure | *"dans les 30 minutes"*, *"immédiatement"*, *"votre compte sera bloqué"* | med |
| `TXT.AUTHORITY` | Impersonates operator, bank, police, customs | *"agent T-Money"*, *"service client Moov"*, *"douane"* | high |
| `TXT.MM_REFUND` | Mobile-money "wrong transfer, send it back" | *"transfert par erreur"*, *"renvoyez le montant"* | very high |
| `TXT.OTP_REQUEST` | Asks user to forward a code | *"renvoie-moi le code"*, *"code à 6 chiffres"* | very high |
| `TXT.PRIZE` | Lottery / prize / gift | *"vous avez gagné"*, *"tirage au sort"* | high |
| `TXT.ADVANCE_FEE` | Small payment to unlock a larger benefit | *"frais de dossier"*, *"frais de douane"* | high |
| `TXT.JOB_LURE` | Fake recruitment / visa / abroad work | *"recrutement urgent"*, *"visa garanti"* | med |
| `TXT.ROMANCE_ESCALATION` | Affection → hardship → money, over a thread | thread-level pattern | high |
| `TXT.INVEST_PROMISE` | Guaranteed returns, crypto/forex | *"bénéfice garanti"*, *"x3 en 7 jours"* | high |
| `TXT.IMPERSONATE_CONTACT` | Known name, unknown number, asks for money | name match + number mismatch | very high |
| `TXT.SECRECY` | Asks user not to tell anyone | *"n'en parle à personne"* | med |
| `TXT.CHANNEL_SHIFT` | Push to move to WhatsApp/Telegram DM | *"écris-moi sur WhatsApp"* | low |
| `TXT.SEXTORTION` | Threat to publish images | threat lexicon | high |

### 2.2 Sender / identity signals

| ID | Signal | Weight |
|---|---|---|
| `SND.UNKNOWN` | Not in contacts | low |
| `SND.FIRST_CONTACT` | First message from this sender < 24 h ago | med |
| `SND.FOREIGN_CC` | Country code inconsistent with claimed identity (a "T-Money agent" on a +234 number) | high |
| `SND.SHARED_INDICATOR` | Number/wallet on the confirmed-scam list | very high |
| `SND.BULK_PATTERN` | Same fingerprint seen across many users in a short window | high |
| `SND.NAME_MISMATCH` | Display name impersonates a brand it does not own | high |

### 2.3 URL / file signals (secondary — this is where VirusTotal lives)

| ID | Signal | Notes |
|---|---|---|
| `URL.VT_MALICIOUS` | VirusTotal detections ≥ threshold | one input, never decisive alone |
| `URL.DOMAIN_AGE` | RDAP registration < 30 days | very strong for phishing |
| `URL.TYPOSQUAT` | Edit/homoglyph distance to a protected brand list | high |
| `URL.PUNYCODE` | IDN homograph | high |
| `URL.SHORTENER` | Expand and re-evaluate the target | neutral until expanded |
| `URL.REDIRECT_CHAIN` | > 2 hops, or cross-TLD hop | med |
| `URL.RISK_TLD` | TLD base rate from our own data | low |
| `URL.CREDENTIAL_FORM` | Fetched page has a password/OTP field | high |
| `FILE.APK` | `.apk` from a messaging app — near-always malicious in this context | very high |
| `FILE.VT_MALICIOUS` | Hash lookup | high |

### 2.4 Structural / behavioural

| ID | Signal |
|---|---|
| `STR.WALLET_ID` | Contains a mobile-money number or wallet ID in a money-request context |
| `STR.AMOUNT` | Explicit currency amount |
| `STR.LANG_MIX` | Code-switching pattern typical of bulk scam templates |
| `BHV.THREAD_ESCALATION` | Rapport → urgency → money across ≥ 3 messages |
| `BHV.MASS_TEMPLATE` | Near-duplicate of a known template (MinHash / SimHash) |

## 3. Scoring and fusion

```
raw   = Σ (weightᵢ × confidenceᵢ)  over fired signals
        + Σ interaction_bonus(pairs)          # e.g. AUTHORITY × MM_REFUND
        − Σ (trust_creditⱼ)                   # known contact, long thread, prior ham

score = 100 × sigmoid(k · (raw − θ))
```

Interaction bonuses matter more than individual weights. `TXT.AUTHORITY` alone is weak —
plenty of legitimate messages claim to be from an operator. `TXT.AUTHORITY` +
`SND.UNKNOWN` + `TXT.MM_REFUND` + `STR.WALLET_ID` is a near-certain scam. The fusion
layer must model that, which is why it is a trained model over signal outputs rather than
a hand-tuned sum.

### Bands

| Score | Band | UI | Action |
|---|---|---|---|
| 0–34 | Sûr | no interruption | — |
| 35–59 | Prudence | subtle chip | "Vérifier" available |
| 60–84 | Probable arnaque | amber banner | reasons + advice |
| 85–100 | Arnaque | red banner, blocking-style | reasons + "ne payez pas" + report |

Thresholds are configurable per locale **and per channel**, and tuned against the corpus,
not guessed.

### 3b. Availability, renormalisation and channel profiles

Channels expose different inputs (doc 02 §3b). Signals therefore declare what they need,
and the engine evaluates only what is available:

```python
@signal("TXT.MM_REFUND",     requires=["text"],                 weight=0.9)
@signal("SND.FIRST_CONTACT", requires=["sender.first_seen_at"], weight=0.4)
@signal("EML.DMARC_FAIL",    requires=["email.auth"],           weight=0.7)

def analyze(msg: Message) -> Verdict:
    available = [s for s in REGISTRY if s.inputs_present(msg)]
    fired     = [s for s in available if s.evaluate(msg)]
    score     = fuse(fired, normaliser=sum(s.weight for s in available))
    profile   = PROFILES[msg.source]
    return Verdict(score, profile.band_for(score), reasons(fired)[:3])
```

Three rules, specified in [ADR-0015](adr/0015-channel-capability-profiles.md):

1. **Never score a missing input as zero.** Renormalise instead. Otherwise a forwarded
   scam — where `SND.*` cannot be evaluated — scores *lower* than the identical text
   captured on-device, i.e. the system looks safer where it knows less.
2. **Interaction bonuses require full availability.** A bonus over
   `AUTHORITY × MM_REFUND × SND.UNKNOWN` must not fire on a channel where `SND.UNKNOWN`
   was never evaluable.
3. **Per-channel band thresholds.** The forward channel gets lower thresholds — less
   evidence is available, and the user's decision to forward is itself weak evidence of
   suspicion.

**Deduplication:** the same message can arrive twice (captured by the app, then forwarded).
Dedupe on `content_hash` so it counts once in metrics and once in the corpus.

**Evaluation:** recall and false-positive rate are reported **per channel profile**. A
single blended number hides the fact that the forward channel has a genuinely lower
ceiling.

## 4. Model stack

- **v0 (week 2):** deterministic rules + lexicons only. Ships. Establishes the baseline
  and the fixture suite. Never delete this — it is the fallback when a model regresses.
- **v1 (week 7):** gradient-boosted trees over signal features + a small multilingual
  transformer (distilled, quantised, ~4 MB) for the text score. Trained on the regional
  corpus. Ships on-device via TFLite.
- **v2 (post-beta):** thread-level sequence model for escalation patterns; per-user
  adaptation kept strictly on-device.
- **LLM tier:** used for adjudication and, importantly, for *generating the explanation*
  in the user's language when the rules produce reason codes but the phrasing needs to
  be natural. Also used offline to help label and cluster new corpus samples.

## 5. Explainability contract

Every fired signal maps to a localised template:

```jsonc
{
  "code": "TXT.MM_REFUND",
  "severity": "high",
  "fr": "Schéma « transfert par erreur » : un vrai transfert erroné est annulé par l'opérateur, jamais remboursé par vous.",
  "en": "\"Wrong transfer\" pattern: a genuine mis-sent transfer is reversed by the operator, never refunded by you.",
  "action": "Ne renvoyez pas d'argent. Appelez le service client officiel."
}
```

The verdict UI shows at most **three** reasons, highest severity first. More than three
is noise and reduces trust.

## 6. Handling false positives

False positives are more dangerous than false negatives for retention: a user who is
warned about their mother's message stops trusting the product permanently.

- Trust credits: known contacts, long-running threads, and senders the user has
  previously marked safe subtract heavily from the score.
- A "wrong" feedback tap immediately suppresses that sender locally and queues the
  sample for review.
- Ship with conservative thresholds; loosen only with corpus evidence.

## 7. Adversarial robustness

Scammers will adapt within weeks of any visible product. Assume it.

- **Lexicon evasion** (leetspeak, spacing, homoglyphs, Ewe/French mixing): normalise
  aggressively before matching — Unicode fold, strip diacritics, collapse repeats, map
  homoglyphs. Test with a mutation harness in CI.
- **Template drift:** the corpus must refresh continuously; a static ruleset decays in
  ~8 weeks.
- **Probing:** a scammer can install the app and A/B test messages until they pass. Rate
  limit, and never expose the numeric score or the exact reason list via any API.
- **Poisoning:** coordinated "this is safe" feedback on real scams. Weight feedback by
  account age and reputation; require multiple independent confirmations before an
  indicator is promoted or demoted.
