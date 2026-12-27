# git-delivery-pack

Git and pull request delivery: the branch model, conventional commits, the changelog, author identity, multi-account CLIs, PR comment discipline, bot review convergence, and guards on merges, force pushes, and tokens.

## Status

**Not installable yet.** Installing this plugin from the marketplace loads no rules, standards, hooks, agents or skills, because Claude Code does not read the `metadata` key. Use the full setup from [`SETUP.md`](../../SETUP.md) until the packs ship their files.

**Skeleton.** The manifest at [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) lists the files this plugin would distribute under its `metadata` key. The files still live in the top-level config tree, so this folder holds only the manifest and this README.

## What is included

| Kind | Files |
|:-----|:------|
| Rules | [`git-workflow.md`](../../rules/git-workflow.md), [`pr-comment-discipline.md`](../../rules/pr-comment-discipline.md), [`ai-review-convergence.md`](../../rules/ai-review-convergence.md), [`no-committed-symlinks.md`](../../rules/no-committed-symlinks.md) |
| Standards | [`git-workflow.md`](../../standards/git-workflow.md), [`changelog.md`](../../standards/changelog.md), [`code-review.md`](../../standards/code-review.md), [`pr-comment-discipline.md`](../../standards/pr-comment-discipline.md), [`pr-comment-channels.md`](../../standards/pr-comment-channels.md), [`ai-review-convergence.md`](../../standards/ai-review-convergence.md), [`git-identity.md`](../../standards/git-identity.md), [`github-accounts.md`](../../standards/github-accounts.md), [`multi-account-cli.md`](../../standards/multi-account-cli.md), [`no-committed-symlinks.md`](../../standards/no-committed-symlinks.md) |
| Hooks | [`conventional-commits.py`](../../hooks/conventional-commits.py), [`git-author-guard.py`](../../hooks/git-author-guard.py), [`pr-merge-blocker.py`](../../hooks/pr-merge-blocker.py), [`force-push-during-review.py`](../../hooks/force-push-during-review.py), [`dirty-tree-push-guard.py`](../../hooks/dirty-tree-push-guard.py), [`staged-scope-guard.py`](../../hooks/staged-scope-guard.py), [`symlink-commit-blocker.py`](../../hooks/symlink-commit-blocker.py), [`gh-token-guard.py`](../../hooks/gh-token-guard.py), [`gh-short-sha-guard.py`](../../hooks/gh-short-sha-guard.py), [`ci-rerun-guard.py`](../../hooks/ci-rerun-guard.py), [`gh-run-watch-blocker.py`](../../hooks/gh-run-watch-blocker.py), [`bulk-resolve-blocker.py`](../../hooks/bulk-resolve-blocker.py), [`pr-comment-discipline.py`](../../hooks/pr-comment-discipline.py), [`review-state-guard.py`](../../hooks/review-state-guard.py), [`release-surface-guard.py`](../../hooks/release-surface-guard.py) |
| Skills | [`deliver`](../../skills/deliver/SKILL.md), [`respond`](../../skills/respond/SKILL.md), [`pr-summary`](../../skills/pr-summary/SKILL.md) |

## Migration plan

When the flat-to-plugin migration ships:

1. Move the files listed under `metadata` in [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) into this directory under matching subpaths.
2. Update the top-level rule loader to discover via the plugin manifest.
3. Register the moved hooks in `hooks/hooks.json`, and point the manifest's `agents` and `skills` fields at the moved files with `./` paths.
4. Remove `status` from `metadata`. The version stays as release-please writes it.
