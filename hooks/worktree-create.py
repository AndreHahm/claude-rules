#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path
from typing import Final

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from _lib.hook_input import read_advisory_payload  # noqa: E402
from _lib.worktree_location import (  # noqa: E402
    Done,
    main_root,
    run_git,
    safe_name,
    sibling_path,
)

HOOK: Final = "worktree-create"
FAILURE_CODE: Final = 2
FETCH_TIMEOUT_S: Final = 120.0
BRANCH_PREFIX: Final = "worktree-"
BASE_REF_HEAD: Final = "head"
REMOTE_HEAD: Final = "refs/remotes/origin/HEAD"
INCLUDE_FILE: Final = ".worktreeinclude"
LISTED: Final = (0,)
CHECKED: Final = (0, 1)


class CreateError(Exception):
    pass


class IncludeError(Exception):
    pass


def _worktree_section(path: Path) -> dict[str, object]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        sys.stderr.write(f"{HOOK}: ignoring unreadable {path}: {error}\n")
        return {}
    worktree = data.get("worktree") if isinstance(data, dict) else None
    return worktree if isinstance(worktree, dict) else {}


def _worktree_settings(root: Path) -> dict[str, object]:
    layers = (
        Path(os.environ.get("HOME", "")) / ".claude" / "settings.json",
        root / ".claude" / "settings.json",
        root / ".claude" / "settings.local.json",
    )
    merged: dict[str, object] = {}
    for layer in layers:
        merged = {**merged, **_worktree_section(layer)}
    return merged


def _registered(root: Path, path: Path) -> bool:
    listing = run_git(str(root), "worktree", "list", "--porcelain").stdout
    return f"worktree {path}" in listing.splitlines()


def _base(root: Path, settings: dict[str, object]) -> str:
    if settings.get("baseRef") == BASE_REF_HEAD:
        return "HEAD"
    remote_head = run_git(str(root), "symbolic-ref", "--quiet", "--short", REMOTE_HEAD)
    if remote_head.returncode != 0:
        return "HEAD"
    ref = remote_head.stdout.strip()
    remote, _, branch = ref.partition("/")
    fetched = run_git(
        str(root), "fetch", "--quiet", remote, branch, timeout=FETCH_TIMEOUT_S
    )
    if fetched.returncode != 0:
        detail = fetched.stderr.strip()
        sys.stderr.write(
            f"{HOOK}: fetch of {ref} failed, using the last fetched copy: {detail}\n"
        )
    return ref


def _add(root: Path, path: Path, branch: str, base: str) -> None:
    known = run_git(
        str(root), "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"
    )
    reuse = ["worktree", "add", str(path), branch]
    create = ["worktree", "add", "--no-track", "-b", branch, str(path), base]
    done = run_git(str(root), *(reuse if known.returncode == 0 else create))
    if done.returncode != 0:
        raise CreateError(f"git worktree add failed: {done.stderr.strip()}")


def _link(root: Path, path: Path, settings: dict[str, object]) -> None:
    names = settings.get("symlinkDirectories")
    for name in names if isinstance(names, list) else []:
        source, destination = root / str(name), path / str(name)
        if source.is_dir() and not destination.exists():
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.symlink_to(source, target_is_directory=True)


def _nul_paths(done: Done, accepted: tuple[int, ...]) -> list[str]:
    if done.returncode not in accepted:
        raise IncludeError(done.stderr.strip())
    return [name for name in done.stdout.split("\0") if name]


def _included(root: Path) -> list[str]:
    patterns = root / INCLUDE_FILE
    if not patterns.exists():
        return []
    matched = _nul_paths(
        run_git(
            str(root),
            "ls-files",
            "-z",
            "--others",
            "--ignored",
            f"--exclude-from={patterns}",
        ),
        LISTED,
    )
    if not matched:
        return []
    return _nul_paths(
        run_git(
            str(root),
            "check-ignore",
            "-z",
            "--stdin",
            input_text="".join(f"{name}\0" for name in matched),
        ),
        CHECKED,
    )


def _copy_included(root: Path, path: Path) -> None:
    try:
        names = _included(root)
    except IncludeError as error:
        sys.stderr.write(f"{HOOK}: skipping {INCLUDE_FILE}: {error}\n")
        return
    for name in names:
        destination = path / name
        if destination.exists() or destination.is_symlink():
            continue
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / name, destination, follow_symlinks=False)
        except OSError as error:
            sys.stderr.write(f"{HOOK}: could not copy {name}: {error}\n")


def _create(payload: dict[str, object]) -> Path:
    name = payload.get("name")
    if not isinstance(name, str) or not name:
        raise CreateError("the payload carries no worktree name")
    cwd = str(payload.get("cwd") or os.getcwd())
    root = main_root(cwd)
    if root is None:
        raise CreateError(f"no git repository found from {cwd}")
    path = sibling_path(root, name)
    if _registered(root, path):
        return path
    settings = _worktree_settings(root)
    _add(root, path, f"{BRANCH_PREFIX}{safe_name(name)}", _base(root, settings))
    _link(root, path, settings)
    _copy_included(root, path)
    return path


def main() -> int:
    try:
        path = _create(read_advisory_payload(HOOK))
    except CreateError as error:
        sys.stderr.write(f"{HOOK}: {error}\n")
        return FAILURE_CODE
    sys.stdout.write(f"{path}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
