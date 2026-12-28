from __future__ import annotations

import ast
import json
import posixpath
import re
import subprocess
import sys
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Final

REPO_ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "hooks"))

from _lib.markdown_link_detector import (  # noqa: E402
    INLINE_CODE_SPAN,
    MARKDOWN_LINK,
    column_inside_ranges,
    find_code_block_ranges,
    line_is_inside_ranges,
)

LIB: Final = "hooks/_lib"
RUNTIME_MODULES: Final = (
    f"{LIB}/__init__.py",
    f"{LIB}/config_root.py",
    f"{LIB}/pack_launch.py",
    f"{LIB}/pack_rules.py",
)
SKIP_LINK_PREFIXES: Final = ("http://", "https://", "mailto:", "ftp://", "tel:", "#")
ROOT_PLACEHOLDER: Final = re.compile(r"\{rule_root\}/([A-Za-z0-9_./-]+\.md)")
LIST_KEYS: Final = ("rules", "standards", "hooks", "agents", "skills")


class PackSourceError(RuntimeError):
    """The repository cannot supply what a pack manifest asks for."""


@dataclass(frozen=True, slots=True)
class PackSpec:
    name: str
    rules: tuple[str, ...]
    standards: tuple[str, ...]
    hooks: tuple[str, ...]
    agents: tuple[str, ...]
    skills: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Link:
    start: int
    end: int
    url: str


def tracked_files(root: Path) -> frozenset[str]:
    result = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise PackSourceError(f"git ls-files failed in {root}: {result.stderr.strip()}")
    return frozenset(name for name in result.stdout.split("\0") if name)


def load_manifest(pack_dir: Path) -> dict[str, object]:
    data = json.loads((pack_dir / ".claude-plugin" / "plugin.json").read_text("utf-8"))
    if not isinstance(data, dict):
        raise PackSourceError(f"{pack_dir.name}: plugin.json is not an object")
    return data


def _string_list(
    metadata: Mapping[str, object], key: str, pack: str
) -> tuple[str, ...]:
    value = metadata.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise PackSourceError(f"{pack}: metadata.{key} is not a list of paths")
    return tuple(value)


def pack_spec(manifest: Mapping[str, object]) -> PackSpec:
    name = manifest.get("name")
    metadata = manifest.get("metadata")
    if not isinstance(name, str) or not isinstance(metadata, dict):
        raise PackSourceError("plugin.json needs a string name and a metadata object")
    lists = {key: _string_list(metadata, key, name) for key in LIST_KEYS}
    return PackSpec(name=name, **lists)


def skill_files(tracked: Iterable[str], skill_dir: str) -> list[str]:
    prefix = skill_dir.rstrip("/") + "/"
    return sorted(path for path in tracked if path.startswith(prefix))


def _lib_name(module: str) -> str:
    return f"{LIB}/{module.split('.', 1)[0]}.py"


def _from_import(node: ast.ImportFrom, in_lib: bool) -> Iterator[str]:
    module = node.module or ""
    if node.level == 0 and module == "_lib":
        yield from (_lib_name(alias.name) for alias in node.names)
    elif node.level == 0 and module.startswith("_lib."):
        yield _lib_name(module.removeprefix("_lib."))
    elif node.level == 1 and in_lib and module:
        yield _lib_name(module)
    elif node.level == 1 and in_lib:
        yield from (_lib_name(alias.name) for alias in node.names)


def lib_imports(source: str, in_lib: bool) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom):
            found.update(_from_import(node, in_lib))
        elif isinstance(node, ast.Import):
            found.update(
                _lib_name(alias.name.removeprefix("_lib."))
                for alias in node.names
                if alias.name.startswith("_lib.")
            )
    return found


def import_closure(root: Path, seeds: Iterable[str]) -> tuple[set[str], set[str]]:
    shipped: set[str] = set()
    missing: set[str] = set()
    pending = list(seeds)
    while pending:
        path = pending.pop()
        if path in shipped or path in missing:
            continue
        if not (root / path).is_file():
            missing.add(path)
            continue
        shipped.add(path)
        source = (root / path).read_text(encoding="utf-8")
        pending.extend(lib_imports(source, path.startswith(f"{LIB}/")))
    return shipped, missing


def _top_level_imports(source: str) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module.split(".", 1)[0])
    return names


def sibling_imports(path: str, source: str, tracked: frozenset[str]) -> set[str]:
    folder = posixpath.dirname(path)
    candidates = (
        posixpath.join(folder, f"{name}.py") for name in _top_level_imports(source)
    )
    return {candidate for candidate in candidates if candidate in tracked}


def script_closure(
    root: Path, tracked: frozenset[str], seeds: Iterable[str]
) -> set[str]:
    found: set[str] = set()
    pending = [seed for seed in seeds if seed.endswith(".py")]
    while pending:
        path = pending.pop()
        if path in found:
            continue
        found.add(path)
        source = (root / path).read_text(encoding="utf-8")
        pending.extend(sibling_imports(path, source, tracked))
    return found


def _string_arguments(source: str, function: str) -> Iterator[str]:
    for node in ast.walk(ast.parse(source)):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)):
            continue
        if node.func.id != function:
            continue
        yield from (
            arg.value
            for arg in node.args
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str)
        )


def cited_targets(source: str) -> set[str]:
    return {target.split("#", 1)[0] for target in _string_arguments(source, "cited")}


def placeholder_targets(text: str) -> set[str]:
    return set(ROOT_PLACEHOLDER.findall(text))


def tool_targets(source: str) -> set[str]:
    return set(_string_arguments(source, "tool_command"))


def calls_function(source: str, function: str) -> bool:
    return any(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == function
        for node in ast.walk(ast.parse(source))
    )


def string_constants(source: str) -> set[str]:
    return {
        node.value
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    }


def data_files(tracked: Iterable[str], constants: set[str]) -> set[str]:
    found: set[str] = set()
    for path in tracked:
        if not path.startswith("hooks/") or path.endswith(".py"):
            continue
        relative = path.removeprefix("hooks/")
        if (
            posixpath.basename(relative) in constants
            or relative.split("/", 1)[0] in constants
        ):
            found.add(path)
    return found


def markdown_links(text: str) -> list[tuple[int, Link]]:
    blocks = find_code_block_ranges(text)
    links: list[tuple[int, Link]] = []
    for number, line in enumerate(text.split("\n"), 1):
        if line_is_inside_ranges(number, blocks):
            continue
        spans = [(m.start(), m.end()) for m in INLINE_CODE_SPAN.finditer(line)]
        links.extend(
            (number, Link(m.start("url"), m.end("url"), m.group("url")))
            for m in MARKDOWN_LINK.finditer(line)
            if not column_inside_ranges(m.start(), spans)
        )
    return links


def relative_target(document: str, url: str) -> tuple[str, str] | None:
    cleaned = url.strip()
    if not cleaned or cleaned.startswith(SKIP_LINK_PREFIXES) or cleaned.startswith("/"):
        return None
    path, hashmark, fragment = cleaned.partition("#")
    joined = posixpath.normpath(posixpath.join(posixpath.dirname(document), path))
    return joined, f"{hashmark}{fragment}"


def linked_files(document: str, text: str, tracked: frozenset[str]) -> set[str]:
    found: set[str] = set()
    for _number, link in markdown_links(text):
        resolved = relative_target(document, link.url)
        if resolved and resolved[0] in tracked:
            found.add(resolved[0])
    return found
