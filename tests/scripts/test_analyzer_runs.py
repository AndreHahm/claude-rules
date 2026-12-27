from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
HOOKS_DIR = REPO_ROOT / "hooks"
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

from _lib.analyzer_commands import Invocation  # noqa: E402
from _lib.analyzer_parsers import RawFinding  # noqa: E402
from _lib import llvm_tools  # noqa: E402
from _lib.analyzer_runs import ANALYZERS, analyzers_for, run  # noqa: E402


def _stub_tool(directory: Path, name: str, body: str) -> None:
    tool = directory / name
    tool.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    tool.chmod(0o755)


def test_analyzers_for_maps_suffixes_to_tools():
    # Arrange
    paths = (Path("a.cpp"), Path("a.py"), Path("a.kt"), Path("a.ts"), Path("a.mjs"))

    # Act
    names = tuple(tuple(a.name for a in analyzers_for(p)) for p in paths)

    # Assert
    assert names == (
        ("clang-tidy", "clang-tidy"),
        ("ruff", "ty"),
        ("detekt",),
        ("oxlint", "oxlint"),
        ("oxlint",),
    )


@pytest.mark.parametrize(
    ("platform", "hint"),
    [
        ("darwin", "run `brew install llvm`"),
        (
            "linux",
            "run `sudo apt install clang-tidy` or the equivalent package of your distribution",
        ),
    ],
)
def test_missing_tool_is_a_failure(tmp_path, monkeypatch, platform, hint):
    # Arrange
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setattr(llvm_tools, "LLVM_PREFIXES", ())
    monkeypatch.setattr(llvm_tools, "LLVM_VERSIONED", str(tmp_path / "llvm-*" / "bin"))
    monkeypatch.setattr(sys, "platform", platform)
    source = tmp_path / "a.c"
    source.write_text("int x;\n", encoding="utf-8")

    # Act
    result = run(ANALYZERS["c"], source)

    # Assert
    assert result.failure == f"clang-tidy is not installed; {hint}"


def test_unexpected_exit_code_is_a_failure(tmp_path, monkeypatch):
    # Arrange
    _stub_tool(tmp_path, "swiftlint", "echo boom >&2; exit 9")
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    source = tmp_path / "a.swift"
    source.write_text("var x = 1\n", encoding="utf-8")

    # Act
    result = run(ANALYZERS["swift"], source)

    # Assert
    assert result.failure == "swiftlint exited 9: boom"


def test_unparsable_output_is_a_failure(tmp_path, monkeypatch):
    # Arrange
    _stub_tool(tmp_path, "swiftlint", "echo not-json")
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    source = tmp_path / "a.swift"
    source.write_text("var x = 1\n", encoding="utf-8")

    # Act
    result = run(ANALYZERS["swift"], source)

    # Assert
    assert result.failure == "swiftlint produced output that could not be parsed"


def test_timeout_is_a_failure(tmp_path, monkeypatch):
    # Arrange
    _stub_tool(tmp_path, "swiftlint", "sleep 5")
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    monkeypatch.setattr("_lib.analyzer_runs.TOOL_TIMEOUT_S", 1)
    source = tmp_path / "a.swift"
    source.write_text("var x = 1\n", encoding="utf-8")

    # Act
    result = run(ANALYZERS["swift"], source)

    # Assert
    assert result.failure == "swiftlint did not finish within 1 seconds"


def test_ruff_reports_a_mutable_default(tmp_path, monkeypatch):
    # Arrange
    monkeypatch.setenv("PATH", f"{Path(sys.executable).parent}:/usr/bin:/bin")
    source = tmp_path / "a.py"
    source.write_text("def f(items=[]):\n    return items\n", encoding="utf-8")

    # Act
    result = run(ANALYZERS["python-ruff"], source)

    # Assert
    assert [(f.line, f.rule) for f in result.findings] == [(1, "B006")]


def test_report_file_output_is_read_back(tmp_path, monkeypatch):
    # Arrange
    _stub_tool(
        tmp_path,
        "detekt",
        'for a; do case "$a" in xml:*) out="${a#xml:}";; esac; done\n'
        'printf \'<checkstyle><file name="%s"><error line="1" message="m" '
        'source="detekt.DataClassShouldBeImmutable"/></file></checkstyle>\' "$2" > "$out"',
    )
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    source = tmp_path / "A.kt"
    source.write_text("data class A(var x: Int)\n", encoding="utf-8")

    # Act
    result = run(ANALYZERS["kotlin"], source)

    # Assert
    assert [(f.line, f.rule) for f in result.findings] == [
        (1, "DataClassShouldBeImmutable")
    ]


def test_a_tool_that_cannot_start_is_a_failure(tmp_path, monkeypatch):
    # Arrange
    tool = tmp_path / "swiftlint"
    tool.write_text("#!/nonexistent/interpreter\n", encoding="utf-8")
    tool.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    source = tmp_path / "a.swift"
    source.write_text("var x = 1\n", encoding="utf-8")

    # Act
    result = run(ANALYZERS["swift"], source)

    # Assert
    assert result.failure.startswith("swiftlint could not start:")


def _refuse_to_execute(_invocation):
    raise AssertionError("a skipped analyzer must not start a process")


def test_a_precheck_reason_skips_without_starting_the_tool(tmp_path, monkeypatch):
    # Arrange
    _stub_tool(tmp_path, "swiftlint", "exit 9")
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    monkeypatch.setattr("_lib.analyzer_runs._execute", _refuse_to_execute)
    analyzer = dataclasses.replace(
        ANALYZERS["swift"], precheck=lambda _path: "no project file"
    )
    source = tmp_path / "a.swift"
    source.write_text("var x = 1\n", encoding="utf-8")

    # Act
    result = run(analyzer, source)

    # Assert
    assert (result.skipped, result.failure, result.findings) == (
        "swiftlint skipped: no project file",
        "",
        (),
    )


def test_a_precheck_skip_needs_no_installed_tool(tmp_path, monkeypatch):
    # Arrange
    monkeypatch.setenv("PATH", str(tmp_path))
    analyzer = dataclasses.replace(
        ANALYZERS["swift"], precheck=lambda _path: "no project file"
    )
    source = tmp_path / "a.swift"
    source.write_text("var x = 1\n", encoding="utf-8")

    # Act
    result = run(analyzer, source)

    # Assert
    assert (result.skipped, result.failure) == (
        "swiftlint skipped: no project file",
        "",
    )


def test_an_advisory_timeout_is_a_skip(tmp_path, monkeypatch):
    # Arrange
    _stub_tool(tmp_path, "swiftlint", "sleep 5")
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    monkeypatch.setattr("_lib.analyzer_runs.TOOL_TIMEOUT_S", 1)
    analyzer = dataclasses.replace(ANALYZERS["swift"], timeout_is_advisory=True)
    source = tmp_path / "a.swift"
    source.write_text("var x = 1\n", encoding="utf-8")

    # Act
    result = run(analyzer, source)

    # Assert
    assert (result.skipped, result.failure) == (
        "swiftlint did not finish within 1 seconds",
        "",
    )


def test_existing_analyzers_keep_the_blocking_defaults():
    # Arrange
    probe = Path("a.x")

    # Act
    settings = {
        (analyzer.precheck(probe), analyzer.timeout_is_advisory)
        for key, analyzer in ANALYZERS.items()
        if key != "rust"
    }

    # Assert
    assert settings == {("", False)}


def test_a_missing_companion_binary_is_a_failure(tmp_path, monkeypatch):
    # Arrange
    _stub_tool(tmp_path, "oxlint", "echo '{\"diagnostics\": []}'")
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    source = tmp_path / "a.ts"
    source.write_text("export const x = 1;\n", encoding="utf-8")

    # Act
    result = run(ANALYZERS["js-types"], source)

    # Assert
    assert result.failure == (
        "tsgolint is not installed; run `pnpm add --global oxlint oxlint-tsgolint`"
    )


def test_a_present_companion_binary_lets_the_pass_run(tmp_path, monkeypatch):
    # Arrange
    _stub_tool(tmp_path, "oxlint", "echo '{\"diagnostics\": []}'")
    _stub_tool(tmp_path, "tsgolint", "exit 0")
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    source = tmp_path / "a.ts"
    source.write_text("export const x = 1;\n", encoding="utf-8")

    # Act
    result = run(ANALYZERS["js-types"], source)

    # Assert
    assert (result.failure, result.findings) == ("", ())


@pytest.mark.parametrize(
    ("name", "text", "names"),
    [
        ("a.sh", "echo $1\n", ("shellcheck",)),
        ("a.bash", "echo $1\n", ("shellcheck",)),
        ("a.ksh", "echo $1\n", ("shellcheck",)),
        ("a.dash", "echo $1\n", ("shellcheck",)),
        ("a.zsh", "echo $1\n", ("shellcheck",)),
        ("deploy", "#!/usr/bin/env bash\n", ("shellcheck",)),
        ("deploy", "#!/bin/zsh\n", ("shellcheck",)),
        ("deploy", "#!/usr/bin/env python3\n", ()),
        ("deploy", "echo $1\n", ()),
        ("a.txt", "#!/bin/sh\n", ()),
    ],
)
def test_shell_files_are_picked_by_suffix_or_shebang(tmp_path, name, text, names):
    # Arrange
    source = tmp_path / name
    source.write_text(text, encoding="utf-8")

    # Act
    picked = tuple(a.name for a in analyzers_for(source))

    # Assert
    assert picked == names


def test_a_zsh_script_is_skipped_without_starting_shellcheck(tmp_path, monkeypatch):
    # Arrange
    monkeypatch.setattr("_lib.analyzer_runs._execute", _refuse_to_execute)
    monkeypatch.setenv("PATH", str(tmp_path))
    source = tmp_path / "setup.zsh"
    source.write_text("print -r -- $1\n", encoding="utf-8")

    # Act
    result = run(ANALYZERS["shell"], source)

    # Assert
    assert (result.skipped, result.failure, result.findings) == (
        "shellcheck skipped: ShellCheck does not support Zsh",
        "",
        (),
    )


def test_a_rust_file_without_a_cargo_manifest_is_skipped(tmp_path, monkeypatch):
    # Arrange
    monkeypatch.setattr("_lib.analyzer_runs._execute", _refuse_to_execute)
    source = tmp_path / "main.rs"
    source.write_text("fn main() {}\n", encoding="utf-8")
    package = tmp_path / "crate"
    package.mkdir()
    (package / "Cargo.toml").write_text("[package]\n", encoding="utf-8")
    inside = package / "lib.rs"

    # Act
    skipped = run(ANALYZERS["rust"], source)
    reasons = (
        ANALYZERS["rust"].precheck(inside),
        ANALYZERS["rust"].timeout_is_advisory,
    )

    # Assert
    assert (skipped.skipped, reasons) == (
        "clippy skipped: no Cargo.toml above this file, so clippy did not run",
        ("", True),
    )


def test_rust_files_go_to_clippy():
    # Arrange
    source = Path("src/lib.rs")

    # Act
    names = tuple(a.name for a in analyzers_for(source))

    # Assert
    assert names == ("clippy",)


def test_a_missing_clippy_component_is_a_failure(tmp_path, monkeypatch):
    # Arrange
    _stub_tool(tmp_path, "cargo", "exit 0")
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    (tmp_path / "Cargo.toml").write_text("[package]\n", encoding="utf-8")
    source = tmp_path / "lib.rs"

    # Act
    result = run(ANALYZERS["rust"], source)

    # Assert
    assert result.failure == (
        "cargo-clippy is not installed; run `rustup component add clippy`"
    )


def test_invocation_env_is_merged_over_the_parent_environment(tmp_path, monkeypatch):
    # Arrange
    _stub_tool(tmp_path, "probe-tool", 'printf "%s|%s" "$ANALYZER_PROBE" "$HOME"')
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    monkeypatch.setenv("HOME", "/home/probe")
    analyzer = dataclasses.replace(
        ANALYZERS["swift"],
        name="probe-tool",
        binary="probe-tool",
        build=lambda binary, path, _scratch: Invocation(
            argv=(binary,), cwd=path.parent, environment={"ANALYZER_PROBE": "set"}
        ),
        parse=lambda output: (RawFinding("a", 1, "env", output),),
    )
    source = tmp_path / "a.swift"
    source.write_text("let x = 1\n", encoding="utf-8")

    # Act
    result = run(analyzer, source)

    # Assert
    assert [f.message for f in result.findings] == ["set|/home/probe"]


def test_sql_files_go_to_sqlfluff():
    # Arrange
    source = Path("models/a.SQL")

    # Act
    names = tuple(a.name for a in analyzers_for(source))

    # Assert
    assert names == ("sqlfluff",)
