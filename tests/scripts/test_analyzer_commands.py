from __future__ import annotations

import hashlib
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
HOOKS_DIR = REPO_ROOT / "hooks"
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

from _lib.analyzer_commands import CONFIG_DIR, Invocation, config  # noqa: E402
from _lib.analyzer_runs import ANALYZERS  # noqa: E402


def test_every_analyzer_config_file_exists():
    # Arrange
    names = (
        "clang-tidy.yaml",
        "clang-tidy-bugs.yaml",
        "golangci.yml",
        "ruff.toml",
        "ty.toml",
        "detekt.yml",
        "swiftlint.yml",
        "oxlint.json",
        "oxlint-types.json",
        "clippy.toml",
        "sqlfluff.cfg",
    )

    # Act
    missing = [name for name in names if not config(name).is_file()]

    # Assert
    assert missing == []


def _build(key: str, path: Path, scratch: Path):
    return ANALYZERS[key].build("tool-bin", path, scratch)


def test_every_builder_names_the_binary_and_its_config(tmp_path):
    # Arrange
    sources = {key: tmp_path / f"src-{key}.txt" for key in ANALYZERS}
    for source in sources.values():
        source.write_text("x\n", encoding="utf-8")

    # Act
    invocations = {key: _build(key, sources[key], tmp_path / key) for key in ANALYZERS}

    # Assert
    assert [key for key, inv in invocations.items() if inv.argv[0] != "tool-bin"] == []


def test_clang_tidy_uses_a_compile_database_when_present(tmp_path):
    # Arrange
    (tmp_path / "compile_commands.json").write_text("[]", encoding="utf-8")
    nested = tmp_path / "src"
    nested.mkdir()
    source = nested / "a.c"
    source.write_text("int a;\n", encoding="utf-8")

    # Act
    invocation = _build("c", source, tmp_path)

    # Assert
    assert invocation.argv[-2:] == ("-p", str(tmp_path))


def test_golangci_runs_the_package_from_the_module_root(tmp_path):
    # Arrange
    (tmp_path / "go.mod").write_text("module m\n", encoding="utf-8")
    package = tmp_path / "internal" / "store"
    package.mkdir(parents=True)
    source = package / "a.go"
    source.write_text("package store\n", encoding="utf-8")

    # Act
    invocation = _build("go", source, tmp_path)

    # Assert
    assert (invocation.cwd, invocation.argv[-1], invocation.path_map) == (
        tmp_path,
        "./internal/store",
        {"internal/store/a.go": str(source)},
    )


def test_oxlint_passes_run_with_our_config_and_no_project_ignores(tmp_path):
    # Arrange
    project = tmp_path / "web"
    nested = project / "src"
    nested.mkdir(parents=True)
    (project / "tsconfig.json").write_text("{}", encoding="utf-8")
    source = nested / "a.ts"

    # Act
    syntax = _build("js", source, tmp_path)
    types = _build("js-types", source, tmp_path)

    # Assert
    assert (syntax.argv, syntax.cwd, types.argv, types.cwd) == (
        (
            "tool-bin",
            "--no-ignore",
            "-c",
            str(config("oxlint.json")),
            "--format",
            "json",
            str(source),
        ),
        nested,
        (
            "tool-bin",
            "--no-ignore",
            "--type-aware",
            "-c",
            str(config("oxlint-types.json")),
            "--format",
            "json",
            str(source),
        ),
        project,
    )


def test_the_oxlint_type_pass_runs_without_a_tsconfig(tmp_path):
    # Arrange
    source = tmp_path / "a.ts"

    # Act
    types = _build("js-types", source, tmp_path)

    # Assert
    assert (types.argv[2], types.cwd) == ("--type-aware", tmp_path)


def test_shellcheck_runs_without_project_rc_in_json1(tmp_path):
    # Arrange
    with_shebang = tmp_path / "deploy"
    with_shebang.write_text("#!/bin/sh\necho $1\n", encoding="utf-8")
    without = tmp_path / "lib.ksh"
    without.write_text("echo $1\n", encoding="utf-8")

    # Act
    read = _build("shell", with_shebang, tmp_path)
    forced = _build("shell", without, tmp_path)

    # Assert
    assert (read.argv, read.cwd, forced.argv) == (
        ("tool-bin", "--norc", "--format=json1", str(with_shebang)),
        tmp_path,
        ("tool-bin", "--norc", "--format=json1", "--shell=ksh", str(without)),
    )


def _crate(root: Path, name: str = "probe") -> Path:
    (root / "src").mkdir(parents=True, exist_ok=True)
    (root / "Cargo.toml").write_text(
        f'[package]\nname = "{name}"\nversion = "0.1.0"\n', encoding="utf-8"
    )
    source = root / "src" / "lib.rs"
    source.write_text("pub fn one() -> u32 {\n    1\n}\n", encoding="utf-8")
    return source


def _clippy_dir(cache: Path, root: Path) -> str:
    digest = hashlib.sha256(str(root.resolve()).encode("utf-8")).hexdigest()[:16]
    return str(cache / "clippy" / digest)


CLIPPY_TAIL = (
    "--",
    "--cap-lints=warn",
    "-A",
    "clippy::all",
    "-W",
    "clippy::needless_pass_by_ref_mut",
    "-W",
    "clippy::mut_from_ref",
    "-W",
    "clippy::declare_interior_mutable_const",
    "-W",
    "clippy::borrow_interior_mutable_const",
    "-W",
    "clippy::mut_mut",
    "-W",
    "static_mut_refs",
)


def test_clippy_runs_the_package_in_its_own_cargo_dir(tmp_path, monkeypatch):
    # Arrange
    cache = tmp_path / "cache"
    monkeypatch.setenv("CLAUDE_ANALYZER_CACHE", str(cache))
    package = tmp_path / "crate"
    source = _crate(package)

    # Act
    invocation = _build("rust", source, tmp_path / "scratch")

    # Assert
    assert invocation == Invocation(
        argv=(
            "tool-bin",
            "clippy",
            "--all-targets",
            "--message-format=json",
            "--quiet",
            *CLIPPY_TAIL,
        ),
        cwd=package,
        path_map={"src/lib.rs": str(source)},
        environment={
            "CARGO_TARGET_DIR": _clippy_dir(cache, package),
            "CLIPPY_CONF_DIR": str(CONFIG_DIR),
        },
    )


def test_clippy_maps_member_paths_from_the_workspace_root(tmp_path, monkeypatch):
    # Arrange
    cache = tmp_path / "cache"
    monkeypatch.setenv("CLAUDE_ANALYZER_CACHE", str(cache))
    workspace = tmp_path / "ws"
    workspace.mkdir()
    (workspace / "Cargo.toml").write_text(
        '[workspace]\nmembers = ["crates/m"]\n', encoding="utf-8"
    )
    (workspace / "crates").mkdir()
    (workspace / "crates" / "Cargo.toml").write_text("[broken", encoding="utf-8")
    member = workspace / "crates" / "m"
    source = _crate(member, "m")

    # Act
    invocation = _build("rust", source, tmp_path / "scratch")

    # Assert
    assert (
        invocation.cwd,
        invocation.path_map,
        invocation.environment["CARGO_TARGET_DIR"],
    ) == (
        member,
        {"crates/m/src/lib.rs": str(source)},
        _clippy_dir(cache, workspace),
    )


def test_sqlfluff_uses_our_rules_and_the_project_dialect(tmp_path):
    # Arrange
    (tmp_path / ".sqlfluff").write_text(
        "[sqlfluff]\ndialect = postgres\n", encoding="utf-8"
    )
    source = tmp_path / "models" / "a.sql"
    source.parent.mkdir()

    # Act
    invocation = _build("sql", source, tmp_path / "scratch")

    # Assert
    assert (invocation.argv, invocation.cwd) == (
        (
            "tool-bin",
            "lint",
            "--format",
            "json",
            "--ignore-local-config",
            "--config",
            str(config("sqlfluff.cfg")),
            "--dialect",
            "postgres",
            str(source),
        ),
        source.parent,
    )
