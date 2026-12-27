# Hooks

**TL;DR:** `hooks` in [`settings.json`](../../settings.json) registers all 114 scripts in [`hooks/`](../../hooks/) on nine lifecycle events, in 173 entries. Almost all of them sit on `PreToolUse`, where a script that exits 2 refuses the tool call before it runs. This page covers how the wiring is laid out. [`docs/hooks.md`](../hooks.md) describes what each script does, its bypass, and the steps for adding a new one.

## How an Entry Is Built

Each event holds a list of groups. A group has a `matcher` and a list of hook entries, and each entry runs one command:

```json
{
  "matcher": "Write|Edit",
  "hooks": [
    { "type": "command", "command": "python3 ~/.claude/hooks/settings-hygiene.py" }
  ]
}
```

- **Commands** call the script through the `$HOME/.claude` link that the setup script creates, so the clone can live anywhere.
- **Matchers** name the tool the group applies to. A value made of letters, digits and `|` is a list of exact tool names. `mcp__.*` is a regular expression that matches every MCP tool. An empty or missing matcher applies to every occurrence of the event.
- **`if`** narrows an entry to one command shape. `conventional-commits.py` runs only on `Bash(git commit *)`, and `rule-index-sync.py` runs on both `git add` and `git commit`.
- **`timeout`** is set on three slow entries: `ai-review-request.py` at 90 seconds, the end-of-turn `immutability-analyzers.py` at 900, and `worktree-remove.py` at 1900.

Most file hooks have one group per tool, `Write` and `Edit`, rather than one combined matcher. Both forms behave the same. No group names `MultiEdit`, because that tool is not in the current official tool list and a matcher naming it never fires. The validator rejects it as an unknown matcher.

## Events

| Event | Entries | What runs there |
|:------|--------:|:----------------|
| `PreToolUse` | 144 | 93 guards on `Bash`, file writes, `Agent`, `NotebookEdit` and MCP calls. They block destructive commands, secrets, banned prose, AI attribution, unsafe code patterns and schema drift before the call runs |
| `PostToolUse` | 6 | The formatter batch, which records each written file for the `Stop` hook to format, the immutability analyzers, the MCP health check, the prompt-injection scanner on `Read`, `WebFetch` and `WebSearch` results, and the AI review request after a push or a new PR |
| `Stop` | 9 | Format and type-check of the files the turn changed, the immutability analyzers, a desktop notification, the webhook notifier, the retro pointer, the vault capture queue, the workspace check, the one-line command check and the sandbox link audit |
| `SessionStart` | 7 | The git status saved before compaction, the resume context, the project workspace, the host health check, the temp-folder sweep, and the vault compile and context loader |
| `UserPromptSubmit` | 2 | The English-only reminder and the vault recall |
| `PreCompact` | 2 | Saves the git status and appends the session's work to the vault before compaction |
| `PostCompact` | 1 | Restores the saved git status after compaction |
| `WorktreeCreate` | 1 | Creates worktrees beside the repository instead of inside it |
| `WorktreeRemove` | 1 | Removes the worktree without force and deletes its branch only when it is merged, so uncommitted or unmerged work is kept |

A `PreToolUse` refusal is final for that call: the tool does not run, and Claude reads the message on stderr and revises. A hook can refuse a call that the permission rules allow, but it cannot approve one that a deny rule refuses. [`permissions.md`](permissions.md) covers the deny rules.

The desktop notification on `Stop` is the one inline shell command. It uses `osascript` on macOS and `notify-send` on Linux, and does nothing when neither exists.

## Profiles

`CLAUDE_HOOK_PROFILE` selects `minimal`, `standard` or `strict`, and the default is `standard`. Most scripts check the profile before they do anything: those built on [`guard_runner.py`](../../hooks/_lib/guard_runner.py) and those that call `should_run` directly. Such a script exits 0 at once when its ID is missing from the active profile, so it stays registered in [`settings.json`](../../settings.json) but has no effect. The scripts in `ALWAYS_ON_HOOKS` in the same file, such as `env-file-guard.py`, the worktree pair and the vault hooks, skip that check and run in every profile, and the two override variables below do not reach them.

`CLAUDE_ENABLED_HOOKS` and `CLAUDE_DISABLED_HOOKS` take comma-separated hook IDs and override the profile for those IDs. An unknown profile name runs every hook. [`hooks/_lib/hook_profile.py`](../../hooks/_lib/hook_profile.py) lists the IDs per profile.

## Keeping the Wiring in Sync

Every script in [`hooks/`](../../hooks/) has at least one entry. [`validate-settings.py`](../../.github/scripts/validate-settings.py) runs in CI and fails on a script with no entry, an entry whose script does not exist, an unknown event name, an unknown tool matcher, and a matcher on an event that ignores matchers, such as `Stop`, `UserPromptSubmit`, `WorktreeCreate` and `WorktreeRemove`. A new script still needs its entries added by hand, as step 3 in [`docs/hooks.md`](../hooks.md) says. [`settings-hygiene.py`](../../hooks/settings-hygiene.py) blocks an edit to [`settings.json`](../../settings.json) that adds a credential or an absolute home path.
