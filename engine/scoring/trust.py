"""Trust credits — evidence that subtracts from the raw score before fusion (doc 03 §6).

Declared with `requires` inputs exactly like signals, so a credit is *skipped*, never
treated as absent-therefore-zero, when its input is missing (ADR-0015). This is what
separates the `TXT.IMPERSONATE_CONTACT` false positive (a real friend who genuinely
changed number, in a long-running thread) from the actual scam: the text is identical,
the trust inputs are not.

Weights are coupled to `engine/scoring/fusion.py`'s K/THETA (doc 15 T2.4: "thresholds are
version-coupled to the signal catalogue"). The current corpus (`tools/corpus/data/`)
carries no sender/thread fields, so `tools/eval/calibrate.py` cannot fit these directly —
they are re-checked by hand against `tests/test_trust.py` whenever K/THETA are
recalibrated, and should move into the calibration script once donated samples with real
sender/thread provenance exist.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from engine.envelope import Message

# A real contact history worth trusting. Below this, "long thread" is not yet evidence —
# a scammer can send several messages in one sitting too.
_LONG_THREAD_MESSAGES = 15


@dataclass(frozen=True)
class TrustFactor:
    code: str
    requires: tuple[str, ...]
    weight: float
    fn: Callable[[Message], float | None]  # returns confidence in [0, 1], or None if absent

    def is_available(self, msg: Message) -> bool:
        return all(msg.has_input(path) for path in self.requires)


def _known_contact(msg: Message) -> float | None:
    if msg.sender.is_known_contact is not True:
        return None
    return 1.0


def _long_thread(msg: Message) -> float | None:
    count = msg.thread.message_count
    if count is None or count < _LONG_THREAD_MESSAGES:
        return None
    return 1.0


def _previously_marked_safe(msg: Message) -> float | None:
    if msg.sender.previously_marked_safe is not True:
        return None
    return 1.0


FACTORS: list[TrustFactor] = [
    TrustFactor(
        code="TRUST.KNOWN_CONTACT",
        requires=("sender.is_known_contact",),
        weight=1.5,
        fn=_known_contact,
    ),
    TrustFactor(
        code="TRUST.LONG_THREAD",
        requires=("thread.message_count",),
        weight=0.9,
        fn=_long_thread,
    ),
    TrustFactor(
        code="TRUST.PREVIOUSLY_SAFE",
        requires=("sender.previously_marked_safe",),
        weight=1.2,
        fn=_previously_marked_safe,
    ),
]


def compute_trust_credit(msg: Message, *, factors: list[TrustFactor] = FACTORS) -> float:
    total = 0.0
    for factor in factors:
        if not factor.is_available(msg):
            continue
        confidence = factor.fn(msg)
        if confidence is None:
            continue
        total += factor.weight * confidence
    return total
