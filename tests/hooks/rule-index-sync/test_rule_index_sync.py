from __future__ import annotations

import importlib.util
import io
import json
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest
from faker import Faker

HOOK = "rule-index-sync"
HOOK_PATH = Path(__file__).resolve().parents[3] / "hooks" / f"{HOOK}.py"
INDEX = "rules/index.yml"


def standard(name: str, description: str) -> str:
    return (
        f"---\nid: STD-0001\nname: {name}\ndescription: {description}\nkind: domain\n"
        "tags: [testing]\ncore: null\ntriggers: [alpha]\nenforced-by: []\n"
        "version: 1.0.0\n---\n\n# Alpha\n"
    )


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    ).stdout


def write(repo: Path, relative: str, text: str) -> None:
    path = repo / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture()
def repo(tmp_path: Path, faker: Faker) -> Path:
    root = tmp_path / "rules-repo"
    root.mkdir()
    git(root, "init", "-q")
    git(root, "config", "user.email", faker.email())
    git(root, "config", "user.name", faker.first_name())
    git(root, "config", "commit.gpgsign", "false")
    write(root, "hooks/_lib/standards_index.py", "")
    write(root, "rules/tags.yml", "tags:\n  testing: Tests\n")
    write(root, "standards/alpha.md", standard("alpha", "Old"))
    write(root, "docs/notes.md", "notes\n")
    write(root, INDEX, "stale\n")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "chore: baseline")
    return root


def bash(repo: Path, command: str) -> dict[str, object]:
    return {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(repo)}


def staged(repo: Path) -> list[str]:
    return git(repo, "diff", "--cached", "--name-only").split()


def index_text(repo: Path) -> str:
    return (repo / INDEX).read_text(encoding="utf-8")


def test_add_of_a_standard_regenerates_and_stages_the_index(repo, run_hook):
    # Arrange
    write(repo, "standards/alpha.md", standard("alpha", "New"))

    # Act
    result = run_hook(HOOK, bash(repo, "git add standards/alpha.md"))

    # Assert
    assert result.code == 0
    assert "description: New" in index_text(repo)
    assert INDEX in staged(repo)
    context = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
    assert "regenerated" in context


@pytest.mark.parametrize("command", ["git add -A", "git add -u", "git add ."])
def test_whole_tree_add_with_a_changed_standard_regenerates(repo, run_hook, command):
    # Arrange
    write(repo, "standards/alpha.md", standard("alpha", "New"))

    # Act
    result = run_hook(HOOK, bash(repo, command))

    # Assert
    assert result.code == 0
    assert "description: New" in index_text(repo)


def test_whole_tree_add_without_a_source_change_leaves_the_index(repo, run_hook):
    # Arrange
    write(repo, "docs/notes.md", "changed\n")

    # Act
    result = run_hook(HOOK, bash(repo, "git add -u"))

    # Assert
    assert result.code == 0
    assert index_text(repo) == "stale\n"


def test_add_of_an_unrelated_path_leaves_the_index(repo, run_hook):
    # Arrange
    write(repo, "docs/notes.md", "changed\n")

    # Act
    result = run_hook(HOOK, bash(repo, "git add docs/notes.md"))

    # Assert
    assert result.code == 0
    assert index_text(repo) == "stale\n"
    assert result.stdout == ""


def test_commit_with_a_staged_standard_regenerates_and_stages(repo, run_hook):
    # Arrange
    write(repo, "standards/alpha.md", standard("alpha", "New"))
    git(repo, "add", "standards/alpha.md")

    # Act
    result = run_hook(HOOK, bash(repo, "git commit -m 'docs: change'"))

    # Assert
    assert result.code == 0
    assert INDEX in staged(repo)


def test_commit_all_sees_an_unstaged_tracked_standard(repo, run_hook):
    # Arrange
    write(repo, "standards/alpha.md", standard("alpha", "New"))

    # Act
    result = run_hook(HOOK, bash(repo, "git commit -am 'docs: change'"))

    # Assert
    assert result.code == 0
    assert "description: New" in index_text(repo)


def test_commit_without_a_source_change_leaves_the_index(repo, run_hook):
    # Arrange
    write(repo, "docs/notes.md", "changed\n")
    git(repo, "add", "docs/notes.md")

    # Act
    result = run_hook(HOOK, bash(repo, "git commit -m 'docs: notes'"))

    # Assert
    assert result.code == 0
    assert index_text(repo) == "stale\n"


def test_a_current_index_is_staged_without_an_announcement(repo, run_hook):
    # Arrange
    run_hook(HOOK, bash(repo, "git add standards/alpha.md"))

    # Act
    result = run_hook(HOOK, bash(repo, "git add standards/alpha.md"))

    # Assert
    assert result.code == 0
    assert result.stdout == ""
    assert INDEX in staged(repo)


def test_invalid_frontmatter_blocks(repo, run_hook):
    # Arrange
    write(repo, "standards/alpha.md", "# No frontmatter\n")

    # Act
    result = run_hook(HOOK, bash(repo, "git add standards/alpha.md"))

    # Assert
    assert result.code == 2
    assert "standards/alpha.md: missing frontmatter" in result.stderr
    assert "RULE_INDEX_SYNC_DISABLE=1" in result.stderr
    assert index_text(repo) == "stale\n"


def test_the_disable_variable_bypasses(repo, run_hook):
    # Arrange
    write(repo, "standards/alpha.md", "# No frontmatter\n")

    # Act
    result = run_hook(
        HOOK,
        bash(repo, "git add standards/alpha.md"),
        env={"RULE_INDEX_SYNC_DISABLE": "1"},
    )

    # Assert
    assert result.code == 0
    assert index_text(repo) == "stale\n"


def test_another_repository_is_ignored(repo, run_hook):
    # Arrange
    (repo / "hooks/_lib/standards_index.py").unlink()
    write(repo, "standards/alpha.md", "# No frontmatter\n")

    # Act
    result = run_hook(HOOK, bash(repo, "git add standards/alpha.md"))

    # Assert
    assert result.code == 0


@pytest.mark.parametrize(
    "payload",
    [
        {"tool_name": "Write", "tool_input": {"file_path": "x"}},
        {"tool_name": "Bash", "tool_input": {"command": "ls"}},
        {"tool_name": "Bash", "tool_input": {"command": "git add --help"}},
    ],
)
def test_irrelevant_calls_pass(repo, run_hook, payload):
    # Arrange
    payload = {**payload, "cwd": str(repo)}

    # Act
    result = run_hook(HOOK, payload)

    # Assert
    assert result.code == 0
    assert index_text(repo) == "stale\n"


def test_outside_a_git_repository_passes(tmp_path, run_hook):
    # Arrange
    payload = bash(tmp_path, "git add standards/alpha.md")

    # Act
    result = run_hook(HOOK, payload)

    # Assert
    assert result.code == 0


def test_a_missing_working_directory_passes(tmp_path, run_hook):
    # Arrange
    payload = bash(tmp_path / "gone", "git add standards/alpha.md")

    # Act
    result = run_hook(HOOK, payload)

    # Assert
    assert result.code == 0


@pytest.fixture
def module(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    spec = importlib.util.spec_from_file_location("rule_index_sync", HOOK_PATH)
    assert spec is not None and spec.loader is not None
    loaded = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, loaded)
    spec.loader.exec_module(loaded)
    return loaded


def test_git_failure_to_launch_returns_none(module, monkeypatch, tmp_path):
    # Arrange
    def refuse(*_args: object, **_kwargs: object) -> None:
        raise OSError("no git")

    monkeypatch.setattr(module.subprocess, "run", refuse)

    # Act
    result = module._git(tmp_path, "status")

    # Assert
    assert result is None


def test_a_failed_index_stage_blocks(module, monkeypatch, repo, capsys):
    # Arrange
    write(repo, "standards/alpha.md", standard("alpha", "New"))
    real_git = module._git

    def git_without_add(cwd: Path, *args: str) -> str | None:
        return None if args[:1] == ("add",) else real_git(cwd, *args)

    monkeypatch.setattr(module, "_git", git_without_add)
    monkeypatch.setattr(module, "_skip", lambda: False)
    monkeypatch.setattr(
        sys, "stdin", io.StringIO(json.dumps(bash(repo, "git add standards/alpha.md")))
    )

    # Act
    code = module.main()

    # Assert
    assert code == 2
    assert f"git add {INDEX} failed" in capsys.readouterr().err
