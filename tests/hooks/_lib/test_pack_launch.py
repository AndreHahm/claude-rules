from __future__ import annotations

import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "hooks"))
sys.path.insert(0, str(REPO_ROOT / "tests"))

from _helpers.cov_env import apply_coverage_env  # noqa: E402
from _lib import audit_log, pack_launch  # noqa: E402

LAUNCHER = REPO_ROOT / "hooks" / "_lib" / "pack_launch.py"
PROBE = (
    "import sys\n"
    "from pathlib import Path\n"
    "if __name__ == '__main__':\n"
    "    Path(sys.argv[0]).with_suffix('.ran').write_text(\n"
    "        ' '.join(sys.argv[1:]) + '|' + sys.stdin.read(), encoding='utf-8'\n"
    "    )\n"
)


def _pack(tmp_path: Path, body: str = PROBE, name: str = "probe.py") -> Path:
    pack = tmp_path / "pack"
    (pack / "hooks").mkdir(parents=True)
    (pack / "hooks" / name).write_text(body, encoding="utf-8")
    return pack


def _setup(
    config: Path,
    event: str,
    matcher: object,
    command: str,
    script: tuple[str, str] | None = None,
) -> None:
    config.mkdir(parents=True, exist_ok=True)
    group: dict[str, object] = {"hooks": [{"type": "command", "command": command}]}
    if matcher is not None:
        group["matcher"] = matcher
    (config / "settings.json").write_text(
        json.dumps({"hooks": {event: [group]}}), encoding="utf-8"
    )
    if script:
        (config / "hooks").mkdir(exist_ok=True)
        (config / "hooks" / script[0]).write_text(script[1], encoding="utf-8")


@pytest.fixture()
def config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    target = tmp_path / "config"
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(target))
    monkeypatch.setattr(sys, "argv", list(sys.argv))
    monkeypatch.setattr(sys, "stdin", io.StringIO("payload"))
    return target


def test_runs_the_hook_main_block_with_its_arguments_and_stdin(
    tmp_path: Path, config: Path
) -> None:
    # Arrange
    pack = _pack(tmp_path)

    # Act
    code = pack_launch.main(["PostToolUse", "Bash", "probe.py", "post"], pack)

    # Assert
    assert code == 0
    assert (pack / "hooks" / "probe.ran").read_text(encoding="utf-8") == "post|payload"


def test_passes_the_hook_exit_code_through(tmp_path: Path, config: Path) -> None:
    # Arrange
    pack = _pack(tmp_path, "import sys\nif __name__ == '__main__':\n    sys.exit(2)\n")

    # Act
    with pytest.raises(SystemExit) as raised:
        pack_launch.main(["PreToolUse", "Bash", "probe.py"], pack)

    # Assert
    assert raised.value.code == 2


@pytest.mark.parametrize(
    "argv",
    [
        ["PreToolUse", "Bash"],
        ["PreToolUse", "Bash", "../probe.py"],
        ["PreToolUse", "Bash", "probe.sh"],
        ["PreToolUse", "Bash", ""],
    ],
)
def test_rejects_a_malformed_call(
    argv: list[str], tmp_path: Path, config: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    pack = _pack(tmp_path)

    # Act
    code = pack_launch.main(argv, pack)

    # Assert
    assert (code, capsys.readouterr().err) == (1, pack_launch.USAGE + "\n")


def test_reports_a_missing_pack_hook(
    tmp_path: Path, config: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    pack = _pack(tmp_path)

    # Act
    code = pack_launch.main(["PreToolUse", "Bash", "gone.py"], pack)

    # Assert
    assert code == 1
    assert capsys.readouterr().err.startswith("pack hook not found: ")


def test_yields_and_logs_when_setup_runs_the_identical_script(
    tmp_path: Path, config: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Arrange
    pack = _pack(tmp_path)
    _setup(
        config,
        "PostToolUse",
        "Bash",
        f"python3 {config}/hooks/probe.py post",
        ("probe.py", PROBE),
    )
    log = tmp_path / "logs" / "hooks.log"
    monkeypatch.delenv("CLAUDE_HOOK_AUDIT_DISABLE", raising=False)
    monkeypatch.setattr(audit_log, "LOG_DIR", str(log.parent))
    monkeypatch.setattr(audit_log, "LOG_PATH", str(log))

    # Act
    code = pack_launch.main(["PostToolUse", "Bash", "probe.py", "post"], pack)

    # Assert
    entry = json.loads(log.read_text(encoding="utf-8").splitlines()[-1])
    assert code == 0
    assert not (pack / "hooks" / "probe.ran").exists()
    assert (entry["hook"], entry["decision"]) == ("pack-launch", "defer")
    assert "identical probe.py" in entry["reason"]


def test_yields_for_a_group_without_matcher_through_the_home_config(
    tmp_path: Path, config: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Arrange
    pack = _pack(tmp_path)
    home = tmp_path / "home"
    monkeypatch.delenv("CLAUDE_CONFIG_DIR")
    monkeypatch.setenv("HOME", str(home))
    _setup(
        home / ".claude",
        "PreCompact",
        None,
        "python3 ~/.claude/hooks/probe.py",
        ("probe.py", PROBE),
    )

    # Act
    code = pack_launch.main(["PreCompact", "", "probe.py"], pack)

    # Assert
    assert code == 0
    assert not (pack / "hooks" / "probe.ran").exists()


@pytest.mark.parametrize(
    ("event", "matcher", "command", "script"),
    [
        (
            "PostToolUse",
            "Bash",
            "python3 {c}/hooks/probe.py post",
            ("probe.py", "stub\n"),
        ),
        ("PostToolUse", "Bash", "python3 {c}/hooks/probe.py post", None),
        ("PreToolUse", "Bash", "python3 {c}/hooks/probe.py post", ("probe.py", PROBE)),
        ("PostToolUse", "Edit", "python3 {c}/hooks/probe.py post", ("probe.py", PROBE)),
        ("PostToolUse", "Bash", "python3 {c}/hooks/probe.py pre", ("probe.py", PROBE)),
        ("PostToolUse", "Bash", "python3 {c}/hooks/other.py post", ("other.py", PROBE)),
        (
            "PostToolUse",
            "Bash",
            "python3 '{c}/hooks/probe.py post",
            ("probe.py", PROBE),
        ),
        ("PostToolUse", "Bash", "echo done", None),
    ],
    ids=[
        "stub-with-same-name",
        "setup-file-absent",
        "other-event",
        "other-matcher",
        "other-arguments",
        "other-script",
        "unparsable-command",
        "no-python-script",
    ],
)
def test_runs_the_pack_hook_when_the_setup_differs(
    event: str,
    matcher: str,
    command: str,
    script: tuple[str, str] | None,
    tmp_path: Path,
    config: Path,
) -> None:
    # Arrange
    pack = _pack(tmp_path)
    _setup(config, event, matcher, command.format(c=config), script)

    # Act
    code = pack_launch.main(["PostToolUse", "Bash", "probe.py", "post"], pack)

    # Assert
    assert code == 0
    assert (pack / "hooks" / "probe.ran").exists()


@pytest.mark.parametrize(
    "settings",
    [
        "{not json",
        "[]",
        '{"hooks": []}',
        '{"hooks": {"PostToolUse": {}}}',
        '{"hooks": {"PostToolUse": ["x"]}}',
        '{"hooks": {"PostToolUse": [{"matcher": "Bash", "hooks": {}}]}}',
        '{"hooks": {"PostToolUse": [{"matcher": "Bash", "hooks": ["x", {"command": 1}]}]}}',
    ],
)
def test_treats_malformed_settings_as_no_setup(
    settings: str, tmp_path: Path, config: Path
) -> None:
    # Arrange
    pack = _pack(tmp_path)
    config.mkdir()
    (config / "settings.json").write_text(settings, encoding="utf-8")

    # Act
    code = pack_launch.main(["PostToolUse", "Bash", "probe.py", "post"], pack)

    # Assert
    assert code == 0
    assert (pack / "hooks" / "probe.ran").exists()


def test_an_unreadable_pack_hook_never_yields(tmp_path: Path, config: Path) -> None:
    # Arrange
    pack = tmp_path / "empty"
    launch = pack_launch.Launch("PostToolUse", "Bash", "probe.py", ())

    # Act
    yields = pack_launch.setup_runs_it(launch, pack, {"CLAUDE_CONFIG_DIR": str(config)})

    # Assert
    assert yields is False


def test_a_real_blocker_blocks_through_the_launcher(tmp_path: Path) -> None:
    # Arrange
    payload = {
        "tool_name": "Write",
        "tool_input": {
            "file_path": str(tmp_path / "a.ts"),
            "content": "const a = b as any;\n",
        },
        "hook_event_name": "PreToolUse",
    }
    env = apply_coverage_env(
        {
            "PATH": "/usr/bin:/bin",
            "HOME": str(tmp_path),
            "CLAUDE_CONFIG_DIR": str(tmp_path),
        }
    )

    # Act
    proc = subprocess.run(
        [
            sys.executable,
            str(LAUNCHER),
            "PreToolUse",
            "Write|Edit",
            "as-any-blocker.py",
        ],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env=env,
        cwd=tmp_path,
        timeout=60,
        check=False,
    )

    # Assert
    assert proc.returncode == 2, proc.stderr
    assert "Blocked: `any` type detected." in proc.stderr
