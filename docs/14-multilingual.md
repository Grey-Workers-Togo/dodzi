# 14 — Multilingual Strategy

**Status:** accepted · **Date:** 2026-08-16
**Related:** [ADR-0003](adr/0003-hybrid-rules-plus-ml-detection.md), [ADR-0009](adr/0009-explainability-is-a-hard-requirement.md), [ADR-0010](adr/0010-regional-scam-corpus-is-the-moat.md)

---

## 1. Two different problems, routinely confused

| | **Output language** | **Input language** |
|---|---|---|
| Question | What language does Dodzi *speak* to the user? | What language is the *scam* written in? |
| Status | Solved — `engine/reasons/` with `SUPPORTED_LOCALES`; a signal without templates for every locale fails registration | **Hard, unsolved, phased below** |
| Cost to add a language | Write the templates | Build lexicons, collect corpus, tune, evaluate |

Keep them separate in code and in planning. They scale completely differently.

## 2. Rule: output locale follows the *user*, not the message

A scam written in Ewe must be explained in whichever language the user reads most
comfortably — which is often French, sometimes English, sometimes Ewe. Never assume the
two match.

```python
# WRONG — explains an Ewe scam in Ewe to a French-reading user
reasons_for(codes, locale=msg.content.language_hint)

# RIGHT — user preference, message language is irrelevant to output
reasons_for(codes, locale=user.locale)
```

`Content.language_hint` exists for **detection routing and telemetry only**. It must never
select the reason locale.

## 3. Languages in scope

| Language | Role | Detection | Reasons |
|---|---|---|---|
| **French** | Primary. Most written scam messages, and the money/action vocabulary even inside other-language messages | Phase 1 | Phase 1 |
| **English** | Secondary; diaspora, Ghana/Nigeria-origin scams, pidgin | Phase 1 | Phase 1 |
| **Ewe / Mina** | Widely spoken in southern Togo; written informally and inconsistently | Phase 2 | Phase 2 |
| **Pidgin / code-switched** | Extremely common in practice — often the *default* register | Phase 1–2 | n/a (rendered in FR/EN) |
| **Kabiyè and others** | Northern Togo | Phase 3, corpus-dependent | Phase 3 |

## 4. Why input language is hard here

**Code-switching inside a single message.** The realistic case is not "an Ewe message" but
one message mixing French, Ewe and English:

> *Bonjour, mi le agent T-Money. Transfert 75.000 F va sur ton compte par erreur, renvoie
> kaba au 9X XX XX XX.*

Language identification on short, code-switched text is unreliable. **Therefore: never
gate lexicon evaluation on a detected language. Run every language's lexicons against
every message.** Union, not switch. This is the single most important rule in this
document.

**No standard orthography.** Ewe's written form uses characters (`ɖ ƒ ɛ ɔ ŋ ʋ`) that phone
keyboards do not offer, so users drop or approximate them, and spelling varies per writer.
A dictionary-derived lexicon will not match what people actually type.

The existing normalisation pipeline (doc 03 §7 — NFKC, case fold, **strip diacritics**,
homoglyph map, collapse repeats) is already the right preprocessing for this, and for a
useful reason: stripping diacritics is what users do anyway.

**Low-resource NLP.** Pretrained models for Ewe and Mina are scarce and weak compared with
French. But **rules and lexicons do not care about resource level** — which is a stronger
argument for ADR-0003's permanent rules tier than "it ships fast".

**Helpful asymmetry.** Even in Ewe or pidgin messages, the *operative* vocabulary is
usually French or English: `transfert`, `code`, `compte`, `agent`, `frais`, plus numerals
and currency. French lexicons therefore already catch a meaningful share of code-switched
scams. Measure this before investing in Ewe lexicons — it may be a larger share than
expected.

## 5. Implementation

### Lexicons are language-tagged but evaluated together

```python
LEXICONS = {
    "fr": {"mm_refund": ["transfert par erreur", "renvoyer le montant", ...]},
    "en": {"mm_refund": ["sent by mistake", "send it back", ...]},
    "ee": {"mm_refund": ["...corpus-derived spellings..."]},
}

def match(norm_text: str) -> list[LexHit]:
    # every language, every time — no language gating (§4)
    return [h for lang in LEXICONS for h in scan(norm_text, LEXICONS[lang], lang)]
```

`SignalResult` should carry which language variant matched, for telemetry and per-language
evaluation — not to change behaviour.

### Ewe/Mina lexicons come from the corpus, never a dictionary

Build them from spellings that appear in real collected messages, including misspellings
and diacritic-free variants. Each entry records the variants observed. This is corpus
work, not linguistics work.

### Evaluation reports per language

Doc 10 requires per-family recall. Add **per-language** recall on the same footing. A
blended number will hide the fact that Ewe recall is near zero.

| Language | Recall | Precision | Support |
|---|---|---|---|
| fr | | | |
| en | | | |
| ee / code-switched | | | |

### Corpus records language honestly

`corpus_samples.lang` should allow `fr`, `en`, `ee`, `mixed` — and `mixed` will be common.
Do not force a single label onto a code-switched message; it destroys the signal you most
need.

## 6. Phasing

| Phase | Detection | Reasons | Trigger |
|---|---|---|---|
| **1 — now** | FR + EN lexicons, union-evaluated, over the normalisation pipeline | FR + EN | Week 2 |
| **2** | Ewe/Mina lexicons derived from corpus spellings | Add `ee` to `SUPPORTED_LOCALES`, written by a native speaker | ≥ 200 Ewe/mixed corpus samples |
| **3** | Multilingual embeddings for paraphrase robustness | — | Model v1 onward |

Phase 3 note: multilingual models covering Ewe do exist (Ewe is in NLLB-200 as `ewe_Latn`,
and several Africa-focused encoder families include it). **Verify actual coverage and
quality on our corpus before committing** — inclusion in a model card is not evidence it
works on real SMS-register text.

## 7. Adding a language — checklist

- [ ] Locale added to `SUPPORTED_LOCALES`
- [ ] Reason templates for **every** registered signal — registration fails otherwise (ADR-0009)
- [ ] Templates written or reviewed by a native speaker, at a plain reading level
- [ ] Lexicon entries derived from corpus spellings, with observed variants
- [ ] ≥ 50 corpus samples in that language, labelled by family
- [ ] Per-language recall reported in the eval harness
- [ ] Mutation tests cover that language's normalisation edge cases

## 8. Known gap: voice notes

A growing share of scams in this market arrive as **WhatsApp voice notes**, particularly
to users with low written literacy — exactly the population most at risk.

- The notification listener sees no content for a voice note. Passive coverage is **zero**
  and cannot be fixed on that path.
- The forward-to-check channel *can* handle it: the user forwards the audio, and we
  transcribe it server-side before running the normal pipeline.

This is a real hole in the product thesis, not a minor omission. ASR for forwarded voice
notes is the only tractable route and should be scoped once the text pipeline is proven.
Whisper-family models handle French acceptably; Ewe transcription quality needs testing
before any promise is made.
