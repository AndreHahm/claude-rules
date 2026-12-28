#!/usr/bin/env python3
from __future__ import annotations

import shutil
import statistics
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "hooks"))

from _lib.bench_hooks import PAYLOADS, _cli, run_one  # noqa: E402

DEFAULT_THRESHOLD_MS = "500"
MISSING_THRESHOLD = "--threshold needs a value in milliseconds"
LAUNCHER = ROOT / "hooks" / "_lib" / "pack_launch.py"
LAUNCHED_HOOK = "as-any-blocker.py"
LAUNCH_EVENT = ("PreToolUse", "Write|Edit")
LAUNCHER_BUDGET_MS = 25.0
LAUNCHER_ITERATIONS = 5


def threshold_from(argv: list[str]) -> str | None:
    if argv[:1] != ["--threshold"]:
        return DEFAULT_THRESHOLD_MS
    return argv[1] if len(argv) > 1 else None


def bench_argv(threshold_ms: str) -> list[str]:
    return [
        "--hooks-dir",
        str(ROOT / "hooks"),
        "--settings",
        str(ROOT / "settings.json"),
        "--iterations",
        "3",
        "--threshold-ms",
        threshold_ms,
    ]


def _median_ms(command: list[str] | None, config: Path, iterations: int) -> float:
    hook = str(ROOT / "hooks" / LAUNCHED_HOOK)
    env = {"CLAUDE_CONFIG_DIR": str(config)}
    return statistics.median(
        run_one(hook, PAYLOADS["write"], env=env, command=command)[0]
        for _ in range(iterations)
    )


def launcher_overhead_ms(iterations: int = LAUNCHER_ITERATIONS) -> float:
    config = Path(tempfile.mkdtemp(prefix="pack-launch-bench-"))
    try:
        shutil.copyfile(ROOT / "settings.json", config / "settings.json")
        (config / "hooks").mkdir()
        (config / "hooks" / LAUNCHED_HOOK).write_text("stub\n", encoding="utf-8")
        launched = [sys.executable, str(LAUNCHER), *LAUNCH_EVENT, LAUNCHED_HOOK]
        direct = _median_ms(None, config, iterations)
        through = _median_ms(launched, config, iterations)
    finally:
        shutil.rmtree(config)
    return through - direct


def launcher_gate(overhead_ms: float, budget_ms: float = LAUNCHER_BUDGET_MS) -> int:
    print(f"pack launcher overhead: {overhead_ms:.1f} ms, budget {budget_ms:.0f} ms")
    if overhead_ms <= budget_ms:
        return 0
    print(f"FAIL pack launcher overhead over {budget_ms:.0f} ms", file=sys.stderr)
    return 1


def main(argv: list[str]) -> int:
    threshold = threshold_from(argv)
    if threshold is None:
        print(MISSING_THRESHOLD, file=sys.stderr)
        return 2
    hooks_code = _cli(bench_argv(threshold))
    return max(hooks_code, launcher_gate(launcher_overhead_ms()))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
