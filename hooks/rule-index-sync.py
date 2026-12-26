#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from _lib.audit_log import record as _audit  # noqa: E402
from _lib.bypass import is_bypassed  # noqa: E402
from _lib.commit_scope import add_scope, commits_all, repo_dir  # noqa: E402
from _lib.git_invocation import strip_git_global_options  # noqa: E402
from _lib.hook_input import read_hook_payload, tool_input_of  # noqa: E402
from _lib.hook_profile import should_run  # noqa: E402
from _lib.standards_index import (  # noqa: E402
    INDEX_PATH,
    TAGS_PATH,
    StandardsIndexError,
    generate,
)

HOOK = "rule-index-sync"
DISABLE_VARIABLE = "RULE_INDEX_SYNC_DISABLE"
GIT_TIMEOUT_SECONDS = 10
STAGING_COMMAND = re.compile(r"(?:^|&&|\|\||;|\|)\s*git\s+(add|commit)\b")
HELP_FLAG = re.compile(r"\s--help\b")
UPDATE_ADDS = frozenset({"-u", "--update"})
WATCHED_PREFIXES = ("rules/", "standards/", "skills/")
WATCHED_DIRS = frozenset({"rules", "standards", "skills"})
GENERATOR_MARKER = "hooks/_lib/standards_index.py"


def _skip() -> bool:
    return (
        os.environ.get(DISABLE_VARIABLE) == "1"
        or is_bypassed(HOOK)
        or not should_run(HOOK)
    )


def _git(cwd: Path, *args: str) -> str | None:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=GIT_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout if proc.returncode == 0 else None


def _command(data: dict[str, object]) -> str:
    if data.get("tool_name", "Bash") != "Bash":
        return ""
    raw = str(tool_input_of(data).get("command", ""))
    if HELP_FLAG.search(raw):
        return ""
    return raw


def _watched(name: str) -> bool:
    cleaned = name.removeprefix("./").rstrip("/")
    return cleaned in WATCHED_DIRS or cleaned.startswith(WATCHED_PREFIXES)


def _names(output: str | None) -> list[str]:
    return [line.strip() for line in (output or "").splitlines() if line.strip()]


def _touches_sources(root: Path, command: str, verbs: set[str]) -> bool:
    if "add" in verbs:
        whole, paths = add_scope(command)
        if any(_watched(path) for path in paths):
            return True
        if whole or any(flag in command.split() for flag in UPDATE_ADDS):
            changed = _git(root, "status", "--porcelain", "--", *sorted(WATCHED_DIRS))
            if _names(changed):
                return True
    if "commit" in verbs:
        staged = _names(_git(root, "diff", "--cached", "--name-only"))
        tracked = (
            _names(_git(root, "diff", "--name-only")) if commits_all(command) else []
        )
        return any(_watched(name) for name in [*staged, *tracked])
    return False


def _block(errors: str) -> int:
    sys.stderr.write(
        f"BLOCKED: {INDEX_PATH} cannot be regenerated, because a standard's "
        "frontmatter is invalid.\n"
        f"{errors}\n"
        "Fix the frontmatter, then run the command again. "
        "The template is docs/templates/STANDARDS.md.\n"
        f"Bypass for a genuine false positive: export {DISABLE_VARIABLE}=1\n"
    )
    _audit(hook=HOOK, decision="block", tool="Bash", detected="invalid frontmatter")
    return 2


def _announce(message: str) -> None:
    payload = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "additionalContext": message,
        }
    }
    sys.stdout.write(json.dumps(payload))


def main() -> int:
    if _skip():
        return 0
    data = read_hook_payload(HOOK)
    command = _command(data)
    verbs = {
        match.group(1)
        for match in STAGING_COMMAND.finditer(strip_git_global_options(command))
    }
    if not verbs:
        return 0
    cwd = Path(repo_dir(command, str(data.get("cwd") or os.getcwd())))
    top = _git(cwd, "rev-parse", "--show-toplevel") if cwd.is_dir() else None
    if top is None:
        return 0
    root = Path(top.strip())
    if not (root / TAGS_PATH).is_file() or not (root / GENERATOR_MARKER).is_file():
        return 0
    if not _touches_sources(root, command, verbs):
        return 0
    try:
        generated = generate(root)
    except StandardsIndexError as error:
        return _block(str(error))
    index = root / INDEX_PATH
    current = index.read_text(encoding="utf-8") if index.is_file() else ""
    if current != generated:
        index.write_text(generated, encoding="utf-8")
    if _git(root, "add", "--", INDEX_PATH) is None:
        return _block(f"git add {INDEX_PATH} failed in {root}")
    if current != generated:
        _announce(
            f"{INDEX_PATH} was regenerated from the standards frontmatter and staged."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
