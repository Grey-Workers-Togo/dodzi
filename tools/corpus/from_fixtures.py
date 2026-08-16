"""Bootstrap corpus generator (T2.1).

Real donated samples do not exist yet — that is founder-owned work (doc 15, "Corpus:
300 -> 2 000 labelled samples"). Until they land, `engine/fixtures/` is the only labelled
text on hand, so this script converts it into the on-disk corpus format to give the eval
harness something honest to run against. Every row is tagged `source="fixture_bootstrap"`
so it is never mistaken for real donated data in a report.

`donated_at` is spread deterministically across four months (derived from the fixture id)
purely so `split_corpus` has more than one month to exercise its future-slice reservation.
It does not claim these fixtures were actually donated over time.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from engine.corpus.schema import CorpusSample
from tools.corpus.store import write_corpus

_FIXTURES_ROOT = Path(__file__).resolve().parents[2] / "engine" / "fixtures"
_OUTPUT = Path(__file__).resolve().parent / "data" / "bootstrap_corpus.jsonl"

_MONTHS = ("2026-05", "2026-06", "2026-07", "2026-08")


def _donated_at(fixture_id: str) -> str:
    digest = hashlib.sha256(fixture_id.encode()).hexdigest()
    month = _MONTHS[int(digest[:8], 16) % len(_MONTHS)]
    return f"{month}-01T00:00:00Z"


def _to_sample(label: str, family_dir: str, fixture: dict) -> CorpusSample | None:
    text = fixture["message"]["content"].get("text")
    if not text:
        return None
    lang = fixture["message"]["content"].get("language_hint") or "fr"
    fixture_id = fixture["id"]
    return CorpusSample(
        id=fixture_id,
        text_redacted=text,
        lang=lang,
        label="scam" if label == "positive" else "ham",
        scam_family=family_dir if label == "positive" else None,
        source="fixture_bootstrap",
        donated_at=_donated_at(fixture_id),
    )


def build() -> list[CorpusSample]:
    samples: list[CorpusSample] = []
    for label in ("positive", "negative"):
        label_root = _FIXTURES_ROOT / label
        for family_dir in sorted(p for p in label_root.iterdir() if p.is_dir()):
            for fixture_path in sorted(family_dir.glob("*.json")):
                fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
                sample = _to_sample(label, family_dir.name, fixture)
                if sample is not None:
                    samples.append(sample)
    return samples


def main() -> None:
    samples = build()
    _OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    write_corpus(_OUTPUT, samples)
    print(f"wrote {len(samples)} samples to {_OUTPUT}")


if __name__ == "__main__":
    main()
