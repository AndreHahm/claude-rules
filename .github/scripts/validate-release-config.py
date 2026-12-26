#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Final

REPO_ROOT: Final = Path(__file__).resolve().parents[2]
CONFIG_PATH: Final = "release-please-config.json"
MANIFEST_PATH: Final = ".release-please-manifest.json"
DEFAULT_CHANGELOG: Final = "CHANGELOG.md"
INITIAL_VERSION: Final = "initial-version"
PLUGIN_MANIFESTS: Final = "plugins/*/.claude-plugin/plugin.json"
SUPPORTED_TYPES: Final = frozenset({"json"})
SEMVER: Final = re.compile(
    r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?", re.ASCII
)
SEGMENT: Final = re.compile(r"\.\.?[A-Za-z_][A-Za-z0-9_-]*|\[\*\]")
WILDCARD: Final = "[*]"
RECURSIVE: Final = ".."


class ReleaseConfigError(Exception):
    pass


def load_json(path: Path, label: str) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ReleaseConfigError(f"cannot read {label}: {error}") from error


def as_object(value: object, where: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ReleaseConfigError(f"{where}: expected a JSON object")
    return {str(key): item for key, item in value.items()}


def parse_jsonpath(path: str) -> tuple[str, ...]:
    rest = path[1:] if path.startswith("$") else None
    segments = tuple(SEGMENT.findall(rest or ""))
    if rest is None or not segments or "".join(segments) != rest:
        raise ReleaseConfigError(
            f"jsonpath {path!r} is outside the checked subset: $.key, $..key, [*]"
        )
    return segments


def descendants(node: object) -> Iterator[object]:
    yield node
    if isinstance(node, dict):
        children: list[object] = list(node.values())
    elif isinstance(node, list):
        children = list(node)
    else:
        return
    for child in children:
        yield from descendants(child)


def select(nodes: list[object], segment: str) -> list[object]:
    if segment == WILDCARD:
        return [item for node in nodes if isinstance(node, list) for item in node]
    if segment.startswith(RECURSIVE):
        key = segment[len(RECURSIVE) :]
        return [
            found[key]
            for node in nodes
            for found in descendants(node)
            if isinstance(found, dict) and key in found
        ]
    key = segment[1:]
    return [node[key] for node in nodes if isinstance(node, dict) and key in node]


def evaluate(document: object, path: str) -> list[object]:
    nodes = [document]
    for segment in parse_jsonpath(path):
        nodes = select(nodes, segment)
    return nodes


def current_version(
    name: str, package: dict[str, object], manifest: dict[str, object], where: str
) -> tuple[str, str] | str:
    if name in manifest:
        source, version = "the manifest", manifest[name]
        label = f"{MANIFEST_PATH}: {name}"
    else:
        source, version = "initial-version", package.get(INITIAL_VERSION)
        if version is None:
            return f"{where}: not in {MANIFEST_PATH} and has no {INITIAL_VERSION}"
        label = f"{where}: {INITIAL_VERSION}"
    if not isinstance(version, str) or not SEMVER.fullmatch(version):
        return f"{label} needs a semver version, got {version!r}"
    return source, version


def extra_file_problems(
    base: Path, entry: object, expected: tuple[str, str], where: str
) -> list[str]:
    source, version = expected
    fields = as_object(entry, where)
    kind = fields.get("type")
    path = fields.get("path")
    jsonpath = fields.get("jsonpath")
    if kind not in SUPPORTED_TYPES:
        return [f"{where}: type {kind!r} is not checked; use json"]
    if not isinstance(path, str) or not isinstance(jsonpath, str):
        return [f"{where}: needs a path and a jsonpath string"]
    matches = evaluate(load_json(base / path, path), jsonpath)
    if not matches:
        return [f"{path}: {jsonpath} matches nothing"]
    return [
        f"{path}: {jsonpath} is {value!r}, {source} says {version}"
        for value in matches
        if value != version
    ]


def package_problems(
    root: Path, name: str, raw: object, manifest: dict[str, object]
) -> list[str]:
    where = f"{CONFIG_PATH} packages.{name}"
    package = as_object(raw, where)
    expected = current_version(name, package, manifest, where)
    if isinstance(expected, str):
        return [expected]
    base = root / name
    problems: list[str] = []
    changelog = package.get("changelog-path", DEFAULT_CHANGELOG)
    if not isinstance(changelog, str) or not (base / changelog).is_file():
        problems.append(f"{where}: changelog-path {changelog!r} is not a file")
    extras = package.get("extra-files", [])
    if not isinstance(extras, list):
        return [*problems, f"{where}: extra-files must be a list"]
    for index, entry in enumerate(extras):
        problems.extend(
            extra_file_problems(base, entry, expected, f"{where} extra-files[{index}]")
        )
    return problems


def listed_paths(root: Path, packages: dict[str, object]) -> set[Path]:
    listed: set[Path] = set()
    for name, raw in packages.items():
        extras = as_object(raw, name).get("extra-files", [])
        if not isinstance(extras, list):
            continue
        for entry in extras:
            path = as_object(entry, name).get("path")
            if isinstance(path, str):
                listed.add((root / name / path).resolve())
    return listed


def unlisted_plugin_problems(root: Path, packages: dict[str, object]) -> list[str]:
    listed = listed_paths(root, packages)
    return [
        f"{manifest.relative_to(root).as_posix()}: not in any extra-files list, "
        "so a release leaves its version behind"
        for manifest in sorted(root.glob(PLUGIN_MANIFESTS))
        if manifest.resolve() not in listed
    ]


def findings(root: Path) -> list[str]:
    config = as_object(load_json(root / CONFIG_PATH, CONFIG_PATH), CONFIG_PATH)
    manifest = as_object(load_json(root / MANIFEST_PATH, MANIFEST_PATH), MANIFEST_PATH)
    packages = as_object(config.get("packages"), f"{CONFIG_PATH} packages")
    problems: list[str] = []
    unknown = sorted(set(manifest) - set(packages))
    if unknown:
        problems.append(
            f"{MANIFEST_PATH} lists {unknown}, which {CONFIG_PATH} packages "
            f"{sorted(packages)} do not configure"
        )
    for name, raw in packages.items():
        problems.extend(package_problems(root, name, raw, manifest))
    problems.extend(unlisted_plugin_problems(root, packages))
    return problems


def run(root: Path) -> int:
    try:
        problems = findings(root)
    except ReleaseConfigError as error:
        print(f"FAILED: the release config check could not run: {error}")
        return 1
    if problems:
        print("FAILED: the release-please config disagrees with the repository.")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print("PASSED: every release-please version field matches the current version.")
    return 0


def main() -> int:
    return run(REPO_ROOT)


if __name__ == "__main__":
    sys.exit(main())
