# Tests

**TL;DR:** pytest suites for every hook, script and tool, run with `make test` or `make test-cov`. Coverage is 100% branch coverage with nothing excluded, and CI enforces it. `make test-all` adds the smoke cases, the hook benchmark, the mutation scan, the linters, the type checker and the drift gate.

## Running the suite

| Command | What it runs |
|:--------|:-------------|
| `make test` | pytest in parallel, no coverage gate |
| `make test-fast` | pytest serial, no coverage, stops at the first failure |
| `make test-cov` | pytest with branch coverage, fails under 100% |
| `make test-shard PYTEST_GROUP=N PYTEST_SEED=S` | one of the four CI shards, keeping its coverage data in `.coverage/` |
| `make cov-combine` | combines the shards' coverage data, fails under 100% |
| `make durations-combine` | merges the shards' recorded durations into `.test_durations`, fails when two shards ran the same test |
| `make test-durations` | re-records `.test_durations` on this machine |
| `make test-smoke` | every hook against its smoke fixtures, as CI does |
| `make test-analyzers` | every analyzer catalog rule against the real tools, local only |
| `make test-all` | `test-cov`, `test-smoke`, `benchmark`, `mutation-scan`, `lint`, `typecheck` and `validate` |

pytest, coverage and ruff read their settings from [`pyproject.toml`](../pyproject.toml). Coverage data is written to `.coverage/`, which is gitignored. A test that starts a hook or script as a subprocess must pass `COVERAGE_PROCESS_START` and `PYTHONPATH` on to it, or its lines are never measured. [`_helpers/cov_env.py`](_helpers/cov_env.py) builds that environment, and [`_subprocess_cov/sitecustomize.py`](_subprocess_cov/sitecustomize.py) starts coverage inside the child.

CI splits the suite across four runners with pytest-split. The split reads each test's recorded time from [`.test_durations`](../.test_durations); a test missing from it counts at the average and still runs. Every shard gets the same pytest-randomly seed, so all four compute the same split.

Each shard also records the time of every test it ran, and the combine job merges those records. The merge fails when two shards ran the same test, because that means their splits diverged. The merged file is uploaded as the `test-durations` artifact. Refresh the committed file from it after adding or removing many tests, or when one shard runs far longer than the others:

1. Open the latest green CI run on `main` under Actions, then CI.
2. Download the `test-durations` artifact from the run's summary page and unzip it over `.test_durations`.
3. Commit the file.

From the command line:

```bash
run_id="$(gh run list --workflow CI --branch main --status success --limit 1 --json databaseId -q '.[0].databaseId')"
gh run download "$run_id" --name test-durations --dir .
```

CI timings balance the shards better than `make test-durations`, which records them on the local machine.

Tests that take more than 5 seconds on CI carry the `slow` marker. `make test PYTEST_M="not slow"` skips them for a quick local loop; CI always runs them.

## Layout

| Path | What it holds |
|:-----|:--------------|
| [`conftest.py`](conftest.py) | Shared fixtures: `tool_use` builds a hook payload, `run_hook` runs a hook on it, `scratch_repo_root` and `repo_scratch` give a throwaway git repository, and an autouse fixture isolates ambient hook state |
| [`_helpers/`](_helpers/) | Support modules. [`hook_assertions.py`](_helpers/hook_assertions.py) holds `assert_blocked`, `assert_allowed` and `assert_modified`. [`git_checkout.py`](_helpers/git_checkout.py) holds `@requires_git_checkout` |
| [`hooks/`](hooks/) | One folder per hook, named after the hook, plus `_lib/` for the shared hook libraries and suites that run every hook, such as the bypass and malformed-input checks |
| [`scripts/`](scripts/) | Tests for [`.github/scripts/`](../.github/scripts/) and [`scripts/`](../scripts/) |
| [`fixtures/`](fixtures/) | Hook payloads in JSON and the smoke cases in `hook-smoke-cases.json` |
| [`corpus/`](corpus/) | The mutation-method-blocker corpus |
| [`conformance/`](conformance/README.md) | The mutation-method-blocker conformance suite: each case declares the expected verdict |
| Folders named after a tool | Tests for the matching file in [`tools/`](../tools/), such as [`slop-scan/`](slop-scan/) |
| [`statusline/`](statusline/) | Tests for [`scripts/statusline.py`](../scripts/statusline.py) |
| [`trust-patterns/`](trust-patterns/README.md) | Fixtures for the `/audit trust` scan |
| [`ai_review/`](ai_review/), [`security/`](security/), [`shell_segments/`](shell_segments/), [`skills/`](skills/) | Tests for [`hooks/_lib/ai_review.py`](../hooks/_lib/ai_review.py), the mutation blocker's security cases, shell segment parsing, and skill templates |

A test whose code lists tracked files with `git ls-files` takes `@requires_git_checkout`. It skips outside a git checkout and still runs when `CI` is set, so a broken CI checkout fails.

## Drift gate

`make validate` walks every registry against what is on disk and fails when the two disagree. That covers a rule or standard missing from [`rules/index.yml`](../rules/index.yml), a skill or agent missing from [`docs/skills.md`](../docs/skills.md) or [`docs/agents.md`](../docs/agents.md), a test-shaped file left in [`hooks/`](../hooks/) where the bypass smoke test would execute it, a [`SETUP.md`](../SETUP.md) tool table that the setup scripts no longer match, and a count check whose pattern stopped matching. That last one matters most: a check that matches nothing cannot fail, so it reports success while verifying nothing, which is how a stale number survives a green run.

## CI

Every pull request runs nine CI jobs on `ubuntu-26.04`: lint, workflow lint, typecheck, hook tests, the Python suite in four shards, a combine job named `Python unit + integration` that merges their coverage and enforces 100% branch coverage with nothing excluded, a release-config check that every release-please version field matches the current version, CodeQL, and dependency review. Each job records its network egress with harden-runner. Every action is pinned to a commit SHA. Dependabot keeps the actions, the Node and Python packages, and the pre-commit hooks current; the weekly [`pin-freshness.yml`](../.github/workflows/pin-freshness.yml) workflow reports when the actionlint version, the uv range, or the runner image label falls behind.
