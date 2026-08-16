"""Language-tagged scam lexicons, evaluated as a union (doc 14 §4-5).

THE RULE: never gate lexicon evaluation on a detected language. Code-switching is the
normal register here — "mi le agent T-Money, transfert va sur ton compte par erreur" —
and language ID on short mixed text is unreliable. Every language's patterns run against
every message; `LexHit.lang` is telemetry, never control flow.

Patterns are normalised at import with the same pipeline as message text
(engine.normalize), so diacritics, case, homoglyphs and repeats are already handled and
must NOT be pre-encoded here. Write patterns in ordinary French/English.

Phase 1 is fr + en. Ewe/Mina (`ee`) is phase 2 and must be built from spellings observed
in the corpus, not from a dictionary — see doc 14 §5.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from engine.normalize import despace, normalise

# --------------------------------------------------------------------------------------
# Lexicons
# --------------------------------------------------------------------------------------
# Design notes on what is deliberately ABSENT, because each omission is load-bearing and
# a future contributor will otherwise "fix" it and break the hard negatives:
#
#   * urgency  — no bare "urgent". "Réunion urgente demain" is not fraud. Only
#                consequence-threats and deadlines qualify.
#   * prize    — no bare "félicitations". "Félicitations pour ton diplôme" is not fraud.
#   * fee      — no bare "frais". Real bank charges say "frais de tenue de compte".
#   * contact  — no bare "c'est moi". Only number-change framing.
#   * authority— only *self-identification* forms. "Le service client m'a dit de
#                rappeler" is a user reporting, not a scammer claiming.

LEXICONS: dict[str, dict[str, tuple[str, ...]]] = {
    "fr": {
        "mm_refund": (
            "transfert par erreur",
            "envoye par erreur",
            "envoyee par erreur",
            "erreur de transfert",
            "transfert errone",
            "renvoyer le montant",
            "renvoyez le montant",
            "renvoie moi l'argent",
            "renvoyez l'argent",
            "retourner le montant",
            "retournez l'argent",
            "rembourser le montant",
            "me renvoyer la somme",
            "veuillez me renvoyer",
            "merci de le renvoyer",
            "merci de renvoyer",
            "je me suis trompe de numero",
            "trompe de numero",
        ),
        "otp_request": (
            "renvoie moi le code",
            "renvoyez moi le code",
            "envoie moi le code",
            "envoyez le code",
            "envoyez nous le code",
            "communiquez nous le code",
            "communiquer le code",
            "donne moi le code",
            "donnez moi le code",
            "partage le code",
            "partagez le code",
            "transfere moi le code",
            "le code que tu as recu",
            "le code recu par sms",
            "code a 6 chiffres",
            "code a six chiffres",
            "je t'ai envoye un code",
            "code de verification recu",
        ),
        "authority": (
            "je suis agent",
            "je suis un agent",
            "je suis l'agent",
            "nous sommes le service",
            "je suis du service",
            "ici le service client",
            "ici la douane",
            "ici la police",
            "service client de",
            "agent officiel",
            "agent assermente",
            "votre conseiller",
            "de la part du service",
            "service technique de",
            "departement de securite",
            "service anti fraude",
        ),
        "urgency": (
            "sera bloque",
            "sera suspendu",
            "sera desactive",
            "sera resilie",
            "sera cloture",
            "dernier delai",
            "delai expire",
            "expire aujourd'hui",
            "avant expiration",
            "sous 24 heures",
            "sous 24h",
            "dans les 30 minutes",
            "dans les 15 minutes",
            "repondez immediatement",
            "reagissez immediatement",
            "faute de quoi",
            "sinon votre compte",
            "avant ce soir sinon",
        ),
        "prize": (
            "vous avez gagne",
            "tu as gagne un",
            "vous etes le gagnant",
            "vous etes l'heureux gagnant",
            "heureux gagnant",
            "votre numero a ete selectionne",
            "numero selectionne",
            "vous avez ete tire au sort",
            "tirage au sort vous",
            "vous remportez",
            "vous avez remporte",
            "gain de",
        ),
        "advance_fee": (
            "frais de dossier",
            "frais de dedouanement",
            "frais de douane",
            "frais d'activation",
            "frais de deblocage",
            "frais de traitement",
            "frais de retrait a payer",
            "frais de transfert a payer",
            "payer les frais avant",
            "reglez les frais",
            "regler les frais pour recevoir",
            "pour recevoir votre gain",
            "afin de debloquer",
            "avant le deblocage",
            "une petite somme pour",
        ),
        "impersonate_contact": (
            "j'ai change de numero",
            "je change de numero",
            "nouveau numero enregistre",
            "enregistre ce numero",
            "enregistrez ce numero",
            "voici mon nouveau numero",
            "mon telephone est casse",
            "j'ai perdu mon telephone",
            "mon telephone est perdu",
            "j'ecris avec le numero",
            "j'utilise le telephone d'un ami",
            "c'est mon nouveau contact",
        ),
    },
    "en": {
        "mm_refund": (
            "sent by mistake",
            "sent it by mistake",
            "wrong transfer",
            "transfer error",
            "send it back",
            "send the money back",
            "return the money",
            "refund the amount",
            "reverse the transaction",
            "please send back",
        ),
        "otp_request": (
            "send me the code",
            "send us the code",
            "share the code",
            "forward the code",
            "give me the code",
            "the code you received",
            "6 digit code",
            "six digit code",
            "verification code you got",
        ),
        "authority": (
            "i am an agent",
            "i'm an agent",
            "this is customer service",
            "this is customs",
            "official agent",
            "security department",
            "fraud department",
            "we are the service",
        ),
        "urgency": (
            "will be blocked",
            "will be suspended",
            "will be deactivated",
            "will be closed",
            "final notice",
            "last warning",
            "expires today",
            "within 24 hours",
            "within 30 minutes",
            "respond immediately",
            "failing which",
        ),
        "prize": (
            "you have won",
            "you've won",
            "you are the winner",
            "lucky winner",
            "your number has been selected",
            "you have been selected as",
            "claim your prize",
        ),
        "advance_fee": (
            "processing fee",
            "clearance fee",
            "customs fee",
            "activation fee",
            "release fee",
            "handling fee of",
            "pay the fee to receive",
            "to release your",
            "small fee to",
        ),
        "impersonate_contact": (
            "i changed my number",
            "i've changed my number",
            "this is my new number",
            "save this number",
            "i lost my phone",
            "my phone is broken",
            "using a friend's phone",
        ),
    },
    # Phase 2 — populate from corpus spellings only (doc 14 §5). Keep the key so the
    # union matcher and per-language evaluation are wired from the start.
    "ee": {},
}

# Institution / brand mentions. Not a signal on their own — used to raise confidence on
# TXT.AUTHORITY, where impersonating a *named* institution is materially worse.
INSTITUTIONS: tuple[str, ...] = (
    "t-money", "tmoney", "flooz", "moov", "togocel", "yas", "orange money",
    "mtn", "momo", "wave", "ecobank", "uba", "coris", "orabank", "bsic",
    "douane", "police", "gendarmerie", "tresor public", "impots",
    "western union", "ria", "moneygram",
)

# Guards: phrases that make a superficially matching message legitimate. The canonical
# case is the real OTP delivery SMS, which contains "code de vérification" but is the
# opposite of a request for one.
NEGATIVE_GUARDS: dict[str, tuple[str, ...]] = {
    "otp_request": (
        "ne le partagez",
        "ne le communiquez",
        "ne partagez jamais",
        "ne communiquez jamais",
        "ne le donnez a personne",
        "do not share",
        "never share",
        "dont share this code",
    ),
}

MIN_DESPACED_LEN = 8


@dataclass(frozen=True)
class LexHit:
    family: str
    lang: str
    pattern: str


def _compile(pattern: str) -> re.Pattern[str]:
    norm = normalise(pattern)
    # (?<!\w) / (?!\w) rather than \b so patterns ending in punctuation still anchor.
    return re.compile(rf"(?<!\w){re.escape(norm)}(?!\w)")


_COMPILED: dict[str, list[tuple[str, str, re.Pattern[str]]]] = {}
_COMPILED_DESPACED: dict[str, list[tuple[str, str, str]]] = {}
_GUARDS: dict[str, list[re.Pattern[str]]] = {}

for _lang, _families in LEXICONS.items():
    for _family, _patterns in _families.items():
        bucket = _COMPILED.setdefault(_family, [])
        despaced_bucket = _COMPILED_DESPACED.setdefault(_family, [])
        for _p in _patterns:
            bucket.append((_lang, _p, _compile(_p)))
            _d = despace(_p)
            if len(_d) >= MIN_DESPACED_LEN:
                despaced_bucket.append((_lang, _p, _d))

for _family, _guards in NEGATIVE_GUARDS.items():
    _GUARDS[_family] = [_compile(g) for g in _guards]

_INSTITUTION_RE = [_compile(i) for i in INSTITUTIONS]


def scan(text: str, family: str) -> list[LexHit]:
    """All hits for `family` across every language. Empty list means no match."""
    norm = normalise(text)

    for guard in _GUARDS.get(family, ()):
        if guard.search(norm):
            return []

    hits: list[LexHit] = []
    seen: set[tuple[str, str]] = set()

    for lang, pattern, rx in _COMPILED.get(family, ()):
        if rx.search(norm) and (lang, pattern) not in seen:
            seen.add((lang, pattern))
            hits.append(LexHit(family=family, lang=lang, pattern=pattern))

    # Second pass for spaced-out evasion ("r e n v o i e  l e  c o d e"). Restricted to
    # longer patterns so short ones cannot match inside unrelated words.
    if not hits:
        flat = despace(text)
        for lang, pattern, d in _COMPILED_DESPACED.get(family, ()):
            if d in flat and (lang, pattern) not in seen:
                seen.add((lang, pattern))
                hits.append(LexHit(family=family, lang=lang, pattern=pattern))

    return hits


def mentions_institution(text: str) -> bool:
    norm = normalise(text)
    return any(rx.search(norm) for rx in _INSTITUTION_RE)
