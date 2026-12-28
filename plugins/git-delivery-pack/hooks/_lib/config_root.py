from __future__ import annotations

import functools
from collections.abc import Mapping
from pathlib import Path
from typing import Final

SETUP_ROOT: Final = "~/.claude"
SETUP_BYPASS: Final = "python3 ~/.claude/scripts/bypass.py"
PACK_BYPASS: Final = "claude-rules-bypass"
MANIFEST: Final = Path(".claude-plugin") / "plugin.json"
GITHUB_SLUG: Final = "AndreHahm/claude-rules"
GITHUB_BLOB: Final = f"https://github.com/{GITHUB_SLUG}/blob/main/"

_MODULE_FILE: Path = Path(__file__)


@functools.cache
def pack_root() -> Path | None:
    candidate = _MODULE_FILE.resolve().parents[2]
    return candidate if (candidate / MANIFEST).is_file() else None


def citation_root() -> str:
    root = pack_root()
    return str(root) if root else SETUP_ROOT


def cited(relative: str) -> str:
    root = pack_root()
    if root is None:
        return f"{SETUP_ROOT}/{relative}"
    shipped = (root / relative.split("#", 1)[0]).is_file()
    return f"{root}/{relative}" if shipped else f"{GITHUB_BLOB}{relative}"


def bypass_command() -> str:
    return PACK_BYPASS if pack_root() else SETUP_BYPASS


def tool_command(name: str) -> str:
    root = pack_root()
    return str(root / "bin" / name) if root else f"python3 {SETUP_ROOT}/tools/{name}.py"


def user_config_dir(env: Mapping[str, str]) -> Path:
    configured = env.get("CLAUDE_CONFIG_DIR", "").strip()
    return Path(configured).expanduser() if configured else Path.home() / ".claude"
