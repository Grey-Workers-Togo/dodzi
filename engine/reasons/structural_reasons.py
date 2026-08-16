"""Reason templates for the STR.* signals — FR + EN (ADR-0009, doc 03 §2.4).

These are all weak-alone signals: the copy says so plainly rather than implying a verdict
the signal cannot support on its own.
"""
from __future__ import annotations

from engine.envelope import Severity
from engine.reasons.registry import register_reason

register_reason(
    "STR.AMOUNT",
    severity=Severity.LOW,
    text={
        "fr": "Le message cite un montant précis. Une somme d'argent seule ne prouve "
              "rien, mais elle compte avec les autres signes présents.",
        "en": "The message names a precise amount of money. An amount alone proves "
              "nothing, but it adds up with the other signs present.",
    },
    action={
        "fr": "Ne vous fiez pas au montant seul. Regardez les autres raisons données ici.",
        "en": "Don't judge by the amount alone. Check the other reasons listed here.",
    },
)

register_reason(
    "STR.PHONE_IN_TEXT",
    severity=Severity.LOW,
    text={
        "fr": "Un numéro de téléphone apparaît dans le message. Anodin seul — un vrai "
              "service peut aussi laisser un numéro de rappel.",
        "en": "A phone number appears in the message. Unremarkable alone — a genuine "
              "service can also leave a callback number.",
    },
    action={
        "fr": "N'appelez et n'envoyez rien à ce numéro sans le vérifier autrement.",
        "en": "Don't call or send anything to this number without verifying it another way.",
    },
)

register_reason(
    "STR.WALLET_ID",
    severity=Severity.MED,
    text={
        "fr": "Le message associe un numéro à une demande d'envoi d'argent — c'est le "
              "numéro où l'expéditeur veut que vous transfériez.",
        "en": "The message pairs a number with a request to send money — the number the "
              "sender wants you to transfer to.",
    },
    action={
        "fr": "N'envoyez rien à ce numéro avant d'avoir vérifié l'identité de l'expéditeur "
              "par un autre moyen.",
        "en": "Don't send anything to this number until you've verified the sender's "
              "identity another way.",
    },
)

register_reason(
    "STR.LANG_MIX",
    severity=Severity.LOW,
    text={
        "fr": "Le message mélange français et anglais dans les mêmes phrases type — un "
              "style fréquent dans les messages envoyés en masse.",
        "en": "The message mixes French and English in template-style phrasing — common "
              "in messages sent out in bulk.",
    },
    action={
        "fr": "Restez attentif aux autres signes ; ce style seul n'est pas une preuve.",
        "en": "Stay alert to the other signs; this style alone isn't proof.",
    },
)
