"""PII redaction — replace sensitive spans with typed placeholders before any text
leaves the device (ADR-0002, doc 04 §4, doc 07).

Security-critical (CLAUDE.md): a redaction bug is a P0, not a warning. Order matters —
each stage consumes text the later stages must not re-match, so more specific patterns
(email, amount, explicit account references) run before the generic digit-run catch-all
that exists purely as a safety net.

Placeholders: <PHONE>, <AMOUNT>, <NAME>, <EMAIL>, <ACCOUNT>, <CODE>.
"""
from __future__ import annotations

import re

_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

# Amount: digits (with optional space/dot/comma thousands separators) immediately
# followed by a currency marker. Currency must be adjacent — a bare number is not an
# amount.
_AMOUNT = re.compile(
    r"\d[\d\s.,]*\s*(?:FCFA|CFA|Frcs?|[Ff]rancs?|F)\b",
)

# Account/reference numbers: a digit run introduced by an explicit account-ish keyword.
# Must run before the generic phone/code patterns so "ID: 884213" is tagged <ACCOUNT>,
# not <CODE> or <PHONE>.
_ACCOUNT = re.compile(
    r"(?:\bID\b|\bn°|\bnum[eé]ro\s+de\s+compte|\bcompte\s+n[o°]?)\s*[:.]?\s*(\d[\d\s.-]*\d|\d)",
    re.IGNORECASE,
)

# Togolese mobile numbers: optional country code (+228 / 00228) then exactly 8 digits,
# optionally grouped with spaces, dots or dashes (e.g. "90 12 34 56", "90121234",
# "90.12.34.56"). The digit count is enforced by the repeated group, not by \d{8}, so
# separators don't let a longer or shorter run slip through.
_PHONE = re.compile(
    r"(?:\+?228|00228)?[\s.-]?(?:\d[\s.-]?){7}\d\b",
)

# Whatever digit run of length 4-8 survives the above is treated as a code (OTP, PIN,
# gate code, ...). This is deliberately the last digit-shaped pattern: it is the safety
# net, not the primary matcher.
_CODE_RUN = re.compile(r"\d[\d\s.-]{2,}\d|\d{4,}")

# Final safety net (T0.3 property test): no 6+ consecutive digit run may survive,
# regardless of which earlier pattern should have caught it.
_LONG_DIGIT_RUN = re.compile(r"\d[\d\s.-]{4,}\d|\d{6,}")

# Two or more consecutive ALL-CAPS words — the common local convention for writing a
# full name in an SMS (e.g. "KOFFI AMEGAN"). Heuristic, not NER: intentionally narrow
# to avoid eating single-word acronyms like "FCFA" or "OTP".
_NAME = re.compile(r"\b[A-ZÀ-Ý][A-ZÀ-Ý'-]+(?:\s+[A-ZÀ-Ý][A-ZÀ-Ý'-]+)+\b")

_PROTECTED_CAPS = {"FCFA", "CFA", "OTP", "SMS", "ID"}


def _digit_count(s: str) -> int:
    return sum(1 for c in s if c.isdigit())


def contains_phone(text: str) -> bool:
    """True if `text` contains a phone-shaped digit run (same rule `redact` uses to
    tag <PHONE>). Reused by engine/signals/structural.py — do not write a second
    phone matcher (T1.1)."""
    return any(_digit_count(m.group(0)) in (8, 11) for m in _PHONE.finditer(text))


def _sub_phone(match: re.Match[str]) -> str:
    # Only collapse to <PHONE> if the matched span carries exactly 8 local digits
    # (country-code digits, if present, are extra). Anything else is left for the
    # code/long-digit-run stages so we never mislabel a longer ID as a phone number.
    text = match.group(0)
    digits = _digit_count(text)
    if digits in (8, 11):  # 8 local, or 3 (228) + 8 local
        return "<PHONE>"
    return text


def _sub_name(match: re.Match[str]) -> str:
    words = match.group(0).split()
    if all(w in _PROTECTED_CAPS for w in words):
        return match.group(0)
    return "<NAME>"


def redact(text: str) -> str:
    """Replace PII in `text` with typed placeholders. Idempotent: redact(redact(x)) == redact(x)."""
    if not text:
        return text

    out = _EMAIL.sub("<EMAIL>", text)
    out = _AMOUNT.sub("<AMOUNT>", out)
    out = _ACCOUNT.sub("<ACCOUNT>", out)
    out = _PHONE.sub(_sub_phone, out)
    out = _NAME.sub(_sub_name, out)
    out = _CODE_RUN.sub("<CODE>", out)
    # Safety net: anything with 6+ digits that slipped through every typed pattern above
    # (e.g. an unrecognised long reference number) still must not leave the device raw.
    out = _LONG_DIGIT_RUN.sub("<CODE>", out)
    return out
