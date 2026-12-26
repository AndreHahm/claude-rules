from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .shell_scripts import dialect_args

CONFIG_DIR = Path(__file__).resolve().parents[2] / "analyzers"


@dataclass(frozen=True, slots=True)
class Invocation:
    argv: tuple[str, ...]
    cwd: Path
    report: Path | None = None
    path_map: dict[str, str] = field(default_factory=dict)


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
