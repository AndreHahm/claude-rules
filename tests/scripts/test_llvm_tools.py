from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
HOOKS_DIR = REPO_ROOT / "hooks"
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

from _lib import llvm_tools  # noqa: E402


def _install(folder: Path, name: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    binary = folder / name
    binary.write_text("", encoding="utf-8")
    binary.chmod(0o755)
    return binary


def _isolate(monkeypatch: pytest.MonkeyPatch, root: Path) -> None:
    monkeypatch.setenv("PATH", str(root / "empty"))
    monkeypatch.setattr(llvm_tools, "LLVM_PREFIXES", ())
    monkeypatch.setattr(llvm_tools, "LLVM_VERSIONED", str(root / "llvm-*" / "bin"))


@pytest.mark.parametrize("name", ["clang-format", "clang-tidy"])
def test_a_tool_on_path_wins_over_every_llvm_install(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, name: str
) -> None:
    # Arrange
    _isolate(monkeypatch, tmp_path)
    on_path = _install(tmp_path / "bin", name)
    _install(tmp_path / "llvm-18" / "bin", name)
    monkeypatch.setenv("PATH", str(tmp_path / "bin"))

    # Act
    result = llvm_tools.find_llvm_tool(name)

    # Assert
    assert result == str(on_path)


def test_a_homebrew_llvm_prefix_is_used_when_the_tool_is_not_on_path(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # Arrange
    _isolate(monkeypatch, tmp_path)
    prefix = tmp_path / "opt" / "llvm" / "bin"
    installed = _install(prefix, "clang-format")
    monkeypatch.setattr(llvm_tools, "LLVM_PREFIXES", (str(prefix),))

    # Act
    result = llvm_tools.find_llvm_tool("clang-format")

    # Assert
    assert result == str(installed)


def test_the_newest_versioned_linux_install_is_used(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # Arrange
    _isolate(monkeypatch, tmp_path)
    for version in ("9", "18", "17"):
        _install(tmp_path / f"llvm-{version}" / "bin", "clang-format")

    # Act
    result = llvm_tools.find_llvm_tool("clang-format")

    # Assert
    assert result == str(tmp_path / "llvm-18" / "bin" / "clang-format")


def test_a_versioned_install_of_another_tool_does_not_count(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # Arrange
    _isolate(monkeypatch, tmp_path)
    _install(tmp_path / "llvm-18" / "bin", "clang-tidy")

    # Act
    result = llvm_tools.find_llvm_tool("clang-format")

    # Assert
    assert result is None
