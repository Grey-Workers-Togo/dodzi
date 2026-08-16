# ADR-0009 — Every verdict must ship a human-readable reason

**Status:** accepted
**Date:** 2026-08-15

## Context

A fraud warning is only useful if the user acts on it. In this product the user is
frequently *mid-conversation with someone who is actively manipulating them*, and the
scammer is supplying a confident, emotionally compelling counter-narrative ("c'est urgent",
"ne dis rien à personne", "je suis ton cousin").

A bare score — "risque 87%" — loses that argument. A specific, checkable reason wins it:

> *Un vrai transfert erroné est annulé par l'opérateur, jamais remboursé par vous.*

That sentence gives the user a fact they can verify and a script to refuse with. It also
teaches the pattern, so they recognise the next one unaided.

There is a second reason: **trust calibration**. When a warning is wrong, a user who can
see *why* the system was wrong ("it flagged this because the number is unknown") forgives
it and keeps using the product. A user who sees only an unexplained red flag on their
mother's message uninstalls.

## Decision

No signal enters the engine unless it can produce a localised, one-sentence explanation a
non-technical user understands. This is enforced at the code level: a signal definition
without reason templates for all supported locales fails CI.

Rules:

- Every verdict at `caution` or above shows **at most three** reasons, ordered by
  severity. More than three is noise and measurably reduces action rates.
- Every reason is paired with **concrete advice**, not a generic caution. "Ne renvoyez pas
  d'argent. Appelez le service client officiel au numéro sur votre carte SIM" beats "soyez
  prudent".
- Explanations are written in the user's language, at a reading level appropriate for a
  second-language reader. No jargon: no "phishing", no "score", no "heuristic".
- If the ML model contributes to a verdict, its contribution is expressed through the
  signals it weighted, never as "the AI thinks so". A model that cannot be attributed to
  signals does not ship (this constrains ADR-0003's model choice, deliberately).
- The **numeric score is never exposed via any API** and is shown in the UI only as a
  band. Exposing it hands scammers an optimisation oracle (doc 06 §4).

## Consequences

**Positive**

- Warnings change behaviour instead of being dismissed.
- False positives are survivable because they are legible.
- Users learn the patterns — a real protective effect beyond the app.
- Forces model choices that remain attributable, which also makes debugging tractable.
- A clear differentiator: link scanners show a flag, we show an argument.

**Negative**

- Rules out end-to-end deep models that produce good scores with no attribution. Accepted;
  the accuracy loss is smaller than the trust gain.
- Localisation cost scales with the signal catalogue × locales. Every new signal is a
  translation task in FR, EN and the local languages.
- Writing good explanations is a specialist skill, not an engineering task. Budget for
  someone who can write plainly in French for a general audience.
- Reason templates must be reviewed for accuracy — a confidently wrong explanation
  ("les agents Moov ne demandent jamais X" when they sometimes do) is worse than none.

## Alternatives rejected

| Alternative | Why rejected |
|---|---|
| Score only | Loses the argument against an active manipulator; unforgivable false positives |
| Generic warning text ("message suspect") | Not checkable, not actionable, not educational |
| Show all fired signals | Noise; also an evasion oracle |
| Post-hoc LLM explanation of a black-box score | Risks plausible-sounding explanations that are not the actual reason. Explanations must be causally tied to fired signals |
