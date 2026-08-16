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
from engine.signals.lexicons import (
    claims_to_be_celebrity,
    has_amount,
    mentions_institution,
    scan,
)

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


@signal("TXT.STRANDED", requires=_TEXT, weight=0.80, families=["stranded"])
def stranded(msg: Message) -> SignalResult | None:
    """"I'm stuck abroad / robbed / in hospital — send me money."

    COMPOUND, and deliberately so. Distress alone is not fraud: a friend really can be
    stuck at an airport, and firing on that would be a cruel false positive at the worst
    possible moment. This fires only when distress framing is paired with an actual ask —
    a money-request phrase or a currency amount.

    Pairs lethally with TXT.IMPERSONATE_CONTACT ("c'est Emmanuel, je suis bloqué au
    Ghana, envoie-moi 200 000 F") and with TXT.IMPERSONATE_CELEBRITY. Declare both as
    interaction bonuses in T1.4.
    """
    text = msg.content.text or ""
    distress = scan(text, "stranded")
    if not distress:
        return None

    asks = scan(text, "money_request")
    if not asks and not has_amount(text):
        return None

    # Distress + explicit ask + a named amount is the full script.
    confidence = 1.0 if (asks and has_amount(text)) else 0.8
    return SignalResult(code="TXT.STRANDED", confidence=confidence)


@signal("TXT.IMPERSONATE_CELEBRITY", requires=_TEXT, weight=0.90, families=["impersonate_celebrity"])
def impersonate_celebrity(msg: Message) -> SignalResult | None:
    """Sender claims to be a public figure — footballer, musician, philanthropist.

    Enormous locally, usually as a fake-gift or fake-charity hook ("j'ai choisi quelques
    fans pour un don"), and often the entry point to an advance-fee ask.

    Two independent routes to firing, because the scripts vary:
      1. self-identification immediately before a known name — "c'est Rihanna",
         "je suis le vrai Mike Tyson";
      2. a generic authenticity claim ("mon compte officiel vérifié") paired with the
         fan-gift framing, which catches impersonation of figures not yet on the list.

    Merely naming a celebrity never fires. "J'ai regardé le combat de Mike Tyson" is a
    hard negative, and the CELEBRITIES list is corpus-driven — extend it from real
    reports, never speculatively.
    """
    text = msg.content.text or ""
    named = claims_to_be_celebrity(text)
    claim = scan(text, "celebrity_claim")
    gift = scan(text, "celebrity_gift")

    if named:
        return SignalResult(code="TXT.IMPERSONATE_CELEBRITY", confidence=1.0 if gift else 0.9)
    if claim and gift:
        return SignalResult(code="TXT.IMPERSONATE_CELEBRITY", confidence=0.8)
    return None


@signal("TXT.JOB_LURE", requires=_TEXT, weight=0.70, families=["job_lure"])
def job_lure(msg: Message) -> SignalResult | None:
    """Fake job offer that requires paying before being hired.

    Narrow by design: a real job posting is not fraud. Only the payment-before-hire
    framing — registration fee, work kit, training deposit — qualifies.
    """
    return _simple(msg, "job_lure", "TXT.JOB_LURE")


@signal("TXT.INVEST_PROMISE", requires=_TEXT, weight=0.65, families=["invest_promise"])
def invest_promise(msg: Message) -> SignalResult | None:
    """Guaranteed or extreme investment return — crypto/trading pyramid framing.

    No legitimate investment guarantees returns. Bare mentions of "investissement" are
    excluded; only the guarantee/multiplier framing fires.
    """
    return _simple(msg, "invest_promise", "TXT.INVEST_PROMISE")


@signal("TXT.SECRECY", requires=_TEXT, weight=0.55, families=["secrecy"])
def secrecy(msg: Message) -> SignalResult | None:
    """Sender instructs the recipient to keep the conversation secret or delete it.

    A legitimate counterparty has no reason to ask you to hide the conversation from
    people who could warn you. This is the scammer isolating the victim.
    """
    return _simple(msg, "secrecy", "TXT.SECRECY")


@signal("TXT.CHANNEL_SHIFT", requires=_TEXT, weight=0.40, families=["channel_shift"])
def channel_shift(msg: Message) -> SignalResult | None:
    """Push to continue on another platform, away from this channel's report/block tools.

    Weak alone — plenty of legitimate conversations move between WhatsApp and Telegram —
    but it removes the safety net the current channel offers, so it counts.
    """
    return _simple(msg, "channel_shift", "TXT.CHANNEL_SHIFT")


@signal("TXT.SEXTORTION", requires=_TEXT, weight=0.90, families=["sextortion"])
def sextortion(msg: Message) -> SignalResult | None:
    """Threat to distribute intimate images/video unless paid.

    Extortion via manufactured or claimed compromising material. Fires on the threat
    itself, independent of whether any material actually exists.
    """
    return _simple(msg, "sextortion", "TXT.SEXTORTION")
