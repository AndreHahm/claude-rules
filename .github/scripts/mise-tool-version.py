#!/usr/bin/env python3
"""Print the version .mise.toml pins for one tool.

CI steps whose action cannot read mise config, such as setup-uv for Python,
take the version from here, so .mise.toml stays the only place it is pinned.
"""

from __future__ import annotations

import sys
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MISE_CONFIG = REPO_ROOT / ".mise.toml"


def tool_version(config: Path, tool: str) -> str:
    try:
        data = tomllib.loads(config.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise SystemExit(f"FAILED: cannot read {config}: {error}") from error
    tools = data.get("tools")
    entry = tools.get(tool) if isinstance(tools, dict) else None
    version = entry.get("version") if isinstance(entry, dict) else entry
    if not isinstance(version, str) or not version:
        raise SystemExit(
            f"FAILED: {config} pins no single {tool} version under [tools]"
        )
    return version


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        raise SystemExit("usage: mise-tool-version.py <tool>")
    print(tool_version(MISE_CONFIG, argv[0]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
