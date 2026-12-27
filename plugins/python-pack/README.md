# python-pack

Python defaults: the Python language rule and standard, and the mutation guard for Python sources.

## Status

**Not installable yet.** Installing this plugin from the marketplace loads no rules, standards, hooks, agents or skills, because Claude Code does not read the `metadata` key. Use the full setup from [`SETUP.md`](../../SETUP.md) until the packs ship their files.

**Skeleton.** The manifest at [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) lists the files this plugin would distribute under its `metadata` key. The files still live in the top-level config tree, so this folder holds only the manifest and this README.

## What is included

| Kind | Files |
|:-----|:------|
| Rules | [`python.md`](../../rules/lang/python.md) |
| Standards | [`python.md`](../../standards/python.md) |
| Hooks | [`python-mutation-guard.py`](../../hooks/python-mutation-guard.py) |

## Migration plan

When the flat-to-plugin migration ships:

1. Move the files listed under `metadata` in [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) into this directory under matching subpaths.
2. Update the top-level rule loader to discover via the plugin manifest.
3. Register the moved hooks in `hooks/hooks.json`, and point the manifest's `agents` and `skills` fields at the moved files with `./` paths.
4. Remove `status` from `metadata`. The version stays as release-please writes it.

## Cross-references

- [`ts-strictness-pack`](../ts-strictness-pack/README.md) is the TypeScript counterpart.
