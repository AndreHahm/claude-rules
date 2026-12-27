from __future__ import annotations

import importlib.util
import runpy
import sys
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[2] / ".github" / "scripts" / "hook-benchmark.py"
)


@pytest.fixture
def bench() -> ModuleType:
    spec = importlib.util.spec_from_file_location("hook_benchmark_entry", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    ("argv", "expected"),
    [([], "500"), (["--threshold", "250"], "250"), (["--threshold"], None)],
)
def test_threshold_from_reads_the_flag(bench, argv, expected):
    # Arrange
    args = argv

    # Act
    result = bench.threshold_from(args)

    # Assert
    assert result == expected


def test_a_threshold_flag_without_a_value_is_rejected(bench, capsys):
    # Arrange
    argv = ["--threshold"]

    # Act
    code = bench.main(argv)

    # Assert
    assert (code, capsys.readouterr().err) == (
        2,
        "--threshold needs a value in milliseconds\n",
    )


def test_the_script_runs_the_benchmark_at_its_threshold(bench, monkeypatch):
    # Arrange
    calls: list[list[str]] = []

    def fake_cli(argv: list[str]) -> int:
        calls.append(argv)
        return 1

    monkeypatch.setattr(sys.modules[bench._cli.__module__], "_cli", fake_cli)
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--threshold", "0"])

    # Act
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_path(str(SCRIPT), run_name="__main__")

    # Assert
    assert (exit_info.value.code, calls) == (1, [bench.bench_argv("0")])
    assert calls[0][-2:] == ["--threshold-ms", "0"]
