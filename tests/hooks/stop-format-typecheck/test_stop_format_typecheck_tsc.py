from __future__ import annotations
import json
import sys
from pathlib import Path
from _stop_format_typecheck_helpers import TSC_ARGS, _load, _make_recording_stub, _run


def _ts_workspace(tmp_path: Path) -> tuple[Path, Path, Path]:
    ws = tmp_path / "ws"
    ws.mkdir()
    (ws / "package.json").write_text("{}", encoding="utf-8")
    (ws / "tsconfig.json").write_text("{}", encoding="utf-8")
    target = ws / "main.ts"
    target.write_text("x\n", encoding="utf-8")
    batch = tmp_path / "batch.txt"
    batch.write_text(f"{target}\n", encoding="utf-8")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    return ws, batch, bin_dir


def _local_bin(ws: Path) -> Path:
    local_bin = ws / "node_modules" / ".bin"
    local_bin.mkdir(parents=True)
    return local_bin


def _write_script(path: Path, body: str, mode: int = 0o755) -> None:
    path.write_text(body, encoding="utf-8")
    path.chmod(mode)


def _isolated_path(bin_dir: Path) -> dict[str, str]:
    return {"PATH": f"{bin_dir}:{Path(sys.executable).parent}"}


def _context(stdout: str) -> str:
    return json.loads(stdout)["hookSpecificOutput"]["additionalContext"]


def test_workspace_tsc_binary_runs_instead_of_npx(tmp_path: Path) -> None:
    # Arrange
    ws, batch, bin_dir = _ts_workspace(tmp_path)
    log = tmp_path / "calls.json"
    _make_recording_stub(_local_bin(ws), "tsc", log)
    _make_recording_stub(bin_dir, "npx", log)
    _make_recording_stub(bin_dir, "prettier", log)

    # Act
    result = _run(batch, bin_dir=bin_dir, env=_isolated_path(bin_dir))

    # Assert
    calls = json.loads(log.read_text())
    assert (result.returncode, [c for c in calls if c["tool"] != "prettier"]) == (
        0,
        [{"tool": "tsc", "args": TSC_ARGS}],
    )


def test_typescript_file_outside_a_workspace_skips_tsc(
    tmp_path: Path,
) -> None:
    # Arrange
    target = tmp_path / "main.ts"
    target.write_text("x\n", encoding="utf-8")
    batch = tmp_path / "batch.txt"
    batch.write_text(f"{target}\n", encoding="utf-8")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log = tmp_path / "calls.json"
    _make_recording_stub(bin_dir, "prettier", log)
    _make_recording_stub(bin_dir, "npx", log)
    _make_recording_stub(bin_dir, "tsc", log)

    # Act
    result = _run(batch, bin_dir=bin_dir, env=_isolated_path(bin_dir))

    # Assert
    calls = json.loads(log.read_text()) if log.exists() else []
    assert (result.returncode, [c for c in calls if c["tool"] != "prettier"]) == (
        0,
        [],
    )


def test_find_ts_workspace_returns_none_when_missing(tmp_path: Path) -> None:
    # Arrange
    module = _load("_sft_mod3")

    # Act
    result = module._find_ts_workspace(tmp_path / "x.ts")

    # Assert
    assert result is None


def test_a_silent_tsc_failure_still_names_the_workspace(tmp_path: Path) -> None:
    # Arrange
    ws, batch, bin_dir = _ts_workspace(tmp_path)
    _write_script(_local_bin(ws) / "tsc", "#!/bin/sh\nexit 1\n")
    _make_recording_stub(bin_dir, "prettier", tmp_path / "calls.json")

    # Act
    result = _run(batch, bin_dir=bin_dir, env=_isolated_path(bin_dir))

    # Assert
    assert (result.returncode, f"tsc in {ws} failed:" in _context(result.stdout)) == (
        0,
        True,
    )


def test_a_tsc_failure_is_reported_back(tmp_path: Path) -> None:
    # Arrange
    ws, batch, bin_dir = _ts_workspace(tmp_path)
    _write_script(
        _local_bin(ws) / "tsc",
        "#!/bin/sh\necho 'main.ts(1,1): error TS2304'\nexit 2\n",
    )

    # Act
    result = _run(batch, bin_dir=bin_dir)

    # Assert
    assert "error TS2304" in _context(result.stdout)


def test_a_missing_workspace_tsc_is_reported_with_the_fix(tmp_path: Path) -> None:
    # Arrange
    ws, batch, bin_dir = _ts_workspace(tmp_path)
    log = tmp_path / "calls.json"
    _make_recording_stub(bin_dir, "npx", log)
    _make_recording_stub(bin_dir, "tsc", log)

    # Act
    result = _run(batch, bin_dir=bin_dir, env=_isolated_path(bin_dir))

    # Assert
    expected = (
        f"tsc in {ws} did not run: node_modules/.bin/tsc is missing; "
        "install the project's dependencies\n"
    )
    assert (
        result.returncode,
        _context(result.stdout).startswith(expected),
        log.exists(),
    ) == (0, True, False)


def test_a_workspace_tsc_that_cannot_start_is_reported(tmp_path: Path) -> None:
    # Arrange
    ws, batch, bin_dir = _ts_workspace(tmp_path)
    _write_script(_local_bin(ws) / "tsc", "#!/bin/sh\nexit 0\n", mode=0o644)

    # Act
    result = _run(batch, bin_dir=bin_dir, env=_isolated_path(bin_dir))

    # Assert
    assert (
        result.returncode,
        _context(result.stdout).startswith(f"tsc in {ws} did not run: [Errno 13]"),
    ) == (0, True)
