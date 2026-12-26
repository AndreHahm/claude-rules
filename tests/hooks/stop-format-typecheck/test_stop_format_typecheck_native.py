from __future__ import annotations
import json
import shutil
import sys
from pathlib import Path
import pytest
from faker import Faker
from _lib import llvm_tools
from _stop_format_typecheck_helpers import (
    _format_calls,
    _load,
    _make_recording_stub,
    _run,
)

GRADLE_PLUGIN = (
    'plugins {\n    id("org.jlleitschuh.gradle.ktlint") version "14.2.0"\n}\n'
)
SPOTLESS_KTLINT = (
    'plugins {\n    id("com.diffplug.spotless") version "8.1.0"\n}\n'
    "spotless {\n    kotlin {\n        ktlint()\n    }\n}\n"
)
SPOTLESS_KTFMT = (
    'plugins {\n    id("com.diffplug.spotless") version "8.1.0"\n}\n'
    "spotless {\n    kotlin {\n        ktfmt()\n    }\n}\n"
)
CATALOG_KTLINT = '[plugins]\nktlint = { id = "org.jlleitschuh.gradle.ktlint", version.ref = "ktlint" }\n'
ALIAS_SPOTLESS_KTLINT = (
    "plugins {\n    alias(libs.plugins.spotless)\n}\n"
    "spotless {\n    kotlin {\n        ktlint()\n    }\n}\n"
)
ZSH_SOURCE = (
    "typeset -A map\n"
    "for k in ${(k)map}; do\n"
    "  print -r -- $k\n"
    "done\n"
    "files=(*(.N))\n"
    "if [[ $x == (a|b) ]]; then\n"
    "print yes\n"
    "fi\n"
)
ZSH_FORMATTED = (
    "typeset -A map\n"
    "for k in ${(k)map}; do\n"
    "\tprint -r -- $k\n"
    "done\n"
    "files=(*(.N))\n"
    "if [[ $x == (a|b) ]]; then\n"
    "\tprint yes\n"
    "fi\n"
)


@pytest.mark.parametrize("marker", [".clang-format", "_clang-format"])
@pytest.mark.parametrize(
    "name", ["a.c", "b.h", "c.cc", "d.cpp", "e.cxx", "f.hh", "g.hpp"]
)
def test_a_clang_format_file_formats_c_sources_in_place(
    tmp_path: Path, faker: Faker, marker: str, name: str
) -> None:
    # Arrange
    config = {marker: "BasedOnStyle: LLVM\n"}

    # Act
    _, calls = _format_calls(tmp_path, config, (name,), ("clang-format",), faker.word())

    # Assert
    assert calls == [{"tool": "clang-format", "args": ["-i", str(tmp_path / name)]}]


def test_c_sources_are_left_alone_without_a_clang_format_file(
    tmp_path: Path, faker: Faker
) -> None:
    # Arrange
    edited = ("a.c", "b.hpp")

    # Act
    result, calls = _format_calls(tmp_path, {}, edited, ("clang-format",), faker.word())

    # Assert
    assert (result.returncode, calls) == (0, [])


def test_c_sources_are_left_alone_when_clang_format_is_installed_nowhere(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, faker: Faker
) -> None:
    # Arrange
    module = _load("_sft_llvm_missing")
    monkeypatch.setenv("PATH", str(Path(sys.executable).parent))
    monkeypatch.setattr(llvm_tools, "LLVM_PREFIXES", ())
    monkeypatch.setattr(llvm_tools, "LLVM_VERSIONED", str(tmp_path / "llvm-*" / "bin"))
    text = f"{faker.word()}\n"
    source = tmp_path / "a.c"
    source.write_text(text, encoding="utf-8")

    # Act
    module._format_all({"c": [str(source)]})

    # Assert
    assert source.read_text(encoding="utf-8") == text


def test_clang_format_is_found_beside_a_versioned_llvm_install(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, faker: Faker
) -> None:
    # Arrange
    module = _load("_sft_llvm")
    llvm_bin = tmp_path / "llvm-18" / "bin"
    llvm_bin.mkdir(parents=True)
    log = tmp_path / "calls.json"
    _make_recording_stub(llvm_bin, "clang-format", log)
    monkeypatch.setenv("PATH", str(Path(sys.executable).parent))
    monkeypatch.setattr(llvm_tools, "LLVM_PREFIXES", ())
    monkeypatch.setattr(llvm_tools, "LLVM_VERSIONED", str(tmp_path / "llvm-*" / "bin"))
    source = tmp_path / "a.c"
    source.write_text(f"{faker.word()}\n", encoding="utf-8")

    # Act
    module._format_all({"c": [str(source)]})

    # Assert
    assert json.loads(log.read_text()) == [
        {"tool": "clang-format", "args": ["-i", str(source)]}
    ]


@pytest.mark.parametrize(
    "config",
    [
        {".editorconfig": "[*.{kt,kts}]\nktlint_code_style = ktlint_official\n"},
        {"build.gradle.kts": GRADLE_PLUGIN},
        {"build.gradle.kts": SPOTLESS_KTLINT},
        {"build.gradle.kts": b"\xff\n" + GRADLE_PLUGIN.encode()},
        {
            "gradle/libs.versions.toml": CATALOG_KTLINT,
            "app/build.gradle.kts": "plugins {\n    alias(libs.plugins.ktlint)\n}\n",
        },
        {"build.gradle.kts": ALIAS_SPOTLESS_KTLINT},
        {
            "gradle/libs.versions.toml": (
                '[plugins]\nktlint = "org.jlleitschuh.gradle.ktlint:14.2.0"\n'
            )
        },
    ],
    ids=[
        "editorconfig-key",
        "gradle-plugin",
        "spotless-ktlint",
        "undecodable-byte",
        "catalog-alias",
        "spotless-alias",
        "catalog-string-notation",
    ],
)
def test_a_ktlint_signal_formats_kotlin_files(
    tmp_path: Path, faker: Faker, config: dict[str, str | bytes]
) -> None:
    # Arrange
    edited = ("a.kt", "b.kts")

    # Act
    _, calls = _format_calls(tmp_path, config, edited, ("ktlint",), faker.word())

    # Assert
    assert calls == [
        {
            "tool": "ktlint",
            "args": ["--format", str(tmp_path / "a.kt"), str(tmp_path / "b.kts")],
        }
    ]


@pytest.mark.parametrize(
    "config",
    [
        {".editorconfig": "[*.{kt,kts}]\nindent_size = 4\n"},
        {"build.gradle.kts": SPOTLESS_KTFMT},
        {
            "gradle/libs.versions.toml": (
                '[plugins]\nkotlin-jvm = { id = "org.jetbrains.kotlin.jvm" }\n'
            )
        },
        {},
    ],
    ids=[
        "bare-kotlin-section",
        "spotless-without-ktlint",
        "catalog-without-ktlint",
        "no-signal",
    ],
)
def test_kotlin_files_are_left_alone_without_a_ktlint_signal(
    tmp_path: Path, faker: Faker, config: dict[str, str | bytes]
) -> None:
    # Arrange
    edited = ("a.kt",)

    # Act
    result, calls = _format_calls(tmp_path, config, edited, ("ktlint",), faker.word())

    # Assert
    assert (result.returncode, calls) == (0, [])


@pytest.mark.parametrize(
    ("stubs", "expected"),
    [
        (("swift-format", "swift"), ["swift-format", "format", "--in-place"]),
        (("swift",), ["swift", "format", "--in-place"]),
    ],
    ids=["standalone-binary", "toolchain-subcommand"],
)
def test_a_swift_format_file_formats_swift_sources_in_place(
    tmp_path: Path, faker: Faker, stubs: tuple[str, ...], expected: list[str]
) -> None:
    # Arrange
    config = {".swift-format": "{}\n"}

    # Act
    _, calls = _format_calls(tmp_path, config, ("a.swift",), stubs, faker.word())

    # Assert
    assert [[call["tool"], *call["args"]] for call in calls] == [
        [*expected, str(tmp_path / "a.swift")]
    ]


def test_swift_sources_are_left_alone_when_no_swift_formatter_is_installed(
    tmp_path: Path, faker: Faker
) -> None:
    # Arrange
    config = {".swift-format": "{}\n"}

    # Act
    result, calls = _format_calls(tmp_path, config, ("a.swift",), (), faker.word())

    # Assert
    assert (result.returncode, result.stderr, calls) == (0, "", [])


def test_swift_sources_are_left_alone_without_a_swift_format_file(
    tmp_path: Path, faker: Faker
) -> None:
    # Arrange
    stubs = ("swift-format", "swift")

    # Act
    _, calls = _format_calls(tmp_path, {}, ("a.swift",), stubs, faker.word())

    # Assert
    assert calls == []


@pytest.mark.parametrize(
    "config",
    [
        {".sqlfluff": "[sqlfluff]\ndialect = postgres\n"},
        {"pyproject.toml": '[project]\nname = "x"\n\n[tool.sqlfluff.core]\n'},
    ],
    ids=["sqlfluff-file", "pyproject-table"],
)
def test_a_sqlfluff_config_runs_sqlfluff_fix(
    tmp_path: Path, faker: Faker, config: dict[str, str | bytes]
) -> None:
    # Arrange
    edited = ("q.sql",)

    # Act
    _, calls = _format_calls(tmp_path, config, edited, ("sqlfluff",), faker.word())

    # Assert
    assert calls == [{"tool": "sqlfluff", "args": ["fix", str(tmp_path / "q.sql")]}]


@pytest.mark.parametrize(
    "config",
    [{"pyproject.toml": '[tool.ruff]\nsrc = ["sqlfluff"]\n'}, {}],
    ids=["pyproject-without-table", "no-signal"],
)
def test_sql_files_are_left_alone_without_a_sqlfluff_config(
    tmp_path: Path, faker: Faker, config: dict[str, str | bytes]
) -> None:
    # Arrange
    edited = ("q.sql",)

    # Act
    result, calls = _format_calls(tmp_path, config, edited, ("sqlfluff",), faker.word())

    # Assert
    assert (result.returncode, calls) == (0, [])


def test_zsh_files_stay_in_the_shfmt_bucket(tmp_path: Path, faker: Faker) -> None:
    # Arrange
    config = {".editorconfig": "[*.zsh]\nindent_style = tab\n"}

    # Act
    _, calls = _format_calls(tmp_path, config, ("a.zsh",), ("shfmt",), faker.word())

    # Assert
    assert calls == [{"tool": "shfmt", "args": ["-w", str(tmp_path / "a.zsh")]}]


@pytest.mark.skipif(shutil.which("shfmt") is None, reason="shfmt is not installed")
def test_the_installed_shfmt_reformats_zsh_without_changing_its_syntax(
    tmp_path: Path,
) -> None:
    # Arrange
    (tmp_path / ".editorconfig").write_text(
        "[*.zsh]\nindent_style = tab\n", encoding="utf-8"
    )
    script = tmp_path / "a.zsh"
    script.write_text(ZSH_SOURCE, encoding="utf-8")
    batch = tmp_path / "batch.txt"
    batch.write_text(f"{script}\n", encoding="utf-8")

    # Act
    _run(batch)

    # Assert
    assert script.read_text(encoding="utf-8") == ZSH_FORMATTED
