"""T1.4 — interaction bonuses must require every participating signal to be *available*,
not just fired, so a bonus naming a SND.* code never applies on the sender-less forward
channel (ADR-0015 rule 2).
"""
from __future__ import annotations

import engine.signals  # noqa: F401  — registers TXT.*/SND.* signals
from engine.analyze import analyze
from engine.envelope import Message, Sender, Source

_OTP_TEXT = "Bonjour, envoyez moi le code que tu as recu par SMS."


def _android_message() -> Message:
    return Message(
        message_id="fixture",
        source=Source.WHATSAPP,
        received_at="2026-08-16T09:12:04Z",
        sender=Sender(is_known_contact=False),
        content={"text": _OTP_TEXT},
    )


def _forwarded_message() -> Message:
    return Message(
        message_id="fixture",
        source=Source.WHATSAPP_FORWARD,
        received_at="2026-08-16T09:12:04Z",
        content={"text": _OTP_TEXT},
    )


def test_bonus_fires_when_all_participating_signals_available():
    result = analyze(_android_message())
    assert result.trace["interaction_bonus"] > 0.0


def test_bonus_does_not_fire_when_a_participating_signal_is_unavailable():
    result = analyze(_forwarded_message())
    assert "SND.UNKNOWN" not in result.trace["available"]
    assert result.trace["interaction_bonus"] == 0.0
