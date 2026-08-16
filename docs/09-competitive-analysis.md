# 09 — Competitive Analysis

**Status:** revised v2 · **Date:** 2026-08-15
**⚠️ Revised after Meta announced WhatsApp Scam Alert on 2026-08-14.**

---

## 0. The thing that changed

On **14 August 2026**, Meta confirmed a beta of **WhatsApp Scam Alert**. From the public
descriptions:

- An **on-device machine-learning model**, downloaded to the phone
- Analyses **"linguistic signals and conversational structure"** — not links
- Trained on **scam conversations previously reported by users**
- **No message content leaves the device** for classification
- Alerts only the recipient; the sender cannot tell they were flagged
- User can block, report, dismiss, or mark the chat as trusted
- Currently a limited beta, being stress-tested with Meta's bug-bounty community; no
  announced regions or rollout date

That is our Tier-1 engine, our privacy posture and our feedback loop, native in the app,
free, with no install. It is the most significant competitive development in this
category and it lands directly on our primary channel.

**We should not soften this.** The plan that existed on 13 August assumed WhatsApp
passive protection was an open field. It is not.

### What Meta explicitly excluded

Three stated limitations, each a real and durable gap:

1. **Non-contacts only.** It does not detect scams from **compromised contacts** — the
   hijacked friend or family account asking for money. That is one of the largest scam
   families in this market.
2. **WhatsApp only.** Nothing for SMS, Telegram, Messenger, or mobile-money operator
   alerts. A large share of local fraud arrives by SMS.
3. **Limited beta, opt-in, no timeline.** Emerging markets are historically last in
   rollout, and optional features have low activation rates.

And one they did not state: their model learns from **globally reported** scams.
Togolese mobile-money scripts in French, Ewe and Mina are a rounding error in Meta's
global report volume. Expect their recall on `mm_refund` in local phrasing to be poor for
a long time — but treat that as a hypothesis to verify, not a comfort.

## 1. The landscape

| Tier | Player | Model | Threat |
|---|---|---|---|
| **Platform-native** | **WhatsApp Scam Alert** | On-device ML, linguistic + conversational signals, non-contacts, free, native | 🔴 **Highest** |
| | Google Messages spam protection | On-device classification, SMS/RCS only | 🟠 Covers SMS, never WhatsApp |
| **Direct local** | Notification interception + VirusTotal competitor | Passive capture, URL reputation analysis | 🟠 Shipped; blind to no-link text |
| **Global AI checkers** | Bitdefender Scamio, Norton Genie, McAfee Scam Detector | User pastes text/screenshot into a chat | 🟡 Pull-only, US/EU-trained |
| **Number reputation** | Truecaller | Crowd-sourced number database, calls + SMS | 🟠 Strong in emerging markets; could add content analysis |
| **Telecom fraud analytics** | Subex, Nsano and similar | Operator-side analytics | 🟢 Different buyer — **potential partners** |

## 2. Where the empty space is now

```
                    PASSIVE (no user action)
                              │
   Google Messages ●          │  ● WhatsApp Scam Alert  ← new, 2026-08-14
   Truecaller     ●           │    (WhatsApp only, non-contacts only)
                              │
   ──────────────────────────┼──────────────────────────────
   number / URL               │              content / intent
   reputation                 │              understanding
                              │
   Local competitor ●         │      ● Scamio  ● Genie
   (passive, URL-only)        │        (smart, pull-only)
                              │
                     PULL (user must ask)
```

The passive + content-aware quadrant is no longer empty. **Dodzi's remaining space is
narrower and more specific:**

> passive + content-aware + **cross-channel** + **known-contact scams** + **local scripts**

That is a real position. It is just not the broad one we assumed a day ago.

## 3. What survives as differentiation

Ranked by how durable each is.

| # | Differentiator | Why it holds |
|---|---|---|
| 1 | **Cross-channel coverage** | One notification listener sees WhatsApp, SMS, Telegram, Messenger together. Meta will never protect a Moov Money SMS. Structural, not a feature gap |
| 2 | **Compromised-contact scams** | Publicly stated gap in Meta's feature; a top family locally. `TXT.IMPERSONATE_CONTACT` and `BHV.THREAD_ESCALATION` become priority signals |
| 3 | **Local corpus** | The only asset Meta's global pipeline will not produce. Now our *primary* moat rather than one of several (ADR-0010) |
| 4 | **Explanation + advice** | Meta shows a warning. We give the checkable reason and the concrete action. That is the difference between a flag and a person who does not send the money |
| 5 | **Shared indicator list** | Number and wallet reputation across channels — no platform-native feature provides this, and it works for voice too |
| 6 | Privacy posture | ⚠️ **Weakened.** Meta now also processes on-device. Still true, no longer distinguishing on WhatsApp |
| 7 | WhatsApp passive protection | ⚠️ **Largely lost** as a standalone claim once Meta rolls out |

## 4. Head to head with the local competitor

Unchanged by Meta's announcement, and still the nearest direct rival.

| Dimension | Them | Dodzi |
|---|---|---|
| Capture | Notification interception, per-app consent | Same — adopt it, do not reinvent |
| Link analysis | VirusTotal | VirusTotal + domain age + typosquat + redirect chain + live page check |
| **No-link scam text** | **Nothing** | **Core capability** |
| Local languages | Likely FR/EN only | FR/EN + Ewe/Mina + pidgin + code-switching |
| Explanation | Score or flag | Three plain reasons + concrete advice |
| Time to market | Already shipped | Behind — mitigated by shipping forward-to-check first (ADR-0014) |

Note that Meta's announcement hurts them more than it hurts us: their entire value on
WhatsApp is link scanning, and Meta now ships free text-level detection in the same app.

### The demo trap
URL-reputation products demo beautifully, because everyone tests with a phishing link.
In the field, the messages that cost people money contain no link, and the product passes
them silently. **Our demo leads with a no-link mobile-money script** and shows a link
scanner returning clean on the same text.

## 5. How each competitor could beat us

- **Meta extends Scam Alert to contacts and adds local-language training data.** The most
  likely serious escalation. Our answer has to be channels they do not own and scripts
  they do not see.
- **Truecaller adds message-content analysis.** They have the distribution and crowd data
  in exactly our markets. Most credible non-Meta threat.
- **The local competitor swaps VirusTotal for an LLM.** Cheap and fast. Assume it within
  six months of seeing us. Only the corpus defends against this.
- **Google extends spam protection across RCS.** Will not touch WhatsApp, but erodes the
  SMS half of our cross-channel claim.

## 6. Strategic response

1. **Reposition from "WhatsApp protection" to "cross-channel protection."** Lead with
   SMS + WhatsApp + Messenger together. This is the one thing Meta structurally cannot do.
2. **Prioritise compromised-contact detection.** A named, public gap in the market
   leader's product.
3. **Treat the corpus as the only real moat.** Everything else was commoditised on
   14 August. Resource it accordingly (ADR-0010).
4. **Ship forward-to-check first** to start the corpus immediately (ADR-0014).
5. **Move the B2B2C conversation earlier.** Operators and banks carry the loss and have no
   visibility into the scripts. Meta's feature does not touch that business — it may even
   help validate the problem for those buyers.
6. **Consider the indicator layer as a product in itself.** "Is this number reported?" is
   cross-channel, works for voice, and no platform-native feature provides it.
7. **Verify Meta's rollout status monthly.** Betas stall, narrow or disappear. Do not
   over-correct on a feature that may not reach this market for a year — but do not bet
   against it either.

## 7. Positioning statement (revised)

> For people in Francophone West Africa who receive fraud attempts on WhatsApp, SMS and
> Messenger every week, Dodzi reads the messages you allow it to and tells you — before
> you reply — when someone is trying to scam you, in your language, with the reason.
> It works across every messaging app on your phone, not just one; it catches scams sent
> from accounts you already trust; and it knows the local scripts, from the mobile-money
> "wrong transfer" to the fake customs fee.

## Sources

- [Meta confirms WhatsApp on-device AI Scam Alert beta — Forbes](https://www.forbes.com/sites/daveywinder/2026/08/14/meta-confirms-new-whatsapp-on-device-ai-powered-scam-alert-beta/)
- [WhatsApp is testing a new warning for scam messages — Malwarebytes](https://www.malwarebytes.com/blog/news/2026/08/whatsapp-is-testing-a-new-warning-for-scam-messages)
- [Scam Alert flags scams without breaking encryption — BetaNews](https://betanews.com/article/whatsapp-scam-alert-encryption/)
- [WhatsApp tests Scam Alert feature — Business Standard](https://www.business-standard.com/technology/tech-news/whatsapp-tests-scam-alert-feature-to-flag-fraud-without-reading-your-chats-126081400825_1.html)
- [Bitdefender Scamio](https://www.bitdefender.com/en-us/consumer/scamio)
- [Introducing Norton Genie](https://seekingalpha.com/pr/19408474-introducing-norton-genie-real-time-ai-powered-scam-detection-at-your-fingertips)
- [Best scam detection tools, 2026 review — Malwarebytes](https://www.malwarebytes.com/solutions/best-scam-detection-tools)
- [Top African startups fighting payment fraud](https://www.techinafrica.com/top-6-african-startups-fighting-payment-fraud/)
- [AI fraud detection in African mobile money — Subex](https://www.subex.com/blog/how-ai-and-analytics-are-revolutionizing-fraud-detection-in-mobile-money/)
