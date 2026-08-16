"""Threshold and curve calibration (T2.4, doc 03 §3, doc 10 §2).

Fits `K`, `THETA` (the fusion sigmoid, engine/scoring/fusion.py) and band thresholds
against the corpus, then writes them to `engine/scoring/calibrated_constants.py` as
generated data — never hand-edited (doc 15 T2.4: "emit the fitted constants as data, not
hand-edited literals").

**Why there is only one fitted profile, not one per channel:** `CorpusSample` (like the
real `corpus_samples` table, doc 04 §2) carries no sender/thread fields, so `SND.*` and
trust-credit signals are unavailable regardless of which `Source` a corpus message is
tagged with (`registry.available_for` checks field *presence*, not the channel — see
`engine/registry.py`). A donated-text corpus structurally cannot distinguish passive
capture from forward-to-check, so this script fits one profile — representing the
forward channel, since that is the one with genuinely no sender/thread inputs in
production too — and derives the passive-capture (`whatsapp`) profile from it by adding
back the fixed +10-point margin the doc 03 §3 baseline already used between the two. That
margin is policy (ADR-0015 rule 3: passive has strictly more evidence, so it can afford to
be pickier), not something a text-only corpus could ever fit.

Only train+validation are used for fitting; held_out stays unseen so
`tools/eval/run.py --split held_out` reports an honest, unbiased number afterwards.

**Caveat, load-bearing:** the corpus available right now is the fixture bootstrap (96
samples engineered to test individual signals in isolation), not the real 300-2000 sample
donated corpus (doc 15, founder-owned, still outstanding). These constants will need
regenerating once real donations land — that is exactly what re-running this script does;
it is a one-command operation, not a rewrite.

Usage:
    python tools/eval/calibrate.py
"""
from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import engine.signals  # noqa: F401  — registers TXT.*/SND.*/STR.* signals
from engine.analyze import analyze
from engine.corpus.schema import CorpusSample
from engine.envelope import Content, Message, Source
from tools.corpus.split import split_corpus
from tools.corpus.store import load_corpus

_REPO_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_CORPUS = _REPO_ROOT / "tools" / "corpus" / "data" / "bootstrap_corpus.jsonl"
_OUTPUT = _REPO_ROOT / "engine" / "scoring" / "calibrated_constants.py"

_TARGET_FP = 0.02  # doc 01 §7
# Fixed policy margin between the forward profile (fitted) and passive capture (derived) —
# matches the doc 03 §3 baseline's constant +10 gap (35/25, 60/50, 85/75). See module
# docstring for why this is policy, not something fit from a sender-less corpus.
_PASSIVE_MARGIN = 10.0

_K_GRID = [round(2.0 + 0.5 * i, 2) for i in range(17)]  # 2.0 .. 10.0 — sharper is not
# always better: an overly steep sigmoid makes the verdict brittle to small raw-score
# perturbations (the exact evasion headroom tools/eval/mutate.py exists to measure).
_THETA_GRID = [round(0.10 + 0.02 * i, 2) for i in range(26)]  # 0.10 .. 0.60


@dataclass
class _Point:
    label: str
    raw: float
    normaliser: float


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def _score(point: _Point, k: float, theta: float) -> float:
    if point.normaliser <= 0:
        return 0.0
    normalised = point.raw / point.normaliser
    return 100.0 * _sigmoid(k * (normalised - theta))


def _collect_points(samples: list[CorpusSample]) -> list[_Point]:
    points: list[_Point] = []
    for sample in samples:
        msg = Message(
            message_id=sample.id,
            source=Source.WHATSAPP_FORWARD,  # sender/thread-less corpus matches this channel's inputs
            received_at=sample.donated_at,
            content=Content(text=sample.text_redacted, language_hint=sample.lang),
        )
        verdict = analyze(msg)
        points.append(_Point(label=sample.label, raw=verdict.trace["raw"], normaliser=verdict.trace["normaliser"]))
    return points


def _threshold_for_fp(sorted_ham_scores: list[float], target_fp: float) -> float:
    """Lowest score threshold keeping the fraction of ham scoring at-or-above it under
    `target_fp`. With a corpus this small, `target_fp` often rounds down to "zero ham
    samples allowed above the line" — a real limitation of a 96-sample corpus, not a bug."""
    n = len(sorted_ham_scores)
    max_fp_count = int(target_fp * n)
    if max_fp_count <= 0:
        return sorted_ham_scores[-1] + 1e-6
    return sorted_ham_scores[n - max_fp_count]


def _recall_and_margin_at_target_fp(scores_scam: list[float], scores_ham: list[float]) -> tuple[float, float]:
    """Returns (recall, margin). Margin is mean(caught scam scores) - threshold: how far
    above the FP-bound line the engine's own confidence sits, not just whether it crossed
    it. A tiny corpus produces many (K, THETA) pairs that tie on recall alone; margin is the
    tie-breaker that keeps calibration from picking a degenerate, barely-separated curve."""
    if not scores_scam:
        return 0.0, 0.0
    if not scores_ham:
        threshold = sorted(scores_scam)[len(scores_scam) // 2]  # no ham to bound FP; fall back to median
    else:
        threshold = _threshold_for_fp(sorted(scores_ham), _TARGET_FP)
    caught = [s for s in scores_scam if s >= threshold]
    recall = len(caught) / len(scores_scam)
    margin = (sum(caught) / len(caught) - threshold) if caught else 0.0
    return recall, margin


def fit_k_theta(points: list[_Point]) -> tuple[float, float]:
    best_k, best_theta = 6.0, 0.35
    best_key = (-1.0, -1.0)
    for k in _K_GRID:
        for theta in _THETA_GRID:
            scam = [_score(p, k, theta) for p in points if p.label == "scam"]
            ham = [_score(p, k, theta) for p in points if p.label == "ham"]
            if not scam:
                continue
            recall, margin = _recall_and_margin_at_target_fp(scam, ham)
            # recall rounded so near-ties compete on margin (separation), not on which grid
            # point happened first
            key = (round(recall, 3), margin)
            if key > best_key:
                best_key = key
                best_k, best_theta = k, theta
    return best_k, best_theta


def fit_band_profile(points: list[_Point], k: float, theta: float) -> tuple[float, float, float]:
    scam = sorted(_score(p, k, theta) for p in points if p.label == "scam")
    ham = sorted(_score(p, k, theta) for p in points if p.label == "ham")

    prudence = _threshold_for_fp(ham, _TARGET_FP) if ham else (scam[len(scam) // 2] if scam else 35.0)
    prudence = min(prudence, 99.0)

    if scam:
        top = max(scam)
        arnaque = min(max(prudence + 1.0, prudence + (top - prudence) * 0.6), 99.5)
    else:
        arnaque = min(prudence + 40.0, 99.5)
    probable_arnaque = (prudence + arnaque) / 2

    return round(prudence, 1), round(probable_arnaque, 1), round(arnaque, 1)


def render(
    k: float, theta: float, profiles: dict[str, tuple[float, float, float]], corpus_path: Path, n: int
) -> str:
    try:
        display_path = corpus_path.resolve().relative_to(_REPO_ROOT).as_posix()
    except ValueError:
        display_path = corpus_path.as_posix()
    header = (
        '"""AUTO-GENERATED by tools/eval/calibrate.py -- do not hand-edit.\n\n'
        f"Fitted against {display_path} ({n} samples, train+validation split).\n"
        "This is the fixture bootstrap corpus, not the real donated corpus (doc 15 build\n"
        "plan: 300 -> 2000 labelled samples is still founder-owned, outstanding work).\n"
        "Recalibrate once real samples land by re-running tools/eval/calibrate.py.\n\n"
        f"Generated: {datetime.now(UTC).isoformat()}\n"
        '"""\n'
        "from __future__ import annotations\n\n"
        f"K = {k}\n"
        f"THETA = {theta}\n\n"
        "BAND_PROFILES: dict[str, tuple[float, float, float]] = {\n"
    )
    body = "".join(
        f'    "{source}": ({prudence}, {probable_arnaque}, {arnaque}),\n'
        for source, (prudence, probable_arnaque, arnaque) in profiles.items()
    )
    return header + body + "}\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", type=Path, default=_DEFAULT_CORPUS)
    parser.add_argument("--out", type=Path, default=_OUTPUT)
    args = parser.parse_args()

    samples = load_corpus(args.corpus)
    splits = split_corpus(samples)
    fit_samples = splits.train + splits.validation
    if not fit_samples:
        fit_samples = samples  # corpus too small for the family/month split to leave any

    points = _collect_points(fit_samples)
    k, theta = fit_k_theta(points)

    forward_profile = fit_band_profile(points, k, theta)
    passive_profile = tuple(min(v + _PASSIVE_MARGIN, 99.5) for v in forward_profile)
    profiles = {
        Source.WHATSAPP_FORWARD.value: forward_profile,
        Source.WHATSAPP.value: passive_profile,
    }

    args.out.write_text(render(k, theta, profiles, args.corpus, len(fit_samples)), encoding="utf-8")
    print(f"K={k} THETA={theta}")
    for source, profile in profiles.items():
        print(f"{source}: {profile}")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
