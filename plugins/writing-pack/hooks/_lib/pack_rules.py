from __future__ import annotations

import hashlib
import json
import os
import sys
from collections.abc import Iterator, Mapping, Sequence
from itertools import groupby
from pathlib import Path, PurePosixPath
from typing import Final

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from _lib.config_root import user_config_dir  # noqa: E402
from _lib.hook_warning import emit_warning  # noqa: E402

PACK_ROOT: Final = Path(__file__).resolve().parents[2]
PARTS_FILE: Final = PurePosixPath("rules") / "parts.json"
CONTEXT_CAP: Final = 10_000
USAGE: Final = "usage: pack_rules.py <part>"


def folder_line(pack: Path | str, folder: str) -> str:
    return (
        f"The rule files below come from {pack}/{folder}/. "
        "Their relative links resolve from that folder."
    )


def render(pack: Path | str, files: Sequence[tuple[str, str]]) -> str:
    blocks: list[str] = []
    for folder, group in groupby(
        files, key=lambda item: str(PurePosixPath(item[0]).parent)
    ):
        blocks.append(folder_line(pack, folder))
        blocks.extend(text.rstrip("\n") for _relative, text in group)
    return "\n\n".join(blocks)


def part_files(pack: Path, part: str) -> list[str]:
    data = json.loads((pack / PARTS_FILE).read_text(encoding="utf-8"))
    files = data["parts"][part]
    if not isinstance(files, list) or not all(isinstance(f, str) for f in files):
        raise ValueError(f"part {part!r} in {PARTS_FILE} is not a list of paths")
    return files


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _setup_copy_digest(config: Path, relative: str) -> str | None:
    try:
        return _digest((config / relative).read_bytes())
    except OSError:
        return None


def remaining(
    pack: Path, files: Sequence[str], env: Mapping[str, str]
) -> Iterator[tuple[str, str]]:
    config = user_config_dir(env)
    for relative in files:
        data = (pack / relative).read_bytes()
        if _setup_copy_digest(config, relative) != _digest(data):
            yield relative, data.decode("utf-8")


def main(argv: Sequence[str], pack: Path = PACK_ROOT) -> int:
    if len(argv) != 1:
        sys.stderr.write(f"{USAGE}\n")
        return 1
    part = argv[0]
    files = list(remaining(pack, part_files(pack, part), os.environ))
    if not files:
        return 0
    text = render(pack, files)
    if len(text) > CONTEXT_CAP:
        message = (
            f"claude-rules pack: rules part {part} is {len(text)} characters, over the "
            f"{CONTEXT_CAP}-character context cap, so none of it was loaded."
        )
        emit_warning(message, "SessionStart")
        return 0
    output = {
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": text,
        }
    }
    sys.stdout.write(json.dumps(output) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
