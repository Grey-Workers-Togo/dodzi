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
            # Donor / NGO / funding-agency impersonation — a distinct local family:
            # "les bailleurs ont approuvé votre financement, réglez les frais".
            "je represente les bailleurs",
            "de la part des bailleurs",
            "je suis le representant",
            "charge de programme",
            "je suis mandate par",
            "responsable du financement",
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
        # Distress-abroad framing. NOT a signal on its own — a real friend really can be
        # stuck at an airport. TXT.STRANDED requires this AND a money ask (see text.py).
        "stranded": (
            "je suis bloque a",
            "je suis bloque au",
            "je suis bloque en",
            "je suis bloque dans",
            "je suis coince a",
            "je suis coince au",
            "je suis coince en",
            "bloque a l'aeroport",
            "bloque a l'etranger",
            "je suis a l'hopital",
            "j'ai eu un accident",
            "j'ai ete arrete",
            "je suis en garde a vue",
            "on m'a tout vole",
            "on m'a vole mes affaires",
            "j'ai perdu mon portefeuille",
            "mon vol a ete annule",
            "je n'ai plus d'argent",
            "je n'ai plus rien sur moi",
            "je suis en difficulte",
        ),
        # Helper family: the ask. Used by compound signals, not registered alone.
        "money_request": (
            "envoie moi",
            "envoyez moi",
            "j'ai besoin que tu m'envoies",
            "j'ai besoin que vous m'envoyiez",
            "peux tu m'envoyer",
            "pouvez vous m'envoyer",
            "pourrais tu m'envoyer",
            "transfere moi",
            "depose moi",
            "prete moi",
            "aide moi avec",
            "j'ai besoin d'argent",
            "il me faut de l'argent",
            "envoie sur ce numero",
            "envoyer sur ce numero",
        ),
        # Celebrity / public-figure impersonation. Self-identification only — naming a
        # celebrity is not a signal, claiming to *be* one is.
        "celebrity_claim": (
            "je suis le vrai",
            "je suis la vraie",
            "oui c'est bien moi",
            "c'est vraiment moi",
            "mon compte officiel",
            "compte officiel verifie",
            "ceci est mon compte prive",
        ),
        # Gift/charity framing that celebrity-impersonation scams almost always carry.
        "celebrity_gift": (
            "don caritatif",
            "dons a mes fans",
            "don a mes fans",
            "j'aide mes fans",
            "programme d'aide aux fans",
            "j'ai choisi quelques fans",
            "selectionne parmi mes fans",
            "selectionne parmi mes abonnes",
            "ma fondation offre",
            "ma fondation caritative",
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
        # Fake job offer requiring upfront payment. No bare "recrutement" — a real job
        # posting is not fraud. Only the payment-before-hire framing qualifies.
        "job_lure": (
            "frais d'inscription pour le poste",
            "frais de dossier pour l'embauche",
            "payer pour valider votre candidature",
            "paiement pour securiser le poste",
            "kit de travail a votre charge",
            "acheter le materiel de travail",
            "avance pour la formation obligatoire",
            "frais de formation avant embauche",
            "verser une caution pour commencer",
            "caution remboursable pour le poste",
            "poste confirme apres paiement",
        ),
        # Investment / crypto promise of guaranteed or extreme return. No bare
        # "investissement" — a real broker mentioning investment is not fraud.
        "invest_promise": (
            "doublez votre argent",
            "triplez votre argent",
            "rendement garanti",
            "profit garanti",
            "gains garantis chaque jour",
            "investissement sans risque",
            "je multiplie vos fonds",
            "je transforme votre argent en",
            "plateforme de trading qui rapporte",
            "benefice quotidien garanti",
            "retour sur investissement immediat",
        ),
        # Instructed secrecy — the scammer's own operational request, not the user
        # reporting having kept something quiet.
        "secrecy": (
            "n'en parle a personne",
            "ne le dis a personne",
            "garde ca secret",
            "reste discret la dessus",
            "ne previens pas ta famille",
            "c'est confidentiel entre nous",
            "surtout ne dis rien",
            "ne montre ce message a personne",
            "efface ce message apres lecture",
            "supprime cette conversation",
        ),
        # Push off-platform, away from the channel's safety features (report/block).
        "channel_shift": (
            "contacte moi sur whatsapp au",
            "ecris moi sur telegram",
            "continuons sur whatsapp",
            "passons sur telegram",
            "donne moi ton whatsapp",
            "ajoute moi sur telegram",
            "parlons en prive sur",
            "ecris moi directement sur",
        ),
        # Sextortion — threat to distribute intimate images/video unless paid.
        "sextortion": (
            "j'ai des photos intimes de toi",
            "j'ai une video de toi",
            "je vais envoyer tes photos",
            "je vais publier tes photos",
            "je diffuse cette video a tes contacts",
            "j'envoie ca a toute ta famille",
            "paye sinon je publie",
            "sinon je partage la video",
            "j'ai pirate ta webcam",
            "j'ai enregistre pendant que tu",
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
        "stranded": (
            "i am stuck in",
            "i'm stuck in",
            "i am stranded",
            "i'm stranded",
            "stuck at the airport",
            "i had an accident",
            "i was arrested",
            "i have been robbed",
            "i've been robbed",
            "i lost my wallet",
            "my flight was cancelled",
            "i have no money left",
        ),
        "money_request": (
            "send me",
            "i need you to send",
            "can you send me",
            "could you send me",
            "transfer me",
            "wire me",
            "i need money",
            "lend me",
        ),
        "celebrity_claim": (
            "i am the real",
            "i'm the real",
            "yes it is really me",
            "this is my official account",
            "my verified account",
        ),
        "celebrity_gift": (
            "giving to my fans",
            "gift to my fans",
            "my foundation is giving",
            "selected among my fans",
            "selected among my followers",
            "charity donation to fans",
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
        "job_lure": (
            "registration fee for the position",
            "processing fee to be hired",
            "pay to secure the job",
            "work kit at your expense",
            "buy your own work equipment",
            "advance payment for mandatory training",
            "refundable deposit for the position",
            "position confirmed after payment",
        ),
        "invest_promise": (
            "double your money",
            "triple your money",
            "guaranteed returns",
            "guaranteed profit",
            "risk free investment",
            "i will multiply your funds",
            "trading platform that pays daily",
            "guaranteed daily profit",
            "immediate return on investment",
        ),
        "secrecy": (
            "don't tell anyone",
            "do not tell anyone",
            "keep this a secret",
            "keep this between us",
            "don't tell your family",
            "delete this message after reading",
            "delete this conversation",
        ),
        "channel_shift": (
            "message me on whatsapp at",
            "text me on telegram",
            "let's continue on whatsapp",
            "let's move to telegram",
            "give me your whatsapp",
            "add me on telegram",
        ),
        "sextortion": (
            "i have intimate photos of you",
            "i have a video of you",
            "i will send your photos",
            "i will post your photos",
            "i will share this video with your contacts",
            "i'm sending this to your whole family",
            "pay or i will post it",
            "i hacked your webcam",
            "i recorded you while you",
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
    # Donor / development-funding bodies, impersonated in grant and "financement" scams.
    "bailleur de fonds", "bailleurs de fonds", "bailleurs", "ong",
    "unicef", "pnud", "banque mondiale", "union europeenne",
    "ambassade", "consulat", "agence de financement", "fonds de soutien",
)

# Public figures impersonated locally. Corpus-driven and expected to grow — add names as
# they appear in real reports, not speculatively. Matched ONLY behind a self-identification
# form (see celebrity_self_id): naming a celebrity is not a signal, claiming to be one is.
CELEBRITIES: tuple[str, ...] = (
    # International
    "mike tyson", "rihanna", "cristiano ronaldo", "lionel messi", "elon musk",
    "bill gates", "mr beast", "mrbeast", "drake", "beyonce", "jay z", "oprah",
    "kim kardashian", "neymar", "mbappe",
    # Continental / regional
    "davido", "wizkid", "burna boy", "tiwa savage", "fally ipupa", "koffi olomide",
    "youssou ndour", "serge beynaud", "didier drogba", "samuel eto'o",
    # Togolese
    "toofan", "king mensah", "santrinos raphael", "emmanuel adebayor",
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
    # longer patterns so short ones cannot match inside unrelated words. Always runs, not
    # just when the first pass found nothing — a message can have one phrase spaced-out
    # and a second one intact, and both contribute to the hit-count confidence in
    # engine/signals/text.py's `_confidence`.
    flat = despace(text)
    for lang, pattern, d in _COMPILED_DESPACED.get(family, ()):
        if d in flat and (lang, pattern) not in seen:
            seen.add((lang, pattern))
            hits.append(LexHit(family=family, lang=lang, pattern=pattern))

    return hits


def mentions_institution(text: str) -> bool:
    norm = normalise(text)
    return any(rx.search(norm) for rx in _INSTITUTION_RE)


# "c'est Rihanna", "je suis le vrai Mike Tyson", "ici Toofan". Self-identification is
# mandatory — "j'ai regardé le combat de Mike Tyson" must not match.
_SELF_ID = (
    r"(?:c'est|c est|cest|je suis|ici|voici"
    r"|this is|it's|it s|i am|i'm)\s+"
    r"(?:le\s+vrai\s+|la\s+vraie\s+|the\s+real\s+)?"
)
_CELEBRITY_RE = re.compile(
    _SELF_ID + r"(?:" + "|".join(re.escape(normalise(c)) for c in CELEBRITIES) + r")(?!\w)"
)

# Amounts. A separator is required in the thousands form so that OTP codes ("483920")
# and account IDs are not read as money. T1.1 should move this into STR.AMOUNT and have
# this function delegate — do not maintain two amount matchers.
_AMOUNT_RE = re.compile(
    r"(?:\b\d{1,3}(?:[ .,]\d{3})+\b)"
    r"|(?:\b\d+\s*(?:f\b|fcfa|cfa|xof|euros?|eur\b|dollars?|usd\b|naira|cedis?)\b)"
)


def claims_to_be_celebrity(text: str) -> bool:
    return bool(_CELEBRITY_RE.search(normalise(text)))


_SPACED_LETTERS = re.compile(r"\b(?:[a-z]\s){2,}[a-z]\b")


def has_amount(text: str) -> bool:
    norm = normalise(text)
    if _AMOUNT_RE.search(norm):
        return True
    # Spacing evasion ('300 d o l l a r s') breaks the digit+currency-word alternative's
    # \b anchors. Full despace() also merges the surrounding words together (no space
    # left anywhere), which breaks those same \b anchors from the other side — so close
    # only genuinely letter-by-letter-spaced runs, leaving real word boundaries intact.
    return bool(_AMOUNT_RE.search(_SPACED_LETTERS.sub(lambda m: m.group(0).replace(" ", ""), norm)))
