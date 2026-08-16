"""Reason templates for the SND.* signals — FR + EN (ADR-0009, doc 03 §2.2)."""
from __future__ import annotations

from engine.envelope import Severity
from engine.reasons.registry import register_reason

register_reason(
    "SND.UNKNOWN",
    severity=Severity.LOW,
    text={
        "fr": "Ce numéro n'est pas dans vos contacts. Anodin seul — beaucoup de premiers "
              "messages légitimes viennent d'inconnus.",
        "en": "This number is not in your contacts. Unremarkable alone — plenty of "
              "genuine first messages come from strangers.",
    },
    action={
        "fr": "Restez prudent avant de partager une information personnelle ou de l'argent.",
        "en": "Stay cautious before sharing personal information or money.",
    },
)

register_reason(
    "SND.FIRST_CONTACT",
    severity=Severity.MED,
    text={
        "fr": "Ce numéro vous a écrit pour la première fois il y a moins de 24 heures. "
              "C'est la fenêtre habituelle avant qu'un numéro frauduleux soit signalé.",
        "en": "This number first messaged you less than 24 hours ago — the usual window "
              "before a fraudulent number gets reported and burned.",
    },
    action={
        "fr": "Vérifiez l'identité de l'expéditeur avant d'agir sur sa demande.",
        "en": "Verify the sender's identity before acting on their request.",
    },
)

register_reason(
    "SND.FOREIGN_CC",
    severity=Severity.HIGH,
    text={
        "fr": "Le numéro vient d'un autre pays alors que le message se présente comme un "
              "service local (opérateur, banque, administration).",
        "en": "The number is from another country while the message claims to be a local "
              "service — an operator, a bank, a government body.",
    },
    action={
        "fr": "Ne faites pas confiance à ce numéro. Contactez le service concerné par son "
              "canal officiel.",
        "en": "Do not trust this number. Contact the actual organisation through its "
              "official channel.",
    },
)

register_reason(
    "SND.NAME_MISMATCH",
    severity=Severity.HIGH,
    text={
        "fr": "Le nom affiché imite une marque connue (opérateur, banque), mais ce numéro "
              "n'est pas dans vos contacts et n'a rien d'officiel.",
        "en": "The display name imitates a known brand — an operator, a bank — but this "
              "number is not in your contacts and has nothing official about it.",
    },
    action={
        "fr": "N'y répondez pas. Les services officiels n'écrivent pas sous un nom de "
              "profil libre.",
        "en": "Do not reply here. Official services do not write to you under a free-text "
              "display name.",
    },
)
