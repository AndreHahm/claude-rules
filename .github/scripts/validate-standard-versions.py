#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "hooks"))

from _lib.checklist_index import FIELDS as CHECKLIST_FIELDS  # noqa: E402
from _lib.checklist_index import checklist_paths  # noqa: E402
from _lib.standards_index import (  # noqa: E402
    VERSION_PATTERN,
    StandardsIndexError,
    frontmatter_block,
    parse_fields,
    source_paths,
)

BASE_ENV = "STANDARDS_BASE_REF"
DEFAULT_BASES = ("origin/main", "main")
ZERO_SHA = "0" * 40
GIT_TIMEOUT_SECONDS = 30


class GitError(Exception):
    pass


def git(root: Path, *args: str) -> str:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=GIT_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise GitError(f"git {' '.join(args)} could not run: {error}") from error
    if proc.returncode != 0:
        raise GitError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout


def resolve_base(root: Path, requested: str | None) -> str:
    candidates = (
        [requested]
        if requested and requested != ZERO_SHA
        else [*DEFAULT_BASES, "HEAD^"]
    )
    for candidate in candidates:
        try:
            return git(root, "merge-base", "HEAD", candidate).strip()
        except GitError:
            continue
    raise GitError(f"no base to compare against; tried {', '.join(candidates)}")


def version_of(
    text: str, where: str, checklist: bool = False
) -> tuple[int, ...] | None:
    block = frontmatter_block(text)
    if block is None:
        return None
    fields = (
        parse_fields(block, where, CHECKLIST_FIELDS, frozenset())
        if checklist
        else parse_fields(block, where)
    )
    version = fields["version"]
    if not VERSION_PATTERN.fullmatch(version):
        raise StandardsIndexError(f"{where}: version must be semver, got {version!r}")
    return tuple(int(part) for part in version.split("."))


def findings(root: Path, base: str) -> list[str]:
    changed = set(git(root, "diff", "--name-only", base, "--").split())
    problems: list[str] = []
    checklists = set(checklist_paths(root))
    for relative in [*source_paths(root), *sorted(checklists)]:
        if relative not in changed:
            continue
        is_checklist = relative in checklists
        try:
            before_text = git(root, "show", f"{base}:{relative}")
        except GitError:
            continue
        before = version_of(before_text, f"{base}:{relative}", is_checklist)
        after = version_of(
            (root / relative).read_text(encoding="utf-8"), relative, is_checklist
        )
        if before is not None and after is not None and after <= before:
            old = ".".join(map(str, before))
            new = ".".join(map(str, after))
            problems.append(
                f"{relative}: changed, but version {new} is not above {old}"
            )
    return problems


def run(root: Path, requested: str | None) -> int:
    try:
        base = resolve_base(root, requested)
        problems = findings(root, base)
    except (GitError, StandardsIndexError) as error:
        print(f"FAILED: the version check could not run: {error}")
        return 1
    if problems:
        print("FAILED: a changed standard or checklist must raise its version.")
        for problem in problems:
            print(f"  - {problem}")
        print(
            "Raise the minor version of each file above. See standards/rule-provenance.md."
        )
        return 1
    print(f"PASSED: every changed standard raised its version against {base[:12]}.")
    return 0


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fail a standard that changed against the base without a higher version.",
    )
    parser.add_argument(
        "--base",
        default=os.environ.get(BASE_ENV),
        help=f"Base commit or ref. Default: ${BASE_ENV}, then origin/main, main, HEAD^.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    return run(REPO_ROOT, parse_args(argv).base)


if __name__ == "__main__":
    sys.exit(main())
