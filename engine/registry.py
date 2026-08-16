"""Signal registration and availability resolution (ADR-0015).

A signal declares the inputs it needs. At analysis time the engine resolves which
signals are *available* on this message (inputs present), evaluates only those, and
never treats a missing input as a non-firing signal for scoring purposes — fusion.py
renormalises over the available set, not the full catalogue.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from engine.envelope import Message, SignalResult

SignalFn = Callable[[Message], SignalResult | None]


@dataclass(frozen=True)
class Signal:
    code: str
    fn: SignalFn
    requires: tuple[str, ...]
    weight: float
    families: tuple[str, ...] = ()

    def is_available(self, msg: Message) -> bool:
        return all(msg.has_input(path) for path in self.requires)

    def evaluate(self, msg: Message) -> SignalResult | None:
        return self.fn(msg)


class Registry:
    def __init__(self) -> None:
        self._signals: dict[str, Signal] = {}

    def register(
        self,
        code: str,
        *,
        requires: list[str],
        weight: float,
        families: list[str] | None = None,
    ) -> Callable[[SignalFn], SignalFn]:
        if not requires:
            raise ValueError(f"signal {code!r} must declare requires=[...] (ADR-0015)")
        if code in self._signals:
            raise ValueError(f"signal code {code!r} already registered — codes are stable forever")

        def decorator(fn: SignalFn) -> SignalFn:
            self._signals[code] = Signal(
                code=code,
                fn=fn,
                requires=tuple(requires),
                weight=weight,
                families=tuple(families or ()),
            )
            return fn

        return decorator

    def all(self) -> list[Signal]:
        return list(self._signals.values())

    def get(self, code: str) -> Signal:
        return self._signals[code]

    def available_for(self, msg: Message) -> list[Signal]:
        return [s for s in self._signals.values() if s.is_available(msg)]

    def clear(self) -> None:
        """Test-only: reset registrations between fixture-harness runs."""
        self._signals.clear()


REGISTRY = Registry()


def signal(
    code: str,
    *,
    requires: list[str],
    weight: float,
    families: list[str] | None = None,
) -> Callable[[SignalFn], SignalFn]:
    """Decorator used by engine/signals/*.py: @signal("TXT.MM_REFUND", requires=["content.text"], weight=0.9)"""
    return REGISTRY.register(code, requires=requires, weight=weight, families=families)
