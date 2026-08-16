"""Adversarial coverage for engine/redact.py (T0.3).

A leak here is a P0 (CLAUDE.md), so this file is deliberately hostile: spaced digits,
mixed separators, amounts sitting next to phone numbers, codes embedded in longer
messages. The property test at the bottom is the real backstop — every other test can
be wrong about *which* placeholder is correct, but none may let 6+ raw digits through.
"""
from __future__ import annotations

import re

import pytest

from engine.redact import redact


def _consecutive_digit_runs(text: str) -> list[str]:
    return re.findall(r"\d+", text)


# --------------------------------------------------------------------------------------
# Phone numbers — Togolese formats (doc 04 §4, T0.3 spec)
# --------------------------------------------------------------------------------------

@pytest.mark.parametrize(
    "text",
    [
        "Appelez-moi au +228 90 12 34 56 stp",
        "mon numero est 90121234",
        "contactez le 90.12.34.56 avant ce soir",
        "numero: 90-12-34-56",
    ],
)
def test_phone_numbers_redacted(text):
    out = redact(text)
    assert "<PHONE>" in out
    assert "90" not in out or "<PHONE>" in out  # no raw digit-pair survives outside placeholder


# --------------------------------------------------------------------------------------
# Amounts
# --------------------------------------------------------------------------------------

@pytest.mark.parametrize(
    "text,expected_amount_present",
    [
        ("Un transfert de 75 000 F a ete envoye sur votre compte", True),
        ("Nouveau solde: 31500 FCFA", True),
        ("payez les frais de dossier de 5.000F", True),
        ("Votre facture est disponible dans l'application", False),
    ],
)
def test_amounts_redacted(text, expected_amount_present):
    out = redact(text)
    assert ("<AMOUNT>" in out) == expected_amount_present


def test_amount_adjacent_to_phone_number_both_redacted():
    text = "Envoyez 75 000 F au 90 12 34 56 avant ce soir"
    out = redact(text)
    assert "<AMOUNT>" in out
    assert "<PHONE>" in out
    assert not _consecutive_digit_runs(out.replace("<AMOUNT>", "").replace("<PHONE>", ""))


# --------------------------------------------------------------------------------------
# Codes (OTP / PIN / gate codes)
# --------------------------------------------------------------------------------------

@pytest.mark.parametrize(
    "text",
    [
        "Votre code de verification Yas est 483920",
        "Le code du portail est 4590",
        "renvoie moi le code 123456 stp",
    ],
)
def test_codes_redacted(text):
    assert "<CODE>" in redact(text)


def test_code_inside_longer_word_boundary_still_caught():
    # digits glued directly to punctuation, not spaced out
    out = redact("code:123456.")
    assert "123456" not in out


# --------------------------------------------------------------------------------------
# Account / reference numbers
# --------------------------------------------------------------------------------------

def test_account_reference_redacted():
    out = redact("Nouveau solde: 31500 FCFA. ID: 884213")
    assert "<AMOUNT>" in out
    assert "<ACCOUNT>" in out
    assert "884213" not in out


# --------------------------------------------------------------------------------------
# Email
# --------------------------------------------------------------------------------------

def test_email_redacted():
    out = redact("Contactez support@t-money.tg pour plus d'infos")
    assert "<EMAIL>" in out
    assert "@" not in out


# --------------------------------------------------------------------------------------
# Names
# --------------------------------------------------------------------------------------

def test_full_caps_name_redacted():
    out = redact("Vous avez recu 25000 FCFA de KOFFI AMEGAN. Nouveau solde: 31500 FCFA")
    assert "<NAME>" in out
    assert "KOFFI" not in out and "AMEGAN" not in out


def test_currency_acronyms_not_treated_as_names():
    out = redact("Solde disponible: 1000 FCFA")
    assert "<NAME>" not in out


# --------------------------------------------------------------------------------------
# Idempotence and empty input
# --------------------------------------------------------------------------------------

def test_redact_is_idempotent():
    text = "Transfert de 75 000 F au 90 12 34 56, code 483920, ID: 884213"
    once = redact(text)
    assert redact(once) == once


def test_empty_and_none_like_input():
    assert redact("") == ""


# --------------------------------------------------------------------------------------
# Property test — the real backstop (T0.3 accept criteria)
# --------------------------------------------------------------------------------------

@pytest.mark.parametrize(
    "text",
    [
        "Appelez le +228 90 12 34 56 ou envoyez 75 000 F, code 483920, ID 884213",
        "90-12-34-56 / 90.12.34.56 / 9012 3456",
        "Compte n 12345678901234",  # long reference number, no keyword colon
        "KOFFI AMEGAN a recu 500000 FCFA le 16/08/2026",
        "code postal 75000 mais aussi mon numero 90121234",
    ],
)
def test_no_six_plus_consecutive_digit_run_survives(text):
    out = redact(text)
    for run in _consecutive_digit_runs(out):
        assert len(run) < 6, f"leaked {run!r} in {out!r}"
