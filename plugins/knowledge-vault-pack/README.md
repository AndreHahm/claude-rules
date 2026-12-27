# knowledge-vault-pack

A second-brain vault as the source of truth for agent memory: knowledge notes, superseding stale memories, project glossaries, and the capture queue, compile, recall, and session capture hooks.

## Status

**Not installable yet.** Installing this plugin from the marketplace loads no rules, standards, hooks, agents or skills, because Claude Code does not read the `metadata` key. Use the full setup from [`SETUP.md`](../../SETUP.md) until the packs ship their files.

**Skeleton.** The manifest at [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) lists the files this plugin would distribute under its `metadata` key. The files still live in the top-level config tree, so this folder holds only the manifest and this README.

## What is included

| Kind | Files |
|:-----|:------|
| Rules | [`knowledge-notes.md`](../../rules/knowledge-notes.md), [`memory-supersede.md`](../../rules/memory-supersede.md), [`project-glossary.md`](../../rules/project-glossary.md) |
| Standards | [`knowledge-notes.md`](../../standards/knowledge-notes.md), [`knowledge-single-source.md`](../../standards/knowledge-single-source.md), [`memory-supersede.md`](../../standards/memory-supersede.md), [`project-glossary.md`](../../standards/project-glossary.md) |
| Hooks | [`vault-capture-queue.py`](../../hooks/vault-capture-queue.py), [`vault-compile.py`](../../hooks/vault-compile.py), [`vault-context-loader.py`](../../hooks/vault-context-loader.py), [`vault-recall.py`](../../hooks/vault-recall.py), [`vault-session-capture.py`](../../hooks/vault-session-capture.py), [`memory-write-guard.py`](../../hooks/memory-write-guard.py), [`knowledge-note-guard.py`](../../hooks/knowledge-note-guard.py) |
| Skills | [`brain`](../../skills/brain/SKILL.md) |

The vault behavior applies only when `SECOND_BRAIN_VAULT` resolves to a directory.

## Migration plan

When the flat-to-plugin migration ships:

1. Move the files listed under `metadata` in [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) into this directory under matching subpaths.
2. Update the top-level rule loader to discover via the plugin manifest.
3. Register the moved hooks in `hooks/hooks.json`, and point the manifest's `agents` and `skills` fields at the moved files with `./` paths.
4. Remove `status` from `metadata`. The version stays as release-please writes it.
