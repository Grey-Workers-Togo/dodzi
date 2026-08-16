"""Per-channel band thresholds (doc 03 §3 bands table, ADR-0015 rule 3).

The forward channel (WhatsApp forward-to-check) sees fewer inputs, so it gets lower
thresholds — both because less evidence is available and because the act of forwarding
is itself weak evidence of suspicion.
"""
from __future__ import annotations

from dataclasses import dataclass

from engine.envelope import Band, Source
from engine.scoring.calibrated_constants import BAND_PROFILES


@dataclass(frozen=True)
class BandProfile:
    prudence: float
    probable_arnaque: float
    arnaque: float

    def band_for(self, score: float) -> Band:
        if score >= self.arnaque:
            return Band.ARNAQUE
        if score >= self.probable_arnaque:
            return Band.PROBABLE_ARNAQUE
        if score >= self.prudence:
            return Band.PRUDENCE
        return Band.SUR


def _profile(source_key: str, fallback: BandProfile) -> BandProfile:
    """Uses the fitted thresholds from tools/eval/calibrate.py when available; falls back
    to the doc 03 §3 baseline for a channel the calibration run had no data for."""
    fitted = BAND_PROFILES.get(source_key)
    if fitted is None:
        return fallback
    prudence, probable_arnaque, arnaque = fitted
    return BandProfile(prudence=prudence, probable_arnaque=probable_arnaque, arnaque=arnaque)


# Forward channel is deliberately more sensitive (lower thresholds) per ADR-0015 rule 3 —
# the doc 03 §3 35/60/85 baseline is the fallback when calibration has no data for a source.
_DEFAULT = _profile("whatsapp", BandProfile(prudence=35, probable_arnaque=60, arnaque=85))
_FORWARD = _profile("whatsapp_forward", BandProfile(prudence=25, probable_arnaque=50, arnaque=75))

PROFILES: dict[Source, BandProfile] = {
    Source.WHATSAPP: _DEFAULT,  # passive notification-listener capture — full inputs
    Source.WHATSAPP_FORWARD: _FORWARD,  # forward-to-check — text only (doc 12, ADR-0015 rule 3)
    Source.SMS: _DEFAULT,
    Source.TELEGRAM: _DEFAULT,
    Source.DISCORD: _DEFAULT,
    Source.EMAIL: _DEFAULT,
    Source.MANUAL: _FORWARD,
}


def profile_for(source: Source) -> BandProfile:
    return PROFILES.get(source, _DEFAULT)
