# Contributing

Thanks for taking the time. This repository is an opinionated engineering
config, so a change here changes how an agent behaves on someone's machine.
The bar is correspondingly high, and most of it is mechanical.

## TL;DR

Fork, branch, run `make test-all` until it is green, and open a pull request
with a Conventional Commits title. CI runs eight jobs and every one of them
must pass. Your commit type decides the next version and its changelog entry,
so the type is not cosmetic.

## Getting Set Up

```bash
git clone https://github.com/andrehahm/claude-rules.git
cd claude-rules
scripts/setup/install-macos.sh install --dev     # macOS
scripts/setup/install-linux.sh install --dev     # Debian or Ubuntu
```

[`SETUP.md`](SETUP.md) owns every install step and version for macOS and Linux, including the manual path without the script. The script installs the pinned toolchain, runs `make install`, which builds `.venv` and `node_modules` from the two lockfiles, and registers the git hooks with `prek install`. After changing a pin, run `uv lock` or `pnpm install` and commit the lockfile with it.

## The Local Gate

Run this before every push. It is the same set CI runs, so a green run here is
a green pipeline. It runs in a git checkout: `make validate`, `make
mutation-scan`, actionlint and part of the test suite read the repository
through git, and fail in a copy that is not one.

```bash
make test-all
```

That expands to:

| Target | What it does |
|--------|--------------|
| `make test-cov` | pytest with branch coverage over hooks and scripts, gated at 100% with no omitted files or excluded lines |
| `make test-smoke` | every hook run against its fixtures by [`hook-smoke.py`](.github/scripts/hook-smoke.py), with the cases in [`hook-smoke-cases.json`](tests/fixtures/hook-smoke-cases.json) |
| `make benchmark` | every registered PreToolUse hook under 500 ms |
| `make mutation-scan` | the in-place mutation scan CI runs over every tracked JS and TS file |
| `make lint` | ruff, actionlint, yamllint, zizmor, markdownlint, lint-skills, ShellCheck over the setup scripts |
| `make typecheck` | mypy --strict |
| `make validate` | `make validate-structure`, which parses every tracked JSON file and the rule index, checks the index paths and unclosed code fences, then the plugin pack checks `make plugins-check` and `make plugins-validate`, then every gating `validate-*` script under [`.github/scripts/`](.github/scripts). [`validate-clarity.py`](.github/scripts/validate-clarity.py) is advisory, always exits 0, and runs by hand |

`make fuzz` runs each Atheris target under [`fuzz/`](fuzz/) for 60 seconds,
or `FUZZ_SECONDS`, against the hook parsers that read text the model wrote. It
is not part of `make test-all`. Atheris ships wheels for Linux x86_64 only, so
elsewhere the target skips and the Fuzz job in CI covers it. A crash leaves
its input under `.fuzz/`.

Run `make format` before `make lint` if the formatter complains. Individual
targets are listed by `make help`.

The packs under [`plugins/`](plugins/) are generated copies. After changing a
rule, standard, hook, skill or agent, or the `metadata` lists in a pack's
`.claude-plugin/plugin.json`, run `make plugins` and commit the regenerated
packs with the change. `make plugins-check` fails while a pack is stale.
[`plugins/README.md`](plugins/README.md) explains what the generator copies.

[`AGENTS.md`](AGENTS.md) holds the tool-neutral rules for Codex and other
agents, and [`CLAUDE.md`](CLAUDE.md) the full rules for Claude Code. They are
written separately: `AGENTS.md` names no skill, hook, agent or Claude-only
path. A rule change that applies to every agent goes into both. Both files stay
under 200 lines.

CI runs the suite in four shards balanced by
[`.test_durations`](.test_durations). After adding or removing many tests,
refresh it from the `test-durations` artifact of a green CI run on `main`, as
[`tests/README.md`](tests/README.md) describes, and commit the file.

[`.pre-commit-config.yaml`](.pre-commit-config.yaml) mirrors the same tools
at the versions pinned in [`pyproject.toml`](pyproject.toml); a
different ruff locally gives a green commit and a red pipeline. [prek](https://github.com/j178/prek) runs it: register it
once with `uv run prek install`, which installs both the pre-commit and the
commit-msg hook, and run it by hand with `uv run prek run --all-files`. Its `local` hooks run the
repository's own guardrails against the staged diff, the same scripts the
Claude Code runtime hooks call, so a commit made outside the agent still gets
the checks.

`make lint` includes zizmor. When you touch
[`release-please-config.json`](release-please-config.json), a version field it
lists, or [`.release-please-manifest.json`](.release-please-manifest.json),
run the check CI runs:

```bash
python3 .github/scripts/validate-release-config.py
```

It fails when an `extra-files` entry points at a missing file, when its
`jsonpath` matches nothing, or when any matched version differs from the
current version. That is the manifest version once a release exists, and the
`initial-version` from the config before the first one.

## Commit Messages

[Conventional Commits](https://www.conventionalcommits.org/), enforced by
[`hooks/conventional-commits.py`](hooks/conventional-commits.py), in a Claude
Code session and as the git `commit-msg` hook that `prek install` registers,
and consumed by release-please. The type decides whether a release pull request opens and
where the entry lands in [`CHANGELOG.md`](CHANGELOG.md):

| Type | Opens a release | Changelog section | Use for |
|------|-----------------|-------------------|---------|
| `feat` | yes | Added | A new rule, standard, skill, hook, or agent |
| `fix` | yes | Fixed | A hook that misfires, a broken cross-reference, a wrong rule |
| `perf` | yes | Performance | A hook that got faster |
| `refactor` | no | hidden | Restructuring with no behavior change |
| `revert` | yes | Reverted | Undoing a previous change |
| `docs` | yes | Documentation | Rules, standards and docs prose |
| `build` | no | hidden | Toolchain and dependency bumps |
| `test`, `style`, `ci`, `chore` | no | hidden | Everything else |

A breaking change adds `!` after the type or a `BREAKING CHANGE:` footer. In
this repository breaking means a rule that reverses previous guidance, a
removed bypass variable, or a hook that now blocks something it used to allow.

Versions start at `1.0.0-alpha.0`. While the version carries the `alpha`
suffix, every release raises only the alpha number, whatever the commit types.
After the move to `1.0.0`, described under
[Releasing and Versioning](README.md#releasing-and-versioning), `feat` raises
the minor, a breaking change the major, and every other releasing type the
patch.

Two things never appear in a commit message, a pull request description, or a
code comment, and both are blocked by hooks:

- AI attribution of any kind, including `Co-authored-by` trailers.
- Workflow process language: phase numbers, references to a planning document,
  or paths into a spec folder.

## Writing Rules and Standards

Prose in this repository follows the same discipline the rules describe.

- Normative statements use one keyword from
  [`rules/normative-keywords.md`](rules/normative-keywords.md). Lowercase is
  the default.
- Every mention of a file that exists in the repository is a Markdown link.
  Enforced by
  [`.github/scripts/validate-markdown-links.py`](.github/scripts/validate-markdown-links.py).
- No em dashes, no parentheses in prose outside the four documented carve-outs,
  no emoji, no ASCII diagrams. Use Mermaid when a diagram is needed.
- A new standard carries the frontmatter from
  [`docs/templates/STANDARDS.md`](docs/templates/STANDARDS.md), with its
  triggers, or it never loads. Run `make index` to regenerate
  [`rules/index.yml`](rules/index.yml); never edit the index by hand. A
  changed standard raises its `version`.
- A new checklist document carries the frontmatter and sections from
  [`docs/templates/CHECKLIST.md`](docs/templates/CHECKLIST.md) and holds at
  most five categories. Run `make index` to regenerate the routing tables in
  [`checklists/README.md`](checklists/README.md).

## Writing Hooks

A hook runs on someone's machine, on every matching tool call, with their
privileges. It gets the strictest review in the repository.

- Fail closed on input a guard cannot read. Read the payload with
  `read_hook_payload` from [`hooks/_lib/hook_input.py`](hooks/_lib/hook_input.py),
  which blocks with exit 2 on stdin that is not a JSON object, a `tool_input`
  that is not an object, or a text field that is not a string. A hook that
  only informs, such as a PostToolUse or SessionStart hook, never blocks.
- Send an advisory, a finding that does not block, through `emit_warning` in
  [`hook_warning.py`](hooks/_lib/hook_warning.py). It shows the warning to the
  user and hands it to the model with an instruction to investigate, then fix
  it or say why it does not apply. The model never sees stderr from a hook that
  exits 0, and `systemMessage` reaches only the user, so `make validate` fails
  an advisory sent any other way.
- Stay fast. The benchmark gate in CI holds hooks under 500 ms.
- Work on macOS and Linux. A hook runs on the `python3` on `PATH`, 3.12 or
  newer, with the standard library only. A tool that only one platform ships,
  such as `sips` or `sysctl vm.swapusage`, needs a fallback for the other, and
  an install hint names the command for both, through
  [`hooks/_lib/install_hints.py`](hooks/_lib/install_hints.py). Tests that
  depend on the platform stub the tool, patch `sys.platform`, or skip on the
  other platform, so the suite passes on both.
- Ship tests under [`tests/hooks/<hook-name>/`](tests) covering the block case,
  the allow case, and the bypass.
- Provide both bypass channels: the parent-shell variable
  `<HOOK_NAME>_DISABLE=1`, and the TTL registry, read through `is_bypassed`
  from [`hooks/_lib/bypass.py`](hooks/_lib/bypass.py). Document the variable in
  the rule that owns the hook. The few hooks that carry no bypass by design are
  named in [`docs/hooks.md`](docs/hooks.md).
- Never invent a source-comment marker to suppress a hook. Escape hatches live
  in the environment variable or the TTL registry, never in a contributor's
  source file.
- Register its ID in `STANDARD_HOOKS` in
  [`hooks/_lib/hook_profile.py`](hooks/_lib/hook_profile.py), or it exits 0 on
  every payload and looks like it passes. Then wire it in
  [`settings.json`](settings.json) and add it to the hooks table in
  [`docs/hooks.md`](docs/hooks.md).

## Source Comments

Project source carries no comments, in any language, including tests. Names,
types, and extracted functions carry the meaning instead. The one exception is
a directive a tool parses, such as `# noqa`, `// eslint-disable-next-line`, or
`# zizmor: ignore[...]`. Enforced by
[`hooks/comment-blocker.py`](hooks/comment-blocker.py).

Reasoning that would have gone in a comment belongs in the pull request
description, where reviewers read it and it cannot drift out of sync.

The workflow files under [`.github/workflows/`](.github/workflows) are
configuration rather than source, and do carry explanatory comments.

## Pull Requests

- One intent per pull request. If the description needs several "and also"
  clauses, split it.
- Open a draft early if you want feedback on direction.
- Keep the diff surgical. Unrelated cleanup in the same diff costs the reviewer
  time verifying lines nobody asked for.
- A problem that CI surfaces is in scope for your pull request even if you did
  not introduce it. See [`rules/found-fix.md`](rules/found-fix.md).
- Update the counts in [`README.md`](README.md) and in [`docs/`](docs/README.md)
  when you add a rule, standard, skill, hook, or agent. `validate-counts.py`
  fails the build otherwise. Add a new skill's row to
  [`docs/skills.md`](docs/skills.md) and a new agent's row to
  [`docs/agents.md`](docs/agents.md), which `validate-registry-drift.py`
  enforces, and a new rule's row to [`docs/rules.md`](docs/rules.md), which no
  check enforces.

## Bot Pull Requests

[`.github/workflows/bot-merge.yml`](.github/workflows/bot-merge.yml)
squash-merges a pull request from Dependabot once every check on its head
commit is green. The release pull request never merges this way. Three
repository variables decide what else it merges. Each takes `0` for no or `1`
for yes; an unset variable takes its default, and any other value fails the
run.

| Variable | Default | Effect |
|:---------|:--------|:-------|
| `BOTM_ENABLED` | `1` | `0` turns bot-merge off, so every bot pull request waits for a maintainer |
| `BOTM_AUTO_MERGE_MAJOR` | `1` | `0` leaves a pull request with a semver-major update open, read from the `update-type` lines and the `from X to Y` versions in the commit message; a message with neither also stays open |
| `BOTM_INCLUDE_PYTHON` | `0` | `1` lets the Python pull requests, the `dependabot/uv/` and `dependabot/pip/` branches, merge on their own as well |

The maintainer sets these variables for this repository. A contributor cannot
change them here, but every fork has its own variables, and bot-merge in a
fork reads the fork's values. To set them in your fork, open the fork on
GitHub, then Settings, then Secrets and variables, then Actions, and choose
the Variables tab. Add or edit the variable and save. The next bot-merge run
in the fork reads the new value.

On the command line, with `<your-account>` standing for the account that owns
the fork:

```bash
gh variable list --repo <your-account>/claude-rules
gh variable set BOTM_INCLUDE_PYTHON --body 1 --repo <your-account>/claude-rules
```

## Releases

You do not tag anything. Every push to `main` runs
[`.github/workflows/release.yml`](.github/workflows/release.yml), which opens
or updates one release pull request. That pull request raises the version in
[`.release-please-manifest.json`](.release-please-manifest.json),
[`package.json`](package.json),
[`.claude-plugin/marketplace.json`](.claude-plugin/marketplace.json) and every
plugin manifest, and prepends the new section to
[`CHANGELOG.md`](CHANGELOG.md). CI runs on it like on any other pull request.
Merging it tags `vX.Y.Z` and publishes the GitHub release.

Releasing is its own decision, not the last step of shipping your change. Your
work is done when your pull request is merged; the release pull request keeps
collecting changes. The maintainer merges it, at most once a week unless a fix
cannot wait, per the release cadence in
[`standards/changelog.md`](standards/changelog.md#release-cadence). An agent
never merges it, and
[`hooks/release-surface-guard.py`](hooks/release-surface-guard.py) blocks the
attempt.

[`CHANGELOG.md`](CHANGELOG.md) is generated from the squash-merged commit
subjects, so write the pull request title as the changelog entry a user would
read. Add the narrative, what changed in the thinking and why, by editing the
release pull request before it is merged.

The workflow authenticates as a GitHub App, because a pull request opened with
`GITHUB_TOKEN` starts no workflow and CI would never run on the release pull
request. It reads the App from the repository secrets
`RELEASE_APP_CLIENT_ID` and `RELEASE_APP_PRIVATE_KEY`, and the App needs read
and write access to contents, issues and pull requests on this repository.

## Code of Conduct

Participation is governed by [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).
