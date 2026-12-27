---
id: CHK-0018
name: checklist-privacy
description: Privacy and data protection, cookies and ePrivacy, children's privacy, anti-spam and marketing
categories: [73, 74, 77, 79]
scopes: [personal-data, frontend]
always-load: false
triggers: [privacy, gdpr, consent, cookie, children, marketing, email]
tags: [privacy, compliance]
enforced-by: [hooks/privacy-leakage-checks.py]
version: 1.0.0
---

# Privacy Checklist

Covers personal data and the law around it: data protection, cookies, children's privacy and marketing messages. Load it for every frontend change and any change that handles data about a person. The routing tables are in [`README.md`](README.md).

## How to Apply

- **Completion gates:** check every new field, log line, cookie and message that touches personal data.
- **`/review`:** check each item against the diff.
- **`/assessment`:** check the lawful basis, consent records and retention of the implementation.

Category 77 is skipped when no user can be under 18. Category 79 is skipped when no communication is sent.

## Categories

### 73. Privacy and Data Protection

**Applies when:** every frontend change. GDPR is the default grade.

The strictest applicable rule wins, and a rule that exists but is not yet mandatory counts as mandatory.

- [ ] Every processing activity has a documented lawful basis
- [ ] Consent is opt-in, granular, withdrawable as easily as granted; no pre-ticked boxes, no bundled consents
- [ ] DSAR endpoint exists; window 30 days max
- [ ] Erasure is truly gone or irreversibly anonymized; soft delete with `isDeleted` flag rejected
- [ ] Breach notification window observed: 72h external + 4 business days SEC for reporting entities
- [ ] Retention default 24 months operational; longer only with explicit legal hold
- [ ] DPO designated; DPIA triggered by profiling, sensitive data, monitoring, ADM, child data, biometric, geolocation
- [ ] International transfers use SCCs or BCRs or adequacy; multi-region with EU data primary in EU
- [ ] Pseudonymous data treated as personal data
- [ ] Sensitive data union of all jurisdictions applied: encryption + access logging + separate consent
- [ ] Personal data not logged; identifiers only
- [ ] Personal data not in URLs, query parameters, or error messages

**Reference:** [`rules/compliance-defaults.md`](../rules/compliance-defaults.md)

### 74. Cookies and ePrivacy

**Applies when:** every frontend change.

The strictest applicable rule wins, and a rule that exists but is not yet mandatory counts as mandatory.

- [ ] Cookie banner shows essential-only by default; non-essential requires explicit affirmative action
- [ ] Reject-all parity with accept-all (same number of clicks)
- [ ] Granular categories: strictly necessary, functional, analytics, marketing, personalization
- [ ] No pre-ticked boxes; no cookie walls; one-click withdrawal
- [ ] Banner is keyboard-operable, focus-trapped, ESC closes (default reject)
- [ ] Consent record kept per user with timestamp, text version, categories, source
- [ ] CCPA "Do Not Sell or Share My Personal Information" link in footer

**Reference:** [`rules/compliance-defaults.md`](../rules/compliance-defaults.md)

### 77. Children's Privacy

**Applies when:** a frontend change where users may be under 18.

The strictest applicable rule wins, and a rule that exists but is not yet mandatory counts as mandatory.

- [ ] Behavioral profiling and advertising disabled for under-18
- [ ] High-privacy default for under-18 (no behavioral profiling, no targeted ads, geolocation off, profile not public)
- [ ] Age verification proportional to risk; ID upload only when legally required
- [ ] Verifiable parental consent under 13 (COPPA acceptable method documented)
- [ ] No streak counts, "active now", or other nudge techniques for under-18
- [ ] Plain-language age-appropriate transparency notice

**Reference:** [`rules/compliance-defaults.md`](../rules/compliance-defaults.md)

### 79. Anti-Spam and Marketing

**Applies when:** a frontend change that sends communications.

The strictest applicable rule wins, and a rule that exists but is not yet mandatory counts as mandatory.

- [ ] Marketing opt-in everywhere (GDPR + CASL + LGPD); CAN-SPAM opt-out treated as floor only
- [ ] One-click unsubscribe + List-Unsubscribe header (RFC 8058)
- [ ] Identity disclosure (legal name + physical address) in every commercial email
- [ ] Accurate subject lines; no clickbait; no "Re:"/"Fwd:" abuse
- [ ] Transactional vs marketing separation; > ~20% marketing content makes transactional become marketing
- [ ] Suppression list permanent; re-imports re-apply suppression
- [ ] Frequency cap respected

**Reference:** [`rules/compliance-defaults.md`](../rules/compliance-defaults.md)

## Neighbours

| Concern | Owner |
|---------|-------|
| Consumer protection, AI and sectoral rules | [`checklist-regulatory.md`](checklist-regulatory.md) |
| Accessibility | [`checklist-frontend.md`](checklist-frontend.md) |
| Audit trail | [`checklist-licensing-audit.md`](checklist-licensing-audit.md) |

## Related Standards

- [`standards/privacy.md`](../standards/privacy.md): the privacy standard
- [`standards/privacy-engineering.md`](../standards/privacy-engineering.md): privacy engineering practice
- [`standards/cookies-eprivacy.md`](../standards/cookies-eprivacy.md): cookies and ePrivacy
- [`standards/children-privacy.md`](../standards/children-privacy.md): children's privacy
- [`standards/marketing-compliance.md`](../standards/marketing-compliance.md): anti-spam and marketing
