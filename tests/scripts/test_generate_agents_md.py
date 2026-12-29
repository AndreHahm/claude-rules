from __future__ import annotations

import importlib.util
import runpy
import sys
from pathlib import Path
from types import ModuleType

import pytest
from faker import Faker

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / ".github" / "scripts" / "generate-agents-md.py"


@pytest.fixture
def module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("generate_agents_md", SCRIPT)
    assert spec is not None and spec.loader is not None
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def _source(root: Path, faker: Faker, lines: int = 3) -> bytes:
    content = "".join(f"{faker.sentence()}\n" for _ in range(lines)).encode()
    (root / "CLAUDE.md").write_bytes(content)
    return content


def test_generate_writes_an_exact_copy(
    module: ModuleType, tmp_path: Path, faker: Faker
) -> None:
    # Arrange
    content = _source(tmp_path, faker)

    # Act
    exit_code = module.run(tmp_path, check=False)

    # Assert
    assert exit_code == 0
    assert (tmp_path / "AGENTS.md").read_bytes() == content


def test_check_passes_on_a_matching_copy(
    module: ModuleType,
    tmp_path: Path,
    faker: Faker,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Arrange
    content = _source(tmp_path, faker)
    (tmp_path / "AGENTS.md").write_bytes(content)

    # Act
    exit_code = module.run(tmp_path, check=True)

    # Assert
    assert exit_code == 0
    assert "PASSED" in capsys.readouterr().out


def test_check_fails_on_drift_and_writes_nothing(
    module: ModuleType,
    tmp_path: Path,
    faker: Faker,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Arrange
    _source(tmp_path, faker)
    stale = faker.sentence().encode()
    (tmp_path / "AGENTS.md").write_bytes(stale)

    # Act
    exit_code = module.run(tmp_path, check=True)

    # Assert
    assert exit_code == 1
    assert "make agents-md" in capsys.readouterr().out
    assert (tmp_path / "AGENTS.md").read_bytes() == stale


def test_check_fails_when_the_copy_is_missing(
    module: ModuleType, tmp_path: Path, faker: Faker
) -> None:
    # Arrange
    _source(tmp_path, faker)

    # Act
    exit_code = module.run(tmp_path, check=True)

    # Assert
    assert exit_code == 1
    assert not (tmp_path / "AGENTS.md").exists()


def test_a_source_over_the_line_limit_fails_both_modes(
    module: ModuleType,
    tmp_path: Path,
    faker: Faker,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Arrange
    _source(tmp_path, faker, lines=module.MAX_LINES + 1)

    # Act
    results = [module.run(tmp_path, check=mode) for mode in (False, True)]

    # Assert
    assert results == [1, 1]
    assert "over the limit" in capsys.readouterr().out
    assert not (tmp_path / "AGENTS.md").exists()


def test_a_missing_source_fails_closed(
    module: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Act
    exit_code = module.run(tmp_path, check=True)

    # Assert
    assert exit_code == 1
    assert "cannot read" in capsys.readouterr().out


def test_an_unwritable_copy_fails_closed(
    module: ModuleType,
    tmp_path: Path,
    faker: Faker,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Arrange
    _source(tmp_path, faker)
    (tmp_path / "AGENTS.md").mkdir()

    # Act
    exit_code = module.run(tmp_path, check=False)

    # Assert
    assert exit_code == 1
    assert "cannot write" in capsys.readouterr().out


@pytest.mark.parametrize(("argv", "expected"), [([], 0), (["--check"], 1)])
def test_main_reads_the_check_flag(
    module: ModuleType,
    tmp_path: Path,
    faker: Faker,
    monkeypatch: pytest.MonkeyPatch,
    argv: list[str],
    expected: int,
) -> None:
    # Arrange
    _source(tmp_path, faker)
    monkeypatch.setattr(module, "REPO_ROOT", tmp_path)

    # Act
    exit_code = module.main(argv)

    # Assert
    assert exit_code == expected
    assert (tmp_path / "AGENTS.md").exists() is (expected == 0)


def test_the_script_entry_parses_its_arguments(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--help"])

    # Act
    with pytest.raises(SystemExit) as raised:
        runpy.run_path(str(SCRIPT), run_name="__main__")

    # Assert
    assert raised.value.code == 0
    assert "--check" in capsys.readouterr().out
