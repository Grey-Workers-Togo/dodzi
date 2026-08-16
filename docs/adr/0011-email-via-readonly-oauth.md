# ADR-0011 — Email via read-only OAuth APIs, not IMAP passwords

**Status:** accepted
**Date:** 2026-08-15

## Context

Email is the secondary channel (doc 08, week 6). Two integration routes exist:

- **IMAP with the user's credentials** — universal, works with any provider, but requires
  the user to hand over a password or app-password. For a security product, asking users
  to type their email password into your app is indefensible: it trains exactly the
  behaviour we are trying to protect them from.
- **Provider OAuth APIs** — Gmail API and Microsoft Graph, with scoped read-only tokens,
  revocable by the user from their account settings at any time.

There is also a scoping question. Gmail already filters bulk spam competently, so
rebuilding bulk spam detection adds nothing. The gap is **targeted fraud that Gmail
passes**: business-email-compromise style payment redirection, invoice fraud, a
convincing message from a compromised contact, and localised scams whose patterns Google's
filters do not model.

## Decision

- Email integration uses **read-only OAuth** only: Gmail API (`gmail.readonly` or the
  narrower metadata scopes where sufficient) and Microsoft Graph (`Mail.Read`).
- No password or app-password collection, ever. No IMAP in v1.
- Scope is deliberately narrow: detect **targeted fraud Gmail lets through**, not bulk
  spam. Do not compete with the provider's spam filter.
- Email-specific signals that the messaging channels cannot provide are the value add:
  SPF/DKIM/DMARC results, header-path analysis, reply-to vs from mismatch, display-name
  impersonation of a known contact, thread-hijack detection, attachment hash lookup.
- Email analysis runs server-side (there is no device tier for it), so the privacy posture
  differs from the app's and must be disclosed separately and plainly.
- Never submit a full `.eml` to VirusTotal or any third-party scanner — attachment hashes
  and URLs only (doc 07 §6).

## Consequences

**Positive**

- No credential handling, so no credential-breach exposure and no contradiction of the
  product's own advice.
- User can revoke access from Google/Microsoft directly, which is a strong trust signal.
- Rich authentication signals unavailable on messaging channels genuinely improve
  detection quality for the cases we target.
- Restricted-scope Google verification is achievable for a security use case with a clear
  purpose.

**Negative**

- Covers Gmail and Outlook only. Users on other providers get nothing in v1.
- Google's restricted-scope verification requires a security assessment and takes real
  time and money — start it early if email matters, or narrow to metadata scopes.
- Server-side processing of email content is a different privacy story from the app's
  on-device model, and marketing must not blur the two.
- Polling versus push (Gmail watch / Graph subscriptions) adds operational complexity.

## Alternatives rejected

| Alternative | Why rejected |
|---|---|
| IMAP with app passwords | Trains the exact behaviour we warn against; credential-breach liability |
| Local mail-client plugin | Tiny addressable audience in this market |
| Browser extension over webmail | Fragile against UI changes; extension permissions are their own review problem |
| Full bulk-spam replacement | Gmail already does this well; no differentiated value |
