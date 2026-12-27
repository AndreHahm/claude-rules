#!/usr/bin/env python3
"""List the requested catalog MCP servers that the user scope does not hold yet.

The catalog is `mcpServers` in the repository's settings.json. Claude Code does
not load MCP servers from a settings file; `claude mcp add-json --scope user`
stores them in $HOME/.claude.json instead, under its top-level `mcpServers`.
The setup scripts register no server by default. With `--mcp a,b` they call
this helper with those names and pass each printed line to that command.

Output: one line per missing server, its name, a tab, and its entry as compact
JSON. `${VAR}` references stay as written, so no credential reaches the file.
"""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

USAGE = "Usage: mcp-catalog.py SETTINGS_JSON CLAUDE_JSON [NAMES]"
SERVER_NAME = re.compile(r"[A-Za-z0-9_-]+")


class CatalogError(Exception):
    """A file the helper reads is missing, unreadable or has the wrong shape."""


def _read_object(path: Path, *, required: bool) -> Mapping[str, object]:
    if not path.exists():
        if required:
            raise CatalogError(f"{path} does not exist")
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise CatalogError(f"{path} is not valid JSON: {error}") from error
    if not isinstance(data, dict):
        raise CatalogError(f"{path} must hold a JSON object")
    return data


def _servers(path: Path, *, required: bool) -> Mapping[str, object]:
    servers = _read_object(path, required=required).get("mcpServers", {})
    if not isinstance(servers, dict):
        raise CatalogError(f"mcpServers in {path} must be an object")
    return servers


def _requested(
    names: str | None, catalog: Mapping[str, object], settings: Path
) -> frozenset[str]:
    if names is None:
        return frozenset(catalog)
    wanted = tuple(name.strip() for name in names.split(","))
    if not all(wanted):
        raise CatalogError(
            "--mcp takes a comma-separated list of names, such as github,playwright"
        )
    unknown = tuple(name for name in wanted if name not in catalog)
    if unknown:
        raise CatalogError(
            f"unknown MCP server {unknown[0]!r}; the catalog in {settings} lists: "
            + ", ".join(catalog)
        )
    return frozenset(wanted)


def missing_servers(
    settings: Path, claude_json: Path, names: str | None = None
) -> tuple[tuple[str, str], ...]:
    """Return (name, compact JSON) for each requested server not yet registered.

    Without names every catalog server counts as requested.
    """
    catalog = _servers(settings, required=True)
    registered = _servers(claude_json, required=False)
    for name, entry in catalog.items():
        if not SERVER_NAME.fullmatch(name):
            raise CatalogError(f"{name!r} in {settings} is not a valid MCP server name")
        if not isinstance(entry, dict):
            raise CatalogError(f"mcpServers.{name} in {settings} must be an object")
    requested = _requested(names, catalog, settings)
    return tuple(
        (name, json.dumps(entry, separators=(",", ":"), ensure_ascii=False))
        for name, entry in catalog.items()
        if name in requested and name not in registered
    )


def main(argv: Sequence[str]) -> int:
    if len(argv) not in (2, 3):
        print(USAGE, file=sys.stderr)
        return 2
    try:
        names = argv[2] if len(argv) == 3 else None
        missing = missing_servers(Path(argv[0]), Path(argv[1]), names)
    except CatalogError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    sys.stdout.write("".join(f"{name}\t{entry}\n" for name, entry in missing))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
