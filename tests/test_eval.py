"""T2.2 — evaluation harness. Confusion counts must be correct, family/lang/channel slices
must not silently blend into a flattering overall number, and the baseline diff must catch a
per-slice regression even when the overall number looks flat (doc 10 §2)."""
from __future__ import annotations

from engine.corpus.schema import CorpusSample
from engine.envelope import Source
from tools.eval.metrics import evaluate
from tools.eval.run import _check_regression, report_to_json

_SCAM_TEXT = (
    "Bonjour, je suis agent T-Money. Un transfert de 75 000 F a ete envoye sur votre "
    "compte par erreur. Merci de le renvoyer au 90 12 34 56."
)
_HAM_TEXT = "Salut, on se voit toujours pour le dejeuner demain ?"


def _sample(id_: str, text: str, label: str, family: str | None) -> CorpusSample:
    return CorpusSample(
        id=id_,
        text_redacted=text,
        lang="fr",
        label=label,
        scam_family=family,
        source="fixture_bootstrap",
        donated_at="2026-08-01T00:00:00Z",
    )


def test_evaluate_confusion_counts_and_channels():
    samples = [
        _sample("scam1", _SCAM_TEXT, "scam", "mm_refund"),
        _sample("ham1", _HAM_TEXT, "ham", None),
    ]
    report = evaluate(samples, channels=(Source.WHATSAPP,))

    assert report.overall.support == 2
    assert report.overall.true_positive + report.overall.false_negative == 1  # 1 scam sample
    assert report.overall.true_negative + report.overall.false_positive == 1  # 1 ham sample

    assert "mm_refund" in report.per_family
    assert report.per_family["mm_refund"].support == 1
    assert "ham" in report.per_family
    assert report.per_family["ham"].support == 1

    assert report.per_channel["whatsapp"].support == 2


def test_evaluate_runs_every_requested_channel_independently():
    samples = [_sample("scam1", _SCAM_TEXT, "scam", "mm_refund")]
    report = evaluate(samples, channels=(Source.WHATSAPP, Source.WHATSAPP_FORWARD))
    assert set(report.per_channel) == {"whatsapp", "whatsapp_forward"}
    assert report.overall.support == 2  # same sample scored once per channel


def test_report_to_json_has_expected_shape():
    samples = [_sample("scam1", _SCAM_TEXT, "scam", "mm_refund")]
    report = evaluate(samples, channels=(Source.WHATSAPP,))
    payload = report_to_json(report)
    assert set(payload) == {"overall", "per_family", "per_lang", "per_channel"}
    assert payload["overall"]["support"] == 1


def test_regression_detected_in_a_single_family_even_when_overall_flat():
    baseline = {
        "overall": {"recall": 0.90, "fp_rate": 0.01},
        "per_family": {
            "mm_refund": {"recall": 0.90, "fp_rate": None},
            "prize": {"recall": 0.90, "fp_rate": None},
        },
        "per_lang": {},
        "per_channel": {},
    }
    current = {
        "overall": {"recall": 0.90, "fp_rate": 0.01},  # unchanged overall
        "per_family": {
            "mm_refund": {"recall": 0.50, "fp_rate": None},  # regressed
            "prize": {"recall": 0.90, "fp_rate": None},
        },
        "per_lang": {},
        "per_channel": {},
    }
    problems = _check_regression(baseline, current)
    assert any("mm_refund" in p for p in problems)


def test_no_regression_when_metrics_hold_or_improve():
    baseline = {"overall": {"recall": 0.80, "fp_rate": 0.02}, "per_family": {}, "per_lang": {}, "per_channel": {}}
    current = {"overall": {"recall": 0.85, "fp_rate": 0.01}, "per_family": {}, "per_lang": {}, "per_channel": {}}
    assert _check_regression(baseline, current) == []
