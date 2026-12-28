#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Final

sys.path.insert(0, str(Path(__file__).resolve().parent))

from plugin_pack_build import (  # noqa: E402
    README_END,
    README_START,
    Context,
    GeneratedFile,
    PackBuild,
    build_pack,
    is_pack_owned,
    ships_as_reference,
    readme_block,
)
from plugin_pack_sources import (  # noqa: E402
    REPO_ROOT,
    PackSourceError,
    cited_targets,
    load_manifest,
    markdown_links,
    pack_spec,
    relative_target,
    tool_targets,
    tracked_files,
)

PLUGINS: Final = "plugins"
MANIFEST_KEYS: Final = frozenset(
    {
        "$schema",
        "name",
        "version",
        "description",
        "author",
        "icon",
        "network",
        "metadata",
    }
)
SIZE_LIMIT: Final = 8 * 1024 * 1024
CACHE_PARTS: Final = ("__pycache__",)


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate every plugin pack under plugins/ from the repository.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Fail when a committed pack differs from a fresh generate, and write nothing.",
    )
    return parser.parse_args(argv)


def pack_dirs(root: Path) -> list[Path]:
    return sorted(
        p.parent.parent for p in (root / PLUGINS).glob("*/.claude-plugin/plugin.json")
    )


def context(root: Path) -> Context:
    settings = json.loads((root / "settings.json").read_text(encoding="utf-8"))
    marketplace = json.loads(
        (root / ".claude-plugin" / "marketplace.json").read_text("utf-8")
    )
    return Context(root, tracked_files(root), settings, str(marketplace["name"]))


def manifest_problems(name: str, manifest: Mapping[str, object]) -> list[str]:
    unknown = sorted(set(manifest) - MANIFEST_KEYS)
    return [f"{name}: plugin.json key {key!r} is not allowed" for key in unknown]


def readme_text(current: str, block: str) -> str:
    start, end = current.find(README_START), current.find(README_END)
    if start != -1 and end > start:
        return current[:start] + block + current[end + len(README_END) :]
    heading = current.find("\n## ")
    if heading == -1:
        return current.rstrip("\n") + "\n\n" + block + "\n"
    return current[: heading + 1] + block + "\n\n" + current[heading + 1 :]


def disk_files(pack: Path) -> Iterator[str]:
    for path in sorted(pack.rglob("*")):
        relative = path.relative_to(pack).as_posix()
        if (
            path.is_file()
            and not is_pack_owned(relative)
            and not set(CACHE_PARTS) & set(path.parts)
        ):
            yield relative


def tree_differences(pack: Path, expected: Mapping[str, GeneratedFile]) -> list[str]:
    actual = set(disk_files(pack))
    found = [
        f"{pack.name}: unexpected file {p}" for p in sorted(actual - set(expected))
    ]
    found += [f"{pack.name}: missing file {p}" for p in sorted(set(expected) - actual)]
    for path in sorted(actual & set(expected)):
        target = pack / path
        if target.read_bytes() != expected[path].data:
            found.append(f"{pack.name}: {path} differs from a fresh generate")
        elif target.stat().st_mode & 0o111 != expected[path].mode & 0o111:
            found.append(f"{pack.name}: {path} has the wrong executable bit")
    return found


def _escaping_links(
    name: str, path: str, text: str, shipped: set[str]
) -> Iterator[str]:
    for number, link in markdown_links(text):
        resolved = relative_target(path, link.url)
        if resolved is None:
            continue
        target = resolved[0]
        inside = target in shipped or any(
            p.startswith(target.rstrip("/") + "/") for p in shipped
        )
        if not inside:
            yield f"{name}: {path}:{number} links {link.url}, which leaves the pack"


def structure_problems(build: PackBuild) -> list[str]:
    shipped = set(build.files) | {"README.md"}
    found: list[str] = []
    for path, generated in sorted(build.files.items()):
        if path.endswith(".md"):
            found += _escaping_links(
                build.name, path, generated.data.decode("utf-8"), shipped
            )
        if path in build.code:
            source = generated.data.decode("utf-8")
            unshipped = {
                t for t in cited_targets(source) - shipped if ships_as_reference(t)
            }
            found += [
                f"{build.name}: {path} cites {t}, which the pack does not ship"
                for t in sorted(unshipped)
            ]
            found += [
                f"{build.name}: {path} calls tool {t}, which the pack does not ship"
                for t in sorted(tool_targets(source))
                if f"bin/{t}" not in shipped
            ]
    return found


def tracked_caches(tracked: frozenset[str]) -> list[str]:
    return [
        f"cache file {path} is tracked under {PLUGINS}/"
        for path in sorted(tracked)
        if path.startswith(f"{PLUGINS}/")
        and ("__pycache__/" in path or path.endswith(".pyc"))
    ]


def shared_rules(rules_by_pack: Sequence[tuple[str, Sequence[str]]]) -> list[str]:
    owners: dict[str, list[str]] = {}
    for name, rules in rules_by_pack:
        for rule in rules:
            owners.setdefault(rule, []).append(name)
    return [
        f"rule {rule} is injected by more than one pack: {', '.join(names)}"
        for rule, names in sorted(owners.items())
        if len(names) > 1
    ]


def write_pack(pack: Path, build: PackBuild) -> None:
    for stale in set(disk_files(pack)) - set(build.files):
        (pack / stale).unlink()
    for path, generated in sorted(build.files.items()):
        target = pack / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.is_file() or target.read_bytes() != generated.data:
            target.write_bytes(generated.data)
        target.chmod(generated.mode)
    for directory in sorted((p for p in pack.rglob("*") if p.is_dir()), reverse=True):
        if not any(directory.iterdir()):
            directory.rmdir()


def _pack_result(
    ctx: Context, pack: Path, check: bool
) -> tuple[list[str], int, tuple[str, tuple[str, ...]]]:
    manifest = load_manifest(pack)
    spec = pack_spec(manifest)
    build = build_pack(ctx, spec)
    problems = [
        *manifest_problems(spec.name, manifest),
        *build.problems,
        *structure_problems(build),
    ]
    readme = pack / "README.md"
    current = (
        readme.read_text(encoding="utf-8") if readme.is_file() else f"# {spec.name}\n"
    )
    wanted = readme_text(current, readme_block(spec, ctx.marketplace, build.inactive))
    if check:
        problems += tree_differences(pack, build.files)
        problems += (
            [f"{spec.name}: README.md install block is stale"]
            if wanted != current
            else []
        )
    else:
        write_pack(pack, build)
        readme.write_text(wanted, encoding="utf-8")
    for note in build.inactive:
        print(f"{spec.name}: inactive hook: {note}")
    size = sum(len(f.data) for f in build.files.values())
    return problems, size, (spec.name, spec.rules)


def run(root: Path, check: bool) -> int:
    try:
        ctx = context(root)
        results = [_pack_result(ctx, pack, check) for pack in pack_dirs(root)]
    except (PackSourceError, OSError, ValueError, KeyError) as error:
        print(f"FAILED: cannot generate plugin packs: {error}")
        return 1
    problems = [
        *tracked_caches(ctx.tracked),
        *(p for found, _size, _rules in results for p in found),
        *shared_rules([rules for _found, _size, rules in results]),
    ]
    total = sum(size for _found, size, _rules in results)
    print(f"plugin packs: {len(results)}, {total} bytes generated")
    if total > SIZE_LIMIT:
        problems.append(f"generated packs total {total} bytes, over {SIZE_LIMIT}")
    for problem in problems:
        print(f"FAILED: {problem}")
    if problems:
        return 1
    print(
        "PASSED: plugin packs match the repository."
        if check
        else "UPDATED: plugin packs generated."
    )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    return run(REPO_ROOT, parse_args(argv).check)


if __name__ == "__main__":
    os.umask(0o022)
    sys.exit(main())
