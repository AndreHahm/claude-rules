from __future__ import annotations

import hashlib
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType

from .analyzer_batch import cache_dir
from .shell_scripts import dialect_args
from .sql_dialects import project_dialect

CONFIG_DIR = Path(__file__).resolve().parents[2] / "analyzers"
CARGO_MANIFEST = "Cargo.toml"
CLIPPY_DIGEST_CHARS = 16
NO_CARGO_MANIFEST = "no Cargo.toml above this file, so clippy did not run"
CLIPPY_LINTS = (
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


@dataclass(frozen=True, slots=True)
class Invocation:
    argv: tuple[str, ...]
    cwd: Path
    report: Path | None = None
    path_map: dict[str, str] = field(default_factory=dict)
    environment: Mapping[str, str] = MappingProxyType({})


def config(name: str) -> Path:
    return CONFIG_DIR / name


def _nearest(start: Path, marker: str) -> Path | None:
    for directory in (start, *start.parents):
        if (directory / marker).exists():
            return directory
    return None


def clang_tidy(binary: str, path: Path, _scratch: Path) -> Invocation:
    database = _nearest(path.parent, "compile_commands.json")
    tail = ("-p", str(database)) if database else ("--",)
    argv = (
        binary,
        f"--config-file={config('clang-tidy.yaml')}",
        "--quiet",
        str(path),
        *tail,
    )
    return Invocation(argv=argv, cwd=path.parent)


def clang_tidy_bugs(binary: str, path: Path, scratch: Path) -> Invocation:
    base = clang_tidy(binary, path, scratch)
    chosen = f"--config-file={config('clang-tidy-bugs.yaml')}"
    return Invocation(argv=(base.argv[0], chosen, *base.argv[2:]), cwd=base.cwd)


def golangci(binary: str, path: Path, _scratch: Path) -> Invocation:
    module = _nearest(path.parent, "go.mod") or path.parent
    relative = path.parent.relative_to(module)
    package = "." if str(relative) == "." else f"./{relative}"
    argv = (
        binary,
        "run",
        f"--config={config('golangci.yml')}",
        "--output.json.path=stdout",
        "--output.text.path=stderr",
        package,
    )
    return Invocation(
        argv=argv, cwd=module, path_map={str(path.relative_to(module)): str(path)}
    )


def ruff(binary: str, path: Path, _scratch: Path) -> Invocation:
    argv = (
        binary,
        "check",
        "--no-cache",
        f"--config={config('ruff.toml')}",
        "--output-format=json",
        str(path),
    )
    return Invocation(argv=argv, cwd=path.parent)


def ty(binary: str, path: Path, _scratch: Path) -> Invocation:
    argv = (
        binary,
        "check",
        "--config-file",
        str(config("ty.toml")),
        "--output-format",
        "gitlab",
        str(path),
    )
    return Invocation(argv=argv, cwd=path.parent)


def detekt(binary: str, path: Path, scratch: Path) -> Invocation:
    report = scratch / "detekt.xml"
    argv = (
        binary,
        "--input",
        str(path),
        "--config",
        str(config("detekt.yml")),
        "--report",
        f"xml:{report}",
    )
    return Invocation(argv=argv, cwd=path.parent, report=report)


def swiftlint(binary: str, path: Path, _scratch: Path) -> Invocation:
    argv = (
        binary,
        "lint",
        "--config",
        str(config("swiftlint.yml")),
        "--reporter",
        "json",
        "--quiet",
        str(path),
    )
    return Invocation(argv=argv, cwd=path.parent)


def oxlint(binary: str, path: Path, _scratch: Path) -> Invocation:
    argv = (
        binary,
        "--no-ignore",
        "-c",
        str(config("oxlint.json")),
        "--format",
        "json",
        str(path),
    )
    return Invocation(argv=argv, cwd=path.parent)


def oxlint_types(binary: str, path: Path, _scratch: Path) -> Invocation:
    argv = (
        binary,
        "--no-ignore",
        "--type-aware",
        "-c",
        str(config("oxlint-types.json")),
        "--format",
        "json",
        str(path),
    )
    return Invocation(
        argv=argv, cwd=_nearest(path.parent, "tsconfig.json") or path.parent
    )


def shellcheck(binary: str, path: Path, _scratch: Path) -> Invocation:
    argv = (binary, "--norc", "--format=json1", *dialect_args(path), str(path))
    return Invocation(argv=argv, cwd=path.parent)


def cargo_precheck(path: Path) -> str:
    return "" if _nearest(path.parent, CARGO_MANIFEST) else NO_CARGO_MANIFEST


def _declares_workspace(directory: Path) -> bool:
    try:
        manifest = tomllib.loads((directory / CARGO_MANIFEST).read_text("utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return False
    return "workspace" in manifest


def _workspace_root(package: Path) -> Path:
    return next(
        (d for d in (package, *package.parents) if _declares_workspace(d)), package
    )


def clippy(binary: str, path: Path, _scratch: Path) -> Invocation:
    package = _nearest(path.parent, CARGO_MANIFEST) or path.parent
    root = _workspace_root(package)
    digest = hashlib.sha256(str(root.resolve()).encode("utf-8")).hexdigest()
    argv = (
        binary,
        "clippy",
        "--all-targets",
        "--message-format=json",
        "--quiet",
        "--",
        "--cap-lints=warn",
        *CLIPPY_LINTS,
    )
    environment = {
        "CARGO_TARGET_DIR": str(cache_dir() / "clippy" / digest[:CLIPPY_DIGEST_CHARS]),
        "CLIPPY_CONF_DIR": str(CONFIG_DIR),
    }
    return Invocation(
        argv=argv,
        cwd=package,
        path_map={str(path.relative_to(root)): str(path)},
        environment=environment,
    )


def sqlfluff(binary: str, path: Path, _scratch: Path) -> Invocation:
    argv = (
        binary,
        "lint",
        "--format",
        "json",
        "--ignore-local-config",
        "--config",
        str(config("sqlfluff.cfg")),
        "--dialect",
        project_dialect(path),
        str(path),
    )
    return Invocation(argv=argv, cwd=path.parent)
