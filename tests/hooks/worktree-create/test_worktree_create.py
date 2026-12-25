from __future__ import annotations

import json
import sys
import zlib
from pathlib import Path

import pytest
from _helpers.hook_assertions import HookResult
from faker import Faker

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_lib"))

from git_repo_fixture import GitRepo, isolated_git_env, new_git_repo  # noqa: E402

HOOK = "worktree-create"


@pytest.fixture
def fake(request: pytest.FixtureRequest) -> Faker:
    generator = Faker()
    generator.seed_instance(zlib.crc32(request.node.name.encode()))
    return generator


@pytest.fixture
def home(tmp_path: Path) -> Path:
    folder = tmp_path / "home"
    (folder / ".claude").mkdir(parents=True)
    return folder


def _env(home: Path) -> dict[str, str]:
    return {**isolated_git_env(), "HOME": str(home)}


def _settings(home: Path, worktree: dict[str, object]) -> None:
    text = json.dumps({"worktree": worktree})
    (home / ".claude" / "settings.json").write_text(text, encoding="utf-8")


def _committed(parent: Path, fake: Faker) -> GitRepo:
    parent.mkdir(parents=True, exist_ok=True)
    repo = new_git_repo(parent)
    repo.stage("README.md", fake.sentence())
    repo.commit()
    return repo


def _clone(origin: GitRepo, parent: Path) -> GitRepo:
    parent.mkdir(parents=True)
    origin.git("clone", "-q", str(origin.root), str(parent / "shop"))
    return GitRepo(parent / "shop")


def _create(tool_use, run_hook, repo: Path, name: str, home: Path) -> HookResult:
    payload = tool_use("", hook_event_name="WorktreeCreate", cwd=str(repo), name=name)
    return run_hook(HOOK, payload, env=_env(home))


def _head(repo: GitRepo, ref: str = "HEAD") -> str:
    return repo.git("rev-parse", ref).strip()


def test_the_worktree_is_a_sibling_on_a_new_branch_from_the_fetched_default_branch(
    tool_use, run_hook, tmp_path, home, fake
):
    # Arrange
    origin = _committed(tmp_path / "origin", fake)
    clone = _clone(origin, tmp_path / "work")
    clone.stage("local.txt", fake.sentence())
    clone.commit()
    origin.stage("upstream.txt", fake.sentence())
    origin.commit()

    # Act
    result = _create(tool_use, run_hook, clone.root, "bold-oak", home)

    # Assert
    created = Path(result.stdout.strip().splitlines()[-1])
    assert (result.code, created) == (0, clone.root.resolve().parent / "shop-bold-oak")
    worktree = GitRepo(created)
    assert worktree.git("branch", "--show-current").strip() == "worktree-bold-oak"
    assert _head(worktree) == _head(origin)


def test_without_a_remote_the_worktree_starts_from_head(
    tool_use, run_hook, tmp_path, home, fake
):
    # Arrange
    repo = _committed(tmp_path, fake)

    # Act
    result = _create(tool_use, run_hook, repo.root, "calm-elk", home)

    # Assert
    created = Path(result.stdout.strip())
    assert result.code == 0
    assert _head(GitRepo(created)) == _head(repo)


def test_base_ref_head_in_the_user_settings_starts_from_local_head(
    tool_use, run_hook, tmp_path, home, fake
):
    # Arrange
    origin = _committed(tmp_path / "origin", fake)
    clone = _clone(origin, tmp_path / "work")
    clone.stage("local.txt", fake.sentence())
    clone.commit()
    _settings(home, {"baseRef": "head"})

    # Act
    result = _create(tool_use, run_hook, clone.root, "local-only", home)

    # Assert
    assert _head(GitRepo(Path(result.stdout.strip()))) == _head(clone)


def test_symlink_directories_from_the_user_settings_are_linked(
    tool_use, run_hook, tmp_path, home, fake
):
    # Arrange
    repo = _committed(tmp_path, fake)
    (repo.root / "node_modules").mkdir()
    _settings(home, {"symlinkDirectories": ["node_modules", "missing"]})

    # Act
    result = _create(tool_use, run_hook, repo.root, "linked", home)

    # Assert
    created = Path(result.stdout.strip())
    assert (created / "node_modules").resolve() == (
        repo.root / "node_modules"
    ).resolve()
    assert not (created / "missing").exists()


def test_project_settings_override_the_user_settings_and_local_overrides_both(
    tool_use, run_hook, tmp_path, home, fake
):
    # Arrange
    origin = _committed(tmp_path / "origin", fake)
    clone = _clone(origin, tmp_path / "work")
    clone.stage("local.txt", fake.sentence())
    clone.commit()
    (clone.root / "node_modules").mkdir()
    (clone.root / "vendor").mkdir()
    _settings(home, {"symlinkDirectories": ["node_modules"]})
    project = clone.root / ".claude"
    project.mkdir()
    (project / "settings.json").write_text(
        json.dumps({"worktree": {"symlinkDirectories": ["vendor"]}}), encoding="utf-8"
    )
    (project / "settings.local.json").write_text(
        json.dumps({"worktree": {"baseRef": "head"}}), encoding="utf-8"
    )

    # Act
    result = _create(tool_use, run_hook, clone.root, "layered", home)

    # Assert
    created = Path(result.stdout.strip())
    assert (created / "vendor").is_symlink()
    assert not (created / "node_modules").exists()
    assert _head(GitRepo(created)) == _head(clone)


def test_a_second_request_for_the_same_name_returns_the_existing_worktree(
    tool_use, run_hook, tmp_path, home, fake
):
    # Arrange
    repo = _committed(tmp_path, fake)
    first = _create(tool_use, run_hook, repo.root, "again", home)

    # Act
    second = _create(tool_use, run_hook, repo.root, "again", home)

    # Assert
    assert (second.code, second.stdout) == (0, first.stdout)


def test_an_existing_branch_is_checked_out_instead_of_recreated(
    tool_use, run_hook, tmp_path, home, fake
):
    # Arrange
    repo = _committed(tmp_path, fake)
    repo.git("branch", "worktree-kept")

    # Act
    result = _create(tool_use, run_hook, repo.root, "kept", home)

    # Assert
    worktree = GitRepo(Path(result.stdout.strip()))
    assert worktree.git("branch", "--show-current").strip() == "worktree-kept"


def test_a_folder_already_at_the_sibling_path_fails_with_the_git_error(
    tool_use, run_hook, tmp_path, home, fake
):
    # Arrange
    repo = _committed(tmp_path, fake)
    taken = repo.root.parent / "repo-taken"
    taken.mkdir()
    (taken / "file.txt").write_text(fake.sentence(), encoding="utf-8")

    # Act
    result = _create(tool_use, run_hook, repo.root, "taken", home)

    # Assert
    assert result.code == 2
    assert "already exists" in result.stderr


def test_outside_a_repository_creation_fails(tool_use, run_hook, tmp_path, home):
    # Arrange
    folder = tmp_path / "plain"
    folder.mkdir()

    # Act
    result = _create(tool_use, run_hook, folder, "nowhere", home)

    # Assert
    assert result.code == 2
    assert "no git repository" in result.stderr


def test_a_payload_without_a_name_fails(tool_use, run_hook, tmp_path, home, fake):
    # Arrange
    repo = _committed(tmp_path, fake)
    payload = tool_use("", hook_event_name="WorktreeCreate", cwd=str(repo.root))

    # Act
    result = run_hook(HOOK, payload, env=_env(home))

    # Assert
    assert result.code == 2
    assert "name" in result.stderr


def test_a_failed_fetch_starts_from_the_last_fetched_copy(
    tool_use, run_hook, tmp_path, home, fake
):
    # Arrange
    origin = _committed(tmp_path / "origin", fake)
    clone = _clone(origin, tmp_path / "work")
    clone.git("remote", "set-url", "origin", str(tmp_path / "gone"))

    # Act
    result = _create(tool_use, run_hook, clone.root, "offline", home)

    # Assert
    assert result.code == 0
    assert "fetch of origin/main failed" in result.stderr
    assert _head(GitRepo(Path(result.stdout.strip()))) == _head(origin)


@pytest.mark.parametrize(
    ("text", "warned"),
    [("{not json", True), ("[]", False), ('{"worktree": "head"}', False)],
)
def test_settings_that_are_not_a_worktree_object_are_ignored(
    tool_use, run_hook, tmp_path, home, fake, text, warned
):
    # Arrange
    repo = _committed(tmp_path, fake)
    (home / ".claude" / "settings.json").write_text(text, encoding="utf-8")

    # Act
    result = _create(tool_use, run_hook, repo.root, "plain", home)

    # Assert
    assert result.code == 0
    assert ("ignoring unreadable" in result.stderr) is warned


LOCAL_PATTERNS = "*.local\n*.local.*\n"


def _with_ignores(repo: GitRepo, ignore: str, include: str | None) -> None:
    repo.stage(".gitignore", ignore)
    if include is not None:
        repo.stage(".worktreeinclude", include)
    repo.commit()


def test_ignored_files_that_match_worktreeinclude_are_copied_at_every_depth(
    tool_use, run_hook, tmp_path, home, fake
):
    # Arrange
    repo = _committed(tmp_path, fake)
    _with_ignores(repo, ".claude/\n" + LOCAL_PATTERNS, LOCAL_PATTERNS)
    names = (
        "env.local",
        "CLAUDE.local.md",
        ".claude/settings.local.json",
        "sub/dir/config.local.yaml",
    )
    texts = {name: fake.sentence() for name in names}
    for name, text in texts.items():
        repo.write(name, text)

    # Act
    result = _create(tool_use, run_hook, repo.root, "copied", home)

    # Assert
    created = Path(result.stdout.strip())
    assert result.code == 0
    assert {name: (created / name).read_text(encoding="utf-8") for name in names} == (
        texts
    )


def test_tracked_unignored_and_unmatched_files_are_not_copied(
    tool_use, run_hook, tmp_path, home, fake
):
    # Arrange
    repo = _committed(tmp_path, fake)
    _with_ignores(repo, "*.local\nbuild/\n", LOCAL_PATTERNS)
    committed = fake.sentence()
    repo.write("kept.local", committed)
    repo.git("add", "-f", "kept.local")
    repo.commit()
    repo.write("kept.local", fake.sentence())
    repo.write("notes.local.md", fake.sentence())
    repo.write("build/out.txt", fake.sentence())

    # Act
    result = _create(tool_use, run_hook, repo.root, "filtered", home)

    # Assert
    created = Path(result.stdout.strip())
    assert (created / "kept.local").read_text(encoding="utf-8") == committed
    assert not (created / "notes.local.md").exists()
    assert not (created / "build").exists()


def test_a_negated_worktreeinclude_pattern_keeps_its_file_out(
    tool_use, run_hook, tmp_path, home, fake
):
    # Arrange
    repo = _committed(tmp_path, fake)
    _with_ignores(repo, "*.local\n", "*.local\n!private.local\n")
    repo.write("shared.local", fake.sentence())
    repo.write("private.local", fake.sentence())

    # Act
    result = _create(tool_use, run_hook, repo.root, "negated", home)

    # Assert
    created = Path(result.stdout.strip())
    assert (created / "shared.local").is_file()
    assert not (created / "private.local").exists()


@pytest.mark.parametrize("include", [None, "*.secret\n"])
def test_without_a_matching_worktreeinclude_nothing_is_copied(
    tool_use, run_hook, tmp_path, home, fake, include
):
    # Arrange
    repo = _committed(tmp_path, fake)
    _with_ignores(repo, "*.local\n", include)
    repo.write("env.local", fake.sentence())

    # Act
    result = _create(tool_use, run_hook, repo.root, "bare", home)

    # Assert
    created = Path(result.stdout.strip())
    assert (result.code, result.stderr) == (0, "")
    assert not (created / "env.local").exists()


def test_a_matching_file_inside_a_symlinked_directory_is_left_alone(
    tool_use, run_hook, tmp_path, home, fake
):
    # Arrange
    repo = _committed(tmp_path, fake)
    _with_ignores(repo, "node_modules/\n", "*.local\n")
    text = fake.sentence()
    repo.write("node_modules/pkg.local", text)
    _settings(home, {"symlinkDirectories": ["node_modules"]})

    # Act
    result = _create(tool_use, run_hook, repo.root, "shared", home)

    # Assert
    created = Path(result.stdout.strip())
    assert (result.code, result.stderr) == (0, "")
    assert (created / "node_modules").is_symlink()
    assert (repo.root / "node_modules" / "pkg.local").read_text(encoding="utf-8") == (
        text
    )


def test_a_file_that_cannot_be_copied_is_reported_and_the_rest_are_copied(
    tool_use, run_hook, tmp_path, home, fake
):
    # Arrange
    repo = _committed(tmp_path, fake)
    _with_ignores(repo, "*.local\n", "*.local\n")
    repo.stage("data", fake.sentence())
    repo.commit()
    repo.git("rm", "-q", "--cached", "data")
    (repo.root / "data").unlink()
    repo.write("data/blocked.local", fake.sentence())
    repo.write("fine.local", fake.sentence())

    # Act
    result = _create(tool_use, run_hook, repo.root, "partial", home)

    # Assert
    created = Path(result.stdout.strip())
    assert result.code == 0
    assert "worktree-create: could not copy data/blocked.local:" in result.stderr
    assert (created / "fine.local").is_file()


def test_a_worktreeinclude_git_cannot_read_is_reported_and_creation_succeeds(
    tool_use, run_hook, tmp_path, home, fake
):
    # Arrange
    repo = _committed(tmp_path, fake)
    _with_ignores(repo, "*.local\n", None)
    (repo.root / ".worktreeinclude").mkdir()
    repo.write("env.local", fake.sentence())

    # Act
    result = _create(tool_use, run_hook, repo.root, "unread", home)

    # Assert
    created = Path(result.stdout.strip())
    assert result.code == 0
    assert "worktree-create: skipping .worktreeinclude:" in result.stderr
    assert not (created / "env.local").exists()
