# writing-pack

Prose discipline for docs, commits, and pull requests: structural anti-slop bans, writing precision, normative keywords, tone, banned phrases and characters, and no AI attribution or process language.

## Status

**Not installable yet.** Installing this plugin from the marketplace loads no rules, standards, hooks, agents or skills, because Claude Code does not read the `metadata` key. Use the full setup from [`SETUP.md`](../../SETUP.md) until the packs ship their files.

**Skeleton.** The manifest at [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) lists the files this plugin would distribute under its `metadata` key. The files still live in the top-level config tree, so this folder holds only the manifest and this README.

## What is included

| Kind | Files |
|:-----|:------|
| Rules | [`anti-slop.md`](../../rules/anti-slop.md), [`writing-precision.md`](../../rules/writing-precision.md), [`normative-keywords.md`](../../rules/normative-keywords.md), [`no-ai-process-leak.md`](../../rules/no-ai-process-leak.md), [`language.md`](../../rules/language.md) |
| Standards | [`tone-and-writing.md`](../../standards/tone-and-writing.md), [`anti-slop.md`](../../standards/anti-slop.md), [`ai-vocabulary.md`](../../standards/ai-vocabulary.md), [`writing-precision.md`](../../standards/writing-precision.md), [`normative-keywords.md`](../../standards/normative-keywords.md), [`no-ai-process-leak.md`](../../standards/no-ai-process-leak.md), [`language.md`](../../standards/language.md) |
| Hooks | [`ai-slop-blocker.py`](../../hooks/ai-slop-blocker.py), [`banned-phrases-blocker.py`](../../hooks/banned-phrases-blocker.py), [`banned-prose-chars.py`](../../hooks/banned-prose-chars.py), [`ai-attribution-blocker.py`](../../hooks/ai-attribution-blocker.py), [`ai-process-leak-blocker.py`](../../hooks/ai-process-leak-blocker.py), [`normative-keyword-discipline.py`](../../hooks/normative-keyword-discipline.py), [`english-only-reminder.py`](../../hooks/english-only-reminder.py) |

## Migration plan

When the flat-to-plugin migration ships:

1. Move the files listed under `metadata` in [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) into this directory under matching subpaths.
2. Update the top-level rule loader to discover via the plugin manifest.
3. Register the moved hooks in `hooks/hooks.json`, and point the manifest's `agents` and `skills` fields at the moved files with `./` paths.
4. Remove `status` from `metadata`. The version stays as release-please writes it.
