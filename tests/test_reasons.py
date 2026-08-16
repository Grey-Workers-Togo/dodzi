import pytest

from engine.envelope import Severity
from engine.reasons.registry import REASONS, register_reason, reasons_for


def test_reason_requires_all_locales():
    with pytest.raises(ValueError):
        register_reason(
            "ZTEST.PARTIAL",
            severity=Severity.HIGH,
            text={"fr": "texte"},
            action={"fr": "action", "en": "action"},
        )


def test_reasons_capped_at_three_highest_severity_first():
    # Snapshot/restore instead of clearing: REASONS is a global singleton also holding
    # real TXT.* production templates registered at import time.
    saved = dict(REASONS)
    try:
        REASONS.clear()
        register_reason("ZTEST.LOW", severity=Severity.LOW, text={"fr": "a", "en": "a"}, action={"fr": "a", "en": "a"})
        register_reason("ZTEST.VH", severity=Severity.VERY_HIGH, text={"fr": "b", "en": "b"}, action={"fr": "b", "en": "b"})
        register_reason("ZTEST.HIGH", severity=Severity.HIGH, text={"fr": "c", "en": "c"}, action={"fr": "c", "en": "c"})
        register_reason("ZTEST.MED", severity=Severity.MED, text={"fr": "d", "en": "d"}, action={"fr": "d", "en": "d"})

        out = reasons_for(["ZTEST.LOW", "ZTEST.VH", "ZTEST.HIGH", "ZTEST.MED"], locale="fr", limit=3)
        assert [r.code for r in out] == ["ZTEST.VH", "ZTEST.HIGH", "ZTEST.MED"]
    finally:
        REASONS.clear()
        REASONS.update(saved)
