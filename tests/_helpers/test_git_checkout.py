from __future__ import annotations

from pathlib import Path

from faker import Faker

from _helpers.git_checkout import lacks_git_checkout


def test_checkout_with_git_directory_is_not_skipped(tmp_path: Path) -> None:
    # Arrange
    (tmp_path / ".git").mkdir()

    # Act
    skip = lacks_git_checkout(tmp_path, {})

    # Assert
    assert skip is False


def test_worktree_with_git_file_is_not_skipped(tmp_path: Path, faker: Faker) -> None:
    # Arrange
    (tmp_path / ".git").write_text(f"gitdir: {tmp_path / faker.word()}\n")

    # Act
    skip = lacks_git_checkout(tmp_path, {})

    # Assert
    assert skip is False


def test_local_tree_without_git_is_skipped(tmp_path: Path) -> None:
    # Arrange
    env: dict[str, str] = {}

    # Act
    skip = lacks_git_checkout(tmp_path, env)

    # Assert
    assert skip is True


def test_ci_without_git_still_runs_so_the_broken_setup_fails(tmp_path: Path) -> None:
    # Arrange
    env = {"CI": "true"}

    # Act
    skip = lacks_git_checkout(tmp_path, env)

    # Assert
    assert skip is False


def test_empty_ci_value_counts_as_local(tmp_path: Path) -> None:
    # Arrange
    env = {"CI": ""}

    # Act
    skip = lacks_git_checkout(tmp_path, env)

    # Assert
    assert skip is True
