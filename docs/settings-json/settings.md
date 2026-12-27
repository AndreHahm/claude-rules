# General Settings

**TL;DR:** This page covers the top-level keys in [`settings.json`](../../settings.json) that are not permissions, hooks, MCP servers or plugins. They pin the model and effort per model, strip commit and PR attribution, remove the built-in git instructions, turn off workflows, background agents and Remote Control, and set the status line, output style and language. One key, `skipWorkflowUsageWarning`, is not in the official settings reference. The `outputStyle` value `Concise` names a custom style that this repository does not ship.

The other parts of the file have their own pages:

| Page | Keys |
|:-----|:-----|
| [`permissions.md`](permissions.md) | `permissions`, `autoMode` |
| [`hooks.md`](hooks.md) | `hooks` |
| [`mcp-servers.md`](mcp-servers.md) | `mcpServers` |
| [`marketplaces-and-plugins.md`](marketplaces-and-plugins.md) | `enabledPlugins`, `extraKnownMarketplaces` |

The file declares the published JSON schema in `$schema`, so an editor validates keys and values while you type. The official [settings reference](https://code.claude.com/docs/en/settings-reference) is the authority for every key.

## Model and Responses

| Key | Value | Effect |
|:----|:------|:-------|
| `model` | `opus` | The default model alias for the main session |
| `modelSettings` | an `effortLevel` per model ID | Saves an effort level for each model. `claude-opus-5` runs at `medium`; `claude-opus-4-8`, `claude-opus-5-5` and `claude-fable-5-2` run at `high`. An entry applies only while that model is in use. `/effort` writes to this key |
| `outputStyle` | `Concise` | Selects the output style. `Concise` is not a built-in style, and the repository has no `output-styles/` folder, so the style has to exist on the machine for this to take effect |
| `language` | `english` | The language Claude answers in, also used for dictation and session titles |
| `showThinkingSummaries` | `true` | Shows thinking summaries in the transcript view |
| `switchModelsOnFlag` | `false` | When a safety classifier flags a request, Claude Code pauses and asks instead of switching to the fallback model on its own |

## Environment

`env` sets two variables for every session:

| Variable | Value | Effect |
|:---------|:------|:-------|
| `CLAUDE_CODE_SUBAGENT_MODEL` | `sonnet` | The model for subagents that do not name one. The agents in [`agents/`](../../agents/) choose their own model, as [`docs/agents.md`](../agents.md) explains |
| `VAULT_AUTO_CAPTURE` | `1` | Turns on [`vault-session-capture.py`](../../hooks/vault-session-capture.py), which captures session notes into the knowledge vault before compaction |

Credentials never go into `env`. MCP servers read theirs from the shell environment, as [`mcp-servers.md`](mcp-servers.md) describes.

## Git and Attribution

| Key | Value | Effect |
|:----|:------|:-------|
| `attribution.commit` | `""` | No co-author trailer on commits |
| `attribution.pr` | `""` | No attribution text in pull request descriptions |
| `attribution.sessionUrl` | `false` | No session link in commits made from cloud or Remote Control sessions |
| `includeGitInstructions` | `false` | Removes the built-in commit and PR instructions from the system prompt. The rules in [`rules/`](../../rules/) and the `/deliver` skill take their place |

The empty strings are the form older Claude Code versions also accept. [`ai-attribution-blocker.py`](../../hooks/ai-attribution-blocker.py) enforces the same outcome at runtime, so an attribution line that slips through another path is still refused.

## Features Turned Off

| Key | Value | Effect |
|:----|:------|:-------|
| `disableWorkflows` | `true` | Turns off dynamic workflows and the bundled workflow commands for every session these settings reach |
| `enableWorkflows` | `false` | The personal workflow toggle that `/config` writes. With `disableWorkflows` set it changes nothing, and it keeps workflows off if `disableWorkflows` is removed |
| `workflowKeywordTriggerEnabled` | `false` | The keyword that starts a workflow from a prompt does nothing |
| `skipWorkflowUsageWarning` | `true` | Not listed in the official settings reference or the published schema. Claude Code may ignore it |
| `disableAgentView` | `true` | Turns off background agents and the agent view |
| `disableRemoteControl` | `true` | Blocks Remote Control, its flag, its auto-start and the in-session toggle |
| `remoteControlAtStartup` | `false` | Never connects Remote Control when a session starts |

The `Workflow`, `CronCreate`, `RemoteTrigger` and `SendMessage` tools are also denied in `permissions.deny`, so a feature that is turned off here cannot be reached through its tool either. [`permissions.md`](permissions.md#denied-tools) lists them.

## Sessions, Worktrees and Updates

| Key | Value | Effect |
|:----|:------|:-------|
| `cleanupPeriodDays` | `90` | Keeps transcripts, orphaned subagent worktrees, tasks, shell snapshots and backups for 90 days |
| `worktree.symlinkDirectories` | `["node_modules"]` | Symlinks `node_modules` into each worktree instead of copying it |
| `autoUpdatesChannel` | `stable` | Follows the stable release channel, which runs about a week behind the latest release and skips versions with major regressions |

## Interface

| Key | Value | Effect |
|:----|:------|:-------|
| `tui` | `fullscreen` | Uses the alternate-screen renderer with virtualized scrollback |
| `statusLine` | a `command` entry | Runs [`scripts/statusline.py`](../../scripts/statusline.py) to draw the status line. [`scripts/README.md`](../../scripts/README.md) describes what it shows |
