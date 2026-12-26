#!/usr/bin/env python3

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from collections import OrderedDict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib.hook_warning import emit_warning  # noqa: E402
from _lib.llvm_tools import find_llvm_tool  # noqa: E402
from _lib.project_scope import walk_up  # noqa: E402

from _lib.bypass import is_bypassed  # noqa: E402

from _lib.hook_profile import should_run  # noqa: E402


HOOK_NAME = "stop-format-typecheck"
ENV_DISABLE = "STOP_FORMAT_DISABLE"
ENV_BATCH = "CLAUDE_FORMATTER_BATCH"
BATCH_DIR = Path.home() / ".claude" / "cache"
TSC_REPORT_LINES = 30
CONFIG_SEARCH_LIMIT = 20
FORMATTER_CONFIGS = {
    "prettier": (
        ".prettierrc",
        ".prettierrc.json",
        ".prettierrc.yaml",
        ".prettierrc.yml",
        ".prettierrc.js",
        ".prettierrc.cjs",
        ".prettierrc.mjs",
        ".prettierrc.toml",
        "prettier.config.js",
        "prettier.config.cjs",
        "prettier.config.mjs",
    ),
    "oxfmt": (".oxfmtrc.json", ".oxfmtrc.jsonc", "oxfmt.config.ts", "oxfmt.config.mts"),
    "python": ("ruff.toml", ".ruff.toml"),
    "shfmt": (),
    "clang-format": (".clang-format", "_clang-format"),
    "ktlint": (),
    "swift-format": (".swift-format",),
    "sqlfluff": (".sqlfluff",),
}
MANIFEST_MENTIONS = {
    "prettier": (("package.json", re.compile(r'"prettier"')),),
    "python": (
        (
            "pyproject.toml",
            re.compile(r"""\[tool\.(?:ruff|black)\b|["'](?:ruff|black)\b"""),
        ),
    ),
    "shfmt": (
        (
            ".editorconfig",
            re.compile(
                r"^\s*\[[^\]]*\b(?:sh|bash|zsh)\b|^\s*(?:shell_variant|binary_next_line"
                r"|switch_case_indent|space_redirects|keep_padding|function_next_line)\b",
                re.MULTILINE,
            ),
        ),
    ),
    "ktlint": (
        (".editorconfig", re.compile(r"^\s*ktlint_\w+\s*=", re.MULTILINE)),
        (
            "build.gradle.kts",
            re.compile(r'id\(\s*"org\.jlleitschuh\.gradle\.ktlint"\s*\)'),
        ),
        (
            "build.gradle.kts",
            re.compile(r"(?:com\.diffplug\.spotless|\bspotless\s*\{)[\s\S]*\bktlint\("),
        ),
        (
            "gradle/libs.versions.toml",
            re.compile(r'"org\.jlleitschuh\.gradle\.ktlint[":]'),
        ),
    ),
    "sqlfluff": (
        ("pyproject.toml", re.compile(r"^\s*\[tool\.sqlfluff\b", re.MULTILINE)),
    ),
}
WEB_TOOLS = ("oxfmt", "prettier")
TSC_TIMEOUT_SECONDS = 60
FORMATTER_TIMEOUT_SECONDS = 60

PRETTIER_EXTS = {
    "js",
    "jsx",
    "ts",
    "tsx",
    "json",
    "css",
    "scss",
    "html",
    "md",
    "yaml",
    "yml",
}
OXFMT_EXTS = PRETTIER_EXTS | {
    "mjs",
    "cjs",
    "mts",
    "cts",
    "jsonc",
    "json5",
    "less",
    "pcss",
    "postcss",
    "graphql",
    "gql",
    "graphqls",
    "toml",
    "markdown",
    "htm",
    "xhtml",
    "vue",
}
PYTHON_EXTS = {"py"}
GO_EXTS = {"go"}
RUST_EXTS = {"rs"}
SHELL_EXTS = {"sh", "bash", "zsh"}
C_EXTS = {"c", "h", "cc", "cpp", "cxx", "hh", "hpp"}
KOTLIN_EXTS = {"kt", "kts"}
SWIFT_EXTS = {"swift"}
SQL_EXTS = {"sql"}
TS_EXTS = {"ts", "tsx"}


def batch_path(session_id: str) -> Path:
    override = os.environ.get(ENV_BATCH)
    if override:
        return Path(override)
    safe = re.sub(r"[^A-Za-z0-9_-]", "", session_id) or "default"
    return BATCH_DIR / f"edit-batch-{safe}.txt"


def _session_id() -> str:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except ValueError as error:
        sys.stderr.write(f"{HOOK_NAME}: unreadable payload: {error}\n")
        return ""
    return str(payload.get("session_id") or "") if isinstance(payload, dict) else ""


def _claim(batch: Path) -> list[str]:
    claimed = batch.with_name(batch.name + ".claimed")
    try:
        os.replace(batch, claimed)
    except FileNotFoundError:
        return []
    try:
        return claimed.read_text(encoding="utf-8").splitlines()
    finally:
        claimed.unlink(missing_ok=True)


def _mentions(manifest: Path, pattern: re.Pattern[str]) -> bool:
    if not manifest.is_file():
        return False
    text = manifest.read_text(encoding="utf-8", errors="replace")
    return pattern.search(text) is not None


def _configured_in(tool: str, directory: Path) -> bool:
    return any(
        (directory / marker).is_file() for marker in FORMATTER_CONFIGS[tool]
    ) or any(
        _mentions(directory / name, pattern)
        for name, pattern in MANIFEST_MENTIONS.get(tool, ())
    )


def configured(tool: str, path: Path) -> bool:
    if tool not in FORMATTER_CONFIGS:
        return True
    return any(
        _configured_in(tool, directory)
        for directory in walk_up(path.parent, limit=CONFIG_SEARCH_LIMIT)
    )


def _web_tool(path: Path) -> str | None:
    for directory in walk_up(path.parent, limit=CONFIG_SEARCH_LIMIT):
        tool = next((t for t in WEB_TOOLS if _configured_in(t, directory)), None)
        if tool is not None:
            return tool
    return None


def _run_quietly(argv: list[str]) -> None:
    try:
        subprocess.run(
            argv,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=FORMATTER_TIMEOUT_SECONDS,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as error:
        sys.stderr.write(f"stop-format-typecheck: {argv[0]} failed: {error}\n")


def _format_with(tool: str, *args: str) -> None:
    if shutil.which(tool) is None:
        return
    _run_quietly([tool, *args])


def _find_ts_workspace(path: Path) -> Path | None:
    for current in walk_up(path.parent, limit=20):
        if (current / "tsconfig.json").is_file() and (
            current / "package.json"
        ).is_file():
            return current
    return None


EXTENSION_BUCKETS = (
    (PYTHON_EXTS, "python"),
    (GO_EXTS, "go"),
    (RUST_EXTS, "rust"),
    (SHELL_EXTS, "shell"),
    (C_EXTS, "c"),
    (KOTLIN_EXTS, "kotlin"),
    (SWIFT_EXTS, "swift"),
    (SQL_EXTS, "sql"),
)
BUCKET_TOOL = {
    "shell": "shfmt",
    "c": "clang-format",
    "kotlin": "ktlint",
    "swift": "swift-format",
    "sql": "sqlfluff",
}
BUCKET_COMMANDS = {
    "oxfmt": ("oxfmt", "--write"),
    "prettier": ("prettier", "--write"),
    "go": ("gofmt", "-w"),
    "shell": ("shfmt", "-w"),
    "kotlin": ("ktlint", "--format"),
    "sql": ("sqlfluff", "fix"),
}


def _web_bucket(path: Path, ext: str) -> str | None:
    tool = _web_tool(path)
    if tool == "oxfmt" or (tool == "prettier" and ext in PRETTIER_EXTS):
        return tool
    return None


def _bucket(path: Path) -> str | None:
    ext = path.suffix.lstrip(".").lower()
    if ext in OXFMT_EXTS:
        return _web_bucket(path, ext)
    name = next((bucket for exts, bucket in EXTENSION_BUCKETS if ext in exts), None)
    if name is None or not configured(BUCKET_TOOL.get(name, name), path):
        return None
    return name


def _format_python(files: list[str]) -> None:
    if shutil.which("ruff"):
        _format_with("ruff", "format", *files)
    elif shutil.which("black"):
        _format_with("black", "--quiet", *files)


def _format_rust(files: list[str]) -> None:
    for path in files:
        _format_with("rustfmt", path)


def _format_c(files: list[str]) -> None:
    binary = find_llvm_tool("clang-format")
    if binary is not None:
        _run_quietly([binary, "-i", *files])


def _format_swift(files: list[str]) -> None:
    if shutil.which("swift-format"):
        _format_with("swift-format", "format", "--in-place", *files)
    elif shutil.which("swift"):
        _format_with("swift", "format", "--in-place", *files)


BUCKET_RUNNERS = {
    "python": _format_python,
    "rust": _format_rust,
    "c": _format_c,
    "swift": _format_swift,
}


def _format_all(buckets: dict[str, list[str]]) -> None:
    for name, files in buckets.items():
        command = BUCKET_COMMANDS.get(name)
        if command is None:
            BUCKET_RUNNERS[name](files)
        else:
            _format_with(*command, *files)


def _tsc_report(workspace: Path) -> str | None:
    tsc = workspace / "node_modules" / ".bin" / "tsc"
    if not tsc.is_file():
        return (
            f"tsc in {workspace} did not run: node_modules/.bin/tsc is missing; "
            "install the project's dependencies"
        )
    argv = [
        str(tsc),
        "--noEmit",
        "--incremental",
        "--tsBuildInfoFile",
        "node_modules/.cache/tsc-hook.tsbuildinfo",
    ]
    try:
        result = subprocess.run(
            argv,
            cwd=str(workspace),
            capture_output=True,
            text=True,
            timeout=TSC_TIMEOUT_SECONDS,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as error:
        return f"tsc in {workspace} did not run: {error}"
    if result.returncode == 0:
        return None
    lines = (result.stdout + result.stderr).strip().splitlines()[:TSC_REPORT_LINES]
    return f"tsc in {workspace} failed:\n" + "\n".join(lines)


def _typecheck(ts_files: list[Path]) -> list[str]:
    workspaces = OrderedDict(
        (str(ws), None) for ws in map(_find_ts_workspace, ts_files) if ws is not None
    )
    reports = [_tsc_report(Path(ws)) for ws in workspaces if Path(ws).is_dir()]
    return [report for report in reports if report]


def main() -> int:
    if os.environ.get(ENV_DISABLE) == "1" or is_bypassed(HOOK_NAME):
        return 0
    if not should_run(HOOK_NAME):
        return 0
    names = OrderedDict(
        (line.strip(), None) for line in _claim(batch_path(_session_id()))
    )
    files = [Path(name) for name in names if name and Path(name).is_file()]
    buckets: dict[str, list[str]] = {}
    for path in files:
        bucket = _bucket(path)
        if bucket:
            buckets = {**buckets, bucket: [*buckets.get(bucket, []), str(path)]}
    _format_all(buckets)
    ts_files = [path for path in files if path.suffix.lstrip(".").lower() in TS_EXTS]
    reports = _typecheck(ts_files)
    if reports:
        emit_warning("\n\n".join(reports), event="Stop")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
