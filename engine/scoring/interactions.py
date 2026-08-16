"""Interaction bonuses — combinations of signals that are worse together than the sum of
their weights (doc 03 §3, ADR-0015 rule 2).

Each `InteractionBonus` names codes that must all be *available*, not just fired, or it
never applies (`fuse()` enforces this). That is what makes the bonus channel-aware: on the
forward-to-check channel, `SND.*` codes are unavailable, so any bonus naming one never
fires there, no matter what the text says.
"""
from __future__ import annotations

from engine.scoring.fusion import InteractionBonus

BONUSES: list[InteractionBonus] = [
    # Self-identified agent + the mobile-money refund script + a wallet number to send
    # to — the full mm_refund script, not just one piece of it.
    InteractionBonus(codes=("TXT.AUTHORITY", "TXT.MM_REFUND", "STR.WALLET_ID"), bonus=0.35),
    # Unsolicited prize plus a fee demanded to release it — the two halves of the
    # advance-fee script rarely appear apart, and together they are the whole scam.
    InteractionBonus(codes=("TXT.PRIZE", "TXT.ADVANCE_FEE"), bonus=0.30),
    # "It's me, new number" plus a named amount — the compromised-contact ask made
    # concrete, not just distress framing.
    InteractionBonus(codes=("TXT.IMPERSONATE_CONTACT", "STR.AMOUNT"), bonus=0.25),
    # OTP theft attempted against a sender with no relationship history — a known
    # contact asking for a code is (rarely) a mistake; a stranger asking is the attack.
    InteractionBonus(codes=("TXT.OTP_REQUEST", "SND.UNKNOWN"), bonus=0.30),
]
