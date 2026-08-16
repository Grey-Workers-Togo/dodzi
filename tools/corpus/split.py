"""Train/validation/held-out splitting — by scam family and month, never randomly
(doc 10 §2). A random split lets near-duplicate messages from the same scam template leak
between train and test and produces a flattering, meaningless recall number.

The most recent month is reserved entirely as a `future` slice, excluded from
train/validation/held-out, so decay can be measured honestly against data the ruleset has
never seen at any stage — as long as the corpus actually spans more than one month.
"""
from __future__ import annotations

import hashlib
from collections import defaultdict
from dataclasses import dataclass, field

from engine.corpus.schema import CorpusSample

_TRAIN_CUTOFF = 0.70
_VALIDATION_CUTOFF = 0.85  # train | validation | held_out = 70 / 15 / 15


@dataclass(frozen=True)
class CorpusSplits:
    train: list[CorpusSample] = field(default_factory=list)
    validation: list[CorpusSample] = field(default_factory=list)
    held_out: list[CorpusSample] = field(default_factory=list)
    future: list[CorpusSample] = field(default_factory=list)


def _group_key(sample: CorpusSample) -> tuple[str, str]:
    family = sample.scam_family or "ham"
    month = sample.donated_at[:7]  # YYYY-MM
    return family, month


def _bucket_position(key: tuple[str, str]) -> float:
    """Deterministic pseudo-random position in [0, 1) for a (family, month) group, stable
    across runs and independent of dict/set ordering."""
    digest = hashlib.sha256("|".join(key).encode()).hexdigest()
    return int(digest[:8], 16) / 0xFFFFFFFF


def split_corpus(samples: list[CorpusSample]) -> CorpusSplits:
    if not samples:
        return CorpusSplits()

    months = {sample.donated_at[:7] for sample in samples}
    reserve_future = len(months) > 1
    latest_month = max(months)

    groups: dict[tuple[str, str], list[CorpusSample]] = defaultdict(list)
    for sample in samples:
        groups[_group_key(sample)].append(sample)

    splits = CorpusSplits()
    for key, group in groups.items():
        _family, month = key
        if reserve_future and month == latest_month:
            splits.future.extend(group)
            continue
        position = _bucket_position(key)
        if position < _TRAIN_CUTOFF:
            splits.train.extend(group)
        elif position < _VALIDATION_CUTOFF:
            splits.validation.extend(group)
        else:
            splits.held_out.extend(group)

    return splits
