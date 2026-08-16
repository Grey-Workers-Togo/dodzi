"""Text normalisation (doc 03 §7, doc 14 §4).

Scammers evade naive matching trivially: URGEEENT, u r g e n t, Cyrillic homoglyphs,
zero-width joiners, dropped diacritics. Everything goes through the same pipeline —
message text *and* lexicon patterns — so the two always meet in the middle.

Stripping diacritics is deliberate and doubles as Ewe/Mina handling (doc 14 §4): phone
keyboards do not offer ɖ ƒ ɛ ɔ ŋ ʋ, so users drop them and we must too.
"""
from __future__ import annotations

import re
import unicodedata

# Cyrillic / Greek lookalikes → Latin. Homograph evasion (doc 06 §4).
_HOMOGLYPHS = str.maketrans(
    {
        "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x",
        "і": "i", "ѕ": "s", "ј": "j", "к": "k", "м": "m", "н": "h", "т": "t",
        "в": "b", "г": "r", "ԁ": "d", "ɡ": "g",
        "ο": "o", "α": "a", "ε": "e", "ρ": "p", "ι": "i", "ν": "v", "τ": "t",
    }
)

# Leetspeak, applied ONLY inside alphabetic words (see _map_leet). Mapping bare digits
# would destroy amounts — "75000 F" must stay "75000 F", not become "tsooo f".
_LEET = {"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s", "€": "e"}

# Zero-width and formatting characters used to break up keywords:
# U+200B-U+200F (zero-width space..right-to-left mark), U+202A-U+202E (bidi controls),
# U+2060 (word joiner), U+FEFF (BOM), U+00AD (soft hyphen).
_INVISIBLE_RANGES = [
    (0x200B, 0x200F),  # zero-width space .. right-to-left mark
    (0x202A, 0x202E),  # bidi control characters
    (0x2060, 0x2060),  # word joiner
    (0xFEFF, 0xFEFF),  # byte-order mark
    (0x00AD, 0x00AD),  # soft hyphen
]
_INVISIBLE = re.compile(
    "[" + "".join(f"{chr(lo)}-{chr(hi)}" if lo != hi else chr(lo) for lo, hi in _INVISIBLE_RANGES) + "]"
)

# Digits are excluded on purpose: collapsing them turns "75000 F" into "750 F" and
# destroys every amount in the corpus. Letters and punctuation only.
_REPEATS = re.compile(r"([^\d\s])\1{2,}")
_WHITESPACE = re.compile(r"\s+")
_NON_ALNUM = re.compile(r"[^0-9a-z]+")


def strip_diacritics(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def _map_leet(text: str) -> str:
    out: list[str] = []
    for i, ch in enumerate(text):
        sub = _LEET.get(ch)
        if sub is not None:
            prev = text[i - 1] if i > 0 else ""
            nxt = text[i + 1] if i + 1 < len(text) else ""
            # Only substitute when the character sits inside a word.
            if prev.isalpha() or nxt.isalpha():
                out.append(sub)
                continue
        out.append(ch)
    return "".join(out)


def normalise(text: str) -> str:
    """Canonical form used for all lexicon matching. Idempotent."""
    text = unicodedata.normalize("NFKC", text)
    text = _INVISIBLE.sub("", text)
    text = text.casefold()
    text = text.translate(_HOMOGLYPHS)
    text = strip_diacritics(text)
    text = _map_leet(text)
    # "urgeeeent" -> "urgent". Runs of 3+ collapse to one; legitimate doubles
    # ("appelle") are preserved, and patterns get the same treatment.
    text = _REPEATS.sub(r"\1", text)
    text = _WHITESPACE.sub(" ", text)
    return text.strip()


def despace(text: str) -> str:
    """Alphanumeric-only form, for catching spaced-out evasion ('u r g e n t')."""
    return _NON_ALNUM.sub("", normalise(text))
