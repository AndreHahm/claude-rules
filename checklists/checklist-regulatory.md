---
id: CHK-0019
name: checklist-regulatory
description: Consumer protection and e-commerce, AI compliance, sectoral overlays, topical regulation
categories: [76, 78, 80, 81]
scopes: [frontend, commerce, llm]
always-load: false
triggers: [consumer, checkout, subscription, "ai act", health, financial, dsa]
tags: [compliance]
enforced-by: [hooks/ai-disclosure-checks.py]
version: 1.0.0
---

# Regulatory Checklist

Covers the laws that apply by product type: consumer protection, AI rules, sectoral overlays and topical regulation. Load it for every frontend change, and for commerce and AI features. The routing tables are in [`README.md`](README.md).

## How to Apply

- **Completion gates:** name the regimes that apply to the product, then check their categories.
- **`/review`:** check each applicable item against the diff.
- **`/assessment`:** check the implementation against every regime that applies to the product.

A category whose regime does not apply to the product is skipped, and the reason is stated.

## Categories

### 76. Consumer Protection and E-Commerce

**Applies when:** a frontend change where consumer protection or e-commerce rules apply.

The strictest applicable rule wins, and a rule that exists but is not yet mandatory counts as mandatory.

- [ ] 14-day withdrawal for distance-sale contracts, no questions asked
- [ ] Pre-contractual info displayed: total price (incl. taxes + fees), seller identity, contact, complaint channel
- [ ] Price transparency: total visible on first display
- [ ] Auto-renewal disclosure pre-purchase with affirmative consent
- [ ] Click-to-Cancel: cancellation requires same number of clicks as subscription
- [ ] Fake-review prohibition observed
- [ ] No dark patterns (countdown without genuine deadline, pre-selected upgrades, confusing decline buttons)

**Reference:** [`rules/compliance-defaults.md`](../rules/compliance-defaults.md)

### 78. AI Compliance

**Applies when:** a frontend change where AI features are present.

The strictest applicable rule wins, and a rule that exists but is not yet mandatory counts as mandatory.

- [ ] Every AI feature classified per EU AI Act risk tier
- [ ] EU AI Act Art. 5 prohibitions respected (no social scoring, no emotion recognition in workplace/education, etc.)
- [ ] Visible AI disclosure label on every model-produced user-facing output
- [ ] Chatbot identifies its nature on first interaction
- [ ] Deepfake watermark on generated content depicting real persons
- [ ] Automated decision with legal/significant effect provides human review path + plain-language explanation + appeal
- [ ] Annual bias audit for any automated decision system
- [ ] Training data transparency for large GenAI providers (California AB 2013)

**Reference:** [`rules/compliance-defaults.md`](../rules/compliance-defaults.md)

### 80. Sectoral Overlays

**Applies when:** a frontend change in a sector these overlays cover.

The strictest applicable rule wins, and a rule that exists but is not yet mandatory counts as mandatory.

- [ ] Health: HIPAA + GDPR Art. 9 + LGPD sensitive; BAA with vendors handling PHI; no analytics or marketing pixels on PHI pages
- [ ] Financial: PCI DSS 4.0 client-side script management; PSD2 SCA; GLBA Safeguards
- [ ] Biometric: BIPA-grade written consent + retention schedule everywhere; treated as sensitive
- [ ] Identity/KYC: regulated provider; never store raw ID documents long-term
- [ ] Crypto: MiCA authorization; reserve disclosure; FATF Travel Rule on transfers at or above USD/EUR 1,000
- [ ] Tax: EU VAT OSS/IOSS; US post-Wayfair sales tax; Brazil PIS/COFINS + ISS
- [ ] Whistleblower: anonymous channel; 7-day acknowledgment; 3-month feedback (EU 2019/1937)

**Reference:** [`rules/compliance-defaults.md`](../rules/compliance-defaults.md)

### 81. Topical Regulation

**Applies when:** a frontend change that this topical regulation covers.

The strictest applicable rule wins, and a rule that exists but is not yet mandatory counts as mandatory.

- [ ] DSA: notice-and-action UI, statement of reasons, internal complaint mechanism, recommender transparency
- [ ] NetzDG (Germany social networks 2M+): 24h removal for manifestly unlawful, 7-day for other unlawful, transparency report
- [ ] Government transparency: 15-working-day response window (strictest among FOIA/LAI/Reg 1049/2001)
- [ ] Open data: machine-readable formats (CSV/JSON/RDF); open license; DCAT metadata
- [ ] Election advertising: sponsor identification + targeting criteria disclosure + public ad repository
- [ ] Geolocation truncated when full precision not needed

**Reference:** [`rules/compliance-defaults.md`](../rules/compliance-defaults.md)

## Neighbours

| Concern | Owner |
|---------|-------|
| Privacy and cookies | [`checklist-privacy.md`](checklist-privacy.md) |
| LLM trust boundary | [`checklist-security.md`](checklist-security.md) |

## Related Standards

- [`standards/consumer-protection.md`](../standards/consumer-protection.md): consumer protection and e-commerce
- [`standards/ai-compliance.md`](../standards/ai-compliance.md): AI compliance
- [`standards/sectoral-compliance.md`](../standards/sectoral-compliance.md): sectoral overlays
- [`standards/topical-compliance.md`](../standards/topical-compliance.md): topical regulation
- [`rules/compliance-defaults.md`](../rules/compliance-defaults.md): the compliance defaults behind these categories
