from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "hooks"))
sys.path.insert(0, str(REPO_ROOT / "tests"))

from _helpers.cov_env import apply_coverage_env  # noqa: E402
from _lib import pack_rules  # noqa: E402

INJECTOR = REPO_ROOT / "hooks" / "_lib" / "pack_rules.py"


def _pack(tmp_path: Path, files: dict[str, str], parts: dict[str, list[str]]) -> Path:
    pack = tmp_path / "pack"
    for relative, text in files.items():
        target = pack / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    (pack / "rules").mkdir(parents=True, exist_ok=True)
    (pack / "rules" / "parts.json").write_text(
        json.dumps({"parts": parts}), encoding="utf-8"
    )
    return pack


@pytest.fixture()
def config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    target = tmp_path / "config"
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(target))
    return target


def test_injects_each_folder_group_under_its_link_base(
    tmp_path: Path, config: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    pack = _pack(
        tmp_path,
        {"rules/a.md": "# A\n", "rules/lang/python.md": "# Py\n"},
        {"1": ["rules/a.md", "rules/lang/python.md"]},
    )

    # Act
    code = pack_rules.main(["1"], pack)

    # Assert
    output = json.loads(capsys.readouterr().out)
    assert code == 0
    assert output["hookSpecificOutput"]["hookEventName"] == "SessionStart"
    assert output["hookSpecificOutput"]["additionalContext"] == (
        f"{pack_rules.folder_line(pack, 'rules')}\n\n# A\n\n"
        f"{pack_rules.folder_line(pack, 'rules/lang')}\n\n# Py"
    )


def test_skips_a_rule_the_setup_already_loads_identically(
    tmp_path: Path, config: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    pack = _pack(
        tmp_path,
        {"rules/a.md": "# A\n", "rules/b.md": "# B\n"},
        {"1": ["rules/a.md", "rules/b.md"]},
    )
    (config / "rules").mkdir(parents=True)
    (config / "rules" / "a.md").write_text("# A\n", encoding="utf-8")
    (config / "rules" / "b.md").write_text("# B, older\n", encoding="utf-8")

    # Act
    pack_rules.main(["1"], pack)

    # Assert
    context = json.loads(capsys.readouterr().out)["hookSpecificOutput"][
        "additionalContext"
    ]
    assert "# A" not in context
    assert "# B" in context


def test_prints_nothing_when_the_setup_covers_the_whole_part(
    tmp_path: Path, config: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    pack = _pack(tmp_path, {"rules/a.md": "# A\n"}, {"1": ["rules/a.md"]})
    (config / "rules").mkdir(parents=True)
    (config / "rules" / "a.md").write_text("# A\n", encoding="utf-8")

    # Act
    code = pack_rules.main(["1"], pack)

    # Assert
    assert (code, capsys.readouterr().out) == (0, "")


def test_reports_instead_of_injecting_a_part_over_the_cap(
    tmp_path: Path, config: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    pack = _pack(
        tmp_path,
        {"rules/big.md": "x" * pack_rules.CONTEXT_CAP},
        {"2": ["rules/big.md"]},
    )

    # Act
    code = pack_rules.main(["2"], pack)

    # Assert
    output = json.loads(capsys.readouterr().out)
    assert code == 0
    assert "rules part 2 is" in output["systemMessage"]
    assert output["hookSpecificOutput"]["additionalContext"].startswith(
        output["systemMessage"]
    )


def test_rejects_a_call_without_exactly_one_part(
    tmp_path: Path, config: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    pack = _pack(tmp_path, {}, {})

    # Act
    code = pack_rules.main([], pack)

    # Assert
    assert (code, capsys.readouterr().err) == (1, pack_rules.USAGE + "\n")


def test_fails_loudly_on_a_malformed_part(tmp_path: Path, config: Path) -> None:
    # Arrange
    pack = _pack(tmp_path, {}, {"1": "rules/a.md"})  # type: ignore[dict-item]

    # Act
    with pytest.raises(ValueError, match="not a list of paths"):
        pack_rules.main(["1"], pack)

    # Assert
    assert (pack / "rules" / "parts.json").is_file()


def test_runs_as_a_session_start_command(tmp_path: Path) -> None:
    # Arrange
    env = apply_coverage_env(
        {"PATH": "/usr/bin:/bin", "CLAUDE_CONFIG_DIR": str(tmp_path)}
    )

    # Act
    proc = subprocess.run(
        [sys.executable, str(INJECTOR)],
        capture_output=True,
        text=True,
        env=env,
        cwd=tmp_path,
        timeout=60,
        check=False,
    )

    # Assert
    assert (proc.returncode, proc.stderr) == (1, pack_rules.USAGE + "\n")
