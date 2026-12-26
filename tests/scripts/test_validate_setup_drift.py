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
SCRIPT = REPO_ROOT / ".github" / "scripts" / "validate-setup-drift.py"


@pytest.fixture
def drift() -> ModuleType:
    spec = importlib.util.spec_from_file_location("validate_setup_drift", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _guide(drift: ModuleType, drop: str = "", extra: str = "") -> str:
    parts = ["# Setup\n"]
    for title, mapping in drift.ROWS.items():
        rows = [row for row in mapping if row != drop]
        if extra and title == "Use the config":
            rows.append(extra)
        lines = "".join(f"| {row} | x |\n" for row in rows)
        parts.append(
            f"## {title}\n\nIntro.\n\n| Tool | Note |\n|:-----|:-----|\n{lines}\nAfter.\n"
        )
    return "\n".join(parts)


def _scripts(drift: ModuleType, drop: str = "", extra_tool: str = "") -> str:
    words = sorted(
        {
            word
            for mapping in drift.ROWS.values()
            for words in mapping.values()
            for word in words
        }
    )
    body = "".join(f"run {word}\n" for word in words if word != drop)
    body += "ensure_pkg curl curl\n"
    if extra_tool:
        body += f"ensure_formula {extra_tool} {extra_tool}\n"
    return body


def _tree(root: Path, guide: str, scripts: str) -> Path:
    (root / "scripts" / "setup").mkdir(parents=True)
    (root / "SETUP.md").write_text(guide, encoding="utf-8")
    (root / "scripts" / "setup" / "install.sh").write_text(scripts, encoding="utf-8")
    return root


def test_the_repository_tables_match_its_scripts(drift):
    # Arrange
    root = REPO_ROOT

    # Act
    found = drift.problems(root)

    # Assert
    assert found == []


def test_a_matching_tree_passes(drift, tmp_path, capsys):
    # Arrange
    root = _tree(tmp_path, _guide(drift), _scripts(drift))

    # Act
    code = drift.main(root)

    # Assert
    assert (code, "PASSED" in capsys.readouterr().out) == (0, True)


def test_a_new_row_without_an_entry_fails(drift, tmp_path):
    # Arrange
    root = _tree(tmp_path, _guide(drift, extra="jq"), _scripts(drift))

    # Act
    found = drift.problems(root)

    # Assert
    assert found == ["SETUP.md '## Use the config': row 'jq' has no entry in ROWS"]


def test_a_removed_row_fails(drift, tmp_path):
    # Arrange
    root = _tree(tmp_path, _guide(drift, drop="RTK"), _scripts(drift))

    # Act
    found = drift.problems(root)

    # Assert
    assert found == ["ROWS 'Use the config': 'RTK' is no longer a row of SETUP.md"]


def test_a_word_the_scripts_no_longer_use_fails(drift, tmp_path):
    # Arrange
    root = _tree(tmp_path, _guide(drift), _scripts(drift, drop="pdftoppm"))

    # Act
    found = drift.problems(root)

    # Assert
    assert found == [
        "scripts/setup: 'pdftoppm' for the SETUP.md row 'poppler' is not in the scripts"
    ]


def test_a_tool_the_scripts_install_without_a_row_fails(drift, tmp_path, capsys):
    # Arrange
    root = _tree(tmp_path, _guide(drift), _scripts(drift, extra_tool="jq"))

    # Act
    code = drift.main(root)

    # Assert
    out = capsys.readouterr().out
    assert code == 1
    assert "installs 'jq', which no SETUP.md row names" in out


def test_a_missing_section_reports_its_table_once(drift, tmp_path):
    # Arrange
    guide = _guide(drift).replace("## Develop the repository", "## Something else")
    root = _tree(tmp_path, guide, _scripts(drift))

    # Act
    found = drift.problems(root)

    # Assert
    assert found == ["SETUP.md: no table under '## Develop the repository'"]


def test_the_script_checks_this_repository():
    # Arrange
    env = apply_coverage_env(dict(os.environ))

    # Act
    proc = subprocess.run(
        [sys.executable, str(SCRIPT)],
        capture_output=True,
        text=True,
        env=env,
        timeout=60,
        check=False,
    )

    # Assert
    assert (proc.returncode, proc.stdout.startswith("PASSED")) == (0, True)
