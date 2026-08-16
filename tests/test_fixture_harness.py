"""Validates the fixture-harness mechanism itself with a synthetic signal, since real
signal families ship in step 2 of the build order."""
import json

from engine.envelope import Severity, SignalResult
from engine.fixtures.harness import run_case
from engine.reasons.registry import register_reason
from engine.registry import signal


# Registered once at import time (not per-test) — the global REGISTRY/REASONS singletons
# reject re-registering the same code, and this code can't collide with real TXT.*/SND.*
# production codes.
@signal("ZTEST.KEYWORD", requires=["content.text"], weight=1.0)
def _keyword(msg):
    if msg.content.text and "arnaque" in msg.content.text:
        return SignalResult(code="ZTEST.KEYWORD")
    return None


register_reason(
    "ZTEST.KEYWORD",
    severity=Severity.HIGH,
    text={"fr": "mot-clé test", "en": "test keyword"},
    action={"fr": "n/a", "en": "n/a"},
)


def _write_fixture(tmp_path, is_negative: bool, text: str, expect_fired: list[str], band=None):
    subdir = "negative" if is_negative else "positive"
    d = tmp_path / subdir / "test_family"
    d.mkdir(parents=True)
    data = {
        "id": "case1",
        "message": {
            "message_id": "m1",
            "source": "sms",
            "received_at": "2026-08-15T09:12:04Z",
            "content": {"text": text},
        },
        "expect": {"signals_fired": expect_fired, **({"band": band} if band else {})},
    }
    path = d / "case1.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_positive_fixture_passes(tmp_path):
    _write_fixture(tmp_path, is_negative=False, text="c'est une arnaque", expect_fired=["ZTEST.KEYWORD"])
    from engine.fixtures import harness

    old_dir = harness.FIXTURES_DIR
    harness.FIXTURES_DIR = tmp_path
    try:
        [case] = harness.load_fixtures()
        result = run_case(case)
    finally:
        harness.FIXTURES_DIR = old_dir

    assert result.passed, result.failures


def test_negative_fixture_catches_unwanted_fire(tmp_path):
    from engine.fixtures import harness

    _write_fixture(tmp_path, is_negative=True, text="c'est une arnaque", expect_fired=["ZTEST.KEYWORD"])
    old_dir = harness.FIXTURES_DIR
    harness.FIXTURES_DIR = tmp_path
    try:
        [case] = harness.load_fixtures()
        result = run_case(case)
    finally:
        harness.FIXTURES_DIR = old_dir

    assert not result.passed
    assert "expected NOT fired but fired" in result.failures[0]
