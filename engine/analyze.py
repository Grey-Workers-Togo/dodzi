"""Engine entrypoint: Message in, Verdict out. No I/O (doc 03, ADR-0015)."""
from __future__ import annotations

from engine.envelope import Message, SignalResult, Verdict
from engine.reasons import reasons_for
from engine.registry import REGISTRY, Registry, Signal
from engine.scoring.banding import profile_for
from engine.scoring.fusion import InteractionBonus, fuse
from engine.scoring.interactions import BONUSES
from engine.scoring.trust import compute_trust_credit


def analyze(
    msg: Message,
    *,
    registry: Registry = REGISTRY,
    interaction_bonuses: list[InteractionBonus] = BONUSES,
    trust_credit: float | None = None,
    locale: str = "fr",
) -> Verdict:
    available = registry.available_for(msg)
    fired: list[tuple[Signal, SignalResult]] = []
    for sig in available:
        result = sig.evaluate(msg)
        if result is not None:
            fired.append((sig, result))

    resolved_trust_credit = compute_trust_credit(msg) if trust_credit is None else trust_credit
    trace = fuse(
        available, fired, interaction_bonuses=interaction_bonuses, trust_credit=resolved_trust_credit
    )
    band = profile_for(msg.source).band_for(trace.score)
    reasons = reasons_for([s.code for s, _ in fired], locale=locale)

    return Verdict(
        band=band,
        reasons=reasons,
        # Debug only — callers must not serialise this across an API boundary (ADR-0009).
        trace={
            "available": trace.available,
            "fired": trace.fired,
            "normaliser": trace.normaliser,
            "weighted_sum": trace.weighted_sum,
            "interaction_bonus": trace.interaction_bonus,
            "trust_credit": trace.trust_credit,
            "raw": trace.raw,
            "score": trace.score,
        },
    )
