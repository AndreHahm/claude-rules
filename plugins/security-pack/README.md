# security-pack

Application and agent security: secrets management, authentication, MCP and container security, secret scanning, env file and dangerous command guards, and prompt injection scanning on reads.

## Status

**Not installable yet.** Installing this plugin from the marketplace loads no rules, standards, hooks, agents or skills, because Claude Code does not read the `metadata` key. Use the full setup from [`SETUP.md`](../../SETUP.md) until the packs ship their files.

**Skeleton.** The manifest at [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) lists the files this plugin would distribute under its `metadata` key. The files still live in the top-level config tree, so this folder holds only the manifest and this README.

## What is included

| Kind | Files |
|:-----|:------|
| Rules | [`security.md`](../../rules/security.md) |
| Standards | [`security.md`](../../standards/security.md), [`secrets-management.md`](../../standards/secrets-management.md), [`authentication.md`](../../standards/authentication.md), [`mcp-security.md`](../../standards/mcp-security.md), [`container-security.md`](../../standards/container-security.md) |
| Hooks | [`secret-scanner.py`](../../hooks/secret-scanner.py), [`env-file-guard.py`](../../hooks/env-file-guard.py), [`dangerous-command-blocker.py`](../../hooks/dangerous-command-blocker.py), [`read-injection-scanner.py`](../../hooks/read-injection-scanner.py), [`internal-config-leakage.py`](../../hooks/internal-config-leakage.py), [`private-terms-guard.py`](../../hooks/private-terms-guard.py) |
| Agents | [`red-team.md`](../../agents/red-team.md) |
| Skills | [`audit`](../../skills/audit/SKILL.md) |

## Migration plan

When the flat-to-plugin migration ships:

1. Move the files listed under `metadata` in [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) into this directory under matching subpaths.
2. Update the top-level rule loader to discover via the plugin manifest.
3. Register the moved hooks in `hooks/hooks.json`, and point the manifest's `agents` and `skills` fields at the moved files with `./` paths.
4. Remove `status` from `metadata`. The version stays as release-please writes it.

## Cross-references

- [`compliance-pack`](../compliance-pack/README.md) carries the cybersecurity baseline for regulated obligations such as TLS, CSP, passwords, and breach notification.
