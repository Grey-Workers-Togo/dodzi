"""Fixture-driven behaviour tests for the TXT.* signals (ADR-0012).

These run the same JSON files the Kotlin port will run. Do not assert behaviour here
that is not expressible as a fixture — add a fixture instead.
"""
from __future__ import annotations

import pytest

from engine.envelope import Message, Source
from engine.fixtures.harness import load_fixtures, run_case
from engine.normalize import despace, normalise
from engine.reasons import REASONS
from engine.registry import REGISTRY
from engine.signals.lexicons import scan

CASES = load_fixtures()


def _ids(cases):
    return [c.id for c in cases]


@pytest.mark.parametrize("case", CASES, ids=_ids(CASES))
def test_fixture(case):
    result = run_case(case)
    assert result.passed, f"{case.id} ({case.path.name}): {result.failures}; fired={result.fired}"


def test_every_signal_has_reason_templates():
    """ADR-0009: a signal without a localised reason does not ship."""
    missing = [s.code for s in REGISTRY.all() if s.code not in REASONS]
    assert not missing, f"signals without reason templates: {missing}"


def test_every_signal_declares_requires():
    for sig in REGISTRY.all():
        assert sig.requires, f"{sig.code} declares no requires (ADR-0015)"


def test_reason_locales_complete():
    for code, tpl in REASONS.items():
        for loc in ("fr", "en"):
            assert tpl.text.get(loc), f"{code} missing {loc} text"
            assert tpl.action.get(loc), f"{code} missing {loc} action"


# --------------------------------------------------------------------------------------
# Normalisation / evasion (doc 03 §7, doc 14 §4)
# --------------------------------------------------------------------------------------

def test_normalise_is_idempotent():
    for s in ["URGEEENT!!!", "Trànsfért par ERREUR", "ѕervice client de Moov"]:
        once = normalise(s)
        assert normalise(once) == once


def test_diacritics_and_case_folded():
    assert normalise("Transfért par Erreur") == normalise("transfert par erreur")


def test_repeat_collapse():
    assert "urgent" in normalise("URGEEEENT")


def test_digits_in_amounts_are_not_leet_mapped():
    """'75000 F' must survive; only digits inside words are mapped."""
    assert "75000" in normalise("transfert de 75000 F")
    assert "urgent" in normalise("urg3nt")


def test_homoglyph_mapping():
    # Cyrillic 'е' and 'о' inside an otherwise Latin word.
    assert scan("Vous avez gagnе 500000 F au tirage au sort", "prize")


def test_spaced_out_evasion_is_caught():
    assert scan("v o u s  a v e z  g a g n e  500000 F", "prize")


def test_despace_helper():
    assert despace("v o u s  a v e z") == "vousavez"


# --------------------------------------------------------------------------------------
# Guards and confidence
# --------------------------------------------------------------------------------------

def test_real_otp_delivery_is_guarded():
    """The canonical hard negative: contains OTP vocabulary, is the opposite of a request."""
    assert scan("Votre code de verification Yas est 483920. Ne le partagez avec personne.",
                "otp_request") == []


def test_authority_confidence_rises_with_named_institution():
    generic = _analyse("Je suis agent, votre dossier presente une anomalie")
    named = _analyse("Je suis agent Moov Money, votre dossier presente une anomalie")
    assert named.trace["weighted_sum"] > generic.trace["weighted_sum"]


def test_multiple_hits_raise_confidence():
    one = _analyse("Un transfert par erreur a ete effectue")
    two = _analyse("Un transfert par erreur a ete effectue, merci de renvoyer le montant")
    assert two.trace["weighted_sum"] > one.trace["weighted_sum"]


def test_empty_text_fires_nothing():
    v = _analyse("")
    assert v.trace["fired"] == []


def test_reasons_capped_at_three():
    v = _analyse(
        "Felicitations vous avez gagne 500000 F au tirage au sort. "
        "Je suis agent Moov Money. Pour recevoir votre gain, payez les frais de dossier. "
        "Votre compte sera bloque si vous ne repondez pas immediatement."
    )
    assert len(v.reasons) <= 3


def test_reason_locale_follows_caller_not_message(_fr="fr", _en="en"):
    """doc 14 §2 — output language is the user's, not the message's."""
    from engine.analyze import analyze

    m = Message.model_validate(
        {
            "message_id": "t",
            "source": Source.WHATSAPP,
            "received_at": "2026-08-16T09:00:00Z",
            "content": {"text": "transfert par erreur, merci de renvoyer le montant",
                        "language_hint": "fr"},
        }
    )
    fr = analyze(m, locale=_fr)
    en = analyze(m, locale=_en)
    assert fr.reasons and en.reasons
    assert fr.reasons[0].text != en.reasons[0].text


def _analyse(text: str):
    from engine.analyze import analyze

    return analyze(
        Message.model_validate(
            {
                "message_id": "t",
                "source": Source.WHATSAPP,
                "received_at": "2026-08-16T09:00:00Z",
                "content": {"text": text, "language_hint": "fr"},
            }
        )
    )
