# Security Policy

## Reporting a Vulnerability

Report privately through GitHub Security Advisories:

1. Open <https://github.com/andrehahm/claude-rules/security/advisories/new>.
2. Describe the issue, the affected file, and the impact.
3. Include reproduction steps and the commit you tested against.

Do not open a public issue for a vulnerability. A public issue is visible to
everyone before a fix exists.

Expect an acknowledgement within 5 business days and an assessment within 10.
There is no bounty programme.

## Supported Versions

This repository ships configuration rather than a runtime library. Only the
latest release on `main` receives fixes. Older tags are historical.

| Version | Supported |
|---------|-----------|
| Latest release | yes |
| Anything older | no |

## Threat Model

The product is a set of rules, runtime hooks, and skills loaded by Claude Code
on a developer workstation. Two consequences follow.

**Hooks execute with the developer's own privileges.** A hook that shells out
unsafely, or that is tricked into approving a destructive command, runs as the
person who installed it. Findings in [`hooks/`](hooks) are treated as the
highest severity class in this repository.

**Hooks are advisory, never a sandbox.** They intercept the tool calls they
have patterns for. An equivalent command the patterns do not cover is not
blocked. They exist to stop an accidental destructive action, never to contain
a determined attacker or untrusted code. Use container or VM isolation for
that. A report that a specific dangerous command bypasses a blocker is a
welcome bug report; a report that hooks are bypassable in principle is a
documented limitation.

**Rules and standards are text loaded into a model's context.** A rule that
instructs an agent to exfiltrate data or weaken a security control is a
vulnerability in this repository even though no code executes.

## What Is Not a Vulnerability

- A hook producing a false positive that blocks legitimate work. That is a bug;
  open an issue.
- A documented bypass environment variable. Each one is a deliberate escape
  hatch, listed in the rule that owns it.
- A dependency advisory whose vulnerable code path is unreachable, per the
  section below.

## Supply Chain

| Control | Where |
|---------|-------|
| Every action pinned to the full hash of a commit, enforced by zizmor | [`.github/workflows/`](.github/workflows), [`.github/zizmor.yml`](.github/zizmor.yml) |
| Network egress of every job recorded by harden-runner in audit mode | [`.github/workflows/`](.github/workflows) |
| Automated action, Node, Python and pre-commit bumps, plus security updates for vulnerable packages | [`.github/dependabot.yml`](.github/dependabot.yml) |
| Weekly check of the actionlint pin, the uv range and the runner label, which no Dependabot ecosystem covers | [`.github/workflows/pin-freshness.yml`](.github/workflows/pin-freshness.yml) |
| Static analysis of the workflows themselves | `zizmor` in the CI lint job |
| Code scanning, while the repository is public | CodeQL, `security-extended` query suite |
| Dependency advisories on every pull request, while the repository is public | `actions/dependency-review-action` |
| Supply-chain posture scoring, while the repository is public | [`.github/workflows/scorecard.yml`](.github/workflows/scorecard.yml) |
| Python toolchain locked with hashes, installed with `uv sync --locked` | [`pyproject.toml`](pyproject.toml), [`uv.lock`](uv.lock) |
| Node toolchain locked with integrity hashes, installed with `pnpm install --frozen-lockfile` | [`package.json`](package.json), [`pnpm-lock.yaml`](pnpm-lock.yaml) |
| Registry signatures of every installed Node package | `pnpm audit signatures` in the CI lint job |
| High and critical advisories in the Node toolchain | `pnpm audit --json` piped into [`audit-node-toolchain.py`](.github/scripts/audit-node-toolchain.py) in the CI lint job, failing closed when the output is not a pnpm advisories report |
| Release pull requests opened by a GitHub App token limited to this repository, so CI runs on every release before it is merged | [`.github/workflows/release.yml`](.github/workflows/release.yml) |
| Secret scanning before commit | [`hooks/secret-scanner.py`](hooks/secret-scanner.py) |

### The `re2js` and `katex` overrides

`markdownlint-cli2` 0.24.0 reaches `re2js` 2.8.6, GHSA-gg6h-894w-4m9c, high,
and `katex` 0.16.47, GHSA-238p-pmpm-9mq7, low, through `markdownlint`. The two
overrides in [`pnpm-workspace.yaml`](pnpm-workspace.yaml) lift them to 2.9.1
and 0.19.1, the patched releases. Drop each one once `markdownlint` depends on
a patched range.

### The `picomatch` audit exception

GHSA-fc5q-39xc-vjpf, high, affects `picomatch` 2.3.2, which reaches this
repository only through `markdownlint-cli2`, by way of `globby`, `fast-glob`
and `micromatch`. No `picomatch` release fixes it, so
[`pnpm-workspace.yaml`](pnpm-workspace.yaml) lists the advisory under
`auditConfig.ignoreGhsas` and the Node toolchain audit passes over it.

| Field | Value |
|---|---|
| rule | The Node toolchain audit fails on any high or critical advisory |
| scope | GHSA-fc5q-39xc-vjpf in `pnpm-workspace.yaml` |
| approved_by | Andre Hahm, 2026-12-25 |
| rationale | The flaw is a regular-expression slowdown on repeated extglob patterns. `markdownlint-cli2` only matches the glob patterns written in this repository's [`Makefile`](Makefile), so nobody outside it can supply one, and nothing from the tooling ships in the rules, hooks or skills |
| alternatives | Lowering the audit to critical only, which would hide every later high finding; replacing `markdownlint-cli2` |
| risk | A slow or stalled lint run on a hostile pattern committed to the `Makefile`, which already needs write access to `main` |
| revisit | When `picomatch` publishes a fix or the advisory is withdrawn; remove the `ignoreGhsas` entry and this section then |
