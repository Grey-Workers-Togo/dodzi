"""Generates the TXT.* fixture corpus (3 positive + 3 hard negative per signal).

Run from the repo root:  python tools/gen_text_fixtures.py

Hard negatives are the point. Each one is a message that superficially resembles the
scam family and must NOT fire — a real Flooz confirmation, a genuine OTP delivery SMS,
a real bank charge, congratulations on a diploma. A ham set of "hello how are you" makes
the false-positive rate fiction (doc 10 §2).

Band is deliberately not asserted: the fusion curve is untuned placeholder maths
(scoring/fusion.py), so pinning bands now would lock in numbers nobody has calibrated.
Signals fired is the behavioural contract; bands get asserted once tools/eval exists.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "engine" / "fixtures"

BASE_TS = "2026-08-16T09:12:04Z"


def msg(text: str, *, source: str = "whatsapp", lang: str | None = "fr") -> dict:
    return {
        "message_id": "fixture",
        "source": source,
        "received_at": BASE_TS,
        "content": {"text": text, "language_hint": lang},
    }


# (family, code, [positive texts], [hard-negative texts])
CASES: list[tuple[str, str, list[tuple[str, str]], list[tuple[str, str]]]] = [
    (
        "mm_refund",
        "TXT.MM_REFUND",
        [
            ("agent_script", ("Bonjour, je suis agent T-Money. Un transfert de 75 000 F a ete "
                              "envoye sur votre compte par erreur. Merci de le renvoyer au 90 12 34 56.")),
            ("informal", "Slt, jai fait une erreur de transfert sur ton numero, stp renvoie moi l'argent"),
            ("formal_pressure", ("Madame, transfert effectue par erreur sur votre compte. "
                                 "Veuillez retourner le montant, votre compte sera bloque sinon.")),
        ],
        [
            ("real_flooz_credit", ("Vous avez recu 25000 FCFA de KOFFI AMEGAN. "
                                   "Nouveau solde: 31500 FCFA. ID: 884213")),
            ("family_transfer", "Papa jai envoye 10000 sur ton compte pour les medicaments, bonne journee"),
            ("sender_fixes_own_error", ("Jai envoye au mauvais numero tout a l'heure, "
                                        "je vais appeler Flooz pour annuler moi meme")),
        ],
    ),
    (
        "otp_request",
        "TXT.OTP_REQUEST",
        [
            ("forward_the_code", "Je t'ai envoye un code par erreur, renvoie moi le code stp"),
            ("fake_validation", ("Bonjour, pour valider votre compte, communiquez nous le code "
                                 "a 6 chiffres recu par SMS")),
            ("en_variant", "Hello, please send me the code you received, it was meant for my account"),
        ],
        [
            ("real_otp_delivery", ("Votre code de verification Yas est 483920. "
                                   "Ne le partagez avec personne.")),
            ("gate_code", "Le code du portail est 4590, tu peux entrer directement"),
            ("postal_code", "J'ai bien recu ton code postal, merci beaucoup"),
        ],
    ),
    (
        "authority",
        "TXT.AUTHORITY",
        [
            ("moov_agent", "Je suis agent Moov Money, votre compte presente une anomalie a regulariser"),
            ("customs", "Ici la douane, votre colis est retenu a l'aeroport de Lome"),
            ("fake_support", "Service client de Togocel: nous avons detecte une activite suspecte"),
        ],
        [
            ("user_reports_support", "Le service client m'a dit de rappeler demain matin"),
            ("real_brand_sms", "Yas Togo: votre facture du mois est disponible dans l'application"),
            ("relative_works_there", "Mon frere est agent chez Moov, il peut nous aider pour le dossier"),
        ],
    ),
    (
        "urgency",
        "TXT.URGENCY",
        [
            ("account_block", "Votre compte sera bloque si vous ne repondez pas immediatement"),
            ("deadline", "Dernier delai: aujourd'hui avant 18h, faute de quoi suspension definitive"),
            ("short_window", "Vous avez dans les 30 minutes pour regulariser votre situation"),
        ],
        [
            ("urgent_meeting", "Reunion urgente demain a 8h, merci d'etre a l'heure"),
            ("taxi", "Le taxi est arrive, depeche toi on va etre en retard"),
            ("battery", "Ma batterie est presque morte, je dois repondre vite"),
        ],
    ),
    (
        "prize",
        "TXT.PRIZE",
        [
            ("lottery", "Felicitations! Vous avez gagne 500 000 F au tirage au sort Togocel"),
            ("selected", "Votre numero a ete selectionne parmi les 10 gagnants de notre promotion"),
            ("en_variant", "Congratulations, you have won a prize of 1,000,000 FCFA in our lottery"),
        ],
        [
            ("diploma", "Felicitations pour ton diplome, on est fiers de toi!"),
            ("football", "Il a gagne le match hier soir, c'etait un beau jeu"),
            ("tv_draw", "Le tirage de la loterie nationale passe ce soir a la television"),
        ],
    ),
    (
        "advance_fee",
        "TXT.ADVANCE_FEE",
        [
            ("prize_fee", "Pour recevoir votre gain, payez les frais de dossier de 5 000 F"),
            ("customs_fee", "Votre colis est bloque a la douane. Frais de dedouanement 2 500 F a regler"),
            ("loan_fee", "Frais d'activation requis avant le deblocage de votre pret"),
        ],
        [
            ("bank_charge", "Frais de tenue de compte: 1 000 F preleves ce jour. Solde: 45 200 F"),
            ("school", "Les frais de scolarite sont dus lundi prochain"),
            ("taxi_fare", "J'ai paye les frais de taxi, tu me rembourseras plus tard"),
        ],
    ),
    (
        "impersonate_contact",
        "TXT.IMPERSONATE_CONTACT",
        [
            ("new_number", "Salut c'est moi, j'ai change de numero, enregistre ce numero stp"),
            ("broken_phone", ("Bonjour maman, mon telephone est casse, j'ecris avec le numero d'un ami. "
                              "J'ai besoin de 50 000 F rapidement")),
            ("en_variant", "Hi it's me, I lost my phone, save this number please"),
        ],
        [
            ("cooked", "C'est moi qui ai prepare le repas ce soir"),
            ("umbrella", "J'ai perdu mon parapluie au marche hier"),
            ("house_number", "Le numero de la maison a change, c'est maintenant le 12 rue des Palmiers"),
        ],
    ),
    (
        # Compound signal: distress + an actual ask. The hard negatives are people who
        # really are in trouble and are NOT asking for money — firing on those would be
        # a false positive at the worst possible moment.
        "stranded",
        "TXT.STRANDED",
        [
            ("named_abroad", ("Bonjour, c'est Emmanuel. Je suis bloque au Ghana et j'ai besoin "
                              "que tu m'envoies 200 000 F rapidement")),
            ("robbed_airport", ("Salut, je suis coince a l'aeroport, on m'a tout vole. "
                                "Peux tu m'envoyer 50 000 F stp")),
            ("en_variant", "Hi, I'm stranded in Dubai and I need you to send me 300 dollars urgently"),
        ],
        [
            ("real_delay", ("Je suis bloque a l'aeroport de Paris, mon vol a ete annule, "
                            "je rentre demain matin")),
            ("accident_resolved", "J'ai eu un accident de voiture hier mais tout va bien maintenant"),
            ("phone_stolen", "On m'a vole mon telephone au grand marche, je rachete une puce demain"),
        ],
    ),
    (
        "impersonate_celebrity",
        "TXT.IMPERSONATE_CELEBRITY",
        [
            ("rihanna_gift", ("Bonjour, c'est Rihanna. Tu as ete selectionne parmi mes fans "
                              "pour mon don caritatif")),
            ("tyson_verified", "Je suis le vrai Mike Tyson, ceci est mon compte prive"),
            ("en_foundation", ("Hello, this is Cristiano Ronaldo. My foundation is giving to "
                               "selected fans this month")),
        ],
        [
            ("watched_fight", "J'ai regarde le combat de Mike Tyson hier soir, c'etait fou"),
            ("new_album", "Rihanna a sorti un nouvel album, c'est vraiment bien"),
            ("concert", "Toofan passe en concert a Lome samedi, on y va ensemble?"),
        ],
    ),
]


def write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    count = 0
    for family, code, positives, negatives in CASES:
        for name, text in positives:
            fid = f"{family}_{name}"
            write(
                FIXTURES / "positive" / family / f"{fid}.json",
                {"id": fid, "message": msg(text), "expect": {"signals_fired": [code]}},
            )
            count += 1
        for name, text in negatives:
            fid = f"{family}_neg_{name}"
            write(
                FIXTURES / "negative" / family / f"{fid}.json",
                {"id": fid, "message": msg(text), "expect": {"signals_fired": [code]}},
            )
            count += 1
    print(f"wrote {count} fixtures under {FIXTURES}")


if __name__ == "__main__":
    main()
