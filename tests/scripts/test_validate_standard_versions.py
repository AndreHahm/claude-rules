from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest
from faker import Faker

from _helpers.cov_env import apply_coverage_env

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / ".github" / "scripts" / "validate-standard-versions.py"


def standard(version: str, body: str = "Body") -> str:
    return (
        f"---\nid: STD-0001\nname: alpha\ndescription: Alpha\nkind: domain\n"
        f"tags: [testing]\ncore: null\ntriggers: [alpha]\nenforced-by: []\n"
        f"version: {version}\n---\n\n# Alpha\n\n{body}\n"
    )


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True, timeout=30
    ).stdout


def write(repo: Path, relative: str, text: str) -> None:
    path = repo / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def module(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    spec = importlib.util.spec_from_file_location("validate_standard_versions", SCRIPT)
    assert spec is not None and spec.loader is not None
    loaded = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, loaded)
    spec.loader.exec_module(loaded)
    return loaded


@pytest.fixture
def repo(tmp_path: Path, faker: Faker) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", faker.email())
    git(root, "config", "user.name", faker.first_name())
    git(root, "config", "commit.gpgsign", "false")
    write(root, "standards/alpha.md", standard("1.0.0"))
    write(root, "standards/legacy.md", "# Legacy\n")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "chore: base")
    git(root, "checkout", "-qb", "feature")
    return root


def test_passes_when_a_changed_standard_raised_its_version(module, repo, capsys):
    # Arrange
    write(repo, "standards/alpha.md", standard("1.1.0", "Changed"))

    # Act
    code = module.run(repo, "main")

    # Assert
    assert code == 0
    assert "PASSED" in capsys.readouterr().out


@pytest.mark.parametrize("version", ["1.0.0", "0.9.0"])
def test_fails_when_a_changed_standard_kept_or_lowered_its_version(
    module, repo, capsys, version
):
    # Arrange
    write(repo, "standards/alpha.md", standard(version, "Changed"))

    # Act
    code = module.run(repo, "main")

    # Assert
    out = capsys.readouterr().out
    assert code == 1
    assert (
        f"standards/alpha.md: changed, but version {version} is not above 1.0.0" in out
    )


def checklist(version: str, body: str = "Body") -> str:
    return (
        "---\nid: CHK-0001\nname: checklist-alpha\ndescription: Alpha\n"
        "categories: [1]\nscopes: [tests]\nalways-load: false\ntriggers: [alpha]\n"
        f"tags: [testing]\nenforced-by: []\nversion: {version}\n---\n\n# Alpha\n\n{body}\n"
    )


@pytest.mark.parametrize(("version", "code"), [("1.0.0", 1), ("1.1.0", 0)])
def test_a_changed_checklist_must_raise_its_version(
    module, repo, capsys, version, code
):
    # Arrange
    write(repo, "checklists/checklist-alpha.md", checklist("1.0.0"))
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "chore: add checklist")
    write(repo, "checklists/checklist-alpha.md", checklist(version, "Changed"))

    # Act
    result = module.run(repo, "HEAD")

    # Assert
    out = capsys.readouterr().out
    assert result == code
    assert (
        "checklists/checklist-alpha.md: changed, but version 1.0.0 is not above 1.0.0"
        in out
    ) == (code == 1)


def test_ignores_new_and_unmigrated_standards(module, repo):
    # Arrange
    write(repo, "standards/beta.md", standard("1.0.0").replace("alpha", "beta"))
    write(repo, "standards/legacy.md", standard("1.0.0").replace("alpha", "legacy"))
    git(repo, "add", "standards/beta.md")

    # Act
    code = module.run(repo, "main")

    # Assert
    assert code == 0


def test_falls_back_to_a_default_base(module, repo):
    # Arrange
    write(repo, "standards/alpha.md", standard("1.0.0", "Changed"))

    # Act
    code = module.run(repo, "0" * 40)

    # Assert
    assert code == 1


def test_fails_closed_without_a_base(module, tmp_path, capsys):
    # Arrange
    root = tmp_path / "plain"
    root.mkdir()

    # Act
    code = module.run(root, None)

    # Assert
    assert code == 1
    assert "could not run: no base to compare against" in capsys.readouterr().out


def test_fails_closed_on_a_malformed_version(module, repo, capsys):
    # Arrange
    write(repo, "standards/alpha.md", standard("one", "Changed"))

    # Act
    code = module.run(repo, "main")

    # Assert
    assert code == 1
    assert "version must be semver" in capsys.readouterr().out


def test_git_that_cannot_launch_is_an_error(module, monkeypatch, tmp_path):
    # Arrange
    def refuse(*_args: object, **_kwargs: object) -> None:
        raise OSError("no git")

    monkeypatch.setattr(module.subprocess, "run", refuse)

    # Act
    with pytest.raises(module.GitError) as caught:
        module.git(tmp_path, "status")

    # Assert
    assert "could not run" in str(caught.value)


def test_main_reads_the_base_from_the_environment(module, repo, monkeypatch):
    # Arrange
    monkeypatch.setattr(module, "REPO_ROOT", repo)
    monkeypatch.setenv("STANDARDS_BASE_REF", "main")

    # Act
    code = module.main([])

    # Assert
    assert code == 0


def test_the_script_runs_as_a_command() -> None:
    # Arrange
    env = apply_coverage_env(dict(os.environ))

    # Act
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--help"],
        capture_output=True,
        text=True,
        env=env,
        timeout=60,
        check=False,
    )

    # Assert
    assert proc.returncode == 0
    assert "--base" in proc.stdout
