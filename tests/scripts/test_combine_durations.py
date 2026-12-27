from __future__ import annotations

import importlib.util
import json
import runpy
import sys
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[2] / ".github" / "scripts" / "combine-durations.py"
)


@pytest.fixture
def durations() -> ModuleType:
    spec = importlib.util.spec_from_file_location("combine_durations", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _shard(tmp_path: Path, name: str, data: object) -> Path:
    path = tmp_path / name
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_disjoint_shards_merge_into_one_sorted_file(durations, tmp_path, capsys):
    # Arrange
    first = _shard(tmp_path, "shard-1.json", {"tests/b.py::t": 2.5})
    second = _shard(tmp_path, "shard-2.json", {"tests/a.py::t": 1})
    output = tmp_path / ".test_durations"

    # Act
    code = durations.main([str(output), str(first), str(second)])

    # Assert
    assert (code, output.read_text(encoding="utf-8"), capsys.readouterr().out) == (
        0,
        '{\n    "tests/a.py::t": 1.0,\n    "tests/b.py::t": 2.5\n}\n',
        "Combined 2 test durations from 2 shards\n",
    )


def test_a_test_recorded_by_two_shards_fails(durations, tmp_path):
    # Arrange
    first = _shard(tmp_path, "shard-1.json", {"tests/a.py::t": 1.0})
    second = _shard(tmp_path, "shard-2.json", {"tests/a.py::t": 2.0})

    # Act
    with pytest.raises(SystemExit) as exit_info:
        durations.combine([first, second])

    # Assert
    assert (
        str(exit_info.value)
        == f"FAILED: tests/a.py::t ran in both {first} and {second}"
    )


def test_a_missing_shard_file_fails(durations, tmp_path):
    # Arrange
    missing = tmp_path / "shard-9.json"

    # Act
    with pytest.raises(SystemExit) as exit_info:
        durations.read_shard(missing)

    # Assert
    assert str(exit_info.value).startswith(f"FAILED: cannot read {missing}: ")


def test_a_shard_file_that_is_not_json_fails(durations, tmp_path):
    # Arrange
    broken = tmp_path / "shard-1.json"
    broken.write_text("{not json", encoding="utf-8")

    # Act
    with pytest.raises(SystemExit) as exit_info:
        durations.read_shard(broken)

    # Assert
    assert str(exit_info.value).startswith(f"FAILED: cannot read {broken}: ")


@pytest.mark.parametrize(
    "data",
    [["tests/a.py::t", 1.0], {"tests/a.py::t": "1.0"}, {"tests/a.py::t": True}],
    ids=["a-list", "a-string-duration", "a-boolean-duration"],
)
def test_a_shard_file_that_is_not_a_duration_map_fails(durations, tmp_path, data):
    # Arrange
    shard = _shard(tmp_path, "shard-1.json", data)

    # Act
    with pytest.raises(SystemExit) as exit_info:
        durations.read_shard(shard)

    # Assert
    assert str(exit_info.value) == (
        f"FAILED: {shard} is not a map of test ids to seconds"
    )


@pytest.mark.parametrize("argv", [[], ["only-the-output"]], ids=["none", "no-shard"])
def test_too_few_arguments_print_the_usage(durations, argv):
    # Arrange
    args = argv

    # Act
    with pytest.raises(SystemExit) as exit_info:
        durations.main(args)

    # Assert
    assert str(exit_info.value) == durations.USAGE


def test_the_script_runs_as_a_program(tmp_path, monkeypatch, capsys):
    # Arrange
    shard = _shard(tmp_path, "shard-1.json", {"tests/a.py::t": 1.0})
    output = tmp_path / ".test_durations"
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), str(output), str(shard)])

    # Act
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_path(str(SCRIPT), run_name="__main__")

    # Assert
    assert (exit_info.value.code, json.loads(output.read_text(encoding="utf-8"))) == (
        0,
        {"tests/a.py::t": 1.0},
    )
