from __future__ import annotations

import hashlib
import json
import os
import runpy
import shlex
import sys
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from _lib.audit_log import record  # noqa: E402
from _lib.config_root import user_config_dir  # noqa: E402

PACK_ROOT: Final = Path(__file__).resolve().parents[2]
HOOK_NAME: Final = "pack-launch"
USAGE: Final = "usage: pack_launch.py <event> <matcher> <script> [args...]"


@dataclass(frozen=True, slots=True)
class Launch:
    event: str
    matcher: str
    script: str
    args: tuple[str, ...]


def parse(argv: Sequence[str]) -> Launch | None:
    if len(argv) < 3:
        return None
    event, matcher, script, *args = argv
    if not script or Path(script).name != script or not script.endswith(".py"):
        return None
    return Launch(event, matcher, script, tuple(args))


def _digest(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def _load_hooks(settings: Path) -> Mapping[str, object]:
    try:
        data = json.loads(settings.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    hooks = data.get("hooks") if isinstance(data, dict) else None
    return hooks if isinstance(hooks, dict) else {}


def _commands(hooks: Mapping[str, object], event: str, matcher: str) -> Iterator[str]:
    groups = hooks.get(event)
    for group in groups if isinstance(groups, list) else []:
        if not isinstance(group, dict) or (group.get("matcher") or "") != matcher:
            continue
        entries = group.get("hooks")
        for entry in entries if isinstance(entries, list) else []:
            command = entry.get("command") if isinstance(entry, dict) else None
            if isinstance(command, str):
                yield command


def _runs_identical(command: str, launch: Launch, pack_digest: str) -> bool:
    try:
        words = shlex.split(command)
    except ValueError:
        return False
    for index, word in enumerate(words):
        if not word.endswith(".py"):
            continue
        target = Path(os.path.expanduser(word))
        if target.name != launch.script:
            continue
        same_args = tuple(words[index + 1 :]) == launch.args
        return same_args and _digest(target) == pack_digest
    return False


def setup_runs_it(launch: Launch, pack: Path, env: Mapping[str, str]) -> bool:
    pack_digest = _digest(pack / "hooks" / launch.script)
    if pack_digest is None:
        return False
    hooks = _load_hooks(user_config_dir(env) / "settings.json")
    return any(
        _runs_identical(command, launch, pack_digest)
        for command in _commands(hooks, launch.event, launch.matcher)
    )


def _record_yield(launch: Launch) -> None:
    record(
        hook=HOOK_NAME,
        decision="defer",
        tool=launch.event,
        reason=f"setup runs the identical {launch.script} for {launch.event} {launch.matcher!r}",
    )


def main(argv: Sequence[str], pack: Path = PACK_ROOT) -> int:
    launch = parse(argv)
    if launch is None:
        sys.stderr.write(f"{USAGE}\n")
        return 1
    script = pack / "hooks" / launch.script
    if not script.is_file():
        sys.stderr.write(f"pack hook not found: {script}\n")
        return 1
    if setup_runs_it(launch, pack, os.environ):
        _record_yield(launch)
        return 0
    sys.argv = [str(script), *launch.args]
    runpy.run_path(str(script), run_name="__main__")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
