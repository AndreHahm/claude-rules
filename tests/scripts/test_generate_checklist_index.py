from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

from _helpers.checklist_tree_support import README, tree, write
from _helpers.cov_env import apply_coverage_env

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / ".github" / "scripts" / "generate-checklist-index.py"


@pytest.fixture
def module(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    spec = importlib.util.spec_from_file_location("generate_checklist_index", SCRIPT)
    assert spec is not None and spec.loader is not None
    loaded = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, loaded)
    spec.loader.exec_module(loaded)
    return loaded


def readme_of(root: Path) -> str:
    return (root / "checklists" / "README.md").read_text(encoding="utf-8")


def test_writes_the_routing_tables(
    module: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    root = tree(tmp_path)

    # Act
    code = module.run(root, check=False)

    # Assert
    assert code == 0
    assert "UPDATED" in capsys.readouterr().out
    assert "| 3 | Three | [`checklist-beta.md`](checklist-beta.md) |" in readme_of(root)


def test_a_round_trip_leaves_a_current_index_unchanged(
    module: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    root = tree(tmp_path)
    module.run(root, check=False)
    written = readme_of(root)
    capsys.readouterr()

    # Act
    code = module.run(root, check=True)

    # Assert
    assert code == 0
    assert "PASSED" in capsys.readouterr().out
    assert readme_of(root) == written


def test_check_fails_on_stale_tables_and_writes_nothing(
    module: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    root = tree(tmp_path)

    # Act
    code = module.run(root, check=True)

    # Assert
    assert code == 1
    assert "is stale" in capsys.readouterr().out
    assert readme_of(root) == README


def test_fails_on_an_invalid_document(
    module: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    root = tree(tmp_path)
    write(root, "checklists/checklist-gamma.md", "# Gamma\n")

    # Act
    code = module.run(root, check=False)

    # Assert
    assert code == 1
    assert (
        "checklists/checklist-gamma.md: missing frontmatter" in capsys.readouterr().out
    )


def test_main_parses_the_check_flag(
    module: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Arrange
    root = tree(tmp_path)
    monkeypatch.setattr(module, "REPO_ROOT", root)

    # Act
    code = module.main(["--check"])

    # Assert
    assert (code, readme_of(root)) == (1, README)


def test_the_repository_index_is_current() -> None:
    # Arrange
    env = apply_coverage_env(dict(os.environ))

    # Act
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--check"],
        capture_output=True,
        text=True,
        env=env,
        timeout=60,
        check=False,
    )

    # Assert
    assert (proc.returncode, proc.stdout.strip()) == (
        0,
        "PASSED: checklists/README.md matches the checklist frontmatter.",
    )
