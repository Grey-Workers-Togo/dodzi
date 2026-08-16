"""TXT.* signals — social-engineering detection with no URL required.

This module is the product (ADR-0004). Every scam family here fires on text alone, which
is what URL-reputation tools structurally cannot do.

Weights follow doc 03 §2.1. Confidence is evidence *within* the signal: one matching
phrase is weaker than several. Reason templates live in engine/reasons/text_reasons.py —
never here (CLAUDE.md).
"""
from __future__ import annotations

from engine.envelope import Message, SignalResult
from engine.registry import signal
from engine.signals.lexicons import mentions_institution, scan

_TEXT = ["content.text"]


def _confidence(n_hits: int) -> float:
    """One phrase is suggestive; two or more independent phrases is the pattern."""
    if n_hits <= 0:
        return 0.0
    if n_hits == 1:
        return 0.8
    return 1.0


def _simple(msg: Message, family: str, code: str) -> SignalResult | None:
    hits = scan(msg.content.text or "", family)
    if not hits:
        return None
    return SignalResult(code=code, confidence=_confidence(len(hits)))


@signal("TXT.MM_REFUND", requires=_TEXT, weight=0.95, families=["mm_refund"])
def mm_refund(msg: Message) -> SignalResult | None:
    """Mobile-money "wrong transfer, send it back". The dominant local scam family.

    A genuine mis-sent mobile-money transfer is reversed by the operator; the recipient
    is never asked to send it back manually. That asymmetry is the whole tell.
    """
    return _simple(msg, "mm_refund", "TXT.MM_REFUND")


@signal("TXT.OTP_REQUEST", requires=_TEXT, weight=0.95, families=["otp_theft"])
def otp_request(msg: Message) -> SignalResult | None:
    """Asks the user to hand over a one-time code — account takeover in progress.

    Guarded against the real OTP delivery SMS, which contains the same vocabulary but
    tells the user *not* to share it (see NEGATIVE_GUARDS in lexicons.py).
    """
    return _simple(msg, "otp_request", "TXT.OTP_REQUEST")


@signal("TXT.AUTHORITY", requires=_TEXT, weight=0.75, families=["authority"])
def authority(msg: Message) -> SignalResult | None:
    """Sender claims to be an operator, bank, customs or police.

    Only self-identification forms count. Naming a brand is not enough — plenty of
    legitimate messages mention Moov or Ecobank — but claiming to *be* them, especially
    a named institution, is strong.
    """
    text = msg.content.text or ""
    hits = scan(text, "authority")
    if not hits:
        return None
    confidence = 1.0 if mentions_institution(text) else 0.6
    if len(hits) >= 2:
        confidence = 1.0
    return SignalResult(code="TXT.AUTHORITY", confidence=confidence)


@signal("TXT.URGENCY", requires=_TEXT, weight=0.45, families=["urgency"])
def urgency(msg: Message) -> SignalResult | None:
    """Manufactured time pressure — the mechanism every scam depends on (doc 13).

    Deliberately narrow: consequence-threats and hard deadlines only. Bare "urgent" is
    excluded, because "réunion urgente demain" is not fraud.
    """
    return _simple(msg, "urgency", "TXT.URGENCY")


@signal("TXT.PRIZE", requires=_TEXT, weight=0.70, families=["prize"])
def prize(msg: Message) -> SignalResult | None:
    """Unsolicited win, draw or selection. Almost always paired with ADVANCE_FEE."""
    return _simple(msg, "prize", "TXT.PRIZE")


@signal("TXT.ADVANCE_FEE", requires=_TEXT, weight=0.70, families=["advance_fee"])
def advance_fee(msg: Message) -> SignalResult | None:
    """Small payment demanded to unlock a larger benefit.

    Narrow by design: real institutions charge "frais de tenue de compte" and that must
    not fire.
    """
    return _simple(msg, "advance_fee", "TXT.ADVANCE_FEE")


@signal("TXT.IMPERSONATE_CONTACT", requires=_TEXT, weight=0.90, families=["impersonate_contact"])
def impersonate_contact(msg: Message) -> SignalResult | None:
    """"It's me, I changed my number" — the compromised/impersonated contact scam.

    Strategically important: Meta stated WhatsApp Scam Alert does not cover scams from
    contacts (doc 09 §0), and this family is a top earner locally.

    Known false-positive source: the message is textually identical when a friend really
    did change number. The `SND.*` trust credits are what separate them, so this signal
    must never be allowed to reach a top band on its own once sender inputs exist.
    """
    return _simple(msg, "impersonate_contact", "TXT.IMPERSONATE_CONTACT")
