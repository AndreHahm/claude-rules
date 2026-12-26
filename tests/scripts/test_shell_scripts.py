from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
HOOKS_DIR = REPO_ROOT / "hooks"
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

from _lib.shell_scripts import (  # noqa: E402
    dialect_args,
    shebang_language,
    zsh_precheck,
)

SHEBANGS = (
    ("#!/bin/sh\n", "sh"),
    ("#!/usr/bin/env bash\n", "bash"),
    ("#!/usr/bin/env -S bash -e\n", "bash"),
    ("#! /bin/dash\n", "dash"),
    ("#!/bin/ksh -p\n", "ksh"),
    ("#!/bin/zsh\n", "zsh"),
    ("#!/usr/bin/env python3\n", ""),
    ("#!/bin/shellish\n", ""),
    ("echo hello\n", ""),
    ("", ""),
)


def _script(directory: Path, name: str, text: str) -> Path:
    path = directory / name
    path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.parametrize(("text", "language"), SHEBANGS)
def test_shebang_language_names_the_shell(tmp_path, text, language):
    # Arrange
    path = _script(tmp_path, "deploy", text)

    # Act
    found = shebang_language(path)

    # Assert
    assert found == language


def test_a_binary_file_has_no_shebang_language(tmp_path):
    # Arrange
    path = tmp_path / "blob"
    path.write_bytes(b"\x7fELF\x00\xff\xfe#!/bin/sh")

    # Act
    found = shebang_language(path)

    # Assert
    assert found == ""


@pytest.mark.parametrize("name", ["missing", "folder"])
def test_an_unreadable_path_has_no_shebang_language(tmp_path, name):
    # Arrange
    (tmp_path / "folder").mkdir()
    path = tmp_path / name

    # Act
    found = shebang_language(path)

    # Assert
    assert found == ""


def test_only_the_first_line_is_read(tmp_path):
    # Arrange
    path = _script(tmp_path, "deploy", "\n#!/bin/bash\n")

    # Act
    found = shebang_language(path)

    # Assert
    assert found == ""


@pytest.mark.parametrize(
    ("name", "text", "reason"),
    [
        ("a.zsh", "echo hi\n", "ShellCheck does not support Zsh"),
        ("deploy", "#!/usr/bin/env zsh\n", "ShellCheck does not support Zsh"),
        ("a.sh", "#!/bin/zsh\n", "ShellCheck does not support Zsh"),
        ("a.sh", "#!/bin/bash\n", ""),
        ("deploy", "#!/bin/sh\n", ""),
    ],
)
def test_zsh_precheck_skips_only_zsh(tmp_path, name, text, reason):
    # Arrange
    path = _script(tmp_path, name, text)

    # Act
    found = zsh_precheck(path)

    # Assert
    assert found == reason


@pytest.mark.parametrize(
    ("name", "text", "args"),
    [
        ("a.sh", "#!/bin/sh\n", ()),
        ("deploy", "#!/usr/bin/env bash\n", ()),
        ("a.sh", "echo $1\n", ("--shell=bash",)),
        ("a.bash", "echo $1\n", ("--shell=bash",)),
        ("a.ksh", "echo $1\n", ("--shell=ksh",)),
        ("a.dash", "echo $1\n", ("--shell=dash",)),
        ("a.KSH", "echo $1\n", ("--shell=ksh",)),
        ("a.sh", "#!/usr/bin/env python3\n", ("--shell=bash",)),
    ],
)
def test_dialect_comes_from_the_shebang_or_the_suffix(tmp_path, name, text, args):
    # Arrange
    path = _script(tmp_path, name, text)

    # Act
    found = dialect_args(path)

    # Assert
    assert found == args
