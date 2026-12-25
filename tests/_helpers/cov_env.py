from __future__ import annotations

import os
import sys
from collections.abc import Mapping
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SUBPROCESS_COV_DIR = REPO_ROOT / "tests" / "_subprocess_cov"
# Holds [tool.coverage]; subprocesses read it through COVERAGE_PROCESS_START.
COVERAGE_CONFIG_PATH = REPO_ROOT / "pyproject.toml"
# Must match data_file in [tool.coverage.run], so subprocess shards land beside
# the controller's data and pytest-cov combines them.
COVERAGE_DATA_FILE = REPO_ROOT / ".coverage" / "coverage"
EMPTY_BYPASS_REGISTRY = os.devnull
BYPASS_STATE_VAR = "CLAUDE_BYPASS_STATE"
AUDIT_DISABLE_VAR = "CLAUDE_HOOK_AUDIT_DISABLE"


def coverage_active() -> bool:
    """True when this process is being measured, so its children must be too.

    A loaded pytest_cov module is no signal: the plugin loads on every run,
    --no-cov included, and a child measured then writes a shard nothing combines.
    """
    if "COVERAGE_PROCESS_START" in os.environ or "COVERAGE_RUN" in os.environ:
        return True
    cov_module = sys.modules.get("coverage")
    if cov_module is None:
        return False
    coverage_cls = getattr(cov_module, "Coverage", None)
    if coverage_cls is None:
        return False
    current = getattr(coverage_cls, "current", lambda: None)
    return current() is not None


def _with_subprocess_coverage(env: dict[str, str]) -> dict[str, str]:
    existing = env.get("PYTHONPATH", "")
    pythonpath = (
        f"{SUBPROCESS_COV_DIR}{os.pathsep}{existing}"
        if existing
        else str(SUBPROCESS_COV_DIR)
    )
    return {
        "COVERAGE_FILE": str(COVERAGE_DATA_FILE),
        "COVERAGE_CORE": "ctrace",
        **env,
        "COVERAGE_PROCESS_START": str(COVERAGE_CONFIG_PATH),
        "CLAUDE_COVERAGE_ROOT": str(REPO_ROOT),
        "PYTHONPATH": pythonpath,
    }


def apply_coverage_env(
    env: Mapping[str, str], *, force_active: bool | None = None
) -> dict[str, str]:
    active = coverage_active() if force_active is None else force_active
    isolated = {
        AUDIT_DISABLE_VAR: "1",
        BYPASS_STATE_VAR: EMPTY_BYPASS_REGISTRY,
        **env,
    }
    if not active:
        return isolated
    return _with_subprocess_coverage(isolated)
