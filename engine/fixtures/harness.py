"""Loads and runs fixtures against the engine (ADR-0012: fixtures are behaviour).

Kotlin runs the same JSON files against its own port of the engine; this module is the
Python side of that shared contract. Keep it free of pytest specifics so tools/eval can
reuse it for corpus-scale runs later.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from engine.analyze import analyze
from engine.envelope import Message

FIXTURES_DIR = Path(__file__).parent


@dataclass(frozen=True)
class FixtureCase:
    id: str
    path: Path
    message: Message
    expect_signals_fired: list[str]
    expect_band: str | None
    is_negative: bool


@dataclass(frozen=True)
class FixtureResult:
    case: FixtureCase
    fired: list[str]
    band: str
    passed: bool
    failures: list[str]


def load_fixtures(subdir: str = "") -> list[FixtureCase]:
    root = FIXTURES_DIR / subdir if subdir else FIXTURES_DIR
    cases: list[FixtureCase] = []
    for path in sorted(root.rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        expect = data.get("expect", {})
        cases.append(
            FixtureCase(
                id=data["id"],
                path=path,
                message=Message.model_validate(data["message"]),
                expect_signals_fired=expect.get("signals_fired", []),
                expect_band=expect.get("band"),
                is_negative="negative" in path.parts,
            )
        )
    return cases


def run_case(case: FixtureCase) -> FixtureResult:
    verdict = analyze(case.message)
    fired = list(verdict.trace["fired"])
    band = verdict.band.value
    failures: list[str] = []

    if case.is_negative:
        unexpected = [c for c in case.expect_signals_fired if c in fired]
        if unexpected:
            failures.append(f"expected NOT fired but fired: {unexpected}")
    else:
        missing = [c for c in case.expect_signals_fired if c not in fired]
        if missing:
            failures.append(f"expected fired but missing: {missing}")
        if case.expect_band is not None and band != case.expect_band:
            failures.append(f"expected band {case.expect_band!r}, got {band!r}")

    return FixtureResult(case=case, fired=fired, band=band, passed=not failures, failures=failures)


def run_all(subdir: str = "") -> list[FixtureResult]:
    return [run_case(c) for c in load_fixtures(subdir)]
