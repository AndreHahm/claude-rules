# Permissions

**TL;DR:** `permissions` in [`settings.json`](../../settings.json) holds 21 allow rules and 55 deny rules. The allow list is broad on purpose: it skips the prompt for whole tools such as `Bash`, `Write` and `Edit`, and leaves blocking to the deny rules and the hooks. 51 deny rules keep Claude out of secret files, and 4 deny whole tools. `autoMode` tunes the classifier that reviews tool calls in auto mode.

## How Rules Are Evaluated

Claude Code checks deny rules first, then ask rules, then allow rules, and the first match decides. An allow rule cannot carve an exception out of a deny rule, and a hook cannot approve a call that a deny rule refuses. The official [permissions page](https://code.claude.com/docs/en/permissions) describes the rule syntax and the precedence in full.

A rule names a tool, optionally with a specifier in parentheses: `Bash(git status *)` matches a command, `Read(./secrets/**)` matches a path. A path that starts with `./` is relative to the project, one that starts with `~/` is relative to the home directory, and `**` matches any depth.

## Allow Rules

The 21 allow rules fall into three groups.

| Group | Rules | Why |
|:------|:------|:----|
| Whole tools | `Read`, `Write`, `Edit`, `NotebookEdit`, `Bash`, `WebFetch`, `WebSearch`, `Skill`, `Monitor` | No prompt for everyday work. Safety comes from the deny rules and the hooks, not from the prompt |
| Read-only git and pnpm | `git diff`, `git log`, `git status`, `git branch`, `git remote`, `git show`, `pnpm run`, `pnpm exec` | Redundant with the whole-tool `Bash` rule, which already matches them |
| Paths | `Read(/tmp/**)`, `Read(/private/tmp/**)`, `Edit(~/.claude/**)` | Temporary files on Linux and macOS, and the config tree itself |

The whole-tool rules make the allow list broad, not read-only. A destructive command is stopped by [`dangerous-command-blocker.py`](../../hooks/dangerous-command-blocker.py) and the other hooks in [`hooks.md`](hooks.md), not by a missing allow rule.

## Deny Rules for Files

51 deny rules block `Read` and `Edit` on files that hold credentials or state that must not change by accident. Every file class has a `Read` rule and an `Edit` rule, except `node_modules`, which is denied for `Read` only to keep large dependency trees out of the context.

| File class | Patterns |
|:-----------|:---------|
| Dotenv files in the project root | `.env`, `.env.local`, `.env.production`, `.env.development`, `.env.staging`, `.env.testing`, `.env.ci`, `.env.docker` |
| Project secrets | `./secrets/**`, `./config/credentials.json`, `./**/*-credentials.json` |
| Keys and certificates at any depth | `*.pem`, `*.key`, `*id_rsa*`, `*id_ed25519*` |
| Terraform state and variables at any depth | `*.tfstate`, `*.tfvars` |
| Home directory credentials | `~/.ssh/**`, `~/.aws/**`, `~/.gnupg/**`, `~/.kube/config`, `~/.docker/config.json`, `~/.npmrc`, `~/.pypirc`, `~/.netrc` |
| Dependencies | `**/node_modules/**`, `Read` only |

The dotenv rules match the project root only. [`env-file-guard.py`](../../hooks/env-file-guard.py) adds a runtime block on `Write` and `Edit` to the same file classes at any depth, plus `credentials/` folders, `.pgpass` and `service-account*.json`. Neither layer covers a `Bash` command such as `cat`, so a secret file outside the deny patterns can still be read through the shell.

## Denied Tools

| Tool | Why it is denied |
|:-----|:-----------------|
| `Workflow` | Multi-agent workflows stay off to cut token use. `disableWorkflows` in [`settings.md`](settings.md#features-turned-off) turns off the feature itself |
| `CronCreate` | No scheduled prompts that run without someone watching |
| `RemoteTrigger` | No remote agent runs started from a session |
| `SendMessage` | No messages to other sessions or agents |

To turn subagents off as well, add `Agent` to this list.

## Auto Mode

`autoMode` customizes the classifier that reviews tool calls while auto mode is on. Each of its three lists starts with `$defaults`, which keeps the built-in entries and appends the ones listed after it. Without `$defaults`, a list would replace the built-in section completely.

| List | Added entries |
|:-----|:--------------|
| `allow` | Read-only package queries through `brew info`, `brew list`, `apt-cache policy`, `apt list` and `dpkg -l`, `shellcheck`, and read-only `gh repo view` and `gh api rate_limit` checks |
| `soft_deny` | Removing packages with `brew`, `apt` or `dnf`, tearing down LaunchAgents or systemd units, and deleting GPG keys |
| `environment` | Nothing beyond `$defaults` |

The classifier blocks a `soft_deny` action unless the user clearly asked for it or an `allow` entry makes an exception. These entries are written for maintaining a dotfiles checkout on macOS and Linux.

While auto mode is on, it suspends allow rules that could run arbitrary code, such as the whole-tool `Bash` rule above. Those commands go through the classifier instead of skipping the prompt. The official [auto mode page](https://code.claude.com/docs/en/auto-mode-config) covers the rule format and the order in which the lists apply.
