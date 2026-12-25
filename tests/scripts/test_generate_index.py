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
SCRIPT = REPO_ROOT / ".github" / "scripts" / "generate-index.py"

STANDARD = (
    "---\nid: STD-0001\nname: alpha\ndescription: Alpha\nkind: domain\n"
    "tags: [testing]\ncore: null\ntriggers: [alpha]\nenforced-by: []\nversion: 1.0.0\n---\n"
)
INDEX = (
    "always_loaded:\n\nlang:\n\non_demand:\n  alpha:\n    path: standards/alpha.md\n"
    "    description: Alpha\n    triggers: [alpha]\n"
)


@pytest.fixture
def module(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    spec = importlib.util.spec_from_file_location("generate_index", SCRIPT)
    assert spec is not None and spec.loader is not None
    loaded = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, loaded)
    spec.loader.exec_module(loaded)
    return loaded


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / "rules").mkdir()
    (tmp_path / "standards").mkdir()
    (tmp_path / "rules" / "tags.yml").write_text(
        "tags:\n  testing: Tests\n", encoding="utf-8"
    )
    (tmp_path / "standards" / "alpha.md").write_text(STANDARD, encoding="utf-8")
    return tmp_path


def test_writes_a_missing_index(module: ModuleType, root: Path) -> None:
    # Arrange
    index = root / "rules" / "index.yml"

    # Act
    code = module.run(root, check=False)

    # Assert
    assert code == 0
    assert index.read_text(encoding="utf-8") == INDEX


def test_check_passes_on_a_current_index(
    module: ModuleType, root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    (root / "rules" / "index.yml").write_text(INDEX, encoding="utf-8")

    # Act
    code = module.run(root, check=True)

    # Assert
    assert code == 0
    assert "PASSED" in capsys.readouterr().out


def test_check_fails_on_a_stale_index_and_writes_nothing(
    module: ModuleType, root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    index = root / "rules" / "index.yml"
    index.write_text("on_demand:\n", encoding="utf-8")

    # Act
    code = module.run(root, check=True)

    # Assert
    assert code == 1
    assert "stale" in capsys.readouterr().out
    assert index.read_text(encoding="utf-8") == "on_demand:\n"


def test_fails_on_invalid_frontmatter(
    module: ModuleType, root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    (root / "standards" / "beta.md").write_text("# Beta\n", encoding="utf-8")

    # Act
    code = module.run(root, check=False)

    # Assert
    assert code == 1
    assert "standards/beta.md: missing frontmatter" in capsys.readouterr().out


def test_main_parses_the_check_flag(
    module: ModuleType, root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Arrange
    monkeypatch.setattr(module, "REPO_ROOT", root)

    # Act
    code = module.main(["--check"])

    # Assert
    assert code == 1
    assert not (root / "rules" / "index.yml").exists()


def test_the_script_runs_as_a_command() -> None:
    # Arrange
    env = apply_coverage_env(dict(os.environ))

    # Act
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--help"],
        capture_output=True,
        text=True,
        env=env,
        timeout=60,
        check=False,
    )

    # Assert
    assert proc.returncode == 0
    assert "--check" in proc.stdout
