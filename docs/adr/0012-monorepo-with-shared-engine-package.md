# ADR-0012 — Monorepo with a shared engine package

**Status:** accepted
**Date:** 2026-08-15

## Context

The project has five deliverables that must stay in lockstep: the detection engine, the
backend, the Android app, two bots and the email module. The engine's rule definitions,
signal codes and reason templates are consumed by all of them, and the Android app
contains a *second implementation* of the rules subset in Kotlin (ADR-0002).

The main correctness risk in the whole project is the two rule implementations silently
diverging. Whatever the repository layout, it must make that divergence impossible to
merge.

## Decision

Single repository:

```
ai-spam-guard/
├── docs/
├── engine/              # Python package: signals, scoring, corpus, fixtures
│   ├── signals/
│   ├── scoring/
│   ├── reasons/         # localised reason templates (source of truth)
│   └── fixtures/        # shared test corpus — consumed by Python AND Kotlin
├── backend/             # FastAPI, depends on engine/
├── android/             # Kotlin app + rules subset re-implementation
├── bots/{telegram,discord}/
├── email/
└── tools/               # corpus curation, ruleset build & signing, eval harness
```

Enforcement rules:

1. **`engine/fixtures/` is the single source of truth for behaviour.** The Python engine
   and the Kotlin fast path both run it in CI. Any disagreement on any fixture fails the
   build for both. This is the rule that keeps ADR-0002 honest.
2. **`engine/reasons/` is the single source of truth for user-facing text.** Android and
   the bots consume generated artefacts; nobody hand-writes reason strings in a client.
3. Signal codes are defined once, in `engine/signals/`, and generated into a Kotlin enum
   and a TypeScript type as build artefacts.
4. A ruleset build in `tools/` produces the signed binary bundle distributed to devices.
5. CI runs the full offline evaluation on every PR touching `engine/` and comments the
   recall/FP delta against the previous version.

## Consequences

**Positive**

- Cross-cutting changes (add a signal, its reason text, its fixtures, its Kotlin mapping)
  land in one atomic commit.
- The fixture suite makes engine divergence a build failure rather than a field bug.
- One CI configuration, one issue tracker, one version history.
- Easy for a 2–3 person team to hold in their heads.

**Negative**

- CI is slower — Android builds are not cheap. Mitigate with path-filtered jobs.
- Mixed-language tooling (Python, Kotlin, Gradle, Docker) in one repo needs care in the
  CI setup.
- Access control is coarse: anyone with repo access sees everything, including corpus
  tooling. Keep the corpus *data* in a separate access-controlled store, not in git.
- Repo size grows with fixtures; keep large corpus artefacts out of git (LFS or object
  storage) and commit only the small fixture subset.

## Alternatives rejected

| Alternative | Why rejected |
|---|---|
| Polyrepo per component | Version skew between engine and clients; cross-cutting changes need coordinated releases; divergence becomes invisible |
| Engine as a published private package | Adds a release cycle between writing a rule and testing it on-device — friction exactly where iteration speed matters most |
| Shared logic as a service the Android app calls | Violates ADR-0002; the fast path must work offline |
