"""Corpus sample schema — offline mirror of the `corpus_samples` table (doc 04 §2).

Server-only provenance columns (`consent_ref`, `reviewed_by`, `reviewed_at`) are optional
here: the fixture-bootstrapped corpus used until real donations arrive has none of them,
and the eval harness (T2.2) does not need them to compute recall/precision.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class CorpusSample(BaseModel):
    id: str
    text_redacted: str
    lang: str
    label: Literal["scam", "ham", "unlabelled"]
    scam_family: str | None = None
    source: str
    donated_at: str  # ISO 8601 date or datetime; only the YYYY-MM prefix drives splitting
    consent_ref: str | None = None
    reviewed_by: str | None = None
    reviewed_at: str | None = None
