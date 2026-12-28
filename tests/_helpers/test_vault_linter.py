from __future__ import annotations

from pathlib import Path

import pytest
from faker import Faker

from _helpers.vault_linter import VAULT_HEALTH_RELATIVE, vault_health_path


def test_the_linter_is_found_in_the_vault_the_variable_names(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, faker: Faker
) -> None:
    # Arrange
    vault = tmp_path / faker.word()
    linter = vault / VAULT_HEALTH_RELATIVE
    linter.parent.mkdir(parents=True)
    linter.write_text("")
    monkeypatch.setenv("SECOND_BRAIN_VAULT", str(vault))

    # Act
    found = vault_health_path()

    # Assert
    assert found == linter


def test_a_vault_without_the_linter_gives_none(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, faker: Faker
) -> None:
    # Arrange
    vault = tmp_path / faker.word()
    vault.mkdir()
    monkeypatch.setenv("SECOND_BRAIN_VAULT", str(vault))

    # Act
    found = vault_health_path()

    # Assert
    assert found is None


def test_a_missing_vault_gives_none(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, faker: Faker
) -> None:
    # Arrange
    monkeypatch.setenv("SECOND_BRAIN_VAULT", str(tmp_path / faker.word()))

    # Act
    found = vault_health_path()

    # Assert
    assert found is None
