"""T2.4 — calibration mechanism (not a claim about the fitted numbers, which are only as
good as the fixture-bootstrap corpus). Verifies the fitting functions behave correctly on
constructed distributions, and that the checked-in generated constants satisfy doc 15's
accept criterion end-to-end."""
from __future__ import annotations

import glob
import json
import math

import engine.signals  # noqa: F401  — registers TXT.*/SND.*/STR.* signals
from engine.analyze import analyze
from engine.envelope import Band, Content, Message, Source
from engine.scoring.banding import profile_for
from tools.eval.calibrate import _Point, _score, fit_band_profile, fit_k_theta


def test_score_matches_sigmoid_formula():
    point = _Point(label="scam", raw=1.0, normaliser=2.0)
    expected = 100.0 * (1.0 / (1.0 + math.exp(-4.0 * (0.5 - 0.25))))
    assert _score(point, k=4.0, theta=0.25) == expected


def test_score_is_zero_when_normaliser_is_non_positive():
    point = _Point(label="scam", raw=1.0, normaliser=0.0)
    assert _score(point, k=6.0, theta=0.35) == 0.0


def test_fit_k_theta_separates_a_clean_synthetic_distribution():
    # scam raw/normaliser well above ham -- any reasonable K/THETA should find perfect
    # separation, so recall should reach 1.0 at the chosen point
    scam_points = [_Point(label="scam", raw=8.0, normaliser=10.0) for _ in range(20)]
    ham_points = [_Point(label="ham", raw=1.0, normaliser=10.0) for _ in range(20)]
    k, theta = fit_k_theta(scam_points + ham_points)
    scam_scores = [_score(p, k, theta) for p in scam_points]
    ham_scores = [_score(p, k, theta) for p in ham_points]
    assert min(scam_scores) > max(ham_scores)


def test_fit_band_profile_is_monotonic_even_with_weak_separation():
    # scam and ham overlap heavily -- the fitted arnaque threshold must still be >= prudence
    scam_points = [_Point(label="scam", raw=2.0, normaliser=10.0) for _ in range(10)]
    ham_points = [_Point(label="ham", raw=1.9, normaliser=10.0) for _ in range(10)]
    prudence, probable_arnaque, arnaque = fit_band_profile(scam_points + ham_points, k=6.0, theta=0.35)
    assert prudence <= probable_arnaque <= arnaque


def test_fit_band_profile_falls_back_when_no_ham_present():
    scam_points = [_Point(label="scam", raw=5.0, normaliser=10.0) for _ in range(4)]
    prudence, probable_arnaque, arnaque = fit_band_profile(scam_points, k=6.0, theta=0.35)
    assert prudence <= probable_arnaque <= arnaque


def test_checked_in_constants_satisfy_the_doc15_accept_criterion():
    """The mm_refund textbook demo reaches arnaque; the hard-negative ham set stays below
    prudence (doc 15 T2.4 accept criterion)."""
    demo = Message(
        message_id="demo",
        source=Source.WHATSAPP,
        received_at="2026-08-16T09:12:04Z",
        content=Content(
            text=(
                "Bonjour, je suis agent T-Money. Un transfert de 75 000 F a ete envoye sur "
                "votre compte par erreur. Merci de le renvoyer au 90 12 34 56."
            ),
            language_hint="fr",
        ),
    )
    assert analyze(demo).band == Band.ARNAQUE

    passive_prudence = profile_for(Source.WHATSAPP).prudence
    for path in glob.glob("engine/fixtures/negative/**/*.json", recursive=True):
        fixture = json.loads(open(path, encoding="utf-8").read())
        text = fixture["message"]["content"]["text"]
        msg = Message(
            message_id="fixture",
            source=Source.WHATSAPP,
            received_at="2026-08-16T09:12:04Z",
            content=Content(text=text, language_hint=fixture["message"]["content"].get("language_hint")),
        )
        verdict = analyze(msg)
        assert verdict.band == Band.SUR, path
        assert verdict.trace["score"] < passive_prudence, path
