from engine.envelope import Source
from engine.scoring.banding import profile_for


def test_forward_channel_more_sensitive_than_default():
    wa = profile_for(Source.WHATSAPP)
    sms = profile_for(Source.SMS)
    assert wa.prudence < sms.prudence
    assert wa.probable_arnaque < sms.probable_arnaque
    assert wa.arnaque < sms.arnaque


def test_band_thresholds_are_inclusive_lower_bound():
    sms = profile_for(Source.SMS)
    from engine.envelope import Band

    assert sms.band_for(34.9).value == Band.SUR.value
    assert sms.band_for(35).value == Band.PRUDENCE.value
    assert sms.band_for(85).value == Band.ARNAQUE.value
