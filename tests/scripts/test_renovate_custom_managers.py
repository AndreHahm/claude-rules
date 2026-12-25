from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
RENOVATE_CONFIG = json.loads((REPO_ROOT / "renovate.json").read_text(encoding="utf-8"))
CUSTOM_MANAGERS = RENOVATE_CONFIG["customManagers"]


def _python_pattern(renovate_pattern: str) -> re.Pattern[str]:
    return re.compile(renovate_pattern.replace("(?<", "(?P<"))


def _target_file(manager: dict[str, object]) -> Path:
    patterns = manager["managerFilePatterns"]
    assert isinstance(patterns, list)
    assert len(patterns) == 1
    exact = patterns[0].strip("/").removeprefix("^").removesuffix("$")
    return REPO_ROOT / exact.replace("\\.", ".")


@pytest.mark.parametrize(
    "manager", CUSTOM_MANAGERS, ids=[m["description"] for m in CUSTOM_MANAGERS]
)
def test_each_custom_manager_finds_exactly_one_pin(manager: dict[str, object]) -> None:
    # Arrange
    text = _target_file(manager).read_text(encoding="utf-8")
    match_strings = manager["matchStrings"]
    assert isinstance(match_strings, list)

    # Act
    matches = [m for p in match_strings for m in _python_pattern(p).finditer(text)]

    # Assert
    assert len(matches) == 1
    assert matches[0].group("currentValue")
