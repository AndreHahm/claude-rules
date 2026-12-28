# Disk Hygiene

**Rule-ID:** RUL-0048

Every worktree, clone, and temp folder a session creates has one known place and is deleted when its work ends.

- A worktree lives beside the main repository as `<repo>/../<repo>-<name>`, with `<name>` reduced to letters, digits, `_` and `-`: create it with a literal `git worktree add ../<repo>-<name>`, never under `.claude/worktrees`, `.work`, `.worktrees`, `~/.cache`, a build folder or a temp folder.
- Remove a worktree with `git worktree remove`, never `rm -rf`, so git drops its metadata; a worktree holding unmerged work is kept and named in the reply.
- Scratch files and throwaway clones go in the session scratchpad, or in a `mktemp -d` folder that the same command deletes with `trap 'rm -rf "$S"' EXIT`; the OS does not clean `$TMPDIR` in time.
- A folder a Docker container under Colima mounts goes in `$HOME/.cache/claude-tmp`, never elsewhere under the home directory.
- A test, script, or hook that creates a temp folder deletes it, on failure too.
- Before a task ends, delete what it created and no longer needs.

Full rule, layout examples, and what the sweeper removes: [`standards/disk-hygiene.md`](https://github.com/AndreHahm/claude-rules/blob/main/standards/disk-hygiene.md). Read it before creating a worktree, a clone, or a temp folder.

## Enforcement

Enforced by: [`hooks/worktree-location-guard.py`](https://github.com/AndreHahm/claude-rules/blob/main/hooks/worktree-location-guard.py).
Enforced by: [`hooks/worktree-create.py`](https://github.com/AndreHahm/claude-rules/blob/main/hooks/worktree-create.py).
Enforced by: [`hooks/worktree-remove.py`](https://github.com/AndreHahm/claude-rules/blob/main/hooks/worktree-remove.py).
Enforced by: [`hooks/temp-sweeper.py`](https://github.com/AndreHahm/claude-rules/blob/main/hooks/temp-sweeper.py).
