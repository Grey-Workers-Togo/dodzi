"""Reason templates for the TXT.* signals — FR + EN (ADR-0009, doc 14 §2).

Every registered signal MUST have an entry here or registration raises. French is
primary and is written for a second-language reader: short sentences, no jargon, no
"phishing", no "score".

`action` is concrete. "Soyez prudent" is not an action; "n'envoyez pas d'argent, appelez
le service client officiel" is.

Reminder (doc 14 §2): the locale is chosen from the USER's preference, never from the
language the scam was written in.
"""
from __future__ import annotations

from engine.envelope import Severity
from engine.reasons.registry import register_reason

register_reason(
    "TXT.MM_REFUND",
    severity=Severity.VERY_HIGH,
    text={
        "fr": "Schéma « transfert par erreur ». Un vrai transfert envoyé par erreur est "
              "annulé par l'opérateur, jamais remboursé par vous.",
        "en": "\"Wrong transfer\" pattern. A genuine mis-sent transfer is reversed by the "
              "operator, never refunded by you.",
    },
    action={
        "fr": "N'envoyez pas d'argent. Appelez le service client officiel au numéro "
              "inscrit sur votre carte SIM.",
        "en": "Do not send money. Call the official customer service number printed on "
              "your SIM card.",
    },
)

register_reason(
    "TXT.OTP_REQUEST",
    severity=Severity.VERY_HIGH,
    text={
        "fr": "On vous demande un code reçu par SMS. Ce code sert à ouvrir votre compte : "
              "le donner revient à donner votre compte.",
        "en": "Someone is asking for a code you received by SMS. That code opens your "
              "account — handing it over hands over the account.",
    },
    action={
        "fr": "Ne communiquez ce code à personne, même à un proche ou à un « agent ».",
        "en": "Do not share this code with anyone, including a relative or an \"agent\".",
    },
)

register_reason(
    "TXT.AUTHORITY",
    severity=Severity.HIGH,
    text={
        "fr": "L'expéditeur se présente comme un agent, un service client ou une "
              "administration. C'est facile à imiter dans un message.",
        "en": "The sender claims to be an agent, customer service or a government body. "
              "That is trivial to fake in a message.",
    },
    action={
        "fr": "Ne répondez pas dans cette conversation. Contactez l'organisme vous-même, "
              "par son numéro officiel.",
        "en": "Do not reply in this conversation. Contact the organisation yourself, on "
              "its official number.",
    },
)

register_reason(
    "TXT.URGENCY",
    severity=Severity.MED,
    text={
        "fr": "Le message vous met sous pression : menace de blocage ou délai très court. "
              "C'est fait pour vous empêcher de réfléchir.",
        "en": "The message puts you under pressure — a threat to block your account, or a "
              "very short deadline. That is designed to stop you thinking.",
    },
    action={
        "fr": "Prenez le temps. Rien de légitime n'exige une réponse en quelques minutes.",
        "en": "Take your time. Nothing legitimate requires an answer within minutes.",
    },
)

register_reason(
    "TXT.PRIZE",
    severity=Severity.HIGH,
    text={
        "fr": "On vous annonce un gain que vous n'avez pas joué. Les vrais tirages ne "
              "préviennent pas par message privé.",
        "en": "You are being told you won something you never entered. Real draws do not "
              "announce winners by private message.",
    },
    action={
        "fr": "N'envoyez ni argent ni informations personnelles. Ignorez et bloquez.",
        "en": "Send no money and no personal details. Ignore and block.",
    },
)

register_reason(
    "TXT.ADVANCE_FEE",
    severity=Severity.HIGH,
    text={
        "fr": "On vous demande de payer une petite somme pour recevoir une somme plus "
              "grande. C'est le schéma des « frais de dossier ».",
        "en": "You are asked to pay a small amount to receive a larger one. That is the "
              "classic advance-fee pattern.",
    },
    action={
        "fr": "Ne payez rien. Un gain, un colis ou un prêt réel ne se débloque jamais "
              "contre un paiement par transfert d'argent.",
        "en": "Pay nothing. A real prize, parcel or loan is never released in exchange "
              "for a money transfer.",
    },
)

register_reason(
    "TXT.STRANDED",
    severity=Severity.VERY_HIGH,
    text={
        "fr": "L'expéditeur dit être en difficulté loin d'ici (bloqué, volé, hospitalisé) "
              "et demande de l'argent. C'est l'un des scénarios les plus utilisés.",
        "en": "The sender claims to be in trouble far away — stranded, robbed, "
              "hospitalised — and asks for money. One of the most common scripts there is.",
    },
    action={
        "fr": "Appelez la personne sur son numéro habituel avant d'envoyer quoi que ce "
              "soit. Une vraie urgence résiste à un appel de vérification.",
        "en": "Call the person on their usual number before sending anything. A real "
              "emergency survives a verification call.",
    },
)

register_reason(
    "TXT.IMPERSONATE_CELEBRITY",
    severity=Severity.VERY_HIGH,
    text={
        "fr": "L'expéditeur se fait passer pour une personnalité connue. Les artistes, "
              "footballeurs et milliardaires ne contactent pas des inconnus par message "
              "privé pour offrir de l'argent.",
        "en": "The sender is posing as a well-known public figure. Musicians, footballers "
              "and billionaires do not message strangers privately to give away money.",
    },
    action={
        "fr": "Ne répondez pas et ne payez aucun « frais » pour recevoir un don. "
              "Bloquez et signalez le compte.",
        "en": "Do not reply and do not pay any \"fee\" to receive a gift. Block and "
              "report the account.",
    },
)

register_reason(
    "TXT.IMPERSONATE_CONTACT",
    severity=Severity.VERY_HIGH,
    text={
        "fr": "Quelqu'un dit être un proche qui a changé de numéro. C'est la méthode la "
              "plus courante pour demander de l'argent en se faisant passer pour un "
              "membre de la famille.",
        "en": "Someone claims to be a relative with a new number. This is the most common "
              "way of asking for money while posing as family.",
    },
    action={
        "fr": "Appelez la personne sur son ancien numéro avant d'envoyer quoi que ce soit. "
              "Si elle ne répond pas, demandez quelque chose que seule elle peut savoir.",
        "en": "Call the person on their old number before sending anything. If they do "
              "not answer, ask something only they could know.",
    },
)
