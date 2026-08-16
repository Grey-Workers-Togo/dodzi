"""Canonical Message / Verdict types (doc 02 §3, ADR-0009, ADR-0015)."""
from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Source(str, Enum):
    WHATSAPP = "whatsapp"
    WHATSAPP_FORWARD = "whatsapp_forward"
    SMS = "sms"
    TELEGRAM = "telegram"
    DISCORD = "discord"
    EMAIL = "email"
    MANUAL = "manual"


class Severity(str, Enum):
    LOW = "low"
    MED = "med"
    HIGH = "high"
    VERY_HIGH = "very_high"


class Band(str, Enum):
    SUR = "sur"
    PRUDENCE = "prudence"
    PROBABLE_ARNAQUE = "probable_arnaque"
    ARNAQUE = "arnaque"


class Sender(BaseModel):
    raw: str | None = None
    display_name: str | None = None
    is_known_contact: bool | None = None
    first_seen_at: str | None = None
    previously_marked_safe: bool | None = None


class Attachment(BaseModel):
    mime: str
    sha256: str


class Content(BaseModel):
    text: str | None = None
    language_hint: str | None = None
    urls: list[str] = Field(default_factory=list)
    attachments: list[Attachment] = Field(default_factory=list)


class Thread(BaseModel):
    thread_id: str | None = None
    message_count: int | None = None
    age_seconds: int | None = None


class EmailAuth(BaseModel):
    spf_pass: bool | None = None
    dkim_pass: bool | None = None
    dmarc_pass: bool | None = None


class Message(BaseModel):
    """Canonical envelope every adapter normalises to. Never contains raw score inputs
    beyond what is documented — this is what signals see, and all they see."""

    message_id: str
    source: Source
    received_at: str
    sender: Sender = Field(default_factory=Sender)
    content: Content = Field(default_factory=Content)
    thread: Thread = Field(default_factory=Thread)
    email_auth: EmailAuth | None = None

    def has_input(self, path: str) -> bool:
        """Resolve dotted path against the envelope; True if present and not None/empty."""
        obj: Any = self
        for part in path.split("."):
            if obj is None:
                return False
            obj = getattr(obj, part, None)
        if obj is None:
            return False
        if isinstance(obj, str) and obj == "":
            return False
        return not (isinstance(obj, (list, dict)) and len(obj) == 0)


class Reason(BaseModel):
    code: str
    severity: Severity
    text: str
    action: str


class SignalResult(BaseModel):
    """What a fired signal returns. confidence in [0, 1]; weight comes from registration."""

    code: str
    confidence: float = 1.0


class Verdict(BaseModel):
    band: Band
    reasons: list[Reason] = Field(default_factory=list)
    # Debug trace only — never serialised across an API boundary (ADR-0009 §"never exposed").
    trace: dict[str, Any] = Field(default_factory=dict)
