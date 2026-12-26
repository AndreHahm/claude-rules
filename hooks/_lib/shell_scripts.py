from __future__ import annotations

import re
from pathlib import Path
from types import MappingProxyType

SHEBANG_BYTES = 256
SHEBANG = re.compile(r"^#!\s*(?:\S*/)?(?:env\s+(?:-S\s+)?)?(sh|bash|dash|ksh|zsh)\b")
ZSH_REASON = "ShellCheck does not support Zsh"
DIALECT_BY_SUFFIX = MappingProxyType({".ksh": "ksh", ".dash": "dash"})
DEFAULT_DIALECT = "bash"


def shebang_language(path: Path) -> str:
    try:
        with path.open("rb") as handle:
            head = handle.read(SHEBANG_BYTES)
    except OSError:
        return ""
    first = head.decode("utf-8", errors="replace").split("\n", 1)[0]
    match = SHEBANG.match(first)
    return match.group(1) if match else ""


def zsh_precheck(path: Path) -> str:
    if path.suffix.lower() == ".zsh" or shebang_language(path) == "zsh":
        return ZSH_REASON
    return ""


def dialect_args(path: Path) -> tuple[str, ...]:
    if shebang_language(path):
        return ()
    dialect = DIALECT_BY_SUFFIX.get(path.suffix.lower(), DEFAULT_DIALECT)
    return (f"--shell={dialect}",)
