# 06 — Threat Model

**Status:** draft v1 · **Date:** 2026-08-15

---

## 0. The uncomfortable framing

We are building an app whose core permission lets it **read every notification on the
device** — messages, banking alerts, OTP codes. That is, functionally, the same
capability as the most valuable class of Android spyware.

This has two consequences:

1. We are a high-value target. Compromising our update channel or our backend gives an
   attacker a mass surveillance capability across the user base.
2. We must be *provably* trustworthy, not merely honest. On-device analysis, no message
   persistence server-side, signed rulesets, and an open description of what leaves the
   phone are not nice-to-haves; they are the licence to operate.

## 1. Assets

| Asset | Why it matters |
|---|---|
| Message content on device | Contains OTPs, banking alerts, private conversation |
| Notification-read capability | The spyware-equivalent capability itself |
| Ruleset / model update channel | Code-adjacent; a malicious bundle changes behaviour on every device |
| Shared indicator list | Poisoning it causes mass false positives or blinds detection |
| Regional corpus | The moat; also contains real (redacted) victim messages |
| Backend credentials, VT API key | Cost and reputational abuse |
| User identity mapping | Linking a person to the numbers that contacted them |

## 2. Adversaries

| Adversary | Capability | Goal |
|---|---|---|
| **Scammer (primary)** | Can install the app, iterate messages freely | Craft messages that pass; discredit the product |
| Organised fraud ring | Bulk numbers, wallets, template generation, many devices | Evade at scale; poison indicators |
| Opportunistic attacker | Standard web attacks | Backend compromise, data theft |
| Malicious insider | Repo + prod access | Exfiltrate corpus; ship a backdoored ruleset |
| Abusive partner / stalker | Physical device access | Repurpose the app to surveil a victim's messages |
| State-level actor | Legal compulsion, network position | Access message content or user mapping |

The **abusive partner** case deserves specific attention: a "family protection" feature
that lets one account watch another's messages is a stalkerware feature with a nicer
name. Design constraints in §6.

## 3. STRIDE on the main flows

### Capture (device)

| Threat | Vector | Mitigation |
|---|---|---|
| Information disclosure | Another app reads our Room DB | SQLCipher; `android:allowBackup="false"`; no external storage; no message text in logs (enforced by a CI lint rule) |
| Elevation | Malicious app impersonates our notification service | Standard Android isolation; verify our own package signature at runtime |
| Tampering | User-space hooking (Xposed/Frida) on rooted devices | Play Integrity attestation for server calls; degrade rather than block — many legitimate users in this market run rooted or custom ROMs |
| Repudiation | Dispute over what was captured | Local, user-visible audit log of every app grant and every escalation |

### Escalation (device → backend)

| Threat | Vector | Mitigation |
|---|---|---|
| Information disclosure | Unredacted PII sent to cloud | Redactor is a tested component; server-side `422` on redaction failure; sampling audit in staging only |
| MITM | Hostile network | TLS 1.3 + certificate pinning with a backup pin and a documented rotation path |
| Spoofing | Fake clients spamming `/analyze` | Device attestation, per-device tokens, rate limits |
| DoS / cost | Bulk escalation to burn the VT quota | Hard per-device quotas; per-URL global cache; circuit breaker on upstream spend |

### Update channel

| Threat | Vector | Mitigation |
|---|---|---|
| Tampering | Malicious ruleset/model pushed | ed25519 signature verified on device against a pinned key; key stored in an HSM/KMS, two-person release approval; staged rollout with automatic rollback on crash/FP spike |
| Downgrade | Replay of an old vulnerable ruleset | Monotonic version counter enforced on device |

### Shared intelligence

| Threat | Vector | Mitigation |
|---|---|---|
| Poisoning (false positives) | Ring reports a bank's real number as a scam | Reputation-weighted votes; N independent confirmations from distinct users/devices/networks; protected-entity allowlist (operators, banks, emergency numbers) that can never be auto-promoted |
| Poisoning (blinding) | Mass "legit" votes on a live campaign | Demotion requires higher evidence than promotion; anomaly detection on vote velocity |
| Privacy leak | Indicator list reveals who contacted whom | Indicators are hashed and only ever promoted from user-*reported* messages, never from passive analysis |

## 4. Adversarial ML — the scammer's own workflow

Assume a competent scammer does this: install the app, send themselves candidate
messages, keep the ones that show green. Our job is to make that loop slow and low-signal.

- **Never expose the numeric score or full reason list** through any programmatic
  interface. The UI shows at most three reasons; the API returns them only to
  attested devices under rate limits.
- **Randomised thresholds** in a narrow band per install so a probe result does not
  generalise across the user base.
- **Delay learning from evasion:** when a message scores just below threshold but shares
  a template fingerprint with confirmed scams, log it for review rather than passing it
  silently.
- **Mutation harness in CI:** every rule is tested against automatically generated
  variants (homoglyphs, spacing, diacritic stripping, synonym swap, French↔Ewe mixing).
  A rule that dies under trivial mutation does not ship.
- **Expect ~8-week ruleset decay.** Budget continuous corpus refresh as an operating cost,
  not a project.

## 5. Backend

Standard, but non-negotiable for this product:

- No message bodies in logs, ever. Structured logging with an allowlist of fields.
- Secrets in a managed store; VT key scoped and rotated; per-service credentials.
- Postgres encrypted at rest; backups encrypted and restore-tested quarterly.
- Admin access to the corpus behind SSO + MFA, every read audited.
- Dependency scanning and SBOM in CI; container images pinned by digest.

## 6. Anti-stalkerware constraints (binding on the "family protection" feature)

If we ship monitoring of another person's device, it must satisfy **all** of:

1. The monitored person completes consent on their own device — not the payer's.
2. A persistent, non-dismissible notification on the monitored device states that
   monitoring is active and by whom.
3. The monitored person can revoke unilaterally, instantly, without the payer's approval.
4. The watcher sees **verdicts only** — never message content, never sender identities.
5. Revocation is not silently reversible; re-enabling requires fresh consent.

If any of these cannot be met, the feature does not ship. This is also a Play policy
requirement, not just an ethical one.

## 7. Legal compulsion

We should be able to answer a lawful demand truthfully with: *we do not hold message
content, we cannot reconstruct conversations, and per-user sender hashes are salted with
a key we do not possess.* That answer only stays true if
[ADR-0005](adr/0005-no-server-side-message-persistence.md) is never quietly relaxed for
convenience. Any PR that adds a message-body column requires an ADR superseding it.

## 8. Residual risks accepted for MVP

| Risk | Why accepted | Revisit |
|---|---|---|
| Rooted-device tampering | Blocking rooted devices would exclude a meaningful share of the target market | Post-beta |
| Notification text truncated by the OS for long messages | Platform behaviour; partial text still yields most signals | Measure impact in beta |
| No iOS coverage | Platform makes it impossible | If Apple ever exposes an equivalent API |
| Voice/call scams uncovered | Out of v1 scope, large gap | v2 |
