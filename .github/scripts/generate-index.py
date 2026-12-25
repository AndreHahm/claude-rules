#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "hooks"))

from _lib.standards_index import INDEX_PATH, StandardsIndexError, generate  # noqa: E402


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate rules/index.yml from the frontmatter of every standard.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Fail when rules/index.yml differs from the generated index, and write nothing.",
    )
    return parser.parse_args(argv)


def run(root: Path, check: bool) -> int:
    try:
        generated = generate(root)
    except StandardsIndexError as error:
        print(f"FAILED: invalid standards frontmatter:\n{error}")
        return 1
    index = root / INDEX_PATH
    current = index.read_text(encoding="utf-8") if index.is_file() else ""
    if current == generated:
        print(f"PASSED: {INDEX_PATH} matches the standards frontmatter.")
        return 0
    if check:
        print(f"FAILED: {INDEX_PATH} is stale. Run `make index` and stage the result.")
        return 1
    index.write_text(generated, encoding="utf-8")
    print(f"UPDATED: {INDEX_PATH} regenerated from the standards frontmatter.")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    return run(REPO_ROOT, parse_args(argv).check)


if __name__ == "__main__":
    sys.exit(main())
