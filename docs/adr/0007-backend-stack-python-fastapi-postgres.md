# ADR-0007 — Python/FastAPI + Postgres + Redis for the backend

**Status:** accepted
**Date:** 2026-08-15

## Context

The backend has three jobs: serve Tier-2/3 escalations, maintain the shared indicator
list, and support the ML training loop. The dominant technical constraint is that the
**detection engine and the ML pipeline must share a language**, because the engine is the
product and duplicating it across runtimes is where bugs will live.

The Android fast path is already a second implementation of the rules subset (ADR-0002);
we are not adding a third.

## Decision

- **Language:** Python 3.12. The ML and NLP ecosystem lives here; the engine is a Python
  package consumed by the API, the bots and the training jobs.
- **API:** FastAPI. Async, Pydantic validation (useful for enforcing the redaction
  contract at the edge), automatic OpenAPI for the bot and client teams.
- **Datastore:** PostgreSQL. Relational fits the schema; `pgvector` is available later for
  template similarity without adding a second datastore.
- **Cache/queue:** Redis for the indicator cache, rate limiting and light job queuing.
- **Background jobs:** start with Redis-backed workers (RQ or arq). Do not introduce
  Celery until there is a reason.
- **Deployment:** Docker Compose on a single VPS behind Caddy for the MVP. Managed
  Postgres if the budget allows.
- **Model serving:** in-process for the GBM; the LLM tier calls out to a provider or a
  self-hosted endpoint (see doc 07 §3 for the compliance implications of that choice).

Explicitly **not** in the MVP: Kubernetes, service mesh, event bus, microservices,
separate model-serving infrastructure.

## Consequences

**Positive**

- One engine implementation shared by API, bots and training. Single source of truth.
- Fast iteration; the detection engine is where the effort should go, not the platform.
- Operationally boring, which is correct at this stage.
- Postgres covers relational, JSON and (later) vector needs in one system.

**Negative**

- Python's per-request throughput is lower than Go or Rust. Irrelevant at MVP volume;
  the escalation rate is deliberately capped (ADR-0002) and the hot path is on-device.
- Single-VPS deployment is a single point of failure. Accepted for beta with documented
  backups and a restore drill; revisit before public launch.
- GIL constraints on CPU-bound scoring. Mitigate with worker processes if it ever shows
  up in profiling — it will not at this scale.

## Alternatives rejected

| Alternative | Why rejected |
|---|---|
| Go or Rust backend | Would force the engine into a second language or a service boundary. The ML ecosystem is in Python |
| Node/TypeScript | Same problem; weaker NLP tooling |
| Serverless (Lambda/Cloud Run) | Cold starts hurt escalation latency; harder to hold model artefacts in memory; opaque cost at low volume |
| MongoDB | The data is relational; indicator integrity and vote accounting want transactions |
| Kubernetes from day one | Operational overhead with no benefit at this scale |
