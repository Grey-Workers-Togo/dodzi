# ADR-0005 — Never persist raw message content server-side

**Status:** accepted
**Date:** 2026-08-15

## Context

Storing message bodies server-side would make several things easier: debugging bad
verdicts, growing the training corpus automatically, retroactively re-scoring old
messages when rules improve, and building analytics.

It would also mean operating a database containing the private conversations of our
users. That database is:

- the single most attractive target for an attacker (doc 06 §1),
- subject to lawful-access demands we could not resist,
- a direct contradiction of the product's central promise, and
- a hard problem under Loi 2019-014 and GDPR, where the volume and sensitivity would
  make our processing very difficult to justify as minimal.

## Decision

The server stores **hashes and derived features only**. There is no message-body column
in the schema, by design.

Specifically:

- `analyses` stores `content_hash`, `sender_hash`, language, signal codes, score, band.
  No text.
- Text reaches the server only in **redacted** form during a Tier-2/3 escalation, is used
  transiently for that analysis, and is not written to durable storage or to logs.
- The **only** persisted text is in `corpus_samples`, and only for samples the user
  explicitly donated with a per-sample consent tap recorded in `consent_ref`. Blanket
  consent at install time does not qualify.
- `sender_hash` uses a **per-user** salt held only on the device, so the server cannot
  correlate a phone number across users. The shared indicator list uses a **separate
  global** salt and is populated only from messages the user actively *reported*.
- Logs use a field allowlist. A CI lint rule fails any build that logs a message field.

**This ADR is load-bearing.** Any pull request adding a message-body column, or removing
the salt separation, requires a new ADR superseding this one, and a corresponding update
to the privacy policy and the Play data safety form.

## Consequences

**Positive**

- The privacy claim is structural and auditable.
- We can answer a lawful demand truthfully: we do not hold conversations and cannot
  reconstruct them.
- Breach blast radius is dramatically reduced — a full database compromise yields hashes
  and feature vectors, not conversations.
- Regulatory position under Loi 2019-014 and GDPR is far more defensible.

**Negative**

- **Debugging is genuinely harder.** A user reporting a wrong verdict cannot be
  investigated unless they donate the sample. Mitigation: make donation a one-tap action
  inside the feedback flow, clearly explained.
- Corpus growth is slower and depends on voluntary donation. This is a real cost against
  ADR-0010's moat, and it is accepted deliberately.
- No retroactive re-scoring of historical messages.
- Duplicate-campaign detection relies on daily-rotating salted hashes, which limits
  cross-day clustering. Accepted.

## Alternatives rejected

| Alternative | Why rejected |
|---|---|
| Store everything, encrypted at rest | Encryption at rest does not help — we hold the keys, so we hold the conversations |
| Store with a short TTL (e.g. 7 days) | Reduces exposure but keeps every structural problem: attractive target, lawful access, regulatory burden |
| Store only flagged messages | Flagged messages include false positives, which are precisely the *legitimate private* messages. Worst possible selection |
| Client-side encrypted blobs the server cannot read | Storage cost with no analytical benefit; if we cannot read it, it does not help debugging either |
