"""SND.* sender/identity signals (doc 03 §2.2, ADR-0015).

Every signal here declares a `sender.*` requirement, so it is *unavailable* — not
non-firing — on channels that cannot supply sender data (the WhatsApp forward-to-check
channel has no sender at all, by design: doc 12). ADR-0015 renormalises the score over
only the available signals, so a forwarded message must never come out looking safer
than the identical text captured on-device just because these signals were skipped.

`SND.SHARED_INDICATOR` needs the indicator store and waits for M4.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from engine.envelope import Message, SignalResult
from engine.registry import signal
from engine.signals.lexicons import mentions_institution, scan

_FIRST_CONTACT_WINDOW = timedelta(hours=24)


def _parse(ts: str) -> datetime | None:
    try:
        return datetime.fromisoformat(ts)
    except ValueError:
        return None


@signal("SND.UNKNOWN", requires=["sender.is_known_contact"], weight=0.20, families=["sender"])
def unknown(msg: Message) -> SignalResult | None:
    """Sender is confirmed not to be in the recipient's contacts. Weak alone — most
    legitimate first messages (a new colleague, a real business) are also from strangers."""
    if msg.sender.is_known_contact is not False:
        return None
    return SignalResult(code="SND.UNKNOWN", confidence=1.0)


@signal("SND.FIRST_CONTACT", requires=["sender.first_seen_at"], weight=0.35, families=["sender"])
def first_contact(msg: Message) -> SignalResult | None:
    """First message from this sender arrived under 24h ago — the window a scammer
    operates in before the number gets reported and burned."""
    first_seen = _parse(msg.sender.first_seen_at or "")
    received = _parse(msg.received_at)
    if first_seen is None or received is None:
        return None
    if received - first_seen > _FIRST_CONTACT_WINDOW:
        return None
    return SignalResult(code="SND.FIRST_CONTACT", confidence=1.0)


@signal(
    "SND.FOREIGN_CC",
    requires=["sender.raw", "content.text"],
    weight=0.55,
    families=["sender"],
)
def foreign_cc(msg: Message) -> SignalResult | None:
    """The sending number's country code does not match the local identity the message
    claims — a "T-Money agent" texting from a +234 number, for example."""
    raw = (msg.sender.raw or "").strip()
    if raw.startswith(("+228", "00228")):
        return None
    if not raw.startswith("+") and not raw.startswith("00"):
        return None
    text = msg.content.text or ""
    if not (scan(text, "authority") and mentions_institution(text)):
        return None
    return SignalResult(code="SND.FOREIGN_CC", confidence=1.0)


@signal(
    "SND.NAME_MISMATCH",
    requires=["sender.display_name", "sender.is_known_contact"],
    weight=0.60,
    families=["sender"],
)
def name_mismatch(msg: Message) -> SignalResult | None:
    """Display name impersonates a brand — "T-Money SAV", "Ecobank Support" — from a
    sender who is not a known contact. A real institution does not reach you this way."""
    if msg.sender.is_known_contact:
        return None
    display_name = msg.sender.display_name or ""
    if not mentions_institution(display_name):
        return None
    return SignalResult(code="SND.NAME_MISMATCH", confidence=1.0)
