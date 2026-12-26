from __future__ import annotations

import glob
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from .analyzer_parsers import (
    Parsed,
    RawFinding,
    parse_checkstyle,
    parse_clang_tidy,
    parse_golangci,
    parse_oxlint,
    parse_ruff,
    parse_swiftlint,
    parse_ty,
)
from .install_hints import InstallHint, apt, brew, release

CONFIG_DIR = Path(__file__).resolve().parents[2] / "analyzers"
TOOL_TIMEOUT_S = 240
CLANG_TIDY_FALLBACKS = (
    "/opt/homebrew/opt/llvm/bin/clang-tidy",
    "/usr/local/opt/llvm/bin/clang-tidy",
)
CLANG_TIDY_VERSIONED = "/usr/lib/llvm-*/bin/clang-tidy"
LLVM_VERSION = re.compile(r"llvm-(\d+)")
CLANG_TIDY_HINT = InstallHint(brew("llvm"), apt("clang-tidy"))
OXLINT_HINT = InstallHint(
    "run `pnpm add --global oxlint oxlint-tsgolint`",
    "run `pnpm add --global oxlint oxlint-tsgolint`",
)


@dataclass(frozen=True, slots=True)
class Invocation:
    argv: tuple[str, ...]
    cwd: Path
    report: Path | None = None
    path_map: dict[str, str] = field(default_factory=dict)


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


def config(name: str) -> Path:
    return CONFIG_DIR / name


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


def _nearest(start: Path, marker: str) -> Path | None:
    for directory in (start, *start.parents):
        if (directory / marker).exists():
            return directory
    return None


def _clang_tidy(binary: str, path: Path, _scratch: Path) -> Invocation:
    database = _nearest(path.parent, "compile_commands.json")
    tail = ("-p", str(database)) if database else ("--",)
    argv = (
        binary,
        f"--config-file={config('clang-tidy.yaml')}",
        "--quiet",
        str(path),
        *tail,
    )
    return Invocation(argv=argv, cwd=path.parent)


def _clang_tidy_bugs(binary: str, path: Path, scratch: Path) -> Invocation:
    base = _clang_tidy(binary, path, scratch)
    chosen = f"--config-file={config('clang-tidy-bugs.yaml')}"
    return Invocation(argv=(base.argv[0], chosen, *base.argv[2:]), cwd=base.cwd)


def _golangci(binary: str, path: Path, _scratch: Path) -> Invocation:
    module = _nearest(path.parent, "go.mod") or path.parent
    relative = path.parent.relative_to(module)
    package = "." if str(relative) == "." else f"./{relative}"
    argv = (
        binary,
        "run",
        f"--config={config('golangci.yml')}",
        "--output.json.path=stdout",
        "--output.text.path=stderr",
        package,
    )
    return Invocation(
        argv=argv, cwd=module, path_map={str(path.relative_to(module)): str(path)}
    )


def _ruff(binary: str, path: Path, _scratch: Path) -> Invocation:
    argv = (
        binary,
        "check",
        "--no-cache",
        f"--config={config('ruff.toml')}",
        "--output-format=json",
        str(path),
    )
    return Invocation(argv=argv, cwd=path.parent)


def _ty(binary: str, path: Path, _scratch: Path) -> Invocation:
    argv = (
        binary,
        "check",
        "--config-file",
        str(config("ty.toml")),
        "--output-format",
        "gitlab",
        str(path),
    )
    return Invocation(argv=argv, cwd=path.parent)


def _detekt(binary: str, path: Path, scratch: Path) -> Invocation:
    report = scratch / "detekt.xml"
    argv = (
        binary,
        "--input",
        str(path),
        "--config",
        str(config("detekt.yml")),
        "--report",
        f"xml:{report}",
    )
    return Invocation(argv=argv, cwd=path.parent, report=report)


def _swiftlint(binary: str, path: Path, _scratch: Path) -> Invocation:
    argv = (
        binary,
        "lint",
        "--config",
        str(config("swiftlint.yml")),
        "--reporter",
        "json",
        "--quiet",
        str(path),
    )
    return Invocation(argv=argv, cwd=path.parent)


def _oxlint(binary: str, path: Path, _scratch: Path) -> Invocation:
    argv = (
        binary,
        "--no-ignore",
        "-c",
        str(config("oxlint.json")),
        "--format",
        "json",
        str(path),
    )
    return Invocation(argv=argv, cwd=path.parent)


def _oxlint_types(binary: str, path: Path, _scratch: Path) -> Invocation:
    argv = (
        binary,
        "--no-ignore",
        "--type-aware",
        "-c",
        str(config("oxlint-types.json")),
        "--format",
        "json",
        str(path),
    )
    return Invocation(
        argv=argv, cwd=_nearest(path.parent, "tsconfig.json") or path.parent
    )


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
        _clang_tidy,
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
        _clang_tidy_bugs,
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
        _golangci,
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
        _ruff,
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
        _ty,
        parse_ty,
    ),
    "js": Analyzer(
        "oxlint",
        "oxlint",
        OXLINT_HINT,
        frozenset({0, 1}),
        _rules("no-import-assign", "no-global-assign", "react/immutability"),
        _rules(),
        _oxlint,
        parse_oxlint,
    ),
    "js-types": Analyzer(
        "oxlint",
        "oxlint",
        OXLINT_HINT,
        frozenset({0, 1}),
        _rules("typescript/prefer-readonly"),
        _rules("typescript/prefer-readonly-parameter-types"),
        _oxlint_types,
        parse_oxlint,
        requires=("tsgolint",),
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
        _detekt,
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
        _swiftlint,
        parse_swiftlint,
    ),
}

LANGUAGE_BY_SUFFIX: dict[str, tuple[str, ...]] = {
    **dict.fromkeys(
        (".c", ".h", ".cc", ".cpp", ".cxx", ".hh", ".hpp"), ("c", "c-bugs")
    ),
    ".go": ("go",),
    ".py": ("python-ruff", "python-ty"),
    ".kt": ("kotlin",),
    ".kts": ("kotlin",),
    ".swift": ("swift",),
    **dict.fromkeys((".js", ".jsx", ".mjs", ".cjs"), ("js",)),
    **dict.fromkeys((".ts", ".tsx", ".mts", ".cts"), ("js", "js-types")),
}


def analyzers_for(path: Path) -> tuple[Analyzer, ...]:
    return tuple(
        ANALYZERS[key] for key in LANGUAGE_BY_SUFFIX.get(path.suffix.lower(), ())
    )


def _execute(invocation: Invocation) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        invocation.argv,
        cwd=invocation.cwd,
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
