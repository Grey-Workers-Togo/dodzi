# ADR-0015 — Channel capability profiles and score renormalisation

**Status:** accepted
**Date:** 2026-08-15

## Context

One engine serves several channels (ADR-0008), but the channels do not deliver the same
information. A message captured by the Android notification listener carries the sender's
number, contact status, first-contact timing and thread history. The same message
forwarded to the WhatsApp number carries **text only** — WhatsApp does not include the
original sender when a message is forwarded. Email carries authentication headers that no
messaging channel has.

| Input | Android notif | WA forward | Telegram bot | Discord | Email |
|---|:---:|:---:|:---:|:---:|:---:|
| Message text | ✅ | ✅ | ✅ | ✅ | ✅ |
| Sender identifier | ✅ | ❌ | partial | ✅ | ✅ |
| Is known contact | ✅ | ❌ | ❌ | ❌ | ✅ |
| Thread history | ✅ | ❌ | partial | ✅ | ✅ |
| First-contact timing | ✅ | ❌ | ❌ | partial | ✅ |
| SPF/DKIM/DMARC | n/a | n/a | n/a | n/a | ✅ |
| Attachments | ✅ | ✅ | ✅ | ✅ | ✅ |

The naive implementation — evaluate every signal, treat a missing input as "did not fire"
— produces a specific and dangerous bug: **a forwarded scam scores lower than the
identical text captured on-device**, purely because the sender signals could not be
evaluated. The system would look *safer* precisely where it knows *less*.

## Decision

Signals declare their required inputs. The engine resolves availability per message,
evaluates only available signals, and **renormalises the score over what was available**.

```python
@signal("TXT.MM_REFUND",      requires=["text"],                    weight=0.9)
@signal("SND.FIRST_CONTACT",  requires=["sender.first_seen_at"],    weight=0.4)
@signal("EML.DMARC_FAIL",     requires=["email.auth"],              weight=0.7)

def analyze(msg: Message) -> Verdict:
    available = [s for s in REGISTRY if s.inputs_present(msg)]
    fired     = [s for s in available if s.evaluate(msg)]
    score     = fuse(fired, normaliser=sum(s.weight for s in available))
    profile   = PROFILES[msg.source]
    return Verdict(score, profile.band_for(score), reasons(fired)[:3])
```

Two further rules:

1. **Per-channel threshold profiles.** Each `source` has its own band thresholds, tuned
   against corpus samples evaluated under that channel's availability mask — never
   guessed. The forward channel gets lower thresholds, partly because less evidence is
   available and partly because the user's act of forwarding is itself weak evidence of
   suspicion.
2. **Deduplication across channels.** The same message may arrive twice — captured by the
   app and then forwarded by the user. Dedupe on `content_hash` so it counts once in
   metrics and once in the corpus.

Interaction bonuses (doc 03 §3) are only applied when **all** participating signals were
available. A bonus for `AUTHORITY × MM_REFUND × SND.UNKNOWN` must not fire on a channel
where `SND.UNKNOWN` could never have been evaluated.

## Consequences

**Positive**

- One engine genuinely serves every channel; adding a channel is a capability declaration
  plus an adapter, not new detection logic.
- Scores are comparable across channels because they are normalised against what was
  knowable.
- Missing-input bugs become impossible to introduce silently — a signal without a
  `requires` declaration fails registration.
- Evaluation can be run per channel mask, so we know real recall on the forward channel
  rather than an on-device number that flatters it.

**Negative**

- Threshold tuning is now per channel, multiplying evaluation work by the number of
  channels.
- Renormalisation makes the score harder to reason about by hand; the fusion layer needs
  its own tests and a debug trace showing available / fired / normaliser.
- A channel with very few available signals (the forward channel today) has a genuinely
  lower accuracy ceiling. This is honest and must be reflected in the metrics rather than
  papered over with inflated weights.
- Corpus fixtures must record which inputs were present, so the same sample can be
  evaluated under different masks.

## Alternatives rejected

| Alternative | Why rejected |
|---|---|
| Treat missing inputs as non-firing | Produces the inverted-safety bug: less information reads as safer |
| Impute missing inputs with priors | Invents evidence; explanations would cite signals that were never actually observed, breaking ADR-0009 |
| A separate engine per channel | Guarantees divergence and multiplies maintenance — the exact failure ADR-0008 and ADR-0012 exist to prevent |
| One global threshold for all channels | Either over-alerts on rich channels or under-alerts on poor ones |
