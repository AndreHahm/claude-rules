from __future__ import annotations

import importlib.util
import shutil
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "hooks"))

from _lib import config_root  # noqa: E402


def _fake_tree(base: Path, *, pack: bool) -> Path:
    module = base / "hooks" / "_lib" / "config_root.py"
    module.parent.mkdir(parents=True)
    shutil.copyfile(REPO_ROOT / "hooks" / "_lib" / "config_root.py", module)
    manifest = base / ".claude-plugin" / ("plugin.json" if pack else "marketplace.json")
    manifest.parent.mkdir()
    manifest.write_text("{}", encoding="utf-8")
    return module


@pytest.fixture()
def located(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    config_root.pack_root.cache_clear()
    yield
    monkeypatch.undo()
    config_root.pack_root.cache_clear()


def _place(monkeypatch: pytest.MonkeyPatch, module: Path) -> None:
    monkeypatch.setattr(config_root, "_MODULE_FILE", module)
    config_root.pack_root.cache_clear()


def test_pack_mode_resolves_inside_the_pack(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, located: None
) -> None:
    # Arrange
    module = _fake_tree(tmp_path, pack=True)
    (tmp_path / "rules").mkdir()
    (tmp_path / "rules" / "testing.md").write_text("# Testing\n", encoding="utf-8")
    _place(monkeypatch, module)

    # Act
    root = config_root.pack_root()

    # Assert
    assert root == tmp_path.resolve()
    assert config_root.cited("rules/testing.md#a") == f"{root}/rules/testing.md#a"
    assert config_root.cited("CLAUDE.md") == f"{config_root.GITHUB_BLOB}CLAUDE.md"
    assert config_root.citation_root() == str(root)
    assert config_root.bypass_command() == "claude-rules-bypass"
    assert config_root.tool_command("test-isolation-proof") == str(
        root / "bin" / "test-isolation-proof"
    )


def test_setup_mode_cites_the_user_config(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, located: None
) -> None:
    # Arrange
    module = _fake_tree(tmp_path, pack=False)
    _place(monkeypatch, module)

    # Act
    root = config_root.pack_root()

    # Assert
    assert root is None
    assert (
        config_root.cited("standards/testing.md#x")
        == "~/.claude/standards/testing.md#x"
    )
    assert config_root.bypass_command() == "python3 ~/.claude/scripts/bypass.py"
    assert (
        config_root.tool_command("test-isolation-proof")
        == "python3 ~/.claude/tools/test-isolation-proof.py"
    )


def test_inherited_plugin_root_does_not_switch_mode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, located: None
) -> None:
    # Arrange
    other = tmp_path / "other"
    _fake_tree(other, pack=True)
    module = _fake_tree(tmp_path / "clone", pack=False)
    monkeypatch.setenv("CLAUDE_PLUGIN_ROOT", str(other))
    _place(monkeypatch, module)

    # Act
    root = config_root.pack_root()

    # Assert
    assert root is None


def test_the_clone_itself_is_never_a_pack(located: None) -> None:
    # Arrange
    manifest = REPO_ROOT / ".claude-plugin" / "plugin.json"

    # Act
    root = config_root.pack_root()

    # Assert
    assert not manifest.exists()
    assert root is None


def test_a_copied_module_detects_its_own_pack(tmp_path: Path) -> None:
    # Arrange
    module = _fake_tree(tmp_path, pack=True)
    spec = importlib.util.spec_from_file_location("copied_config_root", module)
    assert spec is not None and spec.loader is not None
    copied = importlib.util.module_from_spec(spec)

    # Act
    spec.loader.exec_module(copied)

    # Assert
    assert copied.cited("hooks/_lib/config_root.py") == str(module.resolve())
