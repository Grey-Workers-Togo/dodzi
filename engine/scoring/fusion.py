"""Weighted fusion with renormalisation over available signals (doc 03 §3, ADR-0015).

Never score a missing input as zero: normalise the fired-signal sum against the total
weight of signals that were *available* on this message, not the full catalogue.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from engine.envelope import SignalResult
from engine.registry import Signal

# Fusion curve constants — placeholders until tuned against the corpus (doc 03 §3).
# Not a claim of calibration; step 1 ships the mechanism, not the numbers.
K = 6.0
THETA = 0.35


@dataclass(frozen=True)
class InteractionBonus:
    """Fires only when every signal in `codes` was available (ADR-0015 rule 2), not just fired."""

    codes: tuple[str, ...]
    bonus: float


@dataclass
class FusionTrace:
    available: list[str]
    fired: list[str]
    normaliser: float
    weighted_sum: float
    interaction_bonus: float
    trust_credit: float
    raw: float
    score: float


def fuse(
    available: list[Signal],
    fired: list[tuple[Signal, SignalResult]],
    *,
    interaction_bonuses: list[InteractionBonus] = (),  # type: ignore[assignment]
    trust_credit: float = 0.0,
) -> FusionTrace:
    normaliser = sum(s.weight for s in available)
    fired_codes = {s.code for s, _ in fired}
    available_codes = {s.code for s in available}

    weighted_sum = sum(s.weight * r.confidence for s, r in fired)

    bonus_total = 0.0
    for ib in interaction_bonuses:
        if set(ib.codes) <= fired_codes and set(ib.codes) <= available_codes:
            bonus_total += ib.bonus

    raw = weighted_sum + bonus_total - trust_credit

    if normaliser <= 0:
        score = 0.0
    else:
        normalised = raw / normaliser
        score = 100.0 * _sigmoid(K * (normalised - THETA))

    return FusionTrace(
        available=sorted(s.code for s in available),
        fired=sorted(fired_codes),
        normaliser=normaliser,
        weighted_sum=weighted_sum,
        interaction_bonus=bonus_total,
        trust_credit=trust_credit,
        raw=raw,
        score=score,
    )


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))
