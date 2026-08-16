from engine.envelope import Source
from engine.scoring.banding import profile_for


def test_forward_channel_more_sensitive_than_default():
    forward = profile_for(Source.WHATSAPP_FORWARD)
    sms = profile_for(Source.SMS)
    assert forward.prudence < sms.prudence
    assert forward.probable_arnaque < sms.probable_arnaque
    assert forward.arnaque < sms.arnaque


def test_passive_whatsapp_and_forward_whatsapp_use_different_profiles():
    """T0.1: passive capture (full inputs) must not inherit the forward channel's
    over-sensitive thresholds just because both are 'WhatsApp' (doc 15 known defect)."""
    passive = profile_for(Source.WHATSAPP)
    forward = profile_for(Source.WHATSAPP_FORWARD)
    assert passive != forward
    assert passive.prudence > forward.prudence


def test_same_score_bands_stricter_on_passive_whatsapp_than_forward():
    from engine.envelope import Band

    passive = profile_for(Source.WHATSAPP)
    forward = profile_for(Source.WHATSAPP_FORWARD)
    # strictly between the two fitted prudence thresholds -- forward should already alert,
    # passive should not yet
    score = (forward.prudence + passive.prudence) / 2
    assert forward.band_for(score) == Band.PRUDENCE
    assert passive.band_for(score) == Band.SUR


def test_band_thresholds_are_inclusive_lower_bound():
    sms = profile_for(Source.SMS)
    from engine.envelope import Band

    assert sms.band_for(sms.prudence - 0.1).value == Band.SUR.value
    assert sms.band_for(sms.prudence).value == Band.PRUDENCE.value
    assert sms.band_for(sms.arnaque).value == Band.ARNAQUE.value
