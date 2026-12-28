# security-pack

Application and agent security: secrets management, authentication, MCP and container security, secret scanning, env file and dangerous command guards, and prompt injection scanning on reads.

<!-- BEGIN GENERATED: install -->
## Install

```text
/plugin marketplace add AndreHahm/claude-rules
/plugin install security-pack@andres-claude-rules
```

These hooks need the full setup and stay inactive in this pack:

- [`hooks/private-terms-guard.py`](hooks/private-terms-guard.py) finds files outside [`hooks/`](hooks/) through its own location.
<!-- END GENERATED: install -->

## How it runs

Installing this pack adds its rules to the session context at start, runs its hooks through the pack launcher, offers its agents and skills, and ships the standards and other files those cite.

The symlink setup from [`SETUP.md`](../../SETUP.md) covers everything this pack does. When both are active, the setup wins: a hook script or rule file that the setup runs or holds byte for byte loads only from the setup. [`plugins/README.md`](../README.md) explains how packs load and lists their limits.

## What is included

| Kind | Files |
|:-----|:------|
| Rules | [`security.md`](../../rules/security.md) |
| Standards | [`security.md`](../../standards/security.md), [`secrets-management.md`](../../standards/secrets-management.md), [`authentication.md`](../../standards/authentication.md), [`mcp-security.md`](../../standards/mcp-security.md), [`container-security.md`](../../standards/container-security.md) |
| Hooks | [`secret-scanner.py`](../../hooks/secret-scanner.py), [`env-file-guard.py`](../../hooks/env-file-guard.py), [`dangerous-command-blocker.py`](../../hooks/dangerous-command-blocker.py), [`read-injection-scanner.py`](../../hooks/read-injection-scanner.py), [`internal-config-leakage.py`](../../hooks/internal-config-leakage.py), [`private-terms-guard.py`](../../hooks/private-terms-guard.py) |
| Agents | [`red-team.md`](../../agents/red-team.md) |
| Skills | [`audit`](../../skills/audit/SKILL.md) |

## Cross-references

- [`compliance-pack`](../compliance-pack/README.md) carries the cybersecurity baseline for regulated obligations such as TLS, CSP, passwords, and breach notification.
