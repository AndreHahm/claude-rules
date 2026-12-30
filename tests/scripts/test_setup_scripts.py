from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SETUP_DIR = REPO_ROOT / "scripts" / "setup"
LINUX = "install-linux.sh"
MACOS = "install-macos.sh"
PIN_FILES = (".mise.toml", "pyproject.toml", "package.json")
REAL_TOOLS = (
    "awk",
    "basename",
    "cat",
    "cp",
    "cut",
    "date",
    "dirname",
    "git",
    "grep",
    "head",
    "ln",
    "mkdir",
    "mktemp",
    "mv",
    "python3",
    "readlink",
    "rm",
    "sed",
    "sh",
    "tar",
    "tr",
)
GIT_ENV = {
    "GIT_AUTHOR_NAME": "Setup Test",
    "GIT_AUTHOR_EMAIL": "setup@test.invalid",
    "GIT_COMMITTER_NAME": "Setup Test",
    "GIT_COMMITTER_EMAIL": "setup@test.invalid",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
}
BLOCKING_HOOK = "import sys\nsys.exit(2)\n"


def _uv_range() -> tuple[str, str]:
    text = (REPO_ROOT / "pyproject.toml").read_text()
    line = next(
        line for line in text.splitlines() if line.startswith("required-version")
    )
    floor, ceiling = line.split('"')[1].split(",")
    return floor.removeprefix(">="), ceiling.removeprefix("<")


UV_PIN, UV_CEILING = _uv_range()
UV_RANGE = f">={UV_PIN},<{UV_CEILING}"
PNPM_PIN = (
    (REPO_ROOT / "package.json")
    .read_text()
    .split('"packageManager": "pnpm@')[1]
    .split('"')[0]
)


class Machine:
    """A fake clone, a temporary HOME and a PATH of real tools plus stubs."""

    def __init__(self, root: Path, system: str) -> None:
        self.repo = root / "clone"
        self.home = root / "home"
        self.bin = root / "bin"
        self.calls = root / "calls.log"
        for folder in (self.repo, self.home, self.bin):
            folder.mkdir()
        self.calls.touch()
        for tool in REAL_TOOLS:
            found = shutil.which(tool)
            assert found, f"{tool} is needed by the setup script tests"
            (self.bin / tool).symlink_to(found)
        digest_tool = next(
            name for name in ("sha256sum", "shasum") if shutil.which(name)
        )
        (self.bin / digest_tool).symlink_to(shutil.which(digest_tool))
        self.stub("uname", f'case "$1" in -m) echo x86_64 ;; *) echo {system} ;; esac')
        # A regular user by default, whoever runs the suite; a test that needs
        # root replaces this with its own stub.
        user_id = self.bin / "id"
        user_id.write_text("#!/bin/sh\necho 1000\n")
        user_id.chmod(0o755)
        self._clone()

    def _clone(self) -> None:
        shutil.copytree(SETUP_DIR, self.repo / "scripts" / "setup")
        for name in PIN_FILES:
            target = self.repo / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO_ROOT / name, target)
        (self.repo / "hooks").mkdir()
        (self.repo / "hooks" / "dangerous-command-blocker.py").write_text(BLOCKING_HOOK)
        fixture = self.repo / "tests" / "fixtures" / "bash-force-push.json"
        fixture.parent.mkdir(parents=True)
        fixture.write_text("{}\n")
        (self.repo / "settings.json").write_text("{}\n")
        (self.repo / ".gitignore").write_text("build/\n")
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "init")

    def env(self) -> dict[str, str]:
        return {"HOME": str(self.home), "PATH": str(self.bin), "LC_ALL": "C", **GIT_ENV}

    def git(self, *args: str) -> None:
        subprocess.run(
            ["git", *args], cwd=self.repo, env={**os.environ, **GIT_ENV}, check=True
        )

    def stub(self, name: str, body: str) -> None:
        path = self.bin / name
        if path.is_symlink():
            path.unlink()
        path.write_text(f'#!/bin/sh\necho "{name} $*" >> "{self.calls}"\n{body}\n')
        path.chmod(0o755)

    def tool(self, name: str, version: str) -> None:
        self.stub(name, f'echo "{name} {version}"')

    def set_uv_requirement(self, value: str) -> None:
        pyproject = self.repo / "pyproject.toml"
        pyproject.write_text(
            pyproject.read_text().replace(f'"{UV_RANGE}"', f'"{value}"')
        )
        self.git("commit", "-q", "-am", f"uv {value}")

    def present_tier1(self) -> None:
        for name in ("curl", "npm"):
            self.tool(name, "1.4.0")
        self.tool("uv", UV_PIN)
        self.tool("pnpm", PNPM_PIN)

    def track_agents_md(self) -> Path:
        source = self.repo / "AGENTS.md"
        source.write_text("# Rules\n")
        self.git("add", "AGENTS.md")
        self.git("commit", "-q", "-m", "agents")
        return source.resolve()

    def present_tier2(self) -> None:
        self.stub("dpkg", "exit 0")
        for name in ("make", "pdftoppm", "convert", "shellcheck", "ssh-keygen"):
            self.tool(name, "1.0.0")
        self.stub(
            "mise",
            'case "$1" in ls) exit 0 ;; esac',
        )

    def run(
        self,
        script: str,
        *args: str,
        stdin: str = "",
        extra_env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["/bin/sh", str(self.repo / "scripts" / "setup" / script), *args],
            env={**self.env(), **(extra_env or {})},
            input=stdin,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

    def logged(self) -> str:
        return self.calls.read_text()

    def shell(self, snippet: str) -> subprocess.CompletedProcess[str]:
        library = self.repo / "scripts" / "setup" / "setup-common.sh"
        return subprocess.run(
            ["/bin/sh", "-c", f'set -eu; . "{library}"; {snippet}'],
            env=self.env(),
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )


@pytest.fixture
def linux(tmp_path: Path) -> Machine:
    machine = Machine(tmp_path, "Linux")
    machine.stub("apt-get", "exit 0")
    machine.stub("sudo", '"$@"')
    return machine


@pytest.fixture
def macos(tmp_path: Path) -> Machine:
    machine = Machine(tmp_path, "Darwin")
    machine.stub("brew", "exit 0")
    return machine


@pytest.mark.parametrize(
    ("script", "system", "message"),
    [
        (LINUX, "Darwin", "this script is for Linux"),
        (MACOS, "Linux", "this script is for macOS"),
    ],
)
def test_each_script_refuses_the_other_platform(tmp_path, script, system, message):
    # Arrange
    machine = Machine(tmp_path, system)

    # Act
    result = machine.run(script, "install", "--dry-run")

    # Assert
    assert (result.returncode, message in result.stderr) == (1, True)


def test_macos_stops_without_homebrew_and_never_installs_it(tmp_path):
    # Arrange
    machine = Machine(tmp_path, "Darwin")

    # Act
    result = machine.run(MACOS, "install", "--yes")

    # Assert
    assert result.returncode == 1
    assert "Homebrew is missing" in result.stderr
    assert machine.logged().splitlines() == ["uname -s"]


def test_linux_stops_without_apt_get(tmp_path):
    # Arrange
    machine = Machine(tmp_path, "Linux")

    # Act
    result = machine.run(LINUX, "install", "--dry-run")

    # Assert
    assert (result.returncode, "no apt-get" in result.stderr) == (1, True)


@pytest.mark.parametrize("args", [(), ("remove",), ("install", "--force")])
def test_unknown_arguments_print_usage_and_exit_2(linux, args):
    # Arrange
    expected = "Usage: install-linux.sh install|update"

    # Act
    result = linux.run(LINUX, *args)

    # Assert
    assert (result.returncode, expected in result.stderr) == (2, True)


def test_help_prints_usage_and_succeeds(linux):
    # Arrange
    flag = "--help"

    # Act
    result = linux.run(LINUX, flag)

    # Assert
    assert (result.returncode, "--dev" in result.stdout) == (0, True)


def test_dry_run_lists_missing_tools_and_changes_nothing(linux):
    # Arrange
    linux.tool("uv", UV_PIN)

    # Act
    result = linux.run(LINUX, "install", "--dry-run")

    # Assert
    assert result.returncode == 0
    assert "missing  curl, from apt: curl ca-certificates" in result.stdout
    assert (
        "+ sudo apt-get install -y --no-install-recommends nodejs npm" in result.stdout
    )
    assert linux.logged().count("apt-get") == 0
    assert not (linux.home / ".claude").exists()


def test_install_links_tracked_entries_and_skips_dotfiles_and_ignored_files(linux):
    # Arrange
    linux.present_tier1()
    (linux.repo / "build").mkdir()

    # Act
    result = linux.run(LINUX, "install", "--yes")

    # Assert
    claude = linux.home / ".claude"
    assert result.returncode == 0, result.stderr
    assert sorted(path.name for path in claude.iterdir()) == [
        "hooks",
        "package.json",
        "pyproject.toml",
        "scripts",
        "settings.json",
        "tests",
    ]
    assert os.readlink(claude / "hooks") == str(linux.repo.resolve() / "hooks")
    assert "the force-push fixture was blocked with exit 2" in result.stdout


def test_a_second_install_changes_nothing_and_says_so(linux):
    # Arrange
    linux.present_tier1()
    linux.run(LINUX, "install", "--yes")
    before = linux.logged()

    # Act
    result = linux.run(LINUX, "install")

    # Assert
    assert result.returncode == 0
    assert "Nothing to change." in result.stdout
    assert "Apply the changes" not in result.stdout
    assert "apt-get" not in linux.logged()[len(before) :]


def test_a_real_file_in_the_config_folder_moves_to_a_backup(linux):
    # Arrange
    linux.present_tier1()
    claude = linux.home / ".claude"
    claude.mkdir()
    (claude / "settings.json").write_text("mine\n")

    # Act
    result = linux.run(LINUX, "install", "--yes")

    # Assert
    backups = list(linux.home.glob(".claude-backup-*"))
    assert result.returncode == 0, result.stderr
    assert len(backups) == 1
    assert (backups[0] / "settings.json").read_text() == "mine\n"
    assert (claude / "settings.json").is_symlink()


def test_install_links_the_codex_instructions_into_an_existing_codex_home(linux):
    # Arrange
    linux.present_tier1()
    source = linux.track_agents_md()
    (linux.home / ".codex").mkdir()

    # Act
    result = linux.run(LINUX, "install", "--yes")

    # Assert
    target = linux.home / ".codex" / "AGENTS.md"
    assert result.returncode == 0, result.stderr
    assert os.readlink(target) == str(source)


def test_the_codex_link_follows_codex_home(linux):
    # Arrange
    linux.present_tier1()
    source = linux.track_agents_md()
    linux.stub("codex", "exit 0")
    codex_home = linux.home / "custom-codex"

    # Act
    result = linux.run(
        LINUX, "install", "--yes", extra_env={"CODEX_HOME": str(codex_home)}
    )

    # Assert
    assert result.returncode == 0, result.stderr
    assert os.readlink(codex_home / "AGENTS.md") == str(source)
    assert not (linux.home / ".codex").exists()


def test_a_real_codex_instructions_file_moves_to_the_backup(linux):
    # Arrange
    linux.present_tier1()
    linux.track_agents_md()
    target = linux.home / ".codex" / "AGENTS.md"
    target.parent.mkdir()
    target.write_text("mine\n")

    # Act
    result = linux.run(LINUX, "install", "--yes")

    # Assert
    backups = list(linux.home.glob(".claude-backup-*"))
    assert result.returncode == 0, result.stderr
    assert len(backups) == 1
    assert (backups[0] / "codex" / "AGENTS.md").read_text() == "mine\n"
    assert target.is_symlink()


def test_no_codex_folder_appears_without_codex(linux):
    # Arrange
    linux.present_tier1()
    linux.track_agents_md()

    # Act
    result = linux.run(LINUX, "install", "--dry-run")

    # Assert
    assert result.returncode == 0, result.stderr
    assert "skipped  Codex instructions: Codex is not installed" in result.stdout
    assert not (linux.home / ".codex").exists()


def test_a_correct_codex_link_is_reported_present(linux):
    # Arrange
    linux.present_tier1()
    linux.track_agents_md()
    (linux.home / ".codex").mkdir()
    linux.run(LINUX, "install", "--yes")

    # Act
    result = linux.run(LINUX, "install")

    # Assert
    assert result.returncode == 0, result.stderr
    assert "present  Codex instructions linked at" in result.stdout
    assert "Nothing to change." in result.stdout


def test_a_codex_home_that_is_the_clone_is_left_alone(linux):
    # Arrange
    linux.present_tier1()
    source = linux.track_agents_md()
    original = source.read_text()

    # Act
    result = linux.run(
        LINUX, "install", "--yes", extra_env={"CODEX_HOME": str(linux.repo)}
    )

    # Assert
    assert result.returncode == 0, result.stderr
    assert "is the clone itself" in result.stdout
    assert not source.is_symlink()
    assert source.read_text() == original
    assert not list(linux.home.glob(".claude-backup-*/codex"))


def test_a_config_folder_that_is_the_clone_is_left_alone(linux):
    # Arrange
    linux.present_tier1()
    (linux.home / ".claude").symlink_to(linux.repo)

    # Act
    result = linux.run(LINUX, "install", "--yes")

    # Assert
    assert result.returncode == 0, result.stderr
    assert "is the clone itself" in result.stdout
    assert not list(linux.home.glob(".claude-backup-*"))


def test_declining_the_confirmation_changes_nothing(linux):
    # Arrange
    linux.present_tier1()

    # Act
    result = linux.run(LINUX, "install", stdin="n\n")

    # Assert
    assert result.returncode == 1
    assert "aborted; nothing was changed" in result.stderr
    assert not (linux.home / ".claude").exists()


def test_update_refuses_a_dirty_clone(linux):
    # Arrange
    linux.present_tier1()
    (linux.repo / "notes.txt").write_text("draft\n")

    # Act
    result = linux.run(LINUX, "update", "--dry-run")

    # Assert
    assert (result.returncode, "uncommitted changes" in result.stderr) == (1, True)


def test_update_pulls_and_upgrades_the_managed_packages(linux):
    # Arrange
    linux.present_tier1()

    # Act
    result = linux.run(LINUX, "update", "--dry-run")

    # Assert
    assert result.returncode == 0, result.stderr
    assert "+ git -C" in result.stdout and "pull --ff-only" in result.stdout
    assert (
        "+ sudo apt-get install -y --no-install-recommends --only-upgrade git curl"
        in result.stdout
    )


@pytest.mark.parametrize(
    ("installed", "expected"),
    [
        ("2026.12.1", "present  mise 2026.12.1"),
        ("2026.11.0", "missing  mise 2026.12.1, found 2026.11.0"),
        (
            "2026.11.0",
            "+ download the newest mise-{tag}-linux-x64.tar.gz from jdx/mise",
        ),
    ],
)
def test_update_moves_a_release_tool_to_the_newest_release(linux, installed, expected):
    # Arrange
    linux.present_tier1()
    linux.present_tier2()
    linux.stub(
        "mise",
        f'case "$1" in --version) echo "{installed} linux-x64" ;; ls) exit 0 ;; esac',
    )
    linux.stub("curl", 'echo "https://github.com/jdx/mise/releases/tag/v2026.12.1"')

    # Act
    result = linux.run(LINUX, "update", "--dev", "--dry-run")

    # Assert
    assert result.returncode == 0, result.stderr
    assert expected in result.stdout


def test_the_uv_pin_comes_from_pyproject(linux):
    # Arrange
    linux.present_tier1()
    linux.set_uv_requirement(">=9.9.9,<9.10.0")

    # Act
    result = linux.run(LINUX, "install", "--dry-run")

    # Assert
    assert (
        f"missing  uv 9.9.9, the floor of >=9.9.9,<9.10.0, found {UV_PIN}"
        in result.stdout
    )
    assert "+ uv self update 9.9.9" in result.stdout


@pytest.mark.parametrize("version", ["1.2.3", "1.2.99", "1.3.0", "1.3.9"])
def test_a_uv_inside_the_range_is_left_alone(linux, version):
    # Arrange
    linux.present_tier1()
    linux.set_uv_requirement(">=1.2.3,<1.4.0")
    linux.tool("uv", version)

    # Act
    result = linux.run(LINUX, "install", "--dry-run")

    # Assert
    assert f"present  uv {version}" in result.stdout
    assert "uv self update" not in result.stdout


@pytest.mark.parametrize("version", ["1.2.2", "1.4.0", "2.0.0"])
def test_a_uv_outside_the_range_gets_the_floor(linux, version):
    # Arrange
    linux.present_tier1()
    linux.set_uv_requirement(">=1.2.3,<1.4.0")
    linux.tool("uv", version)

    # Act
    result = linux.run(LINUX, "install", "--dry-run")

    # Assert
    assert (
        f"missing  uv 1.2.3, the floor of >=1.2.3,<1.4.0, found {version}"
        in result.stdout
    )
    assert "+ uv self update 1.2.3" in result.stdout


def test_an_exact_uv_pin_stops_the_script(linux):
    # Arrange
    linux.set_uv_requirement(f"=={UV_PIN}")

    # Act
    result = linux.run(LINUX, "install", "--dry-run")

    # Assert
    assert (
        result.returncode,
        "no uv required-version in pyproject.toml" in result.stderr,
    ) == (1, True)


def test_install_puts_pnpm_at_the_pin_into_local_bin(linux):
    # Arrange
    linux.present_tier1()
    (linux.bin / "pnpm").unlink()

    # Act
    result = linux.run(LINUX, "install", "--dry-run")

    # Assert
    assert result.returncode == 0, result.stderr
    assert f"missing  pnpm {PNPM_PIN} in {linux.home}/.local/bin, found none" in (
        result.stdout
    )
    assert (
        f"+ npm install --global --prefix {linux.home}/.local pnpm@{PNPM_PIN}"
        in result.stdout
    )


def test_a_pnpm_off_the_pin_is_replaced(linux):
    # Arrange
    linux.present_tier1()
    linux.tool("pnpm", "1.0.0")

    # Act
    result = linux.run(LINUX, "install", "--dry-run")

    # Assert
    assert f"missing  pnpm {PNPM_PIN} in {linux.home}/.local/bin, found 1.0.0" in (
        result.stdout
    )


@pytest.mark.parametrize("version", [PNPM_PIN, "999.0.0"])
def test_a_pnpm_at_or_above_the_pin_is_left_alone(linux, version):
    # Arrange
    linux.present_tier1()
    linux.tool("pnpm", version)

    # Act
    result = linux.run(LINUX, "install", "--dry-run")

    # Assert
    assert f"present  pnpm {version}" in result.stdout
    assert "npm install" not in result.stdout


def test_the_pnpm_version_is_read_outside_the_clone(linux):
    # Arrange
    linux.present_tier1()
    linux.stub(
        "pnpm",
        f"if [ -f package.json ]; then echo {PNPM_PIN}; else echo 1.0.0; fi",
    )

    # Act
    result = linux.run(LINUX, "install", "--dry-run")

    # Assert
    assert "found 1.0.0" in result.stdout


def test_a_moved_pin_stops_the_script(linux):
    # Arrange
    pyproject = linux.repo / "pyproject.toml"
    pyproject.write_text(
        pyproject.read_text().replace("required-version", "pinned-version")
    )
    linux.git("commit", "-q", "-am", "move pin")

    # Act
    result = linux.run(LINUX, "install", "--dry-run")

    # Assert
    assert (
        result.returncode,
        "no uv required-version in pyproject.toml" in result.stderr,
    ) == (1, True)


def test_dev_adds_the_tier_2_tools(linux):
    # Arrange
    linux.present_tier1()

    # Act
    plain = linux.run(LINUX, "install", "--dry-run")
    dev = linux.run(LINUX, "install", "--dev", "--dry-run")

    # Assert
    for line in (
        "missing  make",
        "missing  ImageMagick",
        "missing  mise, newest release",
        "missing  libatomic1",
        "missing  ssh-keygen, from apt: openssh-client",
    ):
        assert (line in plain.stdout, line in dev.stdout) == (False, True)
    assert "+ mise exec -- make install" in dev.stdout


def test_dev_on_a_current_machine_only_syncs_the_lockfiles(linux):
    # Arrange
    linux.present_tier1()
    linux.present_tier2()
    linux.run(LINUX, "install", "--yes")
    linux.git("config", "prek.managedhook", "commit-msg")

    # Act
    result = linux.run(LINUX, "install", "--dev")

    # Assert
    assert result.returncode == 0, result.stderr
    assert "Nothing to change." in result.stdout
    assert "mise exec -- make install" in linux.logged()
    assert "missing" not in result.stdout


def test_a_prek_hook_file_from_older_git_counts_as_registered(linux):
    # Arrange
    linux.present_tier1()
    linux.present_tier2()
    linux.run(LINUX, "install", "--yes")
    hook = linux.repo / ".git" / "hooks" / "commit-msg"
    hook.write_text("#!/bin/sh\nexec prek hook-impl\n")

    # Act
    result = linux.run(LINUX, "install", "--dev")

    # Assert
    assert result.returncode == 0, result.stderr
    assert "present  git hooks registered with prek" in result.stdout


def test_root_runs_apt_get_without_sudo(linux):
    # Arrange
    linux.present_tier1()
    (linux.bin / "curl").unlink()
    linux.stub("id", "echo 0")

    # Act
    result = linux.run(LINUX, "install", "--dry-run")

    # Assert
    assert (
        "+ apt-get install -y --no-install-recommends curl ca-certificates"
        in result.stdout
    )
    assert "sudo" not in result.stdout


def test_a_missing_optional_tool_is_reported_not_installed(linux):
    # Arrange
    linux.present_tier1()

    # Act
    result = linux.run(LINUX, "install", "--dry-run")

    # Assert
    assert (
        "Optional tools not installed: gh ast-grep agent-browser notify-send"
        in result.stdout
    )


def test_macos_installs_missing_tools_with_homebrew(macos):
    # Arrange
    macos.tool("uv", UV_PIN)
    macos.tool("make", "3.81")

    # Act
    result = macos.run(MACOS, "install", "--dev", "--dry-run")

    # Assert
    assert result.returncode == 0, result.stderr
    for line in (
        "+ brew install node",
        "+ brew install mise",
        "+ brew install poppler",
    ):
        assert line in result.stdout


def test_macos_update_upgrades_only_outdated_formulae(macos):
    # Arrange
    macos.present_tier1()
    macos.stub("brew", 'if [ "$1 $3" = "outdated node" ]; then echo node; fi')

    # Act
    result = macos.run(MACOS, "update", "--dry-run")

    # Assert
    assert "+ brew upgrade node\n" in result.stdout


def test_macos_stops_when_make_is_missing(macos):
    # Arrange
    macos.present_tier1()

    # Act
    result = macos.run(MACOS, "install", "--dev", "--dry-run")

    # Assert
    assert (result.returncode, "xcode-select --install" in result.stderr) == (1, True)


@pytest.mark.parametrize(
    ("have", "want", "verdict"),
    [
        ("3.14", "3.13", 0),
        ("3.13", "3.13", 0),
        ("3.12", "3.13", 1),
        ("1.10.0", "1.9", 0),
        ("0.9", "0.23", 1),
    ],
)
def test_version_ge_compares_each_dotted_part_as_a_number(linux, have, want, verdict):
    # Arrange
    snippet = f"version_ge {have} {want}"

    # Act
    result = linux.shell(snippet)

    # Assert
    assert result.returncode == verdict


def test_a_checksum_mismatch_stops_before_anything_is_unpacked(linux, tmp_path):
    # Arrange
    archive = tmp_path / "tool.tar.gz"
    archive.write_bytes(b"payload")
    sums = tmp_path / "sums"
    sums.write_text(f"{'0' * 64}  ./tool.tar.gz\n")

    # Act
    result = linux.shell(f'verify_checksum "{archive}" "{sums}" tool.tar.gz')

    # Assert
    assert (result.returncode, "checksum mismatch" in result.stderr) == (1, True)


def test_a_matching_checksum_passes(linux, tmp_path):
    # Arrange
    archive = tmp_path / "tool.tar.gz"
    archive.write_bytes(b"payload")
    sums = tmp_path / "sums"
    sums.write_text(f"{hashlib.sha256(b'payload').hexdigest()}  tool.tar.gz\n")

    # Act
    result = linux.shell(f'verify_checksum "{archive}" "{sums}" tool.tar.gz')

    # Assert
    assert result.returncode == 0, result.stderr


def test_an_asset_missing_from_the_checksum_file_stops(linux, tmp_path):
    # Arrange
    sums = tmp_path / "sums"
    sums.write_text(f"{'0' * 64}  other.tar.gz\n")

    # Act
    result = linux.shell(f'verify_checksum /dev/null "{sums}" tool.tar.gz')

    # Assert
    assert (result.returncode, "no checksum for tool.tar.gz" in result.stderr) == (
        1,
        True,
    )


CATALOG = {
    "mcpServers": {
        "github": {"command": "pnpm", "env": {"TOKEN": "${GITHUB_TOKEN}"}},
        "linear": {"type": "http", "url": "https://mcp.linear.app/mcp"},
    }
}
ADD_GITHUB = 'claude mcp add-json --scope user github {"command":"pnpm","env":{"TOKEN":"${GITHUB_TOKEN}"}}'
ADD_LINEAR = 'claude mcp add-json --scope user linear {"type":"http","url":"https://mcp.linear.app/mcp"}'


def _with_catalog(machine: Machine) -> Machine:
    machine.present_tier1()
    machine.stub("claude", "exit 0")
    (machine.repo / "settings.json").write_text(json.dumps(CATALOG))
    machine.git("commit", "-q", "-am", "catalog")
    return machine


def _add_lines(machine: Machine) -> list[str]:
    return [line for line in machine.logged().splitlines() if "mcp add-json" in line]


def test_install_registers_no_mcp_server_by_default(linux):
    # Arrange
    _with_catalog(linux)

    # Act
    result = linux.run(LINUX, "install", "--yes")

    # Assert
    assert result.returncode == 0, result.stderr
    assert "skipped  MCP servers: none requested" in result.stdout
    assert _add_lines(linux) == []


def test_mcp_registers_only_the_named_servers(linux):
    # Arrange
    _with_catalog(linux)

    # Act
    result = linux.run(LINUX, "install", "--mcp", "linear", "--yes")

    # Assert
    assert result.returncode == 0, result.stderr
    assert "missing  MCP servers at user scope: linear" in result.stdout
    assert _add_lines(linux) == [ADD_LINEAR]


def test_mcp_with_an_equals_sign_takes_a_list(linux):
    # Arrange
    _with_catalog(linux)

    # Act
    result = linux.run(LINUX, "install", "--mcp=github,linear", "--yes")

    # Assert
    assert result.returncode == 0, result.stderr
    assert _add_lines(linux) == [ADD_GITHUB, ADD_LINEAR]


def test_a_named_server_already_at_user_scope_is_left_alone(linux):
    # Arrange
    _with_catalog(linux)
    (linux.home / ".claude.json").write_text(
        json.dumps({"mcpServers": {"github": {"command": "mine"}}})
    )

    # Act
    result = linux.run(LINUX, "install", "--mcp", "github,linear", "--yes")

    # Assert
    assert result.returncode == 0, result.stderr
    assert _add_lines(linux) == [ADD_LINEAR]


def test_named_servers_already_registered_need_no_change(linux):
    # Arrange
    _with_catalog(linux)
    (linux.home / ".claude.json").write_text(json.dumps(CATALOG))
    linux.run(LINUX, "install", "--yes")

    # Act
    result = linux.run(LINUX, "install", "--mcp", "github,linear")

    # Assert
    assert result.returncode == 0, result.stderr
    assert "present  MCP servers github,linear at user scope" in result.stdout
    assert "Nothing to change." in result.stdout


def test_dry_run_prints_the_mcp_commands_and_runs_none(linux):
    # Arrange
    _with_catalog(linux)

    # Act
    result = linux.run(LINUX, "install", "--mcp", "github", "--dry-run")

    # Assert
    assert result.returncode == 0, result.stderr
    assert f"  + {ADD_GITHUB}\n" in result.stdout
    assert "mcp add-json" not in linux.logged()


def test_update_registers_the_named_servers_too(linux):
    # Arrange
    _with_catalog(linux)

    # Act
    result = linux.run(LINUX, "update", "--mcp", "linear", "--dry-run")

    # Assert
    assert result.returncode == 0, result.stderr
    assert f"  + {ADD_LINEAR}\n" in result.stdout
    assert ADD_GITHUB not in result.stdout


def test_an_unknown_server_name_stops_before_any_change(linux):
    # Arrange
    _with_catalog(linux)

    # Act
    result = linux.run(LINUX, "install", "--mcp", "github,nope", "--yes")

    # Assert
    assert result.returncode == 1
    assert "unknown MCP server 'nope'" in result.stderr
    assert not (linux.home / ".claude").exists()
    assert _add_lines(linux) == []


@pytest.mark.parametrize("args", [("--mcp",), ("--mcp", "--yes"), ("--mcp=",)])
def test_mcp_without_names_prints_usage_and_exits_2(linux, args):
    # Arrange
    expected = "--mcp NAMES"

    # Act
    result = linux.run(LINUX, "install", *args)

    # Assert
    assert (result.returncode, expected in result.stderr) == (2, True)


def test_mcp_without_the_claude_cli_stops(linux):
    # Arrange
    _with_catalog(linux)
    (linux.bin / "claude").unlink()

    # Act
    result = linux.run(LINUX, "install", "--mcp", "github", "--yes")

    # Assert
    assert result.returncode == 1
    assert "--mcp needs the claude CLI on PATH" in result.stderr


def test_a_broken_user_config_stops_before_any_server_is_added(linux):
    # Arrange
    _with_catalog(linux)
    (linux.home / ".claude.json").write_text("{broken")

    # Act
    result = linux.run(LINUX, "install", "--mcp", "github", "--yes")

    # Assert
    assert result.returncode == 1
    assert "is not valid JSON" in result.stderr
    assert _add_lines(linux) == []


def test_macos_registers_named_servers_too(macos):
    # Arrange
    _with_catalog(macos)

    # Act
    result = macos.run(MACOS, "install", "--mcp", "linear", "--dry-run")

    # Assert
    assert result.returncode == 0, result.stderr
    assert f"  + {ADD_LINEAR}\n" in result.stdout


def test_without_python3_the_mcp_step_waits_for_it(linux):
    # Arrange
    _with_catalog(linux)
    (linux.bin / "python3").unlink()

    # Act
    result = linux.run(LINUX, "install", "--mcp", "github", "--dry-run")

    # Assert
    assert result.returncode == 0, result.stderr
    assert (
        "missing  MCP servers github at user scope, checked once python3 is installed"
        in result.stdout
    )
    assert "+ claude mcp add-json --scope user, for each of github" in result.stdout
