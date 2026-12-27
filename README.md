<div align="center">

<strong>An opinionated engineering config for Claude Code. Rules, runtime hooks, and slash-command skills that turn the CLI into a strict pair-programmer.</strong>

[![ci](https://img.shields.io/github/actions/workflow/status/andrehahm/claude-rules/ci.yml?branch=main&style=flat-square&label=ci)](https://github.com/andrehahm/claude-rules/actions/workflows/ci.yml)
[![mutation method scan](https://img.shields.io/github/actions/workflow/status/andrehahm/claude-rules/mutation-method-scan.yml?branch=main&style=flat-square&label=mutation%20method%20scan)](https://github.com/andrehahm/claude-rules/actions/workflows/mutation-method-scan.yml)
[![release](https://img.shields.io/github/v/release/andrehahm/claude-rules?style=flat-square&label=release)](https://github.com/andrehahm/claude-rules/releases/latest)
[![coverage](https://img.shields.io/badge/coverage-100%25-brightgreen?style=flat-square)](https://github.com/andrehahm/claude-rules/actions/workflows/ci.yml)
[![openssf scorecard](https://img.shields.io/ossf-scorecard/github.com/andrehahm/claude-rules?style=flat-square&label=openssf%20scorecard)](https://scorecard.dev/viewer/?uri=github.com/andrehahm/claude-rules)
[![license](https://img.shields.io/github/license/andrehahm/claude-rules?style=flat-square&label=license)](LICENSE)

</div>

<p align="center">
  <a href="#quick-start">Quick Start</a> |
  <a href="SETUP.md">Setup</a> |
  <a href="CONTRIBUTING.md">Contributing</a> |
  <a href="SECURITY.md">Security</a> |
  <a href="https://github.com/andrehahm/claude-rules/issues">Issues</a> |
  <a href="https://github.com/andrehahm/claude-rules/releases">Releases</a>
</p>

52 always-on rules, 147 on-demand standards, 42 skills, 115 hooks, and 19 agents, plus a 918-item review checklist in 80 categories across 19 scoped documents.

---

## Usage

The guardrails need no command. Every Bash, Write, and Edit call passes through the hooks before it runs, and a blocked call never runs: Claude reads the refusal and changes course. The same refusal, reproduced from a shell with a fixture from this repository:

```console
$ python3 ~/.claude/hooks/dangerous-command-blocker.py < ~/.claude/tests/fixtures/bash-force-push.json
BLOCKED: Use --force-with-lease instead of --force
Command: git push --force origin main
$ echo $?
2
```

Workflows are skills, typed as slash commands inside a session:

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
| [`standards/`](standards) + [`rules/index.yml`](rules/index.yml) | Domain expertise that loads on trigger keywords | When the task needs it |
| [`hooks/`](hooks) | Guardrails: runtime blocks for destructive commands, secrets, banned patterns | Before every tool call |
| [`skills/`](skills) | Documented multi-step workflows: deliver, review, plan, audit | When the user invokes `/<name>` |
| [`agents/`](agents) | Specialized subagents for focused review tasks | When delegated explicitly |
| [`checklists/`](checklists) | 918-item review checklist for code, infra, and process, split into scoped documents | Always-loaded documents plus those the change's scopes route to, during review |

## What's Included

### Rules, always loaded

52 rules in [`rules/`](rules/) load into every conversation as short cores, plus 10 in [`rules/lang/`](rules/lang/) that load only when Claude touches a file of their language. Each core links to its full text in [`standards/`](standards/). [`docs/rules.md`](docs/rules.md) lists every rule and what it covers.

### Standards, loaded on demand

147 standards in [`standards/`](standards/) load only when a task matches their trigger keywords in [`rules/index.yml`](rules/index.yml). [`standards/README.md`](standards/README.md) covers the topics and how loading works.

### Skills

42 skills in [`skills/`](skills/), typed as slash commands. [`docs/skills.md`](docs/skills.md) lists each one and what it does.

### Workflow Decision Guide

The guide in [`docs/skills.md`](docs/skills.md#workflow-decision-guide) picks the skill for a task. It groups scenarios by intent and settles the cases where two skills could apply.

### Hooks

115 hooks in [`hooks/`](hooks/), wired through [`settings.json`](settings.json), run before, after, or around a tool call. [`docs/hooks.md`](docs/hooks.md) lists each hook and covers the bypass channels, the block-message schema, and the steps for adding a hook.

### Custom Agents

19 specialized subagents in [`agents/`](agents/) take focused review tasks off the main session. [`docs/agents.md`](docs/agents.md) lists each agent and explains how its model is chosen.

## Quick Start

[`SETUP.md`](SETUP.md) lists every tool, command and setting for macOS and Linux. The short path:

```bash
git clone https://github.com/andrehahm/claude-rules.git
cd claude-rules
scripts/setup/install-macos.sh install     # macOS
scripts/setup/install-linux.sh install     # Debian or Ubuntu
```

The script installs the missing tools, links the clone into `$HOME/.claude` and runs the verify step from [`SETUP.md`](SETUP.md#verify). The rules and skills load in the next Claude Code session you open.

## Configuration

### MCP Servers

41 MCP servers wired in [`settings.json`](settings.json) across three transports:

- **Stdio, no env:** AWS, Docker, Filesystem, Kubernetes, Lighthouse, Memory, Ollama, Playwright, PostgreSQL, Puppeteer, Railway, Redis, Semgrep, Sequential Thinking
- **Stdio with env:** Brave Search, Browserbase, Cloudflare, Discord, Exa Web Search, fal.ai, Firecrawl, GitHub, Google Maps, LangSmith, Obsidian, Perplexity, Qdrant, Resend, Slack, Todoist
- **Remote HTTP, zero startup:** Asana, Atlassian, Browser Use, ClickHouse, Figma, Linear, Mermaid Chart, Notion, Sentry, Supabase, Vercel

### Permissions

- **51 deny rules** block Read and Edit on sensitive files: `.env` variants, `secrets/`, SSH keys, AWS creds, GnuPG, kube and Docker config, `.npmrc`, `.pypirc`, `.netrc`, `*.pem`, `*.key`, `*.tfstate`, `*.tfvars`, plus Read on `node_modules`
- **21 allow rules** skip the permission prompt. They include the unscoped `Read`, `Write`, `Edit`, `Bash`, `WebFetch`, `WebSearch`, `Skill`, `NotebookEdit`, and `Monitor` tools, so the allow list is broad rather than read-only, plus scoped entries such as `git diff`, `git log`, `git status`, `pnpm run`, and `pnpm exec`. Deny rules still win over these allows, and the hooks are the layer that blocks destructive commands

The `env-file-guard.py` hook adds a runtime block on Write and Edit to the same file classes at any path, plus `credentials/` directories, `.pgpass`, and `service-account*.json`. It does not cover Read or Bash, so a secret file outside the deny globs is still readable.

<details>
<summary><strong>Project structure</strong></summary>

```
$HOME/.claude/
  CLAUDE.md              Core engineering rules, always loaded
  RTK.md                 RTK token-optimized CLI proxy reference
  settings.json          Permissions, hooks, MCP servers
  checklists/            918-item review checklist across 80 categories in 19 scoped documents, with a generated routing index
  rules/                 52 short rule cores, each linking to its full text
    index.yml            Rule and standard catalog, generated from standards frontmatter
    tags.yml             Allowed tags for standards frontmatter
    lang/                10 language-specific cores, loaded per file type: TypeScript, Python, ORM migrations, Go, Rust, Kotlin, C/C++, shell scripts
  standards/             147 on-demand standards, including the full text of every rule
  agents/                19 specialized subagents
  skills/                42 slash-command skills
    audit/trust-patterns.md  IOC catalog for the /audit trust scan
  hooks/                 115 runtime hooks
  .github/scripts/       Validation and maintenance scripts (CI helpers)
  hooks/_lib/            Shared hook libraries (mutation detectors, audit log, suppression, git command normaliser)
  analyzers/             Immutability configs for the end-of-turn analyzers, and their local proof suite
  docs/                  Reference pages for rules, skills, hooks and agents, and the maintenance checklist
    templates/           Templates for a new standard and a new checklist document
  tools/                 Command-line checkers that skills, standards and CI call
  scripts/               Status line and hook bypass helpers
  plugins/               Installable plugin bundles listed in the marketplace manifest
  tests/                 pytest suites, smoke cases, and fixtures
  examples/              Templates for the machine-local config files, copied to the root and never committed
  pyproject.toml         Python dev toolchain, locked in uv.lock
  package.json           Markdown lint toolchain, locked in pnpm-lock.yaml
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

The 147 standards total 29,907 lines. Loading all of them into every conversation would burn the context window. [`rules/index.yml`](rules/index.yml) maps each standard to trigger keywords. When a task matches, e.g. "add a database migration" pulls `database.md`, only the relevant standards load.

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
disagree. Every pull request runs eight CI jobs, the Python suite among them
at 100% branch coverage. [`tests/README.md`](tests/README.md) covers the test
layout, the drift gate and the CI jobs.

Each top-level folder documents itself:

| Folder | README |
|:-------|:-------|
| [`docs/`](docs/) | [Rules, skills, hooks, agents and maintenance](docs/README.md) |
| [`standards/`](standards/) | [On-demand standards](standards/README.md) |
| [`tests/`](tests/) | [Test suites, drift gate and CI](tests/README.md) |
| [`tools/`](tools/) | [Command-line checkers](tools/README.md) |
| [`scripts/`](scripts/) | [Session and release helpers](scripts/README.md) |
| [`examples/`](examples/) | [Templates for machine-local config](examples/README.md) |
| [`plugins/`](plugins/) | [Installable plugin bundles](plugins/README.md) |

## Support

| Need | Where |
|:-----|:------|
| Bug report or feature request | [GitHub Issues](https://github.com/andrehahm/claude-rules/issues) |
| Security report | [Private security advisory](https://github.com/andrehahm/claude-rules/security/advisories/new) |
| Setup | [Setup guide](SETUP.md) |
| Contributing | [Contribution guide](CONTRIBUTING.md) |
| Conduct | [Code of conduct](CODE_OF_CONDUCT.md) |

## Security

Report vulnerabilities privately through
[a security advisory](https://github.com/andrehahm/claude-rules/security/advisories/new),
never a public issue. [`SECURITY.md`](SECURITY.md) carries the threat model,
the supported versions, and the supply-chain controls.

Hooks are advisory. They stop an accidental destructive command; they are not
a sandbox and do not contain untrusted code.

## License

[MIT](LICENSE)
