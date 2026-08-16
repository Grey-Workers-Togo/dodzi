# 13 — Naming

**Status:** proposed — pending founder confirmation · **Date:** 2026-08-15

---

## Chosen name: **Dodzi**

**Tagline (FR):** *Dodzi — prends le temps.*
**Tagline (EN):** *Dodzi — take your time.*

### Why

`Dodzi` is a common Ewe given name in Togo and south-eastern Ghana, generally understood
to mean **patience** / **heart**.

That meaning is the product's entire thesis in one word. **Every scam in our corpus works
by removing the victim's patience** — *"dans les 30 minutes"*, *"c'est urgent"*, *"réponds
vite"*. Urgency is the mechanism. The antidote is not technical sophistication; it is
someone saying *wait, look at this properly*.

Practical properties:

| Criterion | Assessment |
|---|---|
| Pronounceable in French, English, Ewe/Mina | ✅ two syllables, no ambiguous sounds |
| Locally rooted, not imported | ✅ a Togolese name, recognisably from here |
| Warm rather than technical | ✅ reads as a person who looks out for you, like Genie or Alexa |
| Short, typeable, no diacritics needed | ✅ 5 letters, ASCII |
| Distinctive in the anti-fraud category | ✅ no known conflict |
| Says what the product does | ⚠️ indirect — needs the tagline to land |

### ⚠️ Two checks before committing

1. **Native-speaker confirmation.** Confirm the meaning and connotation of *Dodzi* with
   Ewe speakers in Lomé, and check it carries nothing awkward in Mina, Kabiyè or the
   other languages in the market. This is a one-conversation check and you are best
   placed to do it.
2. **Trademark and domain search.** Check the Togolese/OAPI trademark register, plus
   `dodzi.app`, `dodzi.tg`, `usedodzi.com`, and Play Store name availability.

### Changing the name

The name appears in `README.md`, `CLAUDE.md` and the docs as the literal string `Dodzi`.
Changing it is a single find-and-replace across the repo. Do not build brand assets until
the two checks above are done.

---

## Shortlist considered

| Name | Rationale | Verdict |
|---|---|---|
| **Dodzi** | Ewe for patience/heart; names the antidote to scam urgency; local, warm, short | ✅ **chosen** |
| Sento | From *sentinelle*. Neutral, international, safe, forgettable | Fallback if Dodzi fails validation |
| Vigie / Vigi | French for "lookout" — perfect metaphor | ❌ **rejected.** [Vigia Bloqueador Antifraude](https://play.google.com/store/apps/details?id=com.vigia.g2bf.vigia) and [vigiasec.com](https://vigiasec.com/) already occupy this name in anti-fraud |
| Alafia | Yoruba for peace/wellbeing, widely understood across the Gulf of Guinea | Warm, but a common word — hard to own or trademark |
| Wayo Alert | *Wayo* = trickery/con in West African pidgin. Very resonant | ❌ Names the enemy rather than the protection; awkward in French-first markets |
| AI Spam Guard | Current working title | ❌ Describes bulk spam, which is explicitly *not* the product (ADR-0004). Generic, unbrandable, English-only |

## Naming the parts

| Thing | Name |
|---|---|
| Product | Dodzi |
| Android app | Dodzi |
| WhatsApp forward-to-check number | Dodzi (users say *"envoie à Dodzi"*) |
| Detection engine (internal) | `dodzi-engine` |
| Backend service (internal) | `dodzi-api` |
| Shared indicator list (internal) | `dodzi-intel` |

The forward-to-check channel benefits most from a human name: *"envoie-le à Dodzi"* is a
natural sentence, and word-of-mouth instructions are the main distribution mechanism for
that channel.
