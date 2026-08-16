# ADR-0004 — VirusTotal is one signal, not the detection engine

**Status:** accepted
**Date:** 2026-08-15

## Context

The obvious build for a message-fraud product is: extract URLs, query VirusTotal, flag if
detections exceed a threshold. It is quick, it uses a respected data source, and it demos
extremely well. The competitor in this market has built exactly this.

It also answers the wrong question.

The messages that cost people money in this market look like:

> *Bonjour, je suis agent T-Money. Un transfert de 75 000 F a été envoyé sur votre compte
> par erreur. Merci de le renvoyer au 9X XX XX XX.*

> *Salut c'est moi, j'ai changé de numéro. Je suis bloqué, envoie-moi 20 000 F je te
> rembourse demain.*

> *Je t'ai envoyé un code par erreur, renvoie-le moi stp.*

No URL. No attachment. VirusTotal has nothing to look up and returns clean. A product
built on it is silently blind to the majority of real fraud, while appearing to work.

Additional constraints on VirusTotal specifically:
- Public API rate limits make per-message querying impractical at scale; commercial
  pricing is significant.
- Submissions are **not private** — submitted URLs may be shared with the VT community.
  Never submit message text or `.eml` files (doc 07 §6).
- Coverage of freshly registered phishing domains is often poor in the first hours, which
  is exactly when a campaign runs.

## Decision

VirusTotal is **one input among several** in the URL/file signal family
(`URL.VT_MALICIOUS`, `FILE.VT_MALICIOUS`). It is never decisive alone, and it is never
the primary detection path.

The primary detection path is **text and sender analysis** (signal families `TXT.*`,
`SND.*`, `STR.*`, `BHV.*`), which requires no URL at all.

Operational rules:
- Query VT only for URLs and file hashes. Never message content.
- Cache results globally by URL/hash with a TTL; a campaign hits the same URL thousands
  of times.
- Circuit-break on quota and cost; degrade to domain-age and typosquat signals, which
  are cheaper and often stronger for new phishing domains.
- Treat a VT "clean" verdict as **weak evidence of nothing**, never as a safe signal.

## Consequences

**Positive**

- Coverage of the fraud that actually dominates the market.
- Costs stay bounded and predictable.
- We are not architecturally dependent on a third party's pricing or availability.
- Clear, demonstrable differentiation from the incumbent competitor (doc 09 §3).

**Negative**

- Harder to build than a VT wrapper. Text analysis needs a corpus, lexicons, evaluation
  and continuous curation.
- Slower to a demo. Mitigation: the demo leads with a no-link scam and a side-by-side
  against a link scanner returning "clean" — which is a *better* demo.

## Alternatives rejected

| Alternative | Why rejected |
|---|---|
| VT as the primary engine | Blind to no-link social engineering, i.e. most of the market's fraud |
| No URL intel at all | Link phishing is still real; cheap signals like domain age are high value |
| Replace VT with a single commercial threat feed | Same structural problem, plus vendor lock-in |
