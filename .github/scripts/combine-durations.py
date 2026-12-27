#!/usr/bin/env python3
"""Merge the per-shard pytest-split duration files into one .test_durations.

Each CI shard records only the tests it ran. A test recorded by two shards
means the shards computed different splits, so the merge fails instead of
hiding it.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

USAGE = "usage: combine-durations.py <output> <shard-file>..."


def read_shard(path: Path) -> dict[str, float]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SystemExit(f"FAILED: cannot read {path}: {error}") from error
    if not isinstance(data, dict) or not all(
        isinstance(key, str)
        and isinstance(value, (int, float))
        and not isinstance(value, bool)
        for key, value in data.items()
    ):
        raise SystemExit(f"FAILED: {path} is not a map of test ids to seconds")
    return {key: float(value) for key, value in data.items()}


def combine(shards: list[Path]) -> dict[str, float]:
    merged: dict[str, float] = {}
    owner: dict[str, Path] = {}
    for path in shards:
        for test, seconds in read_shard(path).items():
            if test in owner:
                raise SystemExit(f"FAILED: {test} ran in both {owner[test]} and {path}")
            owner[test] = path
            merged[test] = seconds
    return merged


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        raise SystemExit(USAGE)
    output, shards = Path(argv[0]), [Path(arg) for arg in argv[1:]]
    merged = combine(shards)
    output.write_text(
        json.dumps(dict(sorted(merged.items())), indent=4) + "\n", encoding="utf-8"
    )
    print(f"Combined {len(merged)} test durations from {len(shards)} shards")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
