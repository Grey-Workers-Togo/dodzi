from engine.reasons import structural_reasons, text_reasons
from engine.reasons.registry import REASONS, ReasonTemplate, reasons_for, register_reason

__all__ = [
    "REASONS",
    "ReasonTemplate",
    "reasons_for",
    "register_reason",
    "structural_reasons",
    "text_reasons",
]
