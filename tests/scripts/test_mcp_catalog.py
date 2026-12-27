from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

from _helpers.cov_env import apply_coverage_env

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "setup" / "mcp-catalog.py"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("mcp_catalog", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mcp_catalog = _load()


def _write(path: Path, data: object) -> Path:
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_prints_each_catalog_server_missing_from_the_user_scope(tmp_path, capsys):
    # Arrange
    settings = _write(
        tmp_path / "settings.json",
        {
            "mcpServers": {
                "github": {"command": "pnpm", "env": {"TOKEN": "${GITHUB_TOKEN}"}},
                "linear": {"type": "http", "url": "https://mcp.linear.app/mcp"},
            }
        },
    )
    claude_json = _write(
        tmp_path / ".claude.json", {"mcpServers": {"linear": {"type": "http"}}}
    )

    # Act
    code = mcp_catalog.main([str(settings), str(claude_json)])

    # Assert
    assert code == 0
    assert capsys.readouterr().out == (
        'github\t{"command":"pnpm","env":{"TOKEN":"${GITHUB_TOKEN}"}}\n'
    )


def test_a_missing_user_config_means_every_server_is_missing(tmp_path, capsys):
    # Arrange
    settings = _write(
        tmp_path / "settings.json",
        {"mcpServers": {"a": {"command": "x"}, "b": {"command": "y"}}},
    )

    # Act
    code = mcp_catalog.main([str(settings), str(tmp_path / "absent.json")])

    # Assert
    assert code == 0
    assert capsys.readouterr().out == 'a\t{"command":"x"}\nb\t{"command":"y"}\n'


def test_a_catalog_without_servers_prints_nothing(tmp_path, capsys):
    # Arrange
    settings = _write(tmp_path / "settings.json", {})
    claude_json = _write(tmp_path / ".claude.json", {})

    # Act
    code = mcp_catalog.main([str(settings), str(claude_json)])

    # Assert
    assert (code, capsys.readouterr().out) == (0, "")


def test_a_missing_catalog_stops_with_an_error(tmp_path, capsys):
    # Arrange
    absent = tmp_path / "settings.json"

    # Act
    code = mcp_catalog.main([str(absent), str(tmp_path / ".claude.json")])

    # Assert
    assert code == 1
    assert f"ERROR: {absent} does not exist" in capsys.readouterr().err


@pytest.mark.parametrize("which", ["settings.json", ".claude.json"])
def test_a_file_that_is_not_json_stops_with_an_error(tmp_path, capsys, which):
    # Arrange
    _write(tmp_path / "settings.json", {"mcpServers": {}})
    _write(tmp_path / ".claude.json", {})
    (tmp_path / which).write_text("{broken", encoding="utf-8")

    # Act
    code = mcp_catalog.main(
        [str(tmp_path / "settings.json"), str(tmp_path / ".claude.json")]
    )

    # Assert
    assert code == 1
    assert f"ERROR: {tmp_path / which} is not valid JSON" in capsys.readouterr().err


@pytest.mark.parametrize(
    "content",
    [[], {"mcpServers": []}, {"mcpServers": {"a": "not an object"}}],
)
def test_a_wrong_shape_stops_with_an_error(tmp_path, capsys, content):
    # Arrange
    settings = _write(tmp_path / "settings.json", content)

    # Act
    code = mcp_catalog.main([str(settings), str(tmp_path / ".claude.json")])

    # Assert
    assert code == 1
    assert "ERROR:" in capsys.readouterr().err


@pytest.mark.parametrize("name", ["has space", "tab\there", "new\nline", ""])
def test_a_server_name_that_cannot_pass_through_the_shell_stops(tmp_path, capsys, name):
    # Arrange
    settings = _write(tmp_path / "settings.json", {"mcpServers": {name: {}}})

    # Act
    code = mcp_catalog.main([str(settings), str(tmp_path / ".claude.json")])

    # Assert
    assert code == 1
    assert "is not a valid MCP server name" in capsys.readouterr().err


@pytest.mark.parametrize("argv", [[], ["one"], ["one", "two", "three", "four"]])
def test_the_wrong_number_of_arguments_prints_usage(capsys, argv):
    # Arrange
    expected = "Usage: mcp-catalog.py SETTINGS_JSON CLAUDE_JSON [NAMES]"

    # Act
    code = mcp_catalog.main(argv)

    # Assert
    assert (code, expected in capsys.readouterr().err) == (2, True)


def test_the_script_runs_as_a_program(tmp_path):
    # Arrange
    settings = _write(
        tmp_path / "settings.json", {"mcpServers": {"a": {"command": "x"}}}
    )
    env = apply_coverage_env(dict(os.environ))

    # Act
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(settings), str(tmp_path / ".claude.json")],
        capture_output=True,
        text=True,
        env=env,
        timeout=60,
        check=False,
    )

    # Assert
    assert (proc.returncode, proc.stdout) == (0, 'a\t{"command":"x"}\n')


def test_names_limit_the_output_to_those_servers_in_catalog_order(tmp_path, capsys):
    # Arrange
    settings = _write(
        tmp_path / "settings.json",
        {"mcpServers": {"a": {"command": "x"}, "b": {"command": "y"}, "c": {}}},
    )

    # Act
    code = mcp_catalog.main([str(settings), str(tmp_path / ".claude.json"), "c,a"])

    # Assert
    assert code == 0
    assert capsys.readouterr().out == 'a\t{"command":"x"}\nc\t{}\n'


def test_a_named_server_already_registered_is_not_printed(tmp_path, capsys):
    # Arrange
    settings = _write(
        tmp_path / "settings.json",
        {"mcpServers": {"a": {"command": "x"}, "b": {"command": "y"}}},
    )
    claude_json = _write(tmp_path / ".claude.json", {"mcpServers": {"a": {}}})

    # Act
    code = mcp_catalog.main([str(settings), str(claude_json), "a,b"])

    # Assert
    assert (code, capsys.readouterr().out) == (0, 'b\t{"command":"y"}\n')


@pytest.mark.parametrize(
    ("names", "message"),
    [
        ("a,nope", "unknown MCP server 'nope'; the catalog in"),
        ("a,,b", "--mcp takes a comma-separated list of names"),
        ("", "--mcp takes a comma-separated list of names"),
    ],
)
def test_a_name_outside_the_catalog_stops_with_an_error(
    tmp_path, capsys, names, message
):
    # Arrange
    settings = _write(
        tmp_path / "settings.json",
        {"mcpServers": {"a": {"command": "x"}, "b": {"command": "y"}}},
    )

    # Act
    code = mcp_catalog.main([str(settings), str(tmp_path / ".claude.json"), names])

    # Assert
    assert code == 1
    assert message in capsys.readouterr().err
