"""T2.1 — corpus store and loader. Splits must be by (scam family, month), never by
individual sample, and the most recent month must never leak into train/validation/held-out
when the corpus spans more than one month (doc 10 §2)."""
from __future__ import annotations

from pathlib import Path

from engine.corpus.schema import CorpusSample
from tools.corpus.split import split_corpus
from tools.corpus.store import load_corpus, write_corpus

_BOOTSTRAP = Path(__file__).resolve().parents[1] / "tools" / "corpus" / "data" / "bootstrap_corpus.jsonl"


def test_bootstrap_corpus_loads():
    samples = load_corpus(_BOOTSTRAP)
    assert len(samples) == 96
    assert all(s.label in ("scam", "ham") for s in samples)
    assert any(s.scam_family == "mm_refund" for s in samples)


def test_write_then_load_round_trips(tmp_path):
    samples = [
        CorpusSample(
            id="a",
            text_redacted="<AMOUNT> envoye par erreur, renvoie stp",
            lang="fr",
            label="scam",
            scam_family="mm_refund",
            source="fixture_bootstrap",
            donated_at="2026-06-01T00:00:00Z",
        )
    ]
    path = tmp_path / "corpus.jsonl"
    write_corpus(path, samples)
    loaded = load_corpus(path)
    assert loaded == samples


def _sample(id_: str, family: str | None, label: str, month: str) -> CorpusSample:
    return CorpusSample(
        id=id_,
        text_redacted="text",
        lang="fr",
        label=label,
        scam_family=family,
        source="fixture_bootstrap",
        donated_at=f"{month}-01T00:00:00Z",
    )


def test_group_never_split_across_train_validation_held_out():
    # every mm_refund/2026-06 sample must land in exactly one split, together
    samples = [_sample(f"s{i}", "mm_refund", "scam", "2026-06") for i in range(10)]
    samples += [_sample(f"h{i}", None, "ham", "2026-06") for i in range(10)]
    splits = split_corpus(samples)
    assignments = {
        "train": {s.id for s in splits.train},
        "validation": {s.id for s in splits.validation},
        "held_out": {s.id for s in splits.held_out},
    }
    mm_ids = {f"s{i}" for i in range(10)}
    ham_ids = {f"h{i}" for i in range(10)}
    mm_split = [name for name, ids in assignments.items() if mm_ids & ids]
    ham_split = [name for name, ids in assignments.items() if ham_ids & ids]
    assert len(mm_split) == 1
    assert mm_ids <= assignments[mm_split[0]]
    assert len(ham_split) == 1
    assert ham_ids <= assignments[ham_split[0]]


def test_latest_month_reserved_as_future_when_corpus_spans_multiple_months():
    samples = [_sample(f"old{i}", "prize", "scam", "2026-05") for i in range(5)]
    samples += [_sample(f"new{i}", "prize", "scam", "2026-08") for i in range(5)]
    splits = split_corpus(samples)
    future_ids = {s.id for s in splits.future}
    assert future_ids == {f"new{i}" for i in range(5)}
    assert not future_ids & {s.id for s in splits.train + splits.validation + splits.held_out}


def test_single_month_corpus_has_no_future_slice():
    samples = [_sample(f"only{i}", "prize", "scam", "2026-08") for i in range(5)]
    splits = split_corpus(samples)
    assert splits.future == []
    assert len(splits.train) + len(splits.validation) + len(splits.held_out) == 5
