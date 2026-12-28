from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
HOOKS = REPO_ROOT / "hooks"
TIME_LIMIT_S = 5.0

PATHOLOGICAL = [
    ("frontend-render-gate.py", "GIT_COMMIT_INVOCATION", "'git ' + '--a ' * 40 + 'x'"),
    ("git-author-guard.py", "COMMIT_TRIGGERS", "'git' + ' -c' * 60 + ' x'"),
    ("git-author-guard.py", "PUSH_TRIGGER", "'git' + ' -c' * 60 + ' x'"),
    (
        "_lib/workflow_rules.py",
        "CANCELS",
        "'concurrency:' + ('\\n' + ' ' * 3000) * 4",
    ),
]


def _load(relative: str) -> ModuleType:
    path = HOOKS / relative
    name = f"regex_probe_{path.stem.replace('-', '_')}"
    sys.path.insert(0, str(HOOKS))
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(str(HOOKS))


@pytest.mark.parametrize(
    ("relative", "name", "text"),
    PATHOLOGICAL,
    ids=[f"{r}:{n}" for r, n, _t in PATHOLOGICAL],
)
def test_pattern_rejects_a_pathological_input_in_linear_time(
    relative: str, name: str, text: str
) -> None:
    # Arrange
    code = (
        "import importlib.util, sys\n"
        f"sys.path.insert(0, {str(HOOKS)!r})\n"
        f"spec = importlib.util.spec_from_file_location('probe', {str(HOOKS / relative)!r})\n"
        "module = importlib.util.module_from_spec(spec)\n"
        "sys.modules['probe'] = module\n"
        "spec.loader.exec_module(module)\n"
        f"print(getattr(module, {name!r}).search({text}) is None)\n"
    )

    # Act
    try:
        result = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            timeout=TIME_LIMIT_S,
            check=False,
        )
    except subprocess.TimeoutExpired:
        pytest.fail(f"{name} backtracked past {TIME_LIMIT_S} s")

    # Assert
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "True"


@pytest.mark.parametrize(
    "command",
    [
        "git commit -m x",
        "git -c user.name=a commit",
        "git -C repo -c core.x=1 commit",
        "git -c -c commit",
        "git -p commit",
    ],
)
def test_author_guard_still_sees_the_commit(command: str) -> None:
    # Arrange
    module = _load("git-author-guard.py")

    # Act
    match = module.COMMIT_TRIGGERS.search(command)

    # Assert
    assert match is not None


def test_render_gate_still_sees_a_commit_after_long_options() -> None:
    # Arrange
    module = _load("frontend-render-gate.py")

    # Act
    match = module.GIT_COMMIT_INVOCATION.search("git --git-dir=.git --no-pager commit")

    # Assert
    assert match is not None


def test_cancels_still_finds_cancel_in_progress() -> None:
    # Arrange
    module = _load("_lib/workflow_rules.py")
    text = "concurrency:\n  group: ci\n  cancel-in-progress: true\n"

    # Act
    match = module.CANCELS.search(text)

    # Assert
    assert match is not None


@pytest.mark.parametrize(
    "markup",
    ["<script>a</script >", "<SCRIPT>a</script\tdata-x=1>", "<script>a</script>"],
)
def test_script_body_closes_on_every_end_tag_a_browser_accepts(markup: str) -> None:
    # Arrange
    module = _load("_lib/comment_regions.py")

    # Act
    match = module.SCRIPT_BODY.search(markup)

    # Assert
    assert match is not None
    assert match.group(1) == "a"


def test_emoji_class_covers_the_same_characters() -> None:
    # Arrange
    module = _load("banned-prose-chars.py")
    expected = re.compile(
        "[\U0001f300-\U0001faff\U00002600-\U000027bf\U0001f1e6-\U0001f1ff\ufe0f\u200d]"
    )

    # Act
    mismatches = [
        hex(point)
        for point in range(0x1F000, 0x1FB00)
        if bool(module.EMOJI_RE.match(chr(point))) != bool(expected.match(chr(point)))
    ]

    # Assert
    assert mismatches == []
