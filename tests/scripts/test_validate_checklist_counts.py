from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

from _helpers.checklist_tree_support import tree, write
from _helpers.cov_env import apply_coverage_env

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / ".github" / "scripts" / "validate-checklist-counts.py"
CHECKLIST = "### 1. One\n- [ ] a\n- [x] b\n### 2. Two\n- [ ] c\n"


@pytest.fixture
def counts() -> ModuleType:
    spec = importlib.util.spec_from_file_location("validate_checklist_counts", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _tree(root: Path, files: dict[str, str]) -> Path:
    tree(root)
    for name, text in files.items():
        write(root, name, text)
    return root


def test_counts_categories_and_items(counts, tmp_path):
    # Arrange
    write(tmp_path, "checklists/sample.md", CHECKLIST)

    # Act
    result = counts.count_checklist_items(str(tmp_path / "checklists/sample.md"))

    # Assert
    assert result == (2, 3)


def test_counts_add_up_across_documents(counts, tmp_path, capsys):
    # Arrange
    root = _tree(tmp_path, {})

    # Act
    code = counts.main(str(root))

    # Assert
    assert code == 0
    assert capsys.readouterr().out.splitlines()[0] == (
        "Checklist: 3 categories, 4 items in 2 documents"
    )


def test_a_document_that_breaks_the_template_fails(counts, tmp_path, capsys):
    # Arrange
    root = _tree(tmp_path, {"checklists/checklist-gamma.md": CHECKLIST})

    # Act
    code = counts.main(str(root))

    # Assert
    assert code == 1
    assert capsys.readouterr().err.startswith(
        "ERROR: checklist documents break the template:\n"
        "checklists/checklist-gamma.md: missing frontmatter"
    )


def test_mismatched_declarations_are_reported(counts, tmp_path, capsys):
    # Arrange
    root = _tree(
        tmp_path,
        {
            "CLAUDE.md": "A 5 categories list with 4 items.\n",
            "README.md": "3 categories and 40 items.\n",
        },
    )

    # Act
    code = counts.main(str(root))

    # Assert
    assert code == 1
    assert capsys.readouterr().out == (
        "Checklist: 3 categories, 4 items in 2 documents\n\nCount mismatches found:\n"
        "  CLAUDE.md: declares 5 categories, checklist has 3\n"
        "  README.md: declares 40 items, checklist has 4 (diff > 10)\n"
    )


def test_matching_declarations_pass(counts, tmp_path, capsys):
    # Arrange
    root = _tree(tmp_path, {})

    # Act
    code = counts.main(str(root))

    # Assert
    assert (code, capsys.readouterr().out.splitlines()[-1]) == (
        0,
        "All count declarations match.",
    )


@pytest.mark.parametrize("leftover", [{}, {"checklists/checklist.md": CHECKLIST}])
def test_no_checklist_document_fails_closed(counts, tmp_path, capsys, leftover):
    # Arrange
    root = tmp_path
    for name, text in leftover.items():
        write(root, name, text)

    # Act
    code = counts.main(str(root))

    # Assert
    assert code == 1
    assert capsys.readouterr().err.startswith(
        "ERROR: no checklist document matches checklists/checklist-*.md under "
    )


def test_the_script_validates_this_repository():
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
    assert (proc.returncode, proc.stdout.splitlines()[-1]) == (
        0,
        "All count declarations match.",
    )
