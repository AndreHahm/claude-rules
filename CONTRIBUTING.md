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

make install
```

The repository is developed on macOS and Linux, and both are supported.
[`.mise.toml`](.mise.toml) pins Python 3.14, Node 26 and actionlint,
and it is the only place they are pinned: the CI workflows read every version
from it, so a bump there changes what CI runs. `mise install` provides all
three. Without mise, `uv python install 3.14` provides the Python, and
`make install` reads the version from `.mise.toml` and passes it to uv, so
`.venv` is built on 3.14 even when a newer Python is installed.

uv itself is pinned exactly by `required-version` in
[`pyproject.toml`](pyproject.toml): CI installs that version, and any other
version of uv stops with `Required uv version ... does not match the running
version`. Install the pinned version with `uv self update <version>`. pnpm is
pinned by `packageManager` in [`package.json`](package.json).

The setup also needs git and make, plus these system packages for the tests:

| Package | macOS | Debian or Ubuntu | Needed by |
|---------|-------|------------------|-----------|
| poppler | `brew install poppler` | `sudo apt install poppler-utils` | [`tools/figure-check.py`](tools/figure-check.py) and its tests |
| ImageMagick | Not needed, `sips` is built in | `sudo apt install imagemagick` | The change-marker check of [`hooks/frontend-render-gate.py`](hooks/frontend-render-gate.py) |
| actionlint | `mise install`, or `brew install actionlint` | `mise install`, or the release binary from [rhysd/actionlint](https://github.com/rhysd/actionlint/releases) matching the version in `.mise.toml` | `make lint-actions`, which skips with a notice when it is missing |

Never install Homebrew on Linux; use the distribution's package manager.

`make install` runs `uv sync --locked` on the Python that `.mise.toml` names,
which builds `.venv` from [`uv.lock`](uv.lock), and `pnpm install
--frozen-lockfile --ignore-scripts`, which builds `node_modules` from [`pnpm-lock.yaml`](pnpm-lock.yaml). The Python tools
are declared once in the `dev` group of [`pyproject.toml`](pyproject.toml), and
both lockfiles carry every transitive package with its integrity hash. CI
installs from the same two lockfiles, so a version bump lands in one place and
cannot drift between your machine and the pipeline. After changing a pin, run
`uv lock` or `pnpm install` and commit the lockfile with it. The pnpm
version comes from `packageManager` in [`package.json`](package.json), which
is the version CI installs. Node 26 no longer bundles `corepack`, so install
that pnpm version yourself.

The Node toolchain exists only to run `markdownlint-cli2` for `make lint-md`.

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
| `make lint` | ruff, actionlint, yamllint, zizmor, markdownlint, lint-skills |
| `make typecheck` | mypy --strict |
| `make validate` | `make validate-structure`, which parses every tracked JSON file and the rule index, checks the index paths and unclosed code fences, then every gating `validate-*` script under [`.github/scripts/`](.github/scripts). [`validate-clarity.py`](.github/scripts/validate-clarity.py) is advisory, always exits 0, and runs by hand |

Run `make format` before `make lint` if the formatter complains. Individual
targets are listed by `make help`.

[`.pre-commit-config.yaml`](.pre-commit-config.yaml) mirrors the same tools
at the versions pinned in [`pyproject.toml`](pyproject.toml); a
different ruff locally gives a green commit and a red pipeline. Install it
once with `pre-commit install && pre-commit install --hook-type commit-msg`,
and run it by hand with `pre-commit run --all-files`. Its `local` hooks run the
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
[`hooks/conventional-commits.py`](hooks/conventional-commits.py) and consumed
by release-please. The type decides whether a release pull request opens and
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

## Releases

You do not tag anything. Every push to `main` runs
[`.github/workflows/release.yml`](.github/workflows/release.yml), which opens
or updates one release pull request. That pull request raises the version in
[`.release-please-manifest.json`](.release-please-manifest.json),
[`package.json`](package.json),
[`.claude-plugin/marketplace.json`](.claude-plugin/marketplace.json) and both
plugin manifests, and prepends the new section to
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
