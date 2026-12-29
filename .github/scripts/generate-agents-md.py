#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Final

REPO_ROOT: Final = Path(__file__).resolve().parents[2]
SOURCE: Final = "CLAUDE.md"
TARGET: Final = "AGENTS.md"
MAX_LINES: Final = 199


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=f"Write {TARGET} as an exact copy of {SOURCE}.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help=f"Fail when {TARGET} differs from {SOURCE}, and write nothing.",
    )
    return parser.parse_args(argv)


def run(root: Path, check: bool) -> int:
    source = root / SOURCE
    target = root / TARGET
    try:
        content = source.read_bytes()
        current = target.read_bytes() if target.is_file() else None
    except OSError as error:
        print(f"FAILED: cannot read {error.filename}: {error.strerror}")
        return 1
    lines = content.count(b"\n")
    if lines > MAX_LINES:
        print(f"FAILED: {SOURCE} has {lines} lines, over the limit of {MAX_LINES}")
        return 1
    if current == content:
        print(f"PASSED: {TARGET} matches {SOURCE}.")
        return 0
    if check:
        print(f"FAILED: {TARGET} differs from {SOURCE}. Run `make agents-md`.")
        return 1
    try:
        target.write_bytes(content)
    except OSError as error:
        print(f"FAILED: cannot write {error.filename}: {error.strerror}")
        return 1
    print(f"UPDATED: {TARGET} written from {SOURCE}.")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    return run(REPO_ROOT, parse_args(argv).check)


if __name__ == "__main__":
    sys.exit(main())
