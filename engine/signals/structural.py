"""STR.* structural signals — message-shape evidence, independent of scam vocabulary
(doc 03 §2.4).

Deliberately weak alone: a real Flooz balance SMS carries an amount and a phone number
and must not become suspicious on that basis alone. These earn their weight through
interaction bonuses (T1.4), not by firing loud in isolation.
"""
from __future__ import annotations

import re

from engine.envelope import Message, SignalResult
from engine.normalize import normalise
from engine.redact import contains_phone
from engine.registry import signal
from engine.signals.lexicons import has_amount, scan

_TEXT = ["content.text"]

# Distinctive markers only — common short words ("de", "the") would false-positive on
# ordinary code-switched chatter. Picked to be unambiguous to one language.
_FR_MARKERS = ("bonjour", "merci beaucoup", "s'il vous plait", "s'il te plait", "numero de compte")
_EN_MARKERS = ("hello", "please", "thank you", "account number", "kindly")


def _marker_re(phrase: str) -> re.Pattern[str]:
    return re.compile(rf"(?<!\w){re.escape(normalise(phrase))}(?!\w)")


_FR_RE = [_marker_re(p) for p in _FR_MARKERS]
_EN_RE = [_marker_re(p) for p in _EN_MARKERS]


@signal("STR.AMOUNT", requires=_TEXT, weight=0.30, families=["structural"])
def amount(msg: Message) -> SignalResult | None:
    """Explicit currency amount present. Reuses the single amount matcher in
    signals/lexicons.py — never duplicate it (T1.1)."""
    if not has_amount(msg.content.text or ""):
        return None
    return SignalResult(code="STR.AMOUNT", confidence=1.0)


@signal("STR.PHONE_IN_TEXT", requires=_TEXT, weight=0.15, families=["structural"])
def phone_in_text(msg: Message) -> SignalResult | None:
    """A phone-shaped number appears in the body. Weak alone: sharing your own number,
    or a real operator's callback line, is unremarkable."""
    if not contains_phone(msg.content.text or ""):
        return None
    return SignalResult(code="STR.PHONE_IN_TEXT", confidence=1.0)


@signal("STR.WALLET_ID", requires=_TEXT, weight=0.55, families=["structural"])
def wallet_id(msg: Message) -> SignalResult | None:
    """A phone-shaped number paired with a money-request ask — the wallet the sender
    wants money sent to, not just an incidental contact number."""
    text = msg.content.text or ""
    if not contains_phone(text):
        return None
    if not (scan(text, "money_request") or scan(text, "mm_refund")):
        return None
    return SignalResult(code="STR.WALLET_ID", confidence=1.0)


@signal("STR.LANG_MIX", requires=_TEXT, weight=0.20, families=["structural"])
def lang_mix(msg: Message) -> SignalResult | None:
    """French and English both present in one message — the register bulk scam
    templates get pasted in (doc 14 §4), rare in ordinary single-language chatter."""
    text = normalise(msg.content.text or "")
    fr_hits = sum(1 for rx in _FR_RE if rx.search(text))
    en_hits = sum(1 for rx in _EN_RE if rx.search(text))
    if fr_hits == 0 or en_hits == 0:
        return None
    return SignalResult(code="STR.LANG_MIX", confidence=0.7 if fr_hits + en_hits <= 2 else 1.0)
