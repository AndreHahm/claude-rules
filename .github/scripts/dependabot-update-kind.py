#!/usr/bin/env python3
"""Classify a Dependabot commit message as a major or a minor-or-patch update.

bot-merge reads the answer when BOTM_AUTO_MERGE_MAJOR is 0. Dependabot writes
an update-type line for most ecosystems, but its pre-commit commits leave it
out, so the "from X to Y" version pairs in the message count as well. A
message with neither is unknown, and bot-merge holds an unknown update.

Usage: dependabot-update-kind.py < commit-message
Prints one word, major, minor-or-patch or unknown, and exits 0.
"""

from __future__ import annotations

import re
import sys

UPDATE_TYPE = re.compile(
    r"^\s*update-type:\s*version-update:semver-(major|minor|patch)\s*$",
    re.MULTILINE,
)
VERSION_PAIR = re.compile(
    r"\bfrom `?v?(\d+)\.[\w.+-]*`? to `?v?(\d+)\.[\w.+-]*`?", re.IGNORECASE
)


def update_kind(message: str) -> str:
    update_types = UPDATE_TYPE.findall(message)
    pairs = VERSION_PAIR.findall(message)
    if "major" in update_types or any(old != new for old, new in pairs):
        return "major"
    if update_types or pairs:
        return "minor-or-patch"
    return "unknown"


def main(argv: list[str]) -> int:
    if argv:
        print("usage: dependabot-update-kind.py < commit-message", file=sys.stderr)
        return 2
    print(update_kind(sys.stdin.read()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
