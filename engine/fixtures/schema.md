# Fixture schema (ADR-0012: single source of truth, Python and Kotlin must agree)

One JSON file per fixture, in `engine/fixtures/{positive,negative}/<family>/<case>.json`:

```jsonc
{
  "id": "mm_refund_basic_01",
  "message": { /* engine.envelope.Message fields */ },
  "expect": {
    "signals_fired": ["TXT.MM_REFUND"],
    "band": "arnaque"            // one of: sur, prudence, probable_arnaque, arnaque
  }
}
```

- `positive/<family>/` — must fire the family's signal(s) and reach at least the stated band.
- `negative/<family>/` — hard negatives: must NOT fire the listed signals (band check optional).
- Every new signal needs at least 3 positive and 3 hard-negative fixtures (CLAUDE.md).
