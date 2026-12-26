from __future__ import annotations

import glob
import re
import shutil
from pathlib import Path

LLVM_TOOLS = frozenset({"clang-format", "clang-tidy"})
LLVM_PREFIXES = (
    "/opt/homebrew/opt/llvm/bin",
    "/usr/local/opt/llvm/bin",
)
LLVM_VERSIONED = "/usr/lib/llvm-*/bin"
LLVM_VERSION = re.compile(r"llvm-(\d+)")


def llvm_version(path: str) -> int:
    match = LLVM_VERSION.search(path)
    return int(match.group(1)) if match else 0


def _candidates(name: str) -> tuple[str, ...]:
    versioned = sorted(
        glob.glob(f"{LLVM_VERSIONED}/{name}"), key=llvm_version, reverse=True
    )
    return (*(f"{prefix}/{name}" for prefix in LLVM_PREFIXES), *versioned)


def find_llvm_tool(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    return next(
        (candidate for candidate in _candidates(name) if Path(candidate).is_file()),
        None,
    )
