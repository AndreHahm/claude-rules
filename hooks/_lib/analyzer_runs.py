from __future__ import annotations

import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from .analyzer_commands import (
    Invocation,
    cargo_precheck,
    clang_tidy,
    clang_tidy_bugs,
    clippy,
    detekt,
    golangci,
    oxlint,
    oxlint_types,
    ruff,
    shellcheck,
    sqlfluff,
    swiftlint,
    ty,
)
from .analyzer_parsers import (
    Parsed,
    RawFinding,
    parse_cargo_json,
    parse_checkstyle,
    parse_clang_tidy,
    parse_golangci,
    parse_oxlint,
    parse_ruff,
    parse_shellcheck,
    parse_sqlfluff,
    parse_swiftlint,
    parse_ty,
)
from .install_hints import InstallHint, apt, brew, release
from .shell_scripts import shebang_language, zsh_precheck

TOOL_TIMEOUT_S = 240
CLANG_TIDY_FALLBACKS = (
    "/opt/homebrew/opt/llvm/bin/clang-tidy",
    "/usr/local/opt/llvm/bin/clang-tidy",
)
CLANG_TIDY_VERSIONED = "/usr/lib/llvm-*/bin/clang-tidy"
LLVM_VERSION = re.compile(r"llvm-(\d+)")
CLANG_TIDY_HINT = InstallHint(brew("llvm"), apt("clang-tidy"))
CLIPPY_INSTALL = "run `rustup component add clippy`"
SQLFLUFF_INSTALL = "run `uv tool install sqlfluff`"
OXLINT_HINT = InstallHint(
    "run `pnpm add --global oxlint oxlint-tsgolint`",
    "run `pnpm add --global oxlint oxlint-tsgolint`",
)


def _no_precheck(_path: Path) -> str:
    return ""


@dataclass(frozen=True, slots=True)
class Analyzer:
    name: str
    binary: str
    install_hint: InstallHint
    accepted_exits: frozenset[int]
    blocking: frozenset[str]
    advisory: frozenset[str]
    build: Callable[[str, Path, Path], Invocation]
    parse: Callable[[str], Parsed]
    precheck: Callable[[Path], str] = _no_precheck
    timeout_is_advisory: bool = False
    requires: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class RunResult:
    findings: tuple[RawFinding, ...] = ()
    failure: str = ""
    skipped: str = ""


def resolve_binary(binary: str) -> str | None:
    found = shutil.which(binary)
    if found or binary != "clang-tidy":
        return found
    return next(
        (
            candidate
            for candidate in _clang_tidy_candidates()
            if Path(candidate).is_file()
        ),
        None,
    )


def _llvm_version(path: str) -> int:
    match = LLVM_VERSION.search(path)
    return int(match.group(1)) if match else 0


def _clang_tidy_candidates() -> tuple[str, ...]:
    versioned = sorted(glob.glob(CLANG_TIDY_VERSIONED), key=_llvm_version, reverse=True)
    return (*CLANG_TIDY_FALLBACKS, *versioned)


def _rules(*names: str) -> frozenset[str]:
    return frozenset(names)


ANALYZERS: dict[str, Analyzer] = {
    "c": Analyzer(
        "clang-tidy",
        "clang-tidy",
        CLANG_TIDY_HINT,
        frozenset({0, 1}),
        _rules(
            "readability-non-const-parameter",
            "misc-const-correctness",
            "cppcoreguidelines-pro-type-const-cast",
            "readability-make-member-function-const",
        ),
        _rules("cppcoreguidelines-avoid-non-const-global-variables"),
        clang_tidy,
        parse_clang_tidy,
    ),
    "c-bugs": Analyzer(
        "clang-tidy",
        "clang-tidy",
        CLANG_TIDY_HINT,
        frozenset({0, 1}),
        _rules(
            "bugprone-assert-side-effect",
            "bugprone-implicit-widening-of-multiplication-result",
            "bugprone-infinite-loop",
            "bugprone-integer-division",
            "bugprone-macro-repeated-side-effects",
            "bugprone-misplaced-widening-cast",
            "bugprone-signed-char-misuse",
            "bugprone-sizeof-expression",
            "bugprone-suspicious-realloc-usage",
            "bugprone-suspicious-semicolon",
            "bugprone-suspicious-string-compare",
            "bugprone-too-small-loop-variable",
            "bugprone-unused-return-value",
            "clang-analyzer-core.DivideZero",
            "clang-analyzer-core.NullDereference",
            "clang-analyzer-core.StackAddressEscape",
            "clang-analyzer-core.uninitialized.Assign",
            "clang-analyzer-deadcode.DeadStores",
            "clang-analyzer-security.ArrayBound",
            "clang-analyzer-unix.Malloc",
        ),
        _rules(),
        clang_tidy_bugs,
        parse_clang_tidy,
    ),
    "go": Analyzer(
        "golangci-lint",
        "golangci-lint",
        InstallHint(
            brew("golangci-lint"),
            release("https://github.com/golangci/golangci-lint/releases"),
        ),
        frozenset({0, 1}),
        _rules("reassign", "gocritic", "revive"),
        _rules("gochecknoglobals"),
        golangci,
        parse_golangci,
    ),
    "python-ruff": Analyzer(
        "ruff",
        "ruff",
        InstallHint("run `uv tool install ruff`", "run `uv tool install ruff`"),
        frozenset({0, 1}),
        _rules(
            "B006",
            "B008",
            "B020",
            "B909",
            "RUF008",
            "RUF009",
            "RUF012",
            "PLW0602",
            "PLW0603",
            "PLW0642",
            "PLW2901",
        ),
        _rules(),
        ruff,
        parse_ruff,
    ),
    "python-ty": Analyzer(
        "ty",
        "ty",
        InstallHint("run `uv tool install ty`", "run `uv tool install ty`"),
        frozenset({0, 1}),
        _rules(
            "invalid-assignment-final",
            "override-of-final-variable",
            "final-without-value",
        ),
        _rules("invalid-assignment"),
        ty,
        parse_ty,
    ),
    "js": Analyzer(
        "oxlint",
        "oxlint",
        OXLINT_HINT,
        frozenset({0, 1}),
        _rules("no-import-assign", "no-global-assign", "react/immutability"),
        _rules(),
        oxlint,
        parse_oxlint,
    ),
    "js-types": Analyzer(
        "oxlint",
        "oxlint",
        OXLINT_HINT,
        frozenset({0, 1}),
        _rules("typescript/prefer-readonly"),
        _rules("typescript/prefer-readonly-parameter-types"),
        oxlint_types,
        parse_oxlint,
        requires=("tsgolint",),
    ),
    "shell": Analyzer(
        "shellcheck",
        "shellcheck",
        InstallHint(brew("shellcheck"), apt("shellcheck")),
        frozenset({0, 1}),
        _rules(
            "SC2046",
            "SC2068",
            "SC2086",
            "SC2115",
            "SC2154",
            "SC2155",
            "SC2164",
        ),
        _rules("SC2034"),
        shellcheck,
        parse_shellcheck,
        precheck=zsh_precheck,
    ),
    "rust": Analyzer(
        "clippy",
        "cargo",
        InstallHint(CLIPPY_INSTALL, CLIPPY_INSTALL),
        frozenset({0}),
        _rules(
            "needless_pass_by_ref_mut",
            "mut_from_ref",
            "declare_interior_mutable_const",
            "borrow_interior_mutable_const",
            "static_mut_refs",
        ),
        _rules("mut_mut"),
        clippy,
        parse_cargo_json,
        precheck=cargo_precheck,
        timeout_is_advisory=True,
        requires=("cargo-clippy",),
    ),
    "sql": Analyzer(
        "sqlfluff",
        "sqlfluff",
        InstallHint(SQLFLUFF_INSTALL, SQLFLUFF_INSTALL),
        frozenset({0, 1}),
        _rules("AM01", "AM02", "AM03", "AM05", "AM07", "RF01", "RF02"),
        _rules("AM04", "PRS", "TMP", "LXR"),
        sqlfluff,
        parse_sqlfluff,
    ),
    "kotlin": Analyzer(
        "detekt",
        "detekt",
        InstallHint(
            brew("detekt"), release("https://github.com/detekt/detekt/releases")
        ),
        frozenset({0, 2}),
        _rules("DataClassShouldBeImmutable"),
        _rules(),
        detekt,
        parse_checkstyle,
    ),
    "swift": Analyzer(
        "swiftlint",
        "swiftlint",
        InstallHint(
            brew("swiftlint"), release("https://github.com/realm/SwiftLint/releases")
        ),
        frozenset({0, 2}),
        _rules(),
        _rules("shared_static_var", "top_level_var"),
        swiftlint,
        parse_swiftlint,
    ),
}

LANGUAGE_BY_SUFFIX: dict[str, tuple[str, ...]] = {
    **dict.fromkeys(
        (".c", ".h", ".cc", ".cpp", ".cxx", ".hh", ".hpp"), ("c", "c-bugs")
    ),
    ".go": ("go",),
    ".rs": ("rust",),
    ".sql": ("sql",),
    ".py": ("python-ruff", "python-ty"),
    ".kt": ("kotlin",),
    ".kts": ("kotlin",),
    ".swift": ("swift",),
    **dict.fromkeys((".js", ".jsx", ".mjs", ".cjs"), ("js",)),
    **dict.fromkeys((".ts", ".tsx", ".mts", ".cts"), ("js", "js-types")),
    **dict.fromkeys((".sh", ".bash", ".ksh", ".dash", ".zsh"), ("shell",)),
}


def _language_keys(path: Path) -> tuple[str, ...]:
    if path.suffix:
        return LANGUAGE_BY_SUFFIX.get(path.suffix.lower(), ())
    return ("shell",) if shebang_language(path) else ()


def analyzers_for(path: Path) -> tuple[Analyzer, ...]:
    return tuple(ANALYZERS[key] for key in _language_keys(path))


def _environment(invocation: Invocation) -> dict[str, str] | None:
    if not invocation.environment:
        return None
    return {**os.environ, **invocation.environment}


def _execute(invocation: Invocation) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        invocation.argv,
        cwd=invocation.cwd,
        env=_environment(invocation),
        capture_output=True,
        text=True,
        timeout=TOOL_TIMEOUT_S,
        check=False,
    )


def _output_of(
    invocation: Invocation, completed: subprocess.CompletedProcess[str]
) -> str:
    if invocation.report is None:
        return completed.stdout
    return (
        invocation.report.read_text(encoding="utf-8")
        if invocation.report.is_file()
        else ""
    )


def _remap(
    findings: tuple[RawFinding, ...], invocation: Invocation
) -> tuple[RawFinding, ...]:
    return tuple(
        RawFinding(invocation.path_map.get(f.path, f.path), f.line, f.rule, f.message)
        for f in findings
    )


def _last_line(completed: subprocess.CompletedProcess[str]) -> str:
    lines = (completed.stderr or completed.stdout).strip().splitlines()
    return lines[-1][:200] if lines else "no output"


def _run_in(analyzer: Analyzer, binary: str, path: Path, scratch: Path) -> RunResult:
    invocation = analyzer.build(binary, path, scratch)
    completed = _execute(invocation)
    if completed.returncode not in analyzer.accepted_exits:
        return RunResult(
            failure=f"{analyzer.name} exited {completed.returncode}: {_last_line(completed)}"
        )
    parsed = analyzer.parse(_output_of(invocation, completed))
    if parsed is None:
        return RunResult(
            failure=f"{analyzer.name} produced output that could not be parsed"
        )
    return RunResult(findings=_remap(parsed, invocation))


def _not_installed(analyzer: Analyzer, tool: str) -> RunResult:
    return RunResult(
        failure=(
            f"{tool} is not installed; "
            f"{analyzer.install_hint.for_platform(sys.platform)}"
        )
    )


def run(analyzer: Analyzer, path: Path) -> RunResult:
    reason = analyzer.precheck(path)
    if reason:
        return RunResult(skipped=f"{analyzer.name} skipped: {reason}")
    binary = resolve_binary(analyzer.binary)
    if binary is None:
        return _not_installed(analyzer, analyzer.name)
    missing = next((name for name in analyzer.requires if not resolve_binary(name)), "")
    if missing:
        return _not_installed(analyzer, missing)
    try:
        with tempfile.TemporaryDirectory(prefix="analyzer-") as scratch:
            return _run_in(analyzer, binary, path, Path(scratch))
    except subprocess.TimeoutExpired:
        message = f"{analyzer.name} did not finish within {TOOL_TIMEOUT_S} seconds"
        if analyzer.timeout_is_advisory:
            return RunResult(skipped=message)
        return RunResult(failure=message)
    except OSError as error:
        return RunResult(failure=f"{analyzer.name} could not start: {error}")
