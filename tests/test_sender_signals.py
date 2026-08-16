"""ADR-0015 parity test for T1.2: a forward-to-check message must not score safer than
the identical text captured passively, just because sender data was unavailable.
"""
from __future__ import annotations

import engine.signals  # noqa: F401  — registers SND.* signals
from engine.analyze import analyze
from engine.envelope import Band, Message, Sender, Source

_BAND_ORDER = {Band.SUR: 0, Band.PRUDENCE: 1, Band.PROBABLE_ARNAQUE: 2, Band.ARNAQUE: 3}

_TEXT = "C'est moi, j'ai change de numero, envoie moi 50.000 F stp c'est urgent."


def _android_message() -> Message:
    return Message(
        message_id="fixture",
        source=Source.WHATSAPP,
        received_at="2026-08-16T09:12:04Z",
        sender=Sender(
            raw="+22890123456",
            display_name="Kofi",
            is_known_contact=False,
            first_seen_at="2026-08-16T08:00:00Z",
        ),
        content={"text": _TEXT},
    )


def _forwarded_message() -> Message:
    return Message(
        message_id="fixture",
        source=Source.WHATSAPP_FORWARD,
        received_at="2026-08-16T09:12:04Z",
        content={"text": _TEXT},
    )


def test_sender_signals_unavailable_on_forward_channel():
    android = analyze(_android_message())
    forwarded = analyze(_forwarded_message())

    android_snd = [c for c in android.trace["available"] if c.startswith("SND.")]
    forwarded_snd = [c for c in forwarded.trace["available"] if c.startswith("SND.")]

    assert android_snd, "SND.* must be available when sender data is present"
    assert not forwarded_snd, "SND.* must be unavailable on the sender-less forward channel"


def test_forward_channel_not_scored_safer_than_passive_capture():
    android = analyze(_android_message())
    forwarded = analyze(_forwarded_message())

    # Missing SND.* evidence lowers the raw score (there is genuinely less to go on), but
    # the forward channel's stricter band thresholds (banding.py's `_FORWARD` profile)
    # must absorb that gap so the *verdict* is never a safer band than passive capture.
    assert _BAND_ORDER[forwarded.band] >= _BAND_ORDER[android.band]
