# Compliance Defaults

**Rule-ID:** RUL-0021

Two policy locks bind every frontend task and override any laxer project convention:

1. **Strictest applicable rule wins.** When two valid compliance rules conflict, apply the stricter one.
2. **Existing rules count as in force.** A published standard, regulation, or law applies even before its effective date and outside the project's current jurisdictions.

Always loaded for UI work: [accessibility](https://github.com/AndreHahm/claude-rules/blob/main/standards/accessibility-defaults.md), [privacy](https://github.com/AndreHahm/claude-rules/blob/main/standards/privacy-defaults.md), [cookies](https://github.com/AndreHahm/claude-rules/blob/main/standards/cookie-discipline.md), [cybersecurity](https://github.com/AndreHahm/claude-rules/blob/main/standards/cybersecurity-defaults.md), [consumer](https://github.com/AndreHahm/claude-rules/blob/main/standards/consumer-defaults.md).

Loaded on keyword match: [children](https://github.com/AndreHahm/claude-rules/blob/main/standards/children-privacy-defaults.md), [AI](https://github.com/AndreHahm/claude-rules/blob/main/standards/ai-compliance-defaults.md), [anti-spam](https://github.com/AndreHahm/claude-rules/blob/main/standards/anti-spam-defaults.md), [sectoral](https://github.com/AndreHahm/claude-rules/blob/main/standards/sectoral-compliance.md), [topical](https://github.com/AndreHahm/claude-rules/blob/main/standards/topical-compliance.md).

Full rule, locked targets, and rationale: [`standards/compliance-defaults.md`](https://github.com/AndreHahm/claude-rules/blob/main/standards/compliance-defaults.md). Read it before any UI task that touches a compliance domain or a locked target.
