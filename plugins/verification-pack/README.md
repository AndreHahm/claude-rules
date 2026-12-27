# verification-pack

Evidence before done: verification and completion gates, found-fix scope, the render gate for visible changes, the TDD gate, test isolation, and guards against weakened tests and coverage exclusions.

## Status

**Not installable yet.** Installing this plugin from the marketplace loads no rules, standards, hooks, agents or skills, because Claude Code does not read the `metadata` key. Use the full setup from [`SETUP.md`](../../SETUP.md) until the packs ship their files.

**Skeleton.** The manifest at [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) lists the files this plugin would distribute under its `metadata` key. The files still live in the top-level config tree, so this folder holds only the manifest and this README.

## What is included

| Kind | Files |
|:-----|:------|
| Rules | [`verification.md`](../../rules/verification.md), [`found-fix.md`](../../rules/found-fix.md), [`frontend-render-gate.md`](../../rules/frontend-render-gate.md), [`testing.md`](../../rules/testing.md) |
| Standards | [`verification.md`](../../standards/verification.md), [`confidence-and-evidence.md`](../../standards/confidence-and-evidence.md), [`completion-gates.md`](../../standards/completion-gates.md), [`found-fix.md`](../../standards/found-fix.md), [`frontend-render-gate.md`](../../standards/frontend-render-gate.md), [`testing.md`](../../standards/testing.md) |
| Hooks | [`tdd-gate.py`](../../hooks/tdd-gate.py), [`commit-test-weakening.py`](../../hooks/commit-test-weakening.py), [`coverage-exclusion-guard.py`](../../hooks/coverage-exclusion-guard.py), [`found-fix-rationalization-blocker.py`](../../hooks/found-fix-rationalization-blocker.py), [`frontend-render-gate.py`](../../hooks/frontend-render-gate.py), [`test-isolation-guard.py`](../../hooks/test-isolation-guard.py), [`test-isolation-push-gate.py`](../../hooks/test-isolation-push-gate.py), [`mock-internal-blocker.py`](../../hooks/mock-internal-blocker.py), [`test-aaa-markers.py`](../../hooks/test-aaa-markers.py) |
| Skills | [`test`](../../skills/test/SKILL.md), [`tdd`](../../skills/tdd/SKILL.md) |

## Migration plan

When the flat-to-plugin migration ships:

1. Move the files listed under `metadata` in [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) into this directory under matching subpaths.
2. Update the top-level rule loader to discover via the plugin manifest.
3. Register the moved hooks in `hooks/hooks.json`, and point the manifest's `agents` and `skills` fields at the moved files with `./` paths.
4. Remove `status` from `metadata`. The version stays as release-please writes it.
