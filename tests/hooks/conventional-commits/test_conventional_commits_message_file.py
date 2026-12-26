from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from _helpers.cov_env import apply_coverage_env

HOOK = Path(__file__).resolve().parents[3] / "hooks" / "conventional-commits.py"


def _commit_msg(path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(HOOK), str(path)],
        capture_output=True,
        text=True,
        env=apply_coverage_env(dict(os.environ)),
        timeout=30,
        check=False,
    )


def _message(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "COMMIT_EDITMSG"
    path.write_text(text, encoding="utf-8")
    return path


def test_a_conventional_message_file_passes(tmp_path):
    # Arrange
    path = _message(tmp_path, "feat: add the setup guide\n\nBody line.\n")

    # Act
    result = _commit_msg(path)

    # Assert
    assert (result.returncode, result.stderr) == (0, "")


def test_a_non_conventional_message_file_is_blocked(tmp_path):
    # Arrange
    path = _message(tmp_path, "Updated stuff\n")

    # Act
    result = _commit_msg(path)

    # Assert
    assert result.returncode == 2
    assert "Got: Updated stuff" in result.stderr


def test_git_comment_lines_are_not_part_of_the_message(tmp_path):
    # Arrange
    path = _message(
        tmp_path,
        "# Please enter the commit message for your changes.\n"
        "fix: wire the commit-msg stage\n"
        "# " + "x" * 90 + "\n",
    )

    # Act
    result = _commit_msg(path)

    # Assert
    assert result.returncode == 0


@pytest.mark.parametrize(
    "text",
    [
        "Merge branch 'main' into feat/x\n",
        "fixup! feat: add the setup guide\n",
        "squash! feat: add the setup guide\n",
        "amend! feat: add the setup guide\n",
        "# only a comment\n\n",
    ],
)
def test_git_generated_and_empty_messages_pass(tmp_path, text):
    # Arrange
    path = _message(tmp_path, text)

    # Act
    result = _commit_msg(path)

    # Assert
    assert result.returncode == 0


def test_an_unreadable_message_file_is_blocked(tmp_path):
    # Arrange
    path = tmp_path / "missing" / "COMMIT_EDITMSG"

    # Act
    result = _commit_msg(path)

    # Assert
    assert result.returncode == 2
    assert "could not be read" in result.stderr


def test_the_disable_switch_also_covers_the_message_file(tmp_path):
    # Arrange
    path = _message(tmp_path, "Updated stuff\n")
    env = apply_coverage_env({**os.environ, "CONVENTIONAL_COMMITS_DISABLE": "1"})

    # Act
    result = subprocess.run(
        [sys.executable, str(HOOK), str(path)],
        capture_output=True,
        text=True,
        env=env,
        timeout=30,
        check=False,
    )

    # Assert
    assert result.returncode == 0
