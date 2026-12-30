<div align="center">

<strong>An experimental engineering setup for Claude Code: short rules that are always loaded, detailed standards loaded on demand, review checklists, and hooks that block unsafe tool calls.</strong>

[![ci](https://img.shields.io/github/actions/workflow/status/AndreHahm/claude-rules/ci.yml?branch=main&style=flat-square&label=ci)](https://github.com/AndreHahm/claude-rules/actions/workflows/ci.yml)
[![mutation method scan](https://img.shields.io/github/actions/workflow/status/AndreHahm/claude-rules/mutation-method-scan.yml?branch=main&style=flat-square&label=mutation%20method%20scan)](https://github.com/AndreHahm/claude-rules/actions/workflows/mutation-method-scan.yml)
[![release](https://img.shields.io/github/v/release/AndreHahm/claude-rules?style=flat-square&label=release)](https://github.com/AndreHahm/claude-rules/releases/latest)
[![coverage](https://img.shields.io/badge/coverage-100%25-brightgreen?style=flat-square)](https://github.com/AndreHahm/claude-rules/actions/workflows/ci.yml)
[![openssf scorecard](https://img.shields.io/ossf-scorecard/github.com/AndreHahm/claude-rules?style=flat-square&label=openssf%20scorecard)](https://scorecard.dev/viewer/?uri=github.com/AndreHahm/claude-rules)
[![license](https://img.shields.io/github/license/AndreHahm/claude-rules?style=flat-square&label=license)](LICENSE)

</div>

<p align="center">
  <a href="#quick-start">Quick Start</a> |
  <a href="SETUP.md">Setup</a> |
  <a href="CONTRIBUTING.md">Contributing</a> |
  <a href="SECURITY.md">Security</a> |
  <a href="https://github.com/AndreHahm/claude-rules/issues">Issues</a> |
  <a href="https://github.com/AndreHahm/claude-rules/releases">Releases</a>
</p>

> [!WARNING]
> **Experimental. Development in progress.**
> Rules, hooks, skills and the file layout change often, and a release can break the one before it without a migration note.
> Every release is an alpha version. Read what you install, and pin a commit if you need the setup to hold still.

52 always-on rules, 147 on-demand standards, 42 skills, 114 hooks, and 19 agents, plus a 918-item review checklist in 80 categories across 19 scoped documents.

---

## Why This Exists

Claude Code reads its instruction files at the start of every conversation, and they stay in the context window for the whole session. A long instruction file is paid for on every turn, and a rule buried in a wall of text is easy to skip. A rule written as text is also only a request: nothing stops the model from breaking it.

This repository splits the guidance by how often it is needed and how firmly it must hold.

- **Small rules, always loaded.** Each file in [`rules/`](rules/) is a short core that says what to do, not why. The 52 cores and [`CLAUDE.md`](CLAUDE.md) come to about 1,300 lines, so the context every conversation pays for stays small.
- **Detailed standards, loaded on demand.** The full text of each rule, with examples and rationale, lives in [`standards/`](standards/), together with domain standards such as databases, APIs or accessibility. That is about 30,000 lines in total, and none of it loads by default. A standard loads only when the task matches its trigger in [`rules/index.yml`](rules/index.yml).
- **Checklists as guidelines.** [`checklists/`](checklists/) holds what a review walks through before a change counts as done. They guide judgment, they do not block anything, and a review reads only the documents that the change's scopes route to.
- **Hooks as guards.** What must never happen is not left to the model's judgment. [`hooks/`](hooks/) runs before and after tool calls and refuses destructive commands, writes to secret files, banned patterns and AI attribution. A refused call never runs.
- **Skills for repeatable workflows.** Planning, review, delivery and investigation are written down once as skills in [`skills/`](skills/), so every run follows the same steps instead of an improvised version.

The split follows one question per piece of guidance. If breaking it is never acceptable, it becomes a hook. If it shapes every task, it becomes a short rule. If only some tasks need it, it becomes a standard. If it is something to check during review, it goes into a checklist.

## Usage

The guardrails need no command. Every Bash, Write, and Edit call passes through the hooks before it runs, and a blocked call never runs: Claude reads the refusal and changes course. The same refusal, reproduced from a shell with a fixture from this repository:

```console
$ python3 ~/.claude/hooks/dangerous-command-blocker.py < ~/.claude/tests/fixtures/bash-force-push.json
BLOCKED: Use --force-with-lease instead of --force
Command: git push --force origin main
$ echo $?
2
```

Skills are the workflows. Claude starts a skill on its own when a request matches it, and some skills only run when you start them yourself. To start one, type a slash and the skill name inside a session:

```text
/plan add rate limiting to the login endpoint
/review --local
/deliver commit --push
/investigate why the import job times out
```

## How It Works

Each layer catches what the layer above it missed.

```mermaid
graph LR
    A[Session starts] --> B[CLAUDE.md and rules/ load]
    A --> S[settings.json loads permissions, hooks and plugins]
    S -.->|deny and allow rules| D
    S -.->|registers| E
    S -.->|registers| H
    S -.->|registers| I
    B --> C[Claude loads the standards that rules/index.yml matches]
    C --> D[Tool call]
    D --> E{PreToolUse hooks}
    E -->|exit 2| F[Call refused, Claude revises]
    E -->|exit 0| G[Tool runs]
    G --> H[PostToolUse hooks]
    H --> I[Stop hooks format and type-check]
```

| Layer | What it enforces | When it runs |
|:------|:-----------------|:-------------|
| [`CLAUDE.md`](CLAUDE.md) + [`rules/`](rules) | Always-on engineering rules, tone, anti-hallucination, verification gates | Every conversation |
| [`AGENTS.md`](AGENTS.md) | The tool-neutral subset of the rules for Codex and other agents, plus the review section; setup links it as the Codex global instructions | Every Codex session |
| [`standards/`](standards) + [`rules/index.yml`](rules/index.yml) | Domain expertise that loads on trigger keywords | When the task needs it |
| [`settings.json`](settings.json) | Permission deny and allow rules, hook registration, plugins, session settings | Loads at session start; its permission rules apply to every tool call |
| [`hooks/`](hooks) | Guardrails: runtime blocks for destructive commands, secrets, banned patterns | Before and after tool calls, and when Claude stops |
| [`skills/`](skills) | Multi-step workflows: deliver, review, plan, audit | When a request matches the skill, or when the user types `/<name>` |
| [`agents/`](agents) | Specialized subagents for focused review tasks | When delegated explicitly |
| [`checklists/`](checklists) | 918-item review checklist for code, infra, and process, split into scoped documents | Always-loaded documents plus those the change's scopes route to, during review |

## What's Included

### Rules, always loaded

52 rules in [`rules/`](rules/) load into every conversation as short cores, plus 10 in [`rules/lang/`](rules/lang/) that load only when Claude touches a file of their language. Each core links to its full text in [`standards/`](standards/). [`docs/rules.md`](docs/rules.md) lists every rule and what it covers.

### Standards, loaded on demand

147 standards in [`standards/`](standards/) load only when a task matches their trigger keywords in [`rules/index.yml`](rules/index.yml). [`standards/README.md`](standards/README.md) covers the topics and how loading works.

### Skills

42 skills in [`skills/`](skills/). Most of them Claude starts on its own when a request matches; the rest are started by hand with `/<name>`. [`docs/skills.md`](docs/skills.md) lists each one, what it does and how it starts.

### Workflow Decision Guide

The guide in [`docs/skills.md`](docs/skills.md#workflow-decision-guide) picks the skill for a task. It groups scenarios by intent and settles the cases where two skills could apply.

### Hooks

114 hooks in [`hooks/`](hooks/), wired through [`settings.json`](settings.json), run before, after, or around a tool call. [`docs/hooks.md`](docs/hooks.md) lists each hook and covers the bypass channels, the block-message schema, and the steps for adding a hook.

### Custom Agents

19 specialized subagents in [`agents/`](agents/) take focused review tasks off the main session. [`docs/agents.md`](docs/agents.md) lists each agent and explains how its model is chosen.

## Quick Start

[`SETUP.md`](SETUP.md) lists every tool, command and setting for macOS and Linux. The short path:

```bash
git clone https://github.com/AndreHahm/claude-rules.git
cd claude-rules
scripts/setup/install-macos.sh install     # macOS
scripts/setup/install-linux.sh install     # Debian or Ubuntu
```

The script installs the missing tools, links the clone into `$HOME/.claude` and runs the verify step from [`SETUP.md`](SETUP.md#verify). The rules and skills load in the next Claude Code session you open.

To take one slice of the config instead of all of it, install a pack from this repository's marketplace. [`plugins/README.md`](plugins/README.md) lists the nine packs and what a pack cannot do:

```text
/plugin marketplace add AndreHahm/claude-rules
/plugin install writing-pack@andres-claude-rules
```

## settings.json

[`settings.json`](settings.json) is the user settings file that the setup script links into `$HOME/.claude`. It decides what Claude may do without asking, which hooks run on which events, which plugins are on, and how the session itself behaves. Each part has its own page in [`docs/settings-json/`](docs/settings-json/):

| Page | What it describes |
|:-----|:------------------|
| [`permissions.md`](docs/settings-json/permissions.md) | 21 allow rules that skip the prompt, among them whole tools such as `Bash` and `Write`, 51 deny rules that keep Claude out of secret files, 4 denied tools, and the extra entries for the auto mode classifier. The allow list is broad on purpose: the deny rules and the hooks do the blocking |
| [`hooks.md`](docs/settings-json/hooks.md) | How the 114 hook scripts are registered on nine lifecycle events, with matchers, `if` filters and timeouts, and how `CLAUDE_HOOK_PROFILE` switches groups of hooks on and off. [`docs/hooks.md`](docs/hooks.md) describes each script |
| [`mcp-servers.md`](docs/settings-json/mcp-servers.md) | A catalog of 34 MCP servers in three transports and the environment variables they read. Nothing in this config needs one, and Claude Code does not load MCP servers from a settings file, so the setup script registers only the servers named with `--mcp` |
| [`marketplaces-and-plugins.md`](docs/settings-json/marketplaces-and-plugins.md) | The Codacy marketplace, the two enabled plugins, and why this repository's own marketplace is not registered |
| [`settings.md`](docs/settings-json/settings.md) | Everything else: model and effort per model, environment variables, attribution turned off, workflows, background agents and Remote Control turned off, retention, worktrees, update channel, status line and output style |

## Project Structure

<details>
<summary><strong>Project structure</strong></summary>

```
$HOME/.claude/
  CLAUDE.md              Core engineering rules, always loaded
  AGENTS.md              Tool-neutral rules for Codex and other agents, plus the review section
  REVIEW.md              Review rules for pull requests against this repository
  settings.json          Permissions, hooks, plugins, MCP server catalog, session settings
  checklists/            918-item review checklist across 80 categories in 19 scoped documents, with a generated routing index
  rules/                 52 short rule cores, each linking to its full text
    index.yml            Rule and standard catalog, generated from standards frontmatter
    tags.yml             Allowed tags for standards frontmatter
    lang/                10 language-specific cores, loaded per file type: TypeScript, Python, ORM migrations, Go, Rust, Kotlin, C/C++, shell scripts
  standards/             147 on-demand standards, including the full text of every rule
  agents/                19 specialized subagents
  skills/                42 workflow skills
    audit/trust-patterns.md  IOC catalog for the /audit trust scan
  hooks/                 114 runtime hooks
  .github/scripts/       Validation and maintenance scripts (CI helpers)
  hooks/_lib/            Shared hook libraries (mutation detectors, audit log, suppression, git command normaliser)
  analyzers/             Immutability configs for the end-of-turn analyzers, and their local proof suite
  docs/                  Reference pages for rules, skills, hooks and agents, and the maintenance checklist
    templates/           Templates for a new standard and a new checklist document
  tools/                 Command-line checkers that skills, standards and CI call
  scripts/               Status line and hook bypass helpers
  plugins/               Nine installable packs, generated from the config
  tests/                 pytest suites, smoke cases, and fixtures
  examples/              Templates for the machine-local config files, copied to the root and never committed
  pyproject.toml         Python dev toolchain, locked in uv.lock
  package.json           Markdown lint and plugin validation toolchain, locked in pnpm-lock.yaml
  .codacy.yml            Codacy settings: the test suites and the agent instruction files are excluded from analysis
  .coderabbit.yaml       CodeRabbit settings: what it reviews and which tools it runs
  release-please-config.json  Release settings and the initial version; released versions live in .release-please-manifest.json
  .github/workflows/     Lint, validation, hook tests
```

</details>

## FAQ

<details>
<summary><strong>How do I customize or disable a rule?</strong></summary>
<br>

Rules in [`rules/`](rules) load into context automatically. To disable one, delete or rename the file. To customize, edit the markdown. Changes take effect on the next conversation.

</details>

<details>
<summary><strong>How do I add a new skill?</strong></summary>
<br>

Run `/skill-new <name>`. It asks whether the skill is model-invoked or user-invoked, scaffolds the frontmatter and the six sections, and blocks until `python3 tools/lint-skills.py --strict skills/<name>` passes. Pick model-invocation only when Claude, or another skill, must reach the skill on its own; anything only ever typed by hand is user-invoked and costs no context.

</details>

<details>
<summary><strong>Why integration tests over unit tests?</strong></summary>
<br>

The testing rule treats unit tests as a fallback for pure functions. A test that mocks the database may pass while the actual query is broken. The mock proves the mock works, not the code. See [`rules/testing.md`](rules/testing.md).

</details>

<details>
<summary><strong>How does two-tier rule loading save context?</strong></summary>
<br>

The 147 standards total about 30,000 lines. Loading all of them into every conversation would burn the context window. [`rules/index.yml`](rules/index.yml) maps each standard to trigger keywords. When a task matches, e.g. "add a database migration" pulls `database.md`, only the relevant standards load.

</details>

<details>
<summary><strong>What does the dangerous command blocker cover?</strong></summary>
<br>

190 patterns: filesystem destruction, privilege escalation, reverse shells, git destructive operations, AWS/GCP/Azure CLI deletions, Vercel/Netlify/Firebase, Docker and Kubernetes destructive commands, database CLI drops, IaC destroy, SQL statements without WHERE, credential exfiltration.

</details>

## Releasing and Versioning

Releases go through a pull request. Every push to `main` runs
[`release.yml`](.github/workflows/release.yml), where release-please opens or
updates one release pull request. It derives the next version from the
Conventional Commits since the last release, writes it into
[`.release-please-manifest.json`](.release-please-manifest.json),
[`package.json`](package.json),
[`.claude-plugin/marketplace.json`](.claude-plugin/marketplace.json) and every
plugin manifest, and prepends the new section to
[`CHANGELOG.md`](CHANGELOG.md). Merging that pull request tags the version and
publishes the GitHub release. The settings live in
[`release-please-config.json`](release-please-config.json).

| Commit type | Effect |
|-------------|--------|
| `feat`, `fix`, `perf`, `revert`, `docs` | opens a release |
| `!` or a `BREAKING CHANGE:` footer | opens a release |
| `refactor`, `build`, `test`, `style`, `ci`, `chore` | no release, not listed |

The first release is `1.0.0-alpha.0`, set by `initial-version`, and the
manifest stays empty until it is merged. While the version carries the `alpha`
suffix, every release raises only the alpha number, from `1.0.0-alpha.0` to
`1.0.0-alpha.1` and on, whatever the commit type. Leaving alpha is a deliberate
step: remove `versioning`, `prerelease` and `prerelease-type` from the config
and land a commit with a `Release-As: 1.0.0` footer. From then on `feat` opens
a minor release, a breaking change a major, and every other listed type a
patch.

[`CHANGELOG.md`](CHANGELOG.md) is generated from the squash-merged pull
request titles. The reasoning behind a change is added by editing the release
pull request before it is merged.

## Contributing

[`SETUP.md`](SETUP.md) covers the setup, and [`CONTRIBUTING.md`](CONTRIBUTING.md) the local gate and the
conventions. The short version:

```bash
make install
make test-all
```

`make test-all` runs the suite, the linters, the type checker, and `make
validate`, the drift gate that fails when a registry and the files on disk
disagree. Every pull request runs nine CI jobs, the Python suite among them
in four shards combined at 100% branch coverage.
[`tests/README.md`](tests/README.md) covers the test layout, the drift gate
and the CI jobs. [`REVIEW.md`](REVIEW.md) holds the rules that CodeRabbit,
the Codex connector and human reviewers apply to a pull request.

Each top-level folder documents itself:

| Folder | README |
|:-------|:-------|
| [`docs/`](docs/) | [Rules, skills, hooks, agents and maintenance](docs/README.md) |
| [`standards/`](standards/) | [On-demand standards](standards/README.md) |
| [`tests/`](tests/) | [Test suites, drift gate and CI](tests/README.md) |
| [`tools/`](tools/) | [Command-line checkers](tools/README.md) |
| [`scripts/`](scripts/) | [Session and release helpers](scripts/README.md) |
| [`examples/`](examples/) | [Templates for machine-local config](examples/README.md) |
| [`plugins/`](plugins/) | [Nine installable packs, generated from the config](plugins/README.md) |

## Support

| Need | Where |
|:-----|:------|
| Bug report or feature request | [GitHub Issues](https://github.com/AndreHahm/claude-rules/issues) |
| Security report | [Private security advisory](https://github.com/AndreHahm/claude-rules/security/advisories/new) |
| Setup | [Setup guide](SETUP.md) |
| Contributing | [Contribution guide](CONTRIBUTING.md) |
| Conduct | [Code of conduct](CODE_OF_CONDUCT.md) |

## Security

Report vulnerabilities privately through
[a security advisory](https://github.com/AndreHahm/claude-rules/security/advisories/new),
never a public issue. [`SECURITY.md`](SECURITY.md) carries the threat model,
the supported versions, and the supply-chain controls.

Hooks are advisory. They stop an accidental destructive command; they are not
a sandbox and do not contain untrusted code.

## License

[MIT](LICENSE)
