"""JSONL corpus store — read/write (doc 04 §2, T2.1)."""
from __future__ import annotations

from pathlib import Path

from engine.corpus.schema import CorpusSample


def load_corpus(path: Path) -> list[CorpusSample]:
    samples: list[CorpusSample] = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            samples.append(CorpusSample.model_validate_json(line))
    return samples


def write_corpus(path: Path, samples: list[CorpusSample]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for sample in samples:
            handle.write(sample.model_dump_json(exclude_none=True))
            handle.write("\n")
