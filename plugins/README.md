# Plugins

Planned bundles of files from this config, listed in the marketplace manifest [`.claude-plugin/marketplace.json`](../.claude-plugin/marketplace.json). Each plugin has its own README.

**None of them is installable yet.** Installing one from the marketplace loads nothing, because each manifest lists its files under `metadata`, which Claude Code does not read. Use the full setup from [`SETUP.md`](../SETUP.md) instead.

| Plugin | What it bundles |
|:-------|:----------------|
| [`compliance-pack`](compliance-pack/README.md) | GDPR-grade privacy, WCAG 2.2 AA+ accessibility, ePrivacy cookies, cybersecurity, anti-spam, and AI compliance defaults |
| [`ts-strictness-pack`](ts-strictness-pack/README.md) | Maximum TypeScript strictness: immutability by default, branded types, ORM migration parity, and a mutation blocker |
| [`writing-pack`](writing-pack/README.md) | Prose discipline: anti-slop structure bans, writing precision, normative keywords, tone, and no AI attribution |
| [`git-delivery-pack`](git-delivery-pack/README.md) | Branch model, conventional commits, changelog, author identity, PR comment discipline, and merge and force-push guards |
| [`security-pack`](security-pack/README.md) | Secrets management, authentication, MCP and container security, secret scanning, and prompt injection scanning |
| [`verification-pack`](verification-pack/README.md) | Verification and completion gates, found-fix scope, the render gate, the TDD gate, and test isolation |
| [`infra-pack`](infra-pack/README.md) | Docker, twelve-factor, Terraform testing, zero-downtime deploys, and context guards for cloud and cluster CLIs |
| [`knowledge-vault-pack`](knowledge-vault-pack/README.md) | The second-brain vault as the memory source of truth: notes, superseding, glossaries, and the vault hooks |
| [`python-pack`](python-pack/README.md) | The Python language rule and standard, and the mutation guard for Python sources |

Each plugin's `.claude-plugin/plugin.json` lists the files it distributes under its `metadata` key, which Claude Code does not read. Those files still live in the top-level config tree, so a plugin folder holds only its manifest and README. Keep the list out of the `hooks`, `agents`, and `skills` fields until the files move: Claude Code loads those fields, and `claude plugin validate` fails a path that is missing from the plugin folder.

A release writes one version into the marketplace manifest and every plugin manifest through the `extra-files` list in [`release-please-config.json`](../release-please-config.json). [`validate-release-config.py`](../.github/scripts/validate-release-config.py) fails CI when any of them differs from the current version: the released version in [`.release-please-manifest.json`](../.release-please-manifest.json), or `initial-version` before the first release. It also fails when a plugin manifest in this folder is missing from that list, so a new plugin needs its own `extra-files` entry.
