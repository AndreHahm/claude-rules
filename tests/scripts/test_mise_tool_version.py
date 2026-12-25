from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest
from faker import Faker

from _helpers.cov_env import apply_coverage_env

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / ".github" / "scripts" / "mise-tool-version.py"


def _load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("mise_tool_version", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mise_module = _load_script()


def _config(tmp_path: Path, text: str) -> Path:
    path = tmp_path / ".mise.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_reads_a_plain_string_version(tmp_path: Path) -> None:
    # Arrange
    config = _config(tmp_path, '[tools]\npython = "3.14"\nnode = "26"\n')

    # Act
    version = mise_module.tool_version(config, "python")

    # Assert
    assert version == "3.14"


def test_reads_a_version_from_a_table_entry(tmp_path: Path) -> None:
    # Arrange
    config = _config(tmp_path, '[tools]\npython = { version = "3.13" }\n')

    # Act
    version = mise_module.tool_version(config, "python")

    # Assert
    assert version == "3.13"


def test_fails_when_the_tool_is_not_pinned(tmp_path: Path) -> None:
    # Arrange
    config = _config(tmp_path, '[tools]\nnode = "26"\n')

    # Act
    with pytest.raises(SystemExit) as exit_info:
        mise_module.tool_version(config, "python")

    # Assert
    assert exit_info.value.code == (
        f"FAILED: {config} pins no single python version under [tools]"
    )


def test_fails_on_a_list_of_versions(tmp_path: Path) -> None:
    # Arrange
    config = _config(tmp_path, '[tools]\npython = ["3.14", "3.13"]\n')

    # Act
    with pytest.raises(SystemExit) as exit_info:
        mise_module.tool_version(config, "python")

    # Assert
    assert exit_info.value.code == (
        f"FAILED: {config} pins no single python version under [tools]"
    )


def test_fails_on_an_empty_version(tmp_path: Path) -> None:
    # Arrange
    config = _config(tmp_path, '[tools]\npython = ""\n')

    # Act
    with pytest.raises(SystemExit) as exit_info:
        mise_module.tool_version(config, "python")

    # Assert
    assert exit_info.value.code == (
        f"FAILED: {config} pins no single python version under [tools]"
    )


def test_fails_when_tools_is_not_a_table(tmp_path: Path) -> None:
    # Arrange
    config = _config(tmp_path, 'tools = "python"\n')

    # Act
    with pytest.raises(SystemExit) as exit_info:
        mise_module.tool_version(config, "python")

    # Assert
    assert exit_info.value.code == (
        f"FAILED: {config} pins no single python version under [tools]"
    )


def test_fails_on_invalid_toml(tmp_path: Path) -> None:
    # Arrange
    config = _config(tmp_path, "[tools\n")

    # Act
    with pytest.raises(SystemExit) as exit_info:
        mise_module.tool_version(config, "python")

    # Assert
    assert str(exit_info.value.code).startswith(f"FAILED: cannot read {config}: ")


def test_fails_on_a_missing_file(tmp_path: Path, faker: Faker) -> None:
    # Arrange
    config = tmp_path / f"{faker.word()}.toml"

    # Act
    with pytest.raises(SystemExit) as exit_info:
        mise_module.tool_version(config, "python")

    # Assert
    assert str(exit_info.value.code).startswith(f"FAILED: cannot read {config}: ")


def test_main_rejects_a_missing_tool_argument() -> None:
    # Arrange
    argv: list[str] = []

    # Act
    with pytest.raises(SystemExit) as exit_info:
        mise_module.main(argv)

    # Assert
    assert exit_info.value.code == "usage: mise-tool-version.py <tool>"


def test_prints_the_pinned_python_version_of_this_repository() -> None:
    # Arrange
    expected = mise_module.tool_version(REPO_ROOT / ".mise.toml", "python")

    # Act
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "python"],
        capture_output=True,
        text=True,
        env=apply_coverage_env(dict(os.environ)),
        timeout=30,
        check=False,
    )

    # Assert
    assert (proc.returncode, proc.stdout, proc.stderr) == (0, f"{expected}\n", "")


@pytest.mark.parametrize("tool", ["python", "node", "aqua:rhysd/actionlint"])
def test_this_repository_pins_every_tool_ci_reads(tool: str) -> None:
    # Arrange
    config = REPO_ROOT / ".mise.toml"

    # Act
    version = mise_module.tool_version(config, tool)

    # Assert
    assert version.replace(".", "").isdigit()
