"""Evaluation harness entrypoint (T2.2, doc 10 §2).

    python -m tools.eval.run --report
    python -m tools.eval.run --report --corpus tools/corpus/data/bootstrap_corpus.jsonl
    python -m tools.eval.run --report --baseline tools/eval/baseline.json

`--report` prints a table and writes machine-readable JSON (default
`tools/eval/last_report.json`, override with `--out`). `--baseline <path>` diffs the new
report against a previous one and exits non-zero if recall drops or the FP rate rises for
any scam family, language or channel present in both reports — a blended overall number can
regress a single family or channel while looking flat.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from tools.corpus.split import split_corpus
from tools.corpus.store import load_corpus
from tools.eval.metrics import Counts, EvalReport, evaluate

_DEFAULT_CORPUS = Path(__file__).resolve().parents[2] / "tools" / "corpus" / "data" / "bootstrap_corpus.jsonl"
_DEFAULT_OUT = Path(__file__).resolve().parent / "last_report.json"

# Regressions smaller than one-and-a-half samples' worth of proportion are noise, not a
# real recall/FP change -- with the fixture-bootstrap corpus's ~12-sample held_out slice
# (doc 15, real donated corpus still outstanding), a single flip is worth ~8 points on its
# own. `_MIN_TOLERANCE` is a floor for the small-support case; both shrink automatically as
# tools/corpus/ grows, without retuning this file.
_MIN_TOLERANCE = 0.02
_TOLERANCE_SAMPLES = 1.5


def _tolerance_for(support: int) -> float:
    if support <= 0:
        return _MIN_TOLERANCE
    return max(_MIN_TOLERANCE, _TOLERANCE_SAMPLES / support)


def _counts_to_json(counts: Counts) -> dict[str, Any]:
    return {
        "support": counts.support,
        "true_positive": counts.true_positive,
        "false_negative": counts.false_negative,
        "false_positive": counts.false_positive,
        "true_negative": counts.true_negative,
        "recall": counts.recall,
        "precision": counts.precision,
        "fp_rate": counts.fp_rate,
    }


def report_to_json(report: EvalReport) -> dict[str, Any]:
    return {
        "overall": _counts_to_json(report.overall),
        "per_family": {k: _counts_to_json(v) for k, v in sorted(report.per_family.items())},
        "per_lang": {k: _counts_to_json(v) for k, v in sorted(report.per_lang.items())},
        "per_channel": {k: _counts_to_json(v) for k, v in sorted(report.per_channel.items())},
    }


def _fmt(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.1%}"


def print_table(report: EvalReport) -> None:
    print(f"{'':20} {'recall':>8} {'precision':>10} {'fp_rate':>8} {'support':>8}")
    o = report.overall
    print(f"{'OVERALL':20} {_fmt(o.recall):>8} {_fmt(o.precision):>10} {_fmt(o.fp_rate):>8} {o.support:>8}")
    for label, group in (
        ("per_family", report.per_family),
        ("per_lang", report.per_lang),
        ("per_channel", report.per_channel),
    ):
        print(f"-- {label} --")
        for key, counts in sorted(group.items()):
            print(f"{key:20} {_fmt(counts.recall):>8} {_fmt(counts.precision):>10} {_fmt(counts.fp_rate):>8} {counts.support:>8}")


def _check_regression(baseline: dict[str, Any], current: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    for section in ("overall", "per_family", "per_lang", "per_channel"):
        base_section = baseline.get(section, {})
        cur_section = current.get(section, {})
        base_groups = {section: base_section} if section == "overall" else base_section
        cur_groups = {section: cur_section} if section == "overall" else cur_section
        for key, base_counts in base_groups.items():
            cur_counts = cur_groups.get(key)
            if cur_counts is None:
                continue
            tolerance = _tolerance_for(cur_counts.get("support", 0))
            base_recall, cur_recall = base_counts.get("recall"), cur_counts.get("recall")
            if base_recall is not None and cur_recall is not None and cur_recall < base_recall - tolerance:
                problems.append(f"{section}/{key}: recall regressed {base_recall:.1%} -> {cur_recall:.1%}")
            base_fp, cur_fp = base_counts.get("fp_rate"), cur_counts.get("fp_rate")
            if base_fp is not None and cur_fp is not None and cur_fp > base_fp + tolerance:
                problems.append(f"{section}/{key}: fp_rate regressed {base_fp:.1%} -> {cur_fp:.1%}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true", help="run evaluation and print a report")
    parser.add_argument("--corpus", type=Path, default=_DEFAULT_CORPUS)
    parser.add_argument(
        "--split",
        choices=("train", "validation", "held_out", "future", "all"),
        default="held_out",
        help="which split to evaluate (default: held_out — never train on this data)",
    )
    parser.add_argument("--out", type=Path, default=_DEFAULT_OUT)
    parser.add_argument("--baseline", type=Path, default=None, help="previous report JSON to diff against")
    args = parser.parse_args()

    if not args.report:
        parser.print_help()
        return 1

    samples = load_corpus(args.corpus)
    splits = split_corpus(samples)
    chosen = {
        "train": splits.train,
        "validation": splits.validation,
        "held_out": splits.held_out,
        "future": splits.future,
        "all": splits.train + splits.validation + splits.held_out + splits.future,
    }[args.split]

    report = evaluate(chosen)
    print_table(report)

    payload = report_to_json(report)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"\nwrote {args.out}")

    if args.baseline is not None:
        baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
        problems = _check_regression(baseline, payload)
        if problems:
            print("\nREGRESSION:")
            for problem in problems:
                print(f"  - {problem}")
            return 1
        print("\nno regression vs baseline")

    return 0


if __name__ == "__main__":
    sys.exit(main())
