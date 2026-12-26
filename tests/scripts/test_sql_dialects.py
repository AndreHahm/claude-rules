from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
HOOKS_DIR = REPO_ROOT / "hooks"
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

from _lib.sql_dialects import project_dialect  # noqa: E402

PYPROJECT_POSTGRES = '[tool.sqlfluff.core]\ndialect = "postgres"\n'
SQLFLUFF_BIGQUERY = "[sqlfluff]\ndialect = bigquery\n"


def _files(root: Path, files: dict[str, str]) -> Path:
    for name, body in files.items():
        destination = root / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(body, encoding="utf-8")
    source = root / "models" / "a.sql"
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text("SELECT 1;\n", encoding="utf-8")
    return source


@pytest.mark.parametrize(
    ("files", "dialect"),
    [
        ({}, "ansi"),
        ({".sqlfluff": SQLFLUFF_BIGQUERY}, "bigquery"),
        ({"pyproject.toml": PYPROJECT_POSTGRES}, "postgres"),
        (
            {"pyproject.toml": PYPROJECT_POSTGRES, ".sqlfluff": SQLFLUFF_BIGQUERY},
            "postgres",
        ),
        (
            {
                "pyproject.toml": PYPROJECT_POSTGRES,
                "models/.sqlfluff": SQLFLUFF_BIGQUERY,
            },
            "bigquery",
        ),
        (
            {"models/.sqlfluff": "[sqlfluff\n", ".sqlfluff": SQLFLUFF_BIGQUERY},
            "bigquery",
        ),
        (
            {"models/pyproject.toml": "[tool", "pyproject.toml": PYPROJECT_POSTGRES},
            "postgres",
        ),
        (
            {
                "models/.sqlfluff": "[sqlfluff]\nrules = AM01\n",
                ".sqlfluff": SQLFLUFF_BIGQUERY,
            },
            "bigquery",
        ),
        (
            {
                "models/pyproject.toml": "[tool.sqlfluff.core]\ndialect = 3\n",
                "pyproject.toml": PYPROJECT_POSTGRES,
            },
            "postgres",
        ),
        (
            {
                "models/pyproject.toml": "[project]\nname = 'x'\n",
                ".sqlfluff": SQLFLUFF_BIGQUERY,
            },
            "bigquery",
        ),
        ({"models/.sqlfluff": "[other]\ndialect = tsql\n"}, "ansi"),
        (
            {"models/pyproject.toml": "tool = 3\n", ".sqlfluff": SQLFLUFF_BIGQUERY},
            "bigquery",
        ),
    ],
)
def test_project_dialect_follows_sqlfluff_precedence(tmp_path, files, dialect):
    # Arrange
    source = _files(tmp_path, files)

    # Act
    found = project_dialect(source)

    # Assert
    assert found == dialect


def test_an_unreadable_config_falls_through(tmp_path):
    # Arrange
    source = _files(tmp_path, {".sqlfluff": SQLFLUFF_BIGQUERY})
    (source.parent / ".sqlfluff").mkdir()
    (source.parent / "pyproject.toml").mkdir()

    # Act
    found = project_dialect(source)

    # Assert
    assert found == "bigquery"
