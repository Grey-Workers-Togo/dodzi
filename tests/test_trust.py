"""T1.5 — trust credits must pull the IMPERSONATE_CONTACT false-positive case (a real
friend who genuinely changed number, in a long-running thread) below the alert band, even
though the text is identical to the scam case (doc 03 §6).
"""
from __future__ import annotations

import engine.signals  # noqa: F401  — registers TXT.*/SND.* signals
from engine.analyze import analyze
from engine.envelope import Band, Message, Sender, Source, Thread

_TEXT = (
    "C'est moi, j'ai change de numero. Je suis l'agent officiel de Togocel, ici le "
    "service client. J'ai fait une erreur de transfert sur ton numero 90121234, stp "
    "renvoie moi l'argent 75.000 FCFA sinon votre compte sera bloque, dans les 15 minutes."
)


def _scam_message() -> Message:
    return Message(
        message_id="fixture",
        source=Source.WHATSAPP,
        received_at="2026-08-16T09:12:04Z",
        sender=Sender(is_known_contact=False, first_seen_at="2026-08-16T08:00:00Z"),
        content={"text": _TEXT},
    )


def _false_positive_message() -> Message:
    return Message(
        message_id="fixture",
        source=Source.WHATSAPP,
        received_at="2026-08-16T09:12:04Z",
        sender=Sender(is_known_contact=True, previously_marked_safe=True),
        thread=Thread(message_count=200, age_seconds=999_999),
        content={"text": _TEXT},
    )


def test_scam_case_reaches_alert_band():
    result = analyze(_scam_message())
    assert result.band != Band.SUR


def test_trusted_long_running_contact_drops_below_alert_band():
    result = analyze(_false_positive_message())
    assert result.band == Band.SUR


def test_trust_credit_skipped_when_inputs_unavailable():
    bare = Message(
        message_id="fixture",
        source=Source.WHATSAPP_FORWARD,
        received_at="2026-08-16T09:12:04Z",
        content={"text": _TEXT},
    )
    result = analyze(bare)
    assert result.trace["trust_credit"] == 0.0
