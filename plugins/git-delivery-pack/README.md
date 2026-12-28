# git-delivery-pack

Git and pull request delivery: the branch model, conventional commits, the changelog, author identity, multi-account CLIs, PR comment discipline, bot review convergence, and guards on merges, force pushes, and tokens.

<!-- BEGIN GENERATED: install -->
## Install

```text
/plugin marketplace add AndreHahm/claude-rules
/plugin install git-delivery-pack@andres-claude-rules
```
<!-- END GENERATED: install -->

## How it runs

Installing this pack adds its rules to the session context at start, runs its hooks through the pack launcher, offers its skills, and ships the standards and other files those cite.

The symlink setup from [`SETUP.md`](../../SETUP.md) covers everything this pack does. When both are active, the setup wins: a hook script or rule file that the setup runs or holds byte for byte loads only from the setup. [`plugins/README.md`](../README.md) explains how packs load and lists their limits.

## What is included

| Kind | Files |
|:-----|:------|
| Rules | [`git-workflow.md`](../../rules/git-workflow.md), [`pr-comment-discipline.md`](../../rules/pr-comment-discipline.md), [`ai-review-convergence.md`](../../rules/ai-review-convergence.md), [`no-committed-symlinks.md`](../../rules/no-committed-symlinks.md) |
| Standards | [`git-workflow.md`](../../standards/git-workflow.md), [`changelog.md`](../../standards/changelog.md), [`code-review.md`](../../standards/code-review.md), [`pr-comment-discipline.md`](../../standards/pr-comment-discipline.md), [`pr-comment-channels.md`](../../standards/pr-comment-channels.md), [`ai-review-convergence.md`](../../standards/ai-review-convergence.md), [`git-identity.md`](../../standards/git-identity.md), [`github-accounts.md`](../../standards/github-accounts.md), [`multi-account-cli.md`](../../standards/multi-account-cli.md), [`no-committed-symlinks.md`](../../standards/no-committed-symlinks.md) |
| Hooks | [`conventional-commits.py`](../../hooks/conventional-commits.py), [`git-author-guard.py`](../../hooks/git-author-guard.py), [`pr-merge-blocker.py`](../../hooks/pr-merge-blocker.py), [`force-push-during-review.py`](../../hooks/force-push-during-review.py), [`dirty-tree-push-guard.py`](../../hooks/dirty-tree-push-guard.py), [`staged-scope-guard.py`](../../hooks/staged-scope-guard.py), [`symlink-commit-blocker.py`](../../hooks/symlink-commit-blocker.py), [`gh-token-guard.py`](../../hooks/gh-token-guard.py), [`gh-short-sha-guard.py`](../../hooks/gh-short-sha-guard.py), [`ci-rerun-guard.py`](../../hooks/ci-rerun-guard.py), [`gh-run-watch-blocker.py`](../../hooks/gh-run-watch-blocker.py), [`bulk-resolve-blocker.py`](../../hooks/bulk-resolve-blocker.py), [`pr-comment-discipline.py`](../../hooks/pr-comment-discipline.py), [`review-state-guard.py`](../../hooks/review-state-guard.py), [`release-surface-guard.py`](../../hooks/release-surface-guard.py) |
| Skills | [`deliver`](../../skills/deliver/SKILL.md), [`respond`](../../skills/respond/SKILL.md), [`pr-summary`](../../skills/pr-summary/SKILL.md) |
