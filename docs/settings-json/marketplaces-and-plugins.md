# Marketplaces and Plugins

**TL;DR:** [`settings.json`](../../settings.json) registers one extra plugin marketplace, `aseprite-ai-artist`, and enables two plugins: `aseprite` from that marketplace and the built-in `cc-plugin-you-should-know`. The repository's own marketplace, `andres-claude-rules`, is not registered here. Its nine plugins are planned for installing parts of this config elsewhere and are not installable yet, and a full install through the setup script already has all of their files.

## Registered Marketplaces

`extraKnownMarketplaces` maps a marketplace name to its source. Claude Code registers every marketplace in this list that it does not know yet, so nobody has to add it by hand.

| Name | Source | What it offers |
|:-----|:-------|:---------------|
| `aseprite-ai-artist` | GitHub, `with-pebbly/aseprite-ai-artist` | One plugin, `aseprite`, that draws pixel art in a live Aseprite window through MCP, with pixel-art rules, `/aseprite:*` skills and review, palette, rig and animation agents |

Registering a marketplace only makes its plugins available. Each plugin is installed and turned on separately.

## Enabled Plugins

`enabledPlugins` maps a plugin ID, written as `plugin-name@marketplace-name`, to `true` or `false`. A plugin with no entry stays off.

| Plugin ID | Origin | Notes |
|:----------|:-------|:------|
| `aseprite@aseprite-ai-artist` | The marketplace above | Takes effect once the plugin is installed. Without Aseprite on the machine its MCP tools have nothing to connect to |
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

None of the nine plugins is installable yet. The commands below add the marketplace and install a plugin, but the plugin loads nothing:

```bash
claude plugin marketplace add AndreHahm/claude-rules
claude plugin install writing-pack@andres-claude-rules
```

Each plugin manifest lists its files under `metadata`, which Claude Code does not read, so installing a plugin today registers its manifest and README but no rules or hooks. [`plugins/README.md`](../../plugins/README.md) explains why the file lists stay out of the fields Claude Code loads.
