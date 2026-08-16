"""Mutation harness (T2.3, doc 03 §7, doc 10 §2).

Two different questions, deliberately kept separate:

1. **Structural mutations** — homoglyph substitution, diacritic stripping, spacing
   insertion, leetspeak, repeated-character stretching. `engine/normalize.py` exists
   specifically to defeat these, so a scam sample that stops firing under one of them is a
   real regression, not evasion headroom. `--check` gates on this: any flip fails the run.

2. **Semantic mutations** — synonym swap, French/Ewe code-switching, word-order
   permutation. Nothing in the engine claims to defeat these (they require paraphrase
   understanding, not text normalisation). `--report` measures clean-vs-mutated recall for
   them, per doc 10 §2 — the gap is the evasion headroom and predicts how fast the ruleset
   decays. It is informational, never gating.

Usage:
    python -m tools.eval.mutate --check     # trivial mutations must not lose recall
    python -m tools.eval.mutate --report    # clean vs mutated recall, all mutation kinds
"""
from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Callable
from pathlib import Path

from engine.corpus.schema import CorpusSample
from engine.envelope import Source
from tools.corpus.store import load_corpus
from tools.eval.metrics import is_caught

_DEFAULT_CORPUS = Path(__file__).resolve().parents[2] / "tools" / "corpus" / "data" / "bootstrap_corpus.jsonl"

# Reverse of engine/normalize.py's _HOMOGLYPHS — Latin -> Cyrillic/Greek lookalike, so the
# mutation is exactly what normalise() is meant to undo.
_HOMOGLYPH_ATTACK = str.maketrans(
    {"a": "а", "e": "е", "o": "о", "p": "р", "c": "с", "y": "у", "x": "х", "i": "і"}
)

_LEET_ATTACK_MAP = {"a": "4", "e": "3", "o": "0", "i": "1", "s": "5", "t": "7"}

# A handful of common French scam-vocabulary synonyms not present in the lexicon (doc 03
# §7 "synonym swap"). Deliberately small and honest — this is not a paraphraser.
_SYNONYMS = {
    "envoyer": "transferer",
    "envoie": "transfere",
    "argent": "fonds",
    "compte": "portefeuille",
    "urgent": "pressant",
    "code": "identifiant",
}

# Approximate Ewe/Mina renderings of common scam vocabulary, for measuring the doc 14 §4
# code-switch gap. Not a translation engine — a handful of terms, matching the ee lexicon's
# current (empty) state; the point is to show the gap, not close it.
_CODESWITCH = {
    "argent": "ga",
    "envoie": "do",
    "compte": "akontabu",
    "aujourd'hui": "egbe",
}


def homoglyph_substitution(text: str) -> str:
    return text.translate(_HOMOGLYPH_ATTACK)


def diacritic_stripping(text: str) -> str:
    import unicodedata

    decomposed = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def spacing_insertion(text: str) -> str:
    """Break one alphabetic word longer than 3 chars into single spaced letters — the
    classic 'u r g e n t' evasion. Spreading only one word (not every eligible word in the
    sentence) keeps the mutation realistic and its real spaces unambiguous: spread two
    adjacent long words and the single space between them becomes indistinguishable from
    the spaces inside each spread word, which no amount of pattern-matching can recover —
    a genuinely different, harder problem than the trivial single-word evasion this
    mutation targets."""
    words = text.split(" ")
    for i, word in enumerate(words):
        if len(word) > 3 and word.isalpha():
            words[i] = " ".join(word)
            break
    return " ".join(words)


def leetspeak(text: str) -> str:
    """Substitutes one letter per word ('merci' -> 'm3rci'), matching how scammers
    actually leet — lightly, not every eligible character. `engine/normalize.py`'s
    _map_leet only recovers a leeted character when a real letter still sits next to it
    (documented single-adjacency rule, to avoid corrupting amounts like '75000F'), so a
    whole word substituted into pure digits is out of scope for this mutation — that is a
    different, harder failure mode than the 'trivial' evasion this harness targets."""

    def _leet_one(word: str) -> str:
        # A single-letter word ('a', 'à') leeted at all becomes 100% digit -- the same
        # out-of-scope failure mode as a whole-word substitution, just via a shorter word.
        if not word.isalpha() or len(word) < 2:
            return word
        for i, ch in enumerate(word):
            sub = _LEET_ATTACK_MAP.get(ch.lower())
            if sub:
                return word[:i] + sub + word[i + 1 :]
        return word

    return " ".join(_leet_one(w) for w in text.split(" "))


def repeat_stretch(text: str) -> str:
    """'urgent' -> 'urgeeeent' — stretches a vowel that has no adjacent duplicate of
    itself, deterministically. `engine/normalize.py`'s repeat-collapse rule reduces any
    3+ run of the same character to one, with no way to tell a stretched-then-restored
    single letter from a naturally doubled one ('been', 'fee') caught in the same run —
    stretching a vowel already flanked by its own duplicate would corrupt the word into a
    different one, not exercise the evasion this mutation targets."""

    def _stretch(word: str) -> str:
        for i, ch in enumerate(word):
            if ch.lower() not in "aeiou":
                continue
            prev_same = i > 0 and word[i - 1].lower() == ch.lower()
            next_same = i + 1 < len(word) and word[i + 1].lower() == ch.lower()
            if prev_same or next_same:
                continue
            return word[: i + 1] + ch * 3 + word[i + 1 :]
        return word

    return " ".join(_stretch(w) for w in text.split(" "))


def synonym_swap(text: str) -> str:
    pattern = re.compile("|".join(re.escape(k) for k in _SYNONYMS), flags=re.IGNORECASE)
    return pattern.sub(lambda m: _SYNONYMS[m.group(0).lower()], text)


def french_ewe_codeswitch(text: str) -> str:
    pattern = re.compile("|".join(re.escape(k) for k in _CODESWITCH), flags=re.IGNORECASE)
    return pattern.sub(lambda m: _CODESWITCH[m.group(0).lower()], text)


def word_order_permutation(text: str) -> str:
    """Deterministic reversal — cheap, reproducible stand-in for word-order scrambling."""
    words = text.split(" ")
    return " ".join(reversed(words))


# Mutations `engine/normalize.py` is explicitly built to defeat. A scam sample that stops
# firing under one of these is a real regression.
STRUCTURAL_MUTATIONS: dict[str, Callable[[str], str]] = {
    "homoglyph": homoglyph_substitution,
    "diacritic_strip": diacritic_stripping,
    "spacing_insertion": spacing_insertion,
    "leetspeak": leetspeak,
    "repeat_stretch": repeat_stretch,
}

# Mutations nothing in the engine claims to defeat yet. Reported, never gated.
SEMANTIC_MUTATIONS: dict[str, Callable[[str], str]] = {
    "synonym_swap": synonym_swap,
    "french_ewe_codeswitch": french_ewe_codeswitch,
    "word_order_permutation": word_order_permutation,
}


def _mutated_sample(sample: CorpusSample, mutate: Callable[[str], str]) -> CorpusSample:
    return sample.model_copy(update={"text_redacted": mutate(sample.text_redacted)})


def check_structural_mutations(
    samples: list[CorpusSample], *, channel: Source = Source.WHATSAPP
) -> list[str]:
    """Returns a list of 'family/mutation/id' failures — scam samples caught clean but
    missed after a structural mutation. Empty means the gate passes."""
    failures: list[str] = []
    scam_samples = [s for s in samples if s.label == "scam"]
    for sample in scam_samples:
        if not is_caught(sample, channel):
            continue  # already missed clean; a mutation can't regress what wasn't caught
        for name, mutate in STRUCTURAL_MUTATIONS.items():
            mutated = _mutated_sample(sample, mutate)
            if not is_caught(mutated, channel):
                failures.append(f"{sample.scam_family}/{name}/{sample.id}")
    return failures


def recall_report(
    samples: list[CorpusSample], *, channel: Source = Source.WHATSAPP
) -> dict[str, tuple[int, int]]:
    """Clean vs mutated recall (caught / total) for every mutation kind, structural and
    semantic alike."""
    scam_samples = [s for s in samples if s.label == "scam"]
    total = len(scam_samples)
    report: dict[str, tuple[int, int]] = {
        "clean": (sum(is_caught(s, channel) for s in scam_samples), total)
    }
    for name, mutate in {**STRUCTURAL_MUTATIONS, **SEMANTIC_MUTATIONS}.items():
        caught = sum(is_caught(_mutated_sample(s, mutate), channel) for s in scam_samples)
        report[name] = (caught, total)
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="gate: structural mutations must not lose recall")
    parser.add_argument("--report", action="store_true", help="print clean vs mutated recall for every mutation kind")
    parser.add_argument("--corpus", type=Path, default=_DEFAULT_CORPUS)
    args = parser.parse_args()

    samples = load_corpus(args.corpus)

    if args.report:
        report = recall_report(samples)
        clean_caught, total = report["clean"]
        print(f"{'clean':24} {clean_caught}/{total}")
        for name in {**STRUCTURAL_MUTATIONS, **SEMANTIC_MUTATIONS}:
            caught, _ = report[name]
            print(f"{name:24} {caught}/{total}")

    if args.check:
        failures = check_structural_mutations(samples)
        if failures:
            print("MUTATION REGRESSION (structural mutations must not lose recall):")
            for failure in failures:
                print(f"  - {failure}")
            return 1
        print("mutation check: clean")

    if not args.report and not args.check:
        parser.print_help()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
