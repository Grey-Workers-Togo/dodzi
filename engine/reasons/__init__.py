from engine.reasons.registry import REASONS, ReasonTemplate, reasons_for, register_reason
from engine.reasons import text_reasons  # noqa: F401  — import registers TXT.* templates

__all__ = ["REASONS", "ReasonTemplate", "reasons_for", "register_reason", "text_reasons"]
