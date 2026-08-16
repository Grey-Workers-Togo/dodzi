"""The ADR-0015 invariant: a forwarded message (fewer available signals, same fired
signals) must NOT score lower than the identical text captured on-device."""
from engine.envelope import Content, Message, Sender, SignalResult, Source
from engine.registry import Registry


def make_msg(source: Source, with_sender: bool) -> Message:
    return Message(
        message_id="m1",
        source=source,
        received_at="2026-08-15T09:12:04Z",
        content=Content(text="renvoie le code stp"),
        sender=Sender(raw="+228..." if with_sender else None),
    )


def _registry_with_pair() -> Registry:
    # Local registry, isolated from the global one engine.signals populates on import,
    # so these codes never collide with real production signal codes.
    reg = Registry()

    @reg.register("ZTEST.MM_REFUND", requires=["content.text"], weight=0.9)
    def mm_refund(msg):
        return SignalResult(code="ZTEST.MM_REFUND")

    @reg.register("ZTEST.SND_UNKNOWN", requires=["sender.raw"], weight=0.3)
    def snd_unknown(msg):
        return SignalResult(code="ZTEST.SND_UNKNOWN")

    return reg


def test_missing_sender_input_does_not_lower_score():
    from engine.analyze import analyze

    reg = _registry_with_pair()

    on_device = make_msg(Source.SMS, with_sender=True)
    forwarded = make_msg(Source.WHATSAPP_FORWARD, with_sender=False)

    v_device = analyze(on_device, registry=reg)
    v_forward = analyze(forwarded, registry=reg)

    # Same fired signal (ZTEST.MM_REFUND), renormalised over what's available on each
    # channel -> scores must be equal, not lower on the channel that knows less.
    assert v_device.trace["score"] == v_forward.trace["score"]


def test_interaction_bonus_requires_full_availability():
    from engine.analyze import analyze
    from engine.scoring.fusion import InteractionBonus

    reg = _registry_with_pair()
    bonus = [InteractionBonus(codes=("ZTEST.MM_REFUND", "ZTEST.SND_UNKNOWN"), bonus=0.5)]

    on_device = make_msg(Source.SMS, with_sender=True)  # both signals available and fired
    forwarded = make_msg(Source.WHATSAPP_FORWARD, with_sender=False)  # ZTEST.SND_UNKNOWN unavailable

    v_device = analyze(on_device, registry=reg, interaction_bonuses=bonus)
    v_forward = analyze(forwarded, registry=reg, interaction_bonuses=bonus)

    assert v_device.trace["interaction_bonus"] == 0.5
    assert v_forward.trace["interaction_bonus"] == 0.0
