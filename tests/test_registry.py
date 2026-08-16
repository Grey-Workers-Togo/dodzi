import pytest

from engine.envelope import Content, Message, Sender, SignalResult, Source
from engine.registry import Registry


def make_msg(**overrides) -> Message:
    base = dict(
        message_id="m1",
        source=Source.SMS,
        received_at="2026-08-15T09:12:04Z",
        content=Content(text="hello"),
    )
    base.update(overrides)
    return Message(**base)


def test_signal_requires_declaration():
    reg = Registry()
    with pytest.raises(ValueError):
        reg.register("X.NO_REQUIRES", requires=[], weight=1.0)


def test_signal_code_stable_no_redefine():
    reg = Registry()

    @reg.register("X.ONE", requires=["content.text"], weight=1.0)
    def one(msg):
        return SignalResult(code="X.ONE")

    with pytest.raises(ValueError):
        @reg.register("X.ONE", requires=["content.text"], weight=1.0)
        def one_again(msg):
            return SignalResult(code="X.ONE")


def test_availability_resolution_missing_sender():
    reg = Registry()

    @reg.register("X.NEEDS_SENDER", requires=["sender.raw"], weight=1.0)
    def needs_sender(msg):
        return SignalResult(code="X.NEEDS_SENDER")

    @reg.register("X.NEEDS_TEXT", requires=["content.text"], weight=1.0)
    def needs_text(msg):
        return SignalResult(code="X.NEEDS_TEXT")

    msg = make_msg(sender=Sender())  # no raw — e.g. WhatsApp forward
    available = reg.available_for(msg)
    codes = {s.code for s in available}
    assert "X.NEEDS_TEXT" in codes
    assert "X.NEEDS_SENDER" not in codes


def test_has_input_empty_string_and_list_are_missing():
    msg = make_msg(content=Content(text=""))
    assert not msg.has_input("content.text")
    assert not msg.has_input("content.urls")
