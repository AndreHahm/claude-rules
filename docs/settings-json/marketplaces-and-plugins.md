# Marketplaces and Plugins

**TL;DR:** [`settings.json`](../../settings.json) registers one extra plugin marketplace, `codacy`, and enables two plugins: `codacy-skills` from that marketplace and the built-in `cc-plugin-you-should-know`. The repository's own marketplace, `andres-claude-rules`, is not registered here. Its nine plugins install one part of this config each, and a full install through the setup script already covers all of them.

## Registered Marketplaces

`extraKnownMarketplaces` maps a marketplace name to its source. Claude Code registers every marketplace in this list that it does not know yet, so nobody has to add it by hand.

| Name | Source | What it offers |
|:-----|:-------|:---------------|
| `codacy` | GitHub, `codacy/codacy-skills` | One plugin, `codacy-skills`, with skills that run the Codacy Analysis CLI locally, query Codacy Cloud, add Codacy data to a pull request review, tune the Codacy configuration and set up coverage upload |

Registering a marketplace only makes its plugins available. Each plugin is installed and turned on separately. A marketplace only one person needs does not belong here. To add one for a single project, run `claude plugin marketplace add <owner>/<repo> --scope local` in that project. The default scope, `user`, writes to `$HOME/.claude/settings.json`, which the setup links to the clone's [`settings.json`](../../settings.json), so it would change a tracked file.

## Enabled Plugins

`enabledPlugins` maps a plugin ID, written as `plugin-name@marketplace-name`, to `true` or `false`. A plugin with no entry stays off.

| Plugin ID | Origin | Notes |
|:----------|:-------|:------|
| `codacy-skills@codacy` | The marketplace above | Takes effect once the plugin is installed. Its skills call the `codacy` and `codacy-analysis` CLIs, which are installed separately and share one login in `~/.codacy/credentials` |
| `cc-plugin-you-should-know@builtin` | Built into Claude Code, marked by the `@builtin` suffix | Not in the built-in list that `claude plugin list` prints for Claude Code 2.1.353, so the entry has no effect on that version |

To see what is installed and enabled, and from which scope:

```bash
claude plugin list
claude plugin marketplace list
```

In a session, `/plugin` opens the same view.

## This Repository's Marketplace

[`.claude-plugin/marketplace.json`](../../.claude-plugin/marketplace.json) publishes `andres-claude-rules` with nine plugins, such as `writing-pack`, `security-pack` and `python-pack`. [`plugins/README.md`](../../plugins/README.md) lists all nine and what each one bundles.

The marketplace serves a different purpose than the setup script. The setup script links the whole clone into `$HOME/.claude`, so every rule, standard, skill and hook is already active. The plugins let someone take one area, such as the prose rules, without the rest. For that reason [`settings.json`](../../settings.json) neither registers this marketplace nor enables its plugins.

To install one plugin outside the setup:

```bash
claude plugin marketplace add AndreHahm/claude-rules
claude plugin install writing-pack@andres-claude-rules
```

In a session, the same two steps are `/plugin marketplace add AndreHahm/claude-rules` and `/plugin install writing-pack@andres-claude-rules`.

When a plugin and the setup are both active, the setup wins. A plugin hook stays silent when the setup's [`settings.json`](../../settings.json) runs the identical script for the same event, and a plugin rule stays out of the context when the setup holds an identical copy. [`plugins/README.md`](../../plugins/README.md) explains how a plugin loads its rules and hooks, and lists what a plugin cannot do, such as setting permissions.

### How the plugins are built

Each plugin folder is generated, not written by hand. [`generate-plugins.py`](../../.github/scripts/generate-plugins.py) reads the `metadata` lists in each `plugins/<name>/.claude-plugin/plugin.json` and copies those files, the modules they import and the files they cite into the plugin folder. It also writes the plugin's `hooks/hooks.json` and the install block of its README. Claude Code ignores the `metadata` key.

Two checks guard the plugins, both part of `make validate` and the CI Lint job:

| Check | What it fails on |
|:------|:-----------------|
| `make plugins-check` | A committed plugin that differs from a fresh build, byte for byte or by executable bit |
| `make plugins-validate` | Any error or warning from `claude plugin validate --strict` on the marketplace or a plugin |

`make plugins-validate` runs the `claude` pinned in [`package.json`](../../package.json), with a throwaway `HOME`, because the validator writes `.claude.json` there. It needs no login or API key.
