VENV       := $(CURDIR)/.venv
PYTHON_VERSION := $(shell sed -n 's/^python = "\(.*\)"$$/\1/p' .mise.toml)
tool = $(if $(wildcard $(VENV)/bin/$(1)),$(VENV)/bin/$(1),$(1))

PYTHON     := $(call tool,python3)
PYTEST     := $(call tool,pytest)
COVERAGE   := $(call tool,coverage)
# Must match the directory of data_file in [tool.coverage.run] of pyproject.toml.
COVERAGE_DIR := .coverage
RUFF       := $(call tool,ruff)
MYPY       := $(call tool,mypy)

# Must match the paths the CI Lint job passes to ruff. When the two drift,
# a lint failure only ever surfaces after a push.
LINT_PATHS := hooks scripts tools skills .github/scripts tests analyzers fuzz

# The modules held to mypy --strict. The rest of the tree does not pass yet, so
# widening this list is a deliberate change that comes with the fixes. CI calls
# `make typecheck` rather than repeating the list, so the two cannot drift.
TYPECHECK_PATHS := hooks/mutation-method-blocker.py \
                   hooks/_lib/config_root.py \
                   hooks/_lib/pack_launch.py \
                   hooks/_lib/pack_rules.py \
                   .github/scripts/generate-plugins.py \
                   .github/scripts/plugin_pack_build.py \
                   .github/scripts/plugin_pack_sources.py \
                   hooks/_lib/standards_index.py \
                   hooks/_lib/checklist_index.py \
                   hooks/rule-index-sync.py \
                   .github/scripts/generate-index.py \
                   .github/scripts/generate-checklist-index.py \
                   .github/scripts/validate-standard-versions.py \
                   .github/scripts/validate-release-config.py \
                   .github/scripts/validate-setup-drift.py \
                   .github/scripts/combine-durations.py \
                   hooks/markdown-link-discipline.py \
                   hooks/frontend-render-gate.py \
                   hooks/coverage-exclusion-guard.py \
                   hooks/_lib/coverage_exclusion.py \
                   hooks/_lib/change_marker.py \
                   hooks/_lib/image_dimensions.py \
                   hooks/_lib/publish_commands.py \
                   hooks/_lib/ui_evidence.py \
                   hooks/_lib/ui_surface.py \
                   $(sort $(wildcard hooks/_lib/mutation_*.py)) \
                   $(sort $(wildcard hooks/_lib/polyglot_mutation_*.py)) \
                   hooks/_lib/guard_runner.py \
                   hooks/_lib/python_mutation_detectors.py \
                   hooks/_lib/dedup_detectors.py \
                   hooks/_lib/idempotency_detectors.py \
                   hooks/_lib/analyzer_runs.py \
                   hooks/_lib/analyzer_parsers.py \
                   hooks/_lib/analyzer_batch.py \
                   hooks/_lib/changed_lines.py \
                   hooks/_lib/source_scope.py \
                   hooks/immutability-analyzers.py \
                   hooks/python-mutation-guard.py \
                   hooks/polyglot-immutability-guard.py \
                   hooks/idempotency-guard.py \
                   hooks/dedup-store-guard.py \
                   hooks/test-isolation-guard.py \
                   hooks/ci-rerun-guard.py \
                   hooks/test-isolation-push-gate.py \
                   hooks/_lib/isolation_detectors.py \
                   hooks/_lib/isolation_python.py \
                   hooks/_lib/isolation_text.py \
                   hooks/_lib/isolation_proof.py \
                   tools/test-isolation-proof.py \
                   tools/figure-check.py \
                   hooks/_lib/suppression.py \
                   hooks/_lib/audit_log.py \
                   hooks/_lib/project_workspace.py \
                   hooks/_lib/git_invocation.py \
                   hooks/project-workspace.py \
                   hooks/_lib/aaa_structure.py \
                   hooks/_lib/comment_families.py \
                   hooks/_lib/comment_family_index.py \
                   hooks/_lib/comment_regions.py \
                   hooks/_lib/comment_resolution.py \
                   hooks/_lib/comment_syntax.py \
                   hooks/_lib/edit_resolution.py \
                   hooks/_lib/staged_blobs.py \
                   hooks/_lib/tool_directive.py \
                   hooks/_lib/yaml_shell.py \
                   hooks/test-aaa-markers.py \
                   hooks/comment-blocker.py \
                   hooks/_lib/cli_invocations.py \
                   hooks/_lib/shell_segments.py \
                   hooks/_lib/published_text.py \
                   hooks/_lib/hook_input.py \
                   hooks/_lib/machine_identity.py \
                   hooks/_lib/machine_leak.py \
                   hooks/_lib/machine_leak_sources.py \
                   hooks/machine-leak-guard.py \
                   tools/machine-leak-scan.py \
                   hooks/_lib/sandbox_links.py \
                   hooks/sandbox-link-guard.py \
                   hooks/sandbox-link-audit.py \
                   hooks/_lib/worktree_location.py \
                   hooks/worktree-location-guard.py \
                   hooks/worktree-create.py \
                   hooks/worktree-remove.py \
                   hooks/_lib/temp_sweep.py \
                   hooks/temp-sweeper.py \
                   hooks/docker-ephemeral-guard.py \
                   hooks/release-surface-guard.py \
                   $(sort $(wildcard hooks/_lib/release_*.py)) \
                   hooks/_lib/shell_expansion.py \
                   hooks/_lib/install_hints.py \
                   hooks/host-health-check.py

YAMLLINT   := $(call tool,yamllint)
ZIZMOR     := $(call tool,zizmor)

ACTIONLINT := $(shell command -v actionlint 2>/dev/null)

# Must match the config the CI workflow-lint job passes to yamllint.
YAMLLINT_RULES := {extends: default, rules: {line-length: disable, document-start: disable, truthy: {check-keys: false}}}

# Test selectors. Override on the CLI:
#   make test PYTEST_K="some_keyword"
PYTEST_K   ?=
PYTEST_M   ?=
PYTEST_N   ?= auto

# CI shards. Every shard must get the same PYTEST_SEED: pytest-split breaks
# duration ties by collection order, which pytest-randomly shuffles per seed.
PYTEST_SPLITS  ?= 4
PYTEST_GROUP   ?=
PYTEST_SEED    ?=
DURATIONS_FILE := .test_durations
# Each shard records the tests it ran here; durations-combine merges them.
DURATIONS_DIR  := .durations

PYTEST_OPTS = $(if $(PYTEST_K),-k '$(PYTEST_K)',) $(if $(PYTEST_M),-m '$(PYTEST_M)',)

.PHONY: help install test test-fast test-cov test-shard cov-combine durations-combine test-durations test-analyzers test-smoke benchmark mutation-scan fuzz test-all \
        lint lint-py lint-yaml lint-actions lint-workflows lint-md lint-skills lint-sh \
        format format-check typecheck validate validate-structure index index-check plugins plugins-check plugins-validate standard-versions \
        clean clean-pyc clean-cov

help:
	@echo "Targets:"
	@echo "  install      Sync .venv from uv.lock and node_modules from pnpm-lock.yaml"
	@echo "  test         Run pytest (parallel, no coverage gate)"
	@echo "  test-fast    Run pytest serial, no coverage, fail fast"
	@echo "  test-cov     Run pytest with branch coverage, enforce 100%"
	@echo "  test-shard   Run one CI shard, PYTEST_GROUP of PYTEST_SPLITS, keeping its coverage data"
	@echo "  cov-combine  Combine shard coverage data and enforce 100%"
	@echo "  durations-combine  Merge the shards' recorded durations into DURATIONS_FILE"
	@echo "  test-durations  Re-record DURATIONS_FILE, which balances the CI shards"
	@echo "  test-analyzers  Prove every analyzer catalog rule against the real tools, local only"
	@echo "  test-smoke   Run every hook against its smoke fixtures, as CI does"
	@echo "  benchmark    Hold every hook under 500 ms, as CI does"
	@echo "  mutation-scan  Scan tracked JS and TS files for in-place mutation, as CI does"
	@echo "  fuzz         Run every fuzz/ target for FUZZ_SECONDS each, as CI does; Linux x86_64 only"
	@echo "  test-all     test-cov + test-smoke + benchmark + mutation-scan + lint + typecheck + validate"
	@echo "  lint         All linters: ruff + actionlint + yamllint + zizmor + markdownlint + lint-skills + shellcheck"
	@echo "  lint-sh      ShellCheck over the setup scripts; fails when ShellCheck is not installed"
	@echo "  lint-skills  tools/lint-skills.py --strict over every skill"
	@echo "  lint-md      markdownlint-cli2 over the rules, standards, skills, docs and top-level Markdown"
	@echo "  lint-py      ruff check over LINT_PATHS"
	@echo "  lint-yaml    yamllint over .github/"
	@echo "  lint-workflows  zizmor over .github/workflows/, offline unless GH_TOKEN is set"
	@echo "  lint-actions actionlint over .github/workflows/, skipped when actionlint is not installed"
	@echo "  format       ruff format plus ruff check --fix (writes)"
	@echo "  format-check ruff format --check plus ruff check (read-only)"
	@echo "  typecheck    mypy --strict over TYPECHECK_PATHS"
	@echo "  index        regenerate rules/index.yml and the checklists/README.md routing tables from frontmatter"
	@echo "  index-check  fail when rules/index.yml or the checklist routing tables are stale"
	@echo "  plugins      regenerate every plugin pack under plugins/ from the repository"
	@echo "  plugins-check  fail when a committed plugin pack differs from a fresh generate"
	@echo "  plugins-validate  claude plugin validate --strict on the marketplace and every pack, with a throwaway HOME"
	@echo "  standard-versions  fail a changed standard whose version did not rise"
	@echo "  validate     validate-structure plus every .github/scripts/validate-* check"
	@echo "  validate-structure  Parse tracked JSON and rules/index.yml, check index paths and code fences"
	@echo "  clean        Remove caches, coverage data, build artifacts"
	@echo "  clean-pyc    Remove every __pycache__ folder"
	@echo "  clean-cov    Empty the coverage data folder, COVERAGE_DIR"
	@echo "  help         Print this list"

install:
	uv sync --locked --python $(or $(PYTHON_VERSION),$(error .mise.toml names no python version))
	pnpm install --frozen-lockfile --ignore-scripts
	pnpm rebuild @anthropic-ai/claude-code

test:
	$(PYTEST) -n $(PYTEST_N) --no-cov $(PYTEST_OPTS)

test-fast:
	$(PYTEST) --no-cov -x $(PYTEST_OPTS)

test-cov:
	mkdir -p $(COVERAGE_DIR)
	find $(COVERAGE_DIR) -mindepth 1 -delete
	$(PYTEST) -n $(PYTEST_N) $(PYTEST_OPTS)
	if find $(COVERAGE_DIR) -maxdepth 1 -name 'coverage.*' -print -quit | grep -q .; then $(COVERAGE) combine; fi
	$(COVERAGE) report

test-shard:
	$(if $(PYTEST_GROUP),,$(error PYTEST_GROUP is required, a number from 1 to $(PYTEST_SPLITS)))
	$(if $(PYTEST_SEED),,$(error PYTEST_SEED is required and must match on every shard))
	mkdir -p $(COVERAGE_DIR) $(DURATIONS_DIR)
	find $(COVERAGE_DIR) -mindepth 1 -delete
	cp $(DURATIONS_FILE) $(DURATIONS_DIR)/shard-$(PYTEST_GROUP).json
	$(PYTEST) -n $(PYTEST_N) --randomly-seed=$(PYTEST_SEED) \
		--splits $(PYTEST_SPLITS) --group $(PYTEST_GROUP) \
		--splitting-algorithm least_duration \
		--durations-path $(DURATIONS_DIR)/shard-$(PYTEST_GROUP).json \
		--store-durations --clean-durations \
		--cov-fail-under=0 --cov-report= --durations=15 $(PYTEST_OPTS)
	if find $(COVERAGE_DIR) -maxdepth 1 -name 'coverage.*' -print -quit | grep -q .; then $(COVERAGE) combine; fi
	mv $(COVERAGE_DIR)/coverage $(COVERAGE_DIR)/coverage.shard-$(PYTEST_GROUP)

cov-combine:
	$(COVERAGE) combine
	$(COVERAGE) report
	$(COVERAGE) xml
	$(COVERAGE) html

durations-combine:
	$(PYTHON) .github/scripts/combine-durations.py $(DURATIONS_FILE) $(sort $(wildcard $(DURATIONS_DIR)/shard-*.json))

test-durations:
	mkdir -p $(COVERAGE_DIR)
	find $(COVERAGE_DIR) -mindepth 1 -delete
	$(PYTEST) -n $(PYTEST_N) --store-durations --clean-durations \
		--durations-path $(DURATIONS_FILE) $(PYTEST_OPTS)

test-analyzers:
	$(PYTEST) --no-cov -p no:randomly analyzers/tests

test-smoke:
	$(PYTHON) .github/scripts/hook-smoke.py

benchmark:
	$(PYTHON) .github/scripts/hook-benchmark.py --threshold 500

MUTATION_SCAN_GLOBS := '*.ts' '*.tsx' '*.js' '*.jsx' '*.mjs' '*.cjs' '*.mts' '*.cts'

mutation-scan:
	git ls-files -- $(MUTATION_SCAN_GLOBS) ':!:tests/corpus/' \
		| MUTATION_METHOD_BATCH_MODE=1 $(PYTHON) hooks/mutation-method-blocker.py

# Atheris ships wheels for Linux x86_64 only, so other machines skip the run
# and leave fuzzing to the CI job.
FUZZ_SECONDS   ?= 60
FUZZ_TARGETS   := $(sort $(wildcard fuzz/fuzz-*.py))
FUZZ_ARTIFACTS := .fuzz

fuzz:
ifeq ($(shell uname -sm),Linux x86_64)
	mkdir -p $(FUZZ_ARTIFACTS)
	for target in $(FUZZ_TARGETS); do \
		uv run --locked --group fuzz python "$$target" -max_total_time=$(FUZZ_SECONDS) \
			-timeout=10 -artifact_prefix=$(FUZZ_ARTIFACTS)/ || exit 1; \
	done
else
	@echo "fuzzing needs Linux x86_64, where Atheris ships wheels; skipping"
endif

test-all: test-cov test-smoke benchmark mutation-scan lint typecheck validate

lint: lint-py lint-yaml lint-actions lint-workflows lint-md lint-skills lint-sh

lint-sh:
	@command -v shellcheck >/dev/null || { echo "shellcheck is not installed; SETUP.md lists it" >&2; exit 1; }
	shellcheck -x scripts/setup/*.sh

lint-skills:
	$(PYTHON) tools/lint-skills.py --strict

index:
	$(PYTHON) .github/scripts/generate-index.py
	$(PYTHON) .github/scripts/generate-checklist-index.py

index-check:
	$(PYTHON) .github/scripts/generate-index.py --check
	$(PYTHON) .github/scripts/generate-checklist-index.py --check

plugins:
	$(PYTHON) .github/scripts/generate-plugins.py

plugins-check:
	$(PYTHON) .github/scripts/generate-plugins.py --check

plugins-validate:
	@scratch=$$(mktemp -d) && trap 'rm -r -- "$$scratch"' EXIT && \
	for target in . plugins/*/; do \
	  HOME="$$scratch" CLAUDE_CONFIG_DIR="$$scratch/.claude" pnpm exec claude plugin validate "$$target" --strict || exit 1; \
	done

standard-versions:
	$(PYTHON) .github/scripts/validate-standard-versions.py

lint-md:
	pnpm exec markdownlint-cli2 "rules/*.md" "rules/lang/*.md" "standards/*.md" \
	  "skills/*/SKILL.md" "checklists/*.md" "CLAUDE.md" "AGENTS.md" "README.md" "REVIEW.md" \
	  "CONTRIBUTING.md" "SETUP.md" "SECURITY.md" "CODE_OF_CONDUCT.md" "docs/*.md" "docs/settings-json/*.md" "docs/templates/*.md" \
	  "examples/README.md" "plugins/README.md" "scripts/README.md" \
	  "tests/README.md" "tools/README.md"

validate-structure:
	$(PYTHON) -c "import json, subprocess; files = subprocess.run(['git', 'ls-files', '*.json'], capture_output=True, text=True, check=True).stdout.split(); [json.load(open(f)) for f in files]; print(f'{len(files)} JSON files parse')"
	$(PYTHON) -c "import os, sys, yaml; idx = yaml.safe_load(open('rules/index.yml')); paths = [e.get('path', f'rules/{n}.md') for s in ('always_loaded', 'on_demand') for n, e in (idx.get(s) or {}).items()]; missing = [p for p in paths if not os.path.exists(p)]; [print(f'ERROR: {p} referenced in index.yml does not exist') for p in missing]; print(f'{len(paths)} index.yml paths checked'); sys.exit(1 if missing else 0)"
	@errors=0; \
	for f in rules/*.md skills/*/SKILL.md checklists/*.md; do \
	  count=$$(grep -c '^[[:space:]]*```' "$$f" || true); \
	  if [ $$(( $${count:-0} % 2 )) -ne 0 ]; then \
	    echo "ERROR: $$f has unclosed code block ($$count triple-backtick lines)"; \
	    errors=$$((errors + 1)); \
	  fi; \
	done; \
	if [ "$$errors" -gt 0 ]; then echo "$$errors file(s) with markdown issues"; exit 1; fi; \
	echo "All markdown files valid"

validate: validate-structure index-check plugins-check plugins-validate standard-versions
	@fail=0; \
	for script in validate-counts validate-markdown-links validate-skills \
	              validate-agents validate-settings validate-patterns \
	              validate-cross-refs validate-registry-drift \
	              validate-normative-keywords validate-checklist-counts \
	              validate-instruction-budget validate-public-content \
	              validate-hook-warnings validate-release-config \
	              validate-setup-drift; do \
	  printf '%-34s ' "$$script"; \
	  if output=$$($(PYTHON) .github/scripts/$$script.py 2>&1); then \
	    echo PASS; \
	  else \
	    echo FAIL; printf '%s\n' "$$output"; fail=1; \
	  fi; \
	done; \
	exit $$fail


lint-py:
	$(RUFF) check $(LINT_PATHS)

lint-yaml:
	$(YAMLLINT) -d "$(YAMLLINT_RULES)" .github/

lint-workflows:
	$(ZIZMOR) $(if $(GH_TOKEN),,--offline) --persona=regular --min-severity=low .github/workflows/ .github/dependabot.yml

lint-actions:
ifndef ACTIONLINT
	@echo "actionlint not installed; skipping"
else
	@if [ -d .github/workflows ]; then \
		$(ACTIONLINT); \
	else \
		echo "no .github/workflows; skipping"; \
	fi
endif

format:
	$(RUFF) format $(LINT_PATHS)
	$(RUFF) check --fix $(LINT_PATHS)

format-check:
	$(RUFF) format --check $(LINT_PATHS)
	$(RUFF) check $(LINT_PATHS)

typecheck:
	$(MYPY) --strict $(TYPECHECK_PATHS)

clean: clean-pyc clean-cov
	rm -rf .ruff_cache .mypy_cache .pytest_cache htmlcov coverage.xml .fuzz

clean-pyc:
	$(PYTHON) -c "import pathlib, shutil; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').rglob('__pycache__')]"

clean-cov:
	[ ! -d $(COVERAGE_DIR) ] || find $(COVERAGE_DIR) -mindepth 1 -delete
	rm -f coverage.xml
