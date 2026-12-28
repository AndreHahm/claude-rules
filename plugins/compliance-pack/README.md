# compliance-pack

GDPR-grade privacy, WCAG 2.2 AA+ accessibility, ePrivacy cookies, cybersecurity, anti-spam, and AI compliance defaults in one pack.

<!-- BEGIN GENERATED: install -->
## Install

```text
/plugin marketplace add AndreHahm/claude-rules
/plugin install compliance-pack@andres-claude-rules
```
<!-- END GENERATED: install -->

## How it runs

Installing this pack adds its rules to the session context at start, runs its hooks through the pack launcher, offers its agents, and ships the standards and other files those cite.

The symlink setup from [`SETUP.md`](../../SETUP.md) covers everything this pack does. When both are active, the setup wins: a hook script or rule file that the setup runs or holds byte for byte loads only from the setup. [`plugins/README.md`](../README.md) explains how packs load and lists their limits.

## Policy

Two master rules govern every file in this bundle:

1. **Strictest applicable rule wins.** When two valid compliance rules conflict, the stricter applies.
2. **Existing rules are respected even when not yet mandatory.** A published standard or law is treated as if in force, regardless of effective date.

## What is included

The pack ships its own copies under [`rules/`](rules/), [`standards/`](standards/), [`hooks/`](hooks/), [`checklists/`](checklists/) and [`agents/`](agents/). The `metadata` lists in [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) name the files it starts from. Domains covered:

| Domain | Coverage |
|---|---|
| Accessibility | WCAG 2.2 AA mandatory, AAA where feasible; EN 301 549; mobile clauses |
| Privacy | GDPR + LGPD + CCPA family + PIPEDA + Quebec Law 25 |
| Cookies | ePrivacy opt-in default; reject-all parity; categorized consent |
| Cybersecurity | TLS 1.3, nonce-based CSP, NIST 800-63B passwords, MFA, breach notification timelines |
| Anti-spam | Opt-in everywhere; one-click unsubscribe; suppression list discipline |
| AI compliance | EU AI Act risk tiers, disclosure labels, deepfake watermarking, automated-decision rights |
| Children | UK Children's Code + California AADC + COPPA + GDPR Art. 8 + LGPD Art. 14 |
| Consumer | EU CRD 14-day withdrawal; Brazil CDC; FTC Click-to-Cancel; fake-review prohibition |

## Disclaimer

The compliance standards are technical defaults aligned with the laws referenced. They are not legal advice. A project owner consults counsel for jurisdiction-specific application.
