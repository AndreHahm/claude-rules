#!/usr/bin/env python3
"""Fail when the SETUP.md tool tables and the setup scripts disagree.

ROWS translates each table row into the words the scripts use for that tool.
A row with no entry, an entry with no row, a word the scripts no longer use,
or a tool the scripts install that no row names, each fails the check.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
GUIDE = "SETUP.md"
SCRIPTS = "scripts/setup"

ROWS: dict[str, dict[str, tuple[str, ...]]] = {
    "Use the config": {
        "Claude Code": (),
        "Git": ("git",),
        "Python as `python3` on `PATH`": ("python3",),
        "RTK": ("rtk",),
        "Node with `npx`": ("npx",),
        "uv with `uvx`": ("uv",),
    },
    "Develop the repository": {
        "make": ("make",),
        "mise, recommended": ("mise",),
        "Python, Node and actionlint": ("mise install",),
        "uv": ("uv",),
        "pnpm": ("pnpm",),
        "poppler": ("pdftoppm",),
        "Image downscaler": ("ImageMagick",),
        "ShellCheck": ("shellcheck",),
        "ssh-keygen": ("ssh-keygen",),
        "Python tools: pytest, ruff, mypy, yamllint, zizmor, prek": ("make install",),
    },
}

# Tools a script installs only to run its own steps, which no reader needs.
SCRIPT_ONLY = frozenset({"curl"})

INSTALLED_TOOL = re.compile(
    r'^\s*(?:ensure_pkg|ensure_formula|release_tool "\$setup_ok" "[^"]*") ([\w-]+)',
    re.MULTILINE,
)
HEADING = re.compile(r"^## (.+)$", re.MULTILINE)
SEPARATOR = re.compile(r"^\|(?:\s*:?-+:?\s*\|)+\s*$")


def section(text: str, title: str) -> str:
    headings = list(HEADING.finditer(text))
    for index, match in enumerate(headings):
        if match.group(1).strip() == title:
            end = (
                headings[index + 1].start() if index + 1 < len(headings) else len(text)
            )
            return text[match.end() : end]
    return ""


def first_table_rows(body: str) -> list[str]:
    rows: list[str] = []
    started = False
    for line in body.splitlines():
        if SEPARATOR.match(line):
            started = True
        elif started and line.startswith("|"):
            rows.append(line.split("|")[1].strip())
        elif started:
            break
    return rows


def script_text(root: Path) -> str:
    return "\n".join(
        path.read_text(encoding="utf-8")
        for path in sorted((root / SCRIPTS).glob("*.sh"))
    )


def problems(root: Path) -> list[str]:
    guide = (root / GUIDE).read_text(encoding="utf-8")
    scripts = script_text(root)
    found: list[str] = []
    known_words: set[str] = set(SCRIPT_ONLY)
    for title, mapping in ROWS.items():
        rows = first_table_rows(section(guide, title))
        if not rows:
            found.append(f"{GUIDE}: no table under '## {title}'")
        found.extend(
            f"{GUIDE} '## {title}': row '{row}' has no entry in ROWS"
            for row in rows
            if row not in mapping
        )
        found.extend(
            f"ROWS '{title}': '{row}' is no longer a row of {GUIDE}"
            for row in mapping
            if rows and row not in rows
        )
        for row, words in mapping.items():
            known_words.update(words)
            found.extend(
                f"{SCRIPTS}: '{word}' for the {GUIDE} row '{row}' is not in the scripts"
                for word in words
                if not re.search(rf"(?<![\w-]){re.escape(word)}(?![\w-])", scripts)
            )
    found.extend(
        f"{SCRIPTS}: installs '{tool}', which no {GUIDE} row names"
        for tool in sorted(set(INSTALLED_TOOL.findall(scripts)) - known_words)
    )
    return found


def main(root: Path = REPO_ROOT) -> int:
    found = problems(root)
    if not found:
        print(f"PASSED: the {GUIDE} tool tables match {SCRIPTS}.")
        return 0
    print(f"FAILED: {len(found)} drift finding(s) between {GUIDE} and {SCRIPTS}:")
    for line in found:
        print(f"  - {line}")
    print("Change the table, the scripts and ROWS in this file together.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
