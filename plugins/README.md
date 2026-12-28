# Plugins

Nine packs, each one slice of this config, listed in the marketplace manifest [`.claude-plugin/marketplace.json`](../.claude-plugin/marketplace.json). Each pack has its own README.

```text
/plugin marketplace add AndreHahm/claude-rules
/plugin install writing-pack@andres-claude-rules
```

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

## What a pack loads

- **Rules.** A `SessionStart` hook, [`pack_rules.py`](../hooks/_lib/pack_rules.py), adds the rule files named in the pack's `metadata` list to the session context. [`rules/parts.json`](python-pack/rules/parts.json) splits them into parts of at most 10,000 characters. A part over that cap loads nothing and prints a warning. Any other rule file in the pack ships only because a loaded file cites it, and does not load.
- **Hooks.** [`hooks/hooks.json`](python-pack/hooks/hooks.json) registers each hook through [`pack_launch.py`](../hooks/_lib/pack_launch.py), which runs the pack's copy of the script.
- **Agents and skills.** They sit in the pack's own agent and skill folders, where Claude Code finds them.
- **Commands.** Files in the pack's `bin/` folder are on the Bash tool's `PATH` while the pack is enabled.
- **Reference files.** The standards, checklists and examples that the rules and hooks cite ship as plain files.

## Packs next to the full setup

The symlink setup from [`SETUP.md`](../SETUP.md) covers everything a pack does. When both are active, the setup wins:

- The launcher skips a pack hook when the setup's [`settings.json`](../settings.json) runs the identical script, with the same arguments, for the same event and matcher. It records the skip as `defer` in the audit log.
- The rule injector skips each rule file whose copy in the setup is byte-identical.

A pack hook or rule that differs from the setup's copy still runs, so an older setup never silences a newer pack.

## Limits

- A language rule such as [`rules/lang/python.md`](../rules/lang/python.md) loads in every session inside a pack. The `paths` filter in its frontmatter works only in the full setup.
- A pack cannot set permissions, `env` or the model. Those stay in the setup's [`settings.json`](../settings.json).
- Reference files link to GitHub for anything outside the pack. Inside a pack, a hook that cites a file the pack does not ship prints its GitHub URL.
- The bypass command is `claude-rules-bypass` inside a pack, from the pack's `bin/` folder.
- Packs with a `bin/` folder install in Claude Code only. claude.ai and Cowork refuse a plugin that has a `bin/` folder at its root.
- A few hooks need the full setup and stay inactive in a pack. The generated install block in each pack README lists them.

## Generated, not edited

[`generate-plugins.py`](../.github/scripts/generate-plugins.py) writes every pack from the repository. The `metadata` lists in each `.claude-plugin/plugin.json` are its input: the files to copy, to which it adds the modules they import and the files they cite directly. A Python script that ships because a file cites it brings along the modules it imports from its own folder, so the copy runs. Claude Code ignores the `metadata` key. Edit the source files and the `metadata` lists, then run `make plugins`. The generator fails when two packs list the same rule file, so installing two packs never loads one rule twice. Only the hand-written part of each pack README, outside the generated install block, is edited in place. So is the manifest folder of each pack, which holds the manifest and the pack's placeholder `icon.png`. The manifest's `icon` field points at that image. Only Anthropic's plugin directory reads it, for the pack's listing, and Claude Code ignores it. The manifest's `network.hosts` field lists the hosts the pack's own hooks and skills reach. A host that a skill reaches on behalf of the project, such as the cloud a deploy targets, is not listed. The field only declares the hosts: `claude plugin validate` prints them, and it does not allow or block any host.

CI fails when a pack is stale or invalid. `make plugins-check` compares the committed packs with a fresh build, and `make plugins-validate` runs `claude plugin validate --strict` on the marketplace and every pack.

A release writes one version into the marketplace manifest and every plugin manifest through the `extra-files` list in [`release-please-config.json`](../release-please-config.json). [`validate-release-config.py`](../.github/scripts/validate-release-config.py) fails CI when any of them differs from the current version: the released version in [`.release-please-manifest.json`](../.release-please-manifest.json), or `initial-version` before the first release. It also fails when a plugin manifest in this folder is missing from that list, so a new plugin needs its own `extra-files` entry.
