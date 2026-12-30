from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

from _helpers.cov_env import apply_coverage_env

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / ".github" / "scripts" / "dependabot-update-kind.py"
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "bot-merge.yml"


def _load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("dependabot_update_kind", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


kinds = _load_script()

PRE_COMMIT_MAJOR = """chore(deps): bump pre-commit/pre-commit-hooks from v5.0.0 to v6.0.0

Bumps the hooks group with 1 update: [https://github.com/pre-commit/pre-commit-hooks](https://github.com/pre-commit/pre-commit-hooks).


Updates `https://github.com/pre-commit/pre-commit-hooks` from v5.0.0 to 6.0.0
- [Release notes](https://github.com/pre-commit/pre-commit-hooks/releases)

---
updated-dependencies:
- dependency-name: https://github.com/pre-commit/pre-commit-hooks
  dependency-version: 6.0.0
  dependency-type: direct:production
  dependency-group: hooks
...

Signed-off-by: dependabot[bot] <support@github.com>
"""

PRE_COMMIT_MINOR = PRE_COMMIT_MAJOR.replace("v6.0.0", "v5.1.0").replace(
    "6.0.0", "5.1.0"
)

ACTIONS_MINOR = """build(ci): bump actions/checkout from 7.0.1 to 7.1.0

Bumps [actions/checkout](https://github.com/actions/checkout) from 7.0.1 to 7.1.0.

---
updated-dependencies:
- dependency-name: actions/checkout
  dependency-version: 7.1.0
  dependency-type: direct:production
  update-type: version-update:semver-minor
...
"""

GROUP_WITH_ONE_MAJOR = """build(deps): bump the minor-patch group with 2 updates

Updates `ruff` from 0.15.1 to 0.15.2
Updates `pytest` from 9.0.2 to 10.0.0

---
updated-dependencies:
- dependency-name: ruff
  update-type: version-update:semver-patch
- dependency-name: pytest
  update-type: version-update:semver-major
...
"""


@pytest.mark.parametrize(
    ("message", "kind"),
    [
        (PRE_COMMIT_MAJOR, "major"),
        (PRE_COMMIT_MINOR, "minor-or-patch"),
        (ACTIONS_MINOR, "minor-or-patch"),
        (GROUP_WITH_ONE_MAJOR, "major"),
        (ACTIONS_MINOR.replace("semver-minor", "semver-major"), "major"),
        ("Bumps x from 1.2.3 to 2.0.0.", "major"),
        ("Bumps x from `0.13.0` to `0.14.0`.", "minor-or-patch"),
    ],
)
def test_update_kind_reads_update_types_and_version_pairs(
    message: str, kind: str
) -> None:
    # Act
    result = kinds.update_kind(message)

    # Assert
    assert result == kind


@pytest.mark.parametrize(
    "message",
    [
        "",
        "Bumps x from 1f2e3d4 to 9a8b7c6.",
        "Bump the hooks group with 1 update",
    ],
)
def test_update_kind_is_unknown_without_a_type_or_a_version_pair(
    message: str,
) -> None:
    # Act
    result = kinds.update_kind(message)

    # Assert
    assert result == "unknown"


def _run(*args: str, stdin: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        input=stdin,
        capture_output=True,
        text=True,
        env=apply_coverage_env(dict(os.environ)),
        timeout=30,
        check=False,
    )


def test_the_script_prints_the_kind_of_the_message_on_stdin() -> None:
    # Act
    proc = _run(stdin=PRE_COMMIT_MAJOR)

    # Assert
    assert (proc.returncode, proc.stdout, proc.stderr) == (0, "major\n", "")


def test_the_script_rejects_arguments_with_exit_code_2() -> None:
    # Act
    proc = _run("extra")

    # Assert
    assert (proc.returncode, proc.stdout, proc.stderr) == (
        2,
        "",
        "usage: dependabot-update-kind.py < commit-message\n",
    )


def test_bot_merge_holds_everything_but_a_minor_or_patch_update() -> None:
    # Arrange
    workflow = WORKFLOW.read_text(encoding="utf-8")

    # Act
    classifies = "python3 .github/scripts/dependabot-update-kind.py" in workflow
    holds = 'if [ "${kind}" != "minor-or-patch" ]; then' in workflow

    # Assert
    assert classifies
    assert holds
    assert "sparse-checkout: .github/scripts/dependabot-update-kind.py" in workflow
