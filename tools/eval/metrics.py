"""Evaluation metrics — recall/precision/FP rate, sliced by scam family, language and
channel capability mask (doc 10 §2, T2.2).

**"Caught"** means the engine put the message in any band above `Band.SUR` — `sur` is the
product's own definition of "nothing to see here" (doc 03 §3), so anything else is a
warning the user actually saw. A softer definition (e.g. only `arnaque`) would understate
recall against the doc 01 §7 target, which is stated against the alert the user receives,
not against the top band alone.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import engine.signals  # noqa: F401  — registers TXT.*/SND.*/STR.* signals
from engine.analyze import analyze
from engine.corpus.schema import CorpusSample
from engine.envelope import Band, Content, Message, Source

# Channels evaluated per sample to report recall per capability mask (doc 10 §2). The
# forward channel has no sender/thread inputs, so its recall ceiling is structurally lower
# — that gap is exactly what this table is meant to surface, not hide.
CHANNELS: tuple[Source, ...] = (Source.WHATSAPP, Source.WHATSAPP_FORWARD)


def _message_for(sample: CorpusSample, channel: Source) -> Message:
    return Message(
        message_id=sample.id,
        source=channel,
        received_at=sample.donated_at,
        content=Content(text=sample.text_redacted, language_hint=sample.lang),
    )


def is_caught(sample: CorpusSample, channel: Source) -> bool:
    verdict = analyze(_message_for(sample, channel))
    return verdict.band != Band.SUR


@dataclass
class Counts:
    true_positive: int = 0
    false_negative: int = 0
    false_positive: int = 0
    true_negative: int = 0

    @property
    def support(self) -> int:
        return self.true_positive + self.false_negative + self.false_positive + self.true_negative

    @property
    def recall(self) -> float | None:
        denom = self.true_positive + self.false_negative
        return None if denom == 0 else self.true_positive / denom

    @property
    def precision(self) -> float | None:
        denom = self.true_positive + self.false_positive
        return None if denom == 0 else self.true_positive / denom

    @property
    def fp_rate(self) -> float | None:
        denom = self.false_positive + self.true_negative
        return None if denom == 0 else self.false_positive / denom


def _accumulate(counts: Counts, sample: CorpusSample, caught: bool) -> None:
    is_scam = sample.label == "scam"
    if is_scam and caught:
        counts.true_positive += 1
    elif is_scam and not caught:
        counts.false_negative += 1
    elif not is_scam and caught:
        counts.false_positive += 1
    else:
        counts.true_negative += 1


@dataclass
class EvalReport:
    overall: Counts = field(default_factory=Counts)
    per_family: dict[str, Counts] = field(default_factory=dict)
    per_lang: dict[str, Counts] = field(default_factory=dict)
    per_channel: dict[str, Counts] = field(default_factory=dict)


def evaluate(samples: list[CorpusSample], *, channels: tuple[Source, ...] = CHANNELS) -> EvalReport:
    report = EvalReport()
    for sample in samples:
        for channel in channels:
            caught = is_caught(sample, channel)

            _accumulate(report.overall, sample, caught)

            family_key = sample.scam_family or "ham"
            _accumulate(report.per_family.setdefault(family_key, Counts()), sample, caught)

            _accumulate(report.per_lang.setdefault(sample.lang, Counts()), sample, caught)

            _accumulate(report.per_channel.setdefault(channel.value, Counts()), sample, caught)

    return report
