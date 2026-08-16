"""Localised reason templates — the single source of truth for user-facing text
(ADR-0009). A signal without a template for every supported locale fails registration.
"""
from __future__ import annotations

from dataclasses import dataclass

from engine.envelope import Reason, Severity

SUPPORTED_LOCALES = ("fr", "en")


@dataclass(frozen=True)
class ReasonTemplate:
    code: str
    severity: Severity
    text: dict[str, str]
    action: dict[str, str]

    def render(self, locale: str) -> Reason:
        loc = locale if locale in self.text else "fr"
        return Reason(
            code=self.code,
            severity=self.severity,
            text=self.text[loc],
            action=self.action[loc],
        )


REASONS: dict[str, ReasonTemplate] = {}


def register_reason(
    code: str,
    *,
    severity: Severity,
    text: dict[str, str],
    action: dict[str, str],
) -> None:
    missing = [loc for loc in SUPPORTED_LOCALES if loc not in text or loc not in action]
    if missing:
        raise ValueError(f"reason {code!r} missing locales {missing} (ADR-0009)")
    if code in REASONS:
        raise ValueError(f"reason code {code!r} already registered")
    REASONS[code] = ReasonTemplate(code=code, severity=severity, text=text, action=action)


_SEVERITY_ORDER = {
    Severity.VERY_HIGH: 0,
    Severity.HIGH: 1,
    Severity.MED: 2,
    Severity.LOW: 3,
}


def reasons_for(codes: list[str], locale: str = "fr", limit: int = 3) -> list[Reason]:
    """Top `limit` reasons for fired signal codes, highest severity first (doc 03 §5)."""
    templates = [REASONS[c] for c in codes if c in REASONS]
    templates.sort(key=lambda t: _SEVERITY_ORDER[t.severity])
    return [t.render(locale) for t in templates[:limit]]
