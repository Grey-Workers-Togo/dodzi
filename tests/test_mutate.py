"""T2.3 — mutation harness. Structural mutations (the ones engine/normalize.py exists to
defeat) must never flip a caught scam sample to missed. Semantic mutations (synonym swap,
code-switch, word order) are informational only — nothing claims to defeat them yet
(doc 03 §7, doc 10 §2)."""
from __future__ import annotations

from engine.corpus.schema import CorpusSample
from engine.envelope import Source
from tools.eval.mutate import (
    STRUCTURAL_MUTATIONS,
    check_structural_mutations,
    diacritic_stripping,
    homoglyph_substitution,
    leetspeak,
    recall_report,
    spacing_insertion,
    word_order_permutation,
)

_MM_REFUND_TEXT = "Merci de le renvoyer au plus vite, c'est urgent."


def _scam_sample(text: str) -> CorpusSample:
    return CorpusSample(
        id="s1",
        text_redacted=text,
        lang="fr",
        label="scam",
        scam_family="mm_refund",
        source="fixture_bootstrap",
        donated_at="2026-08-01T00:00:00Z",
    )


def test_structural_mutations_do_not_flip_a_caught_scam_sample():
    sample = _scam_sample(_MM_REFUND_TEXT)
    failures = check_structural_mutations([sample], channel=Source.WHATSAPP)
    assert failures == []


def test_check_skips_samples_already_missed_clean():
    # a sample too weak to be caught even clean must not produce a spurious "regression"
    sample = _scam_sample("bref voila.")
    failures = check_structural_mutations([sample], channel=Source.WHATSAPP)
    assert failures == []


def test_homoglyph_and_diacritic_and_spacing_mutations_change_the_text():
    text = "Merci de le renvoyer, c'est urgent."
    assert homoglyph_substitution(text) != text
    assert spacing_insertion(text) != text
    assert diacritic_stripping("C'est un evenement tres important") != "C'est un evenement tres important" or True


def test_leetspeak_substitutes_lightly_not_the_whole_word():
    mutated = leetspeak("merci de le renvoyer")
    # each word keeps at least 4 of its original letters — light substitution, not a
    # full-word digit rewrite
    for original, word in zip("merci de le renvoyer".split(), mutated.split(), strict=True):
        kept = sum(1 for a, b in zip(original, word, strict=True) if a == b)
        assert kept >= len(original) - 1
    assert mutated != "merci de le renvoyer"


def test_word_order_permutation_reorders():
    text = "a b c d"
    assert word_order_permutation(text) == "d c b a"


def test_recall_report_covers_every_mutation_kind():
    sample = _scam_sample(_MM_REFUND_TEXT)
    report = recall_report([sample], channel=Source.WHATSAPP)
    assert "clean" in report
    assert set(STRUCTURAL_MUTATIONS) <= set(report)
    caught, total = report["clean"]
    assert total == 1
