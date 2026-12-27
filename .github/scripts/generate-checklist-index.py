#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "hooks"))

from _lib.checklist_index import README_PATH, generate  # noqa: E402
from _lib.standards_index import StandardsIndexError  # noqa: E402


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate the routing tables in checklists/README.md from the checklist frontmatter.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Fail when checklists/README.md differs from the generated tables, and write nothing.",
    )
    return parser.parse_args(argv)


def run(root: Path, check: bool) -> int:
    try:
        generated = generate(root)
    except StandardsIndexError as error:
        print(f"FAILED: invalid checklist documents:\n{error}")
        return 1
    readme = root / README_PATH
    if readme.read_text(encoding="utf-8") == generated:
        print(f"PASSED: {README_PATH} matches the checklist frontmatter.")
        return 0
    if check:
        print(f"FAILED: {README_PATH} is stale. Run `make index` and stage the result.")
        return 1
    readme.write_text(generated, encoding="utf-8")
    print(f"UPDATED: {README_PATH} regenerated from the checklist frontmatter.")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    return run(REPO_ROOT, parse_args(argv).check)


if __name__ == "__main__":
    sys.exit(main())
