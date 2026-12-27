# infra-pack

Infrastructure and deployment: Docker dependencies, twelve-factor apps, Terraform testing, zero-downtime deploys, and context guards for Docker, kubectl, Terraform workspaces, AWS profiles, and gcloud config.

## Status

**Not installable yet.** Installing this plugin from the marketplace loads no rules, standards, hooks, agents or skills, because Claude Code does not read the `metadata` key. Use the full setup from [`SETUP.md`](../../SETUP.md) until the packs ship their files.

**Skeleton.** The manifest at [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) lists the files this plugin would distribute under its `metadata` key. The files still live in the top-level config tree, so this folder holds only the manifest and this README.

## What is included

| Kind | Files |
|:-----|:------|
| Rules | [`docker-dependencies.md`](../../rules/docker-dependencies.md) |
| Standards | [`docker-dependencies.md`](../../standards/docker-dependencies.md), [`infrastructure.md`](../../standards/infrastructure.md), [`terraform-testing.md`](../../standards/terraform-testing.md), [`twelve-factor.md`](../../standards/twelve-factor.md), [`zero-downtime-deployments.md`](../../standards/zero-downtime-deployments.md) |
| Hooks | [`docker-context-guard.py`](../../hooks/docker-context-guard.py), [`docker-ephemeral-guard.py`](../../hooks/docker-ephemeral-guard.py), [`dockerfile-compose-quality.py`](../../hooks/dockerfile-compose-quality.py), [`colima-temp-mount-guard.py`](../../hooks/colima-temp-mount-guard.py), [`kubectl-context-guard.py`](../../hooks/kubectl-context-guard.py), [`terraform-workspace-guard.py`](../../hooks/terraform-workspace-guard.py), [`aws-profile-guard.py`](../../hooks/aws-profile-guard.py), [`gcloud-config-guard.py`](../../hooks/gcloud-config-guard.py) |
| Skills | [`deploy`](../../skills/deploy/SKILL.md), [`infra`](../../skills/infra/SKILL.md) |

## Migration plan

When the flat-to-plugin migration ships:

1. Move the files listed under `metadata` in [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) into this directory under matching subpaths.
2. Update the top-level rule loader to discover via the plugin manifest.
3. Register the moved hooks in `hooks/hooks.json`, and point the manifest's `agents` and `skills` fields at the moved files with `./` paths.
4. Remove `status` from `metadata`. The version stays as release-please writes it.

## Cross-references

- [`security-pack`](../security-pack/README.md) carries container security.
