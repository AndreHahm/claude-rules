# infra-pack

Infrastructure and deployment: Docker dependencies, twelve-factor apps, Terraform testing, zero-downtime deploys, and context guards for Docker, kubectl, Terraform workspaces, AWS profiles, and gcloud config.

<!-- BEGIN GENERATED: install -->
## Install

```text
/plugin marketplace add AndreHahm/claude-rules
/plugin install infra-pack@andres-claude-rules
```
<!-- END GENERATED: install -->

## How it runs

Installing this pack adds its rules to the session context at start, runs its hooks through the pack launcher, offers its skills, and ships the standards and other files those cite.

The symlink setup from [`SETUP.md`](../../SETUP.md) covers everything this pack does. When both are active, the setup wins: a hook script or rule file that the setup runs or holds byte for byte loads only from the setup. [`plugins/README.md`](../README.md) explains how packs load and lists their limits.

## What is included

| Kind | Files |
|:-----|:------|
| Rules | [`docker-dependencies.md`](../../rules/docker-dependencies.md) |
| Standards | [`docker-dependencies.md`](../../standards/docker-dependencies.md), [`infrastructure.md`](../../standards/infrastructure.md), [`terraform-testing.md`](../../standards/terraform-testing.md), [`twelve-factor.md`](../../standards/twelve-factor.md), [`zero-downtime-deployments.md`](../../standards/zero-downtime-deployments.md) |
| Hooks | [`docker-context-guard.py`](../../hooks/docker-context-guard.py), [`docker-ephemeral-guard.py`](../../hooks/docker-ephemeral-guard.py), [`dockerfile-compose-quality.py`](../../hooks/dockerfile-compose-quality.py), [`colima-temp-mount-guard.py`](../../hooks/colima-temp-mount-guard.py), [`kubectl-context-guard.py`](../../hooks/kubectl-context-guard.py), [`terraform-workspace-guard.py`](../../hooks/terraform-workspace-guard.py), [`aws-profile-guard.py`](../../hooks/aws-profile-guard.py), [`gcloud-config-guard.py`](../../hooks/gcloud-config-guard.py) |
| Skills | [`deploy`](../../skills/deploy/SKILL.md), [`infra`](../../skills/infra/SKILL.md) |

## Cross-references

- [`security-pack`](../security-pack/README.md) carries container security.
