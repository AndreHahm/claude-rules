from __future__ import annotations

import ast
import json
import posixpath
import shlex
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final

sys.path.insert(0, str(Path(__file__).resolve().parent))

from plugin_pack_sources import (  # noqa: E402
    LIB,
    REPO_ROOT,
    RUNTIME_MODULES,
    PackSpec,
    calls_function,
    cited_targets,
    data_files,
    import_closure,
    linked_files,
    markdown_links,
    placeholder_targets,
    relative_target,
    script_closure,
    skill_files,
    string_constants,
    tool_targets,
)

sys.path.insert(0, str(REPO_ROOT / "hooks"))

from _lib.config_root import GITHUB_BLOB, GITHUB_SLUG  # noqa: E402
from _lib.pack_rules import render  # noqa: E402

GITHUB_TREE: Final = f"https://github.com/{GITHUB_SLUG}/tree/main/"
PART_BUDGET: Final = 9_500
PATH_ALLOWANCE: Final = "/" + "p" * 199
PLUGIN_ROOT: Final = "${CLAUDE_PLUGIN_ROOT}"
LAUNCHER: Final = f"{PLUGIN_ROOT}/hooks/_lib/pack_launch.py"
INJECTOR: Final = f"{PLUGIN_ROOT}/hooks/_lib/pack_rules.py"
SETUP_HOOKS: Final = "~/.claude/hooks/"
BYPASS_SOURCE: Final = "scripts/bypass.py"
BYPASS_BIN: Final = "bin/claude-rules-bypass"
EXECUTABLE: Final = 0o755
REGULAR: Final = 0o644
README_START: Final = "<!-- BEGIN GENERATED: install -->"
README_END: Final = "<!-- END GENERATED: install -->"
PACK_RUNTIME: Final = frozenset(RUNTIME_MODULES)
PASSED_KEYS: Final = ("if", "timeout")
PACK_OWNED: Final = frozenset({"README.md"})
SCANNED_FOLDERS: Final = frozenset(
    {".claude-plugin", "agents", "commands", "output-styles", "skills"}
)


@dataclass(frozen=True, slots=True)
class GeneratedFile:
    data: bytes
    mode: int


@dataclass(slots=True)
class PackBuild:
    name: str
    files: dict[str, GeneratedFile] = field(default_factory=dict)
    code: set[str] = field(default_factory=set)
    inactive: list[str] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class Context:
    root: Path
    tracked: frozenset[str]
    settings: Mapping[str, object]
    marketplace: str


@dataclass(frozen=True, slots=True)
class LaunchEntry:
    script: str
    hook: dict[str, object]


def is_pack_owned(path: str) -> bool:
    return path in PACK_OWNED or path.startswith(".claude-plugin/")


def ships_as_reference(path: str) -> bool:
    folder, slash, _rest = path.partition("/")
    return bool(slash) and folder not in SCANNED_FOLDERS


def _read(ctx: Context, path: str) -> str:
    return (ctx.root / path).read_text(encoding="utf-8")


def _mode(ctx: Context, path: str) -> int:
    return EXECUTABLE if (ctx.root / path).stat().st_mode & 0o111 else REGULAR


def listed_documents(ctx: Context, spec: PackSpec) -> list[str]:
    skills = [f for skill in spec.skills for f in skill_files(ctx.tracked, skill)]
    plain = [*spec.rules, *spec.standards, *spec.agents]
    return [*(p for p in plain if p in ctx.tracked), *skills]


def missing_listed(ctx: Context, spec: PackSpec) -> list[str]:
    plain = [*spec.rules, *spec.standards, *spec.agents, *spec.hooks]
    missing = [path for path in plain if path not in ctx.tracked]
    empty = [skill for skill in spec.skills if not skill_files(ctx.tracked, skill)]
    return [f"{spec.name}: listed file {p} does not exist" for p in [*missing, *empty]]


def _python_sources(ctx: Context, paths: Iterable[str]) -> dict[str, str]:
    return {path: _read(ctx, path) for path in paths if path.endswith(".py")}


def bin_files(modules: Mapping[str, str]) -> dict[str, str]:
    sources = modules.values()
    bypass = f"{LIB}/output.py" in modules or any(
        calls_function(source, "bypass_command") for source in sources
    )
    bins = {BYPASS_BIN: BYPASS_SOURCE} if bypass else {}
    tools = set().union(*(tool_targets(source) for source in sources))
    return {**bins, **{f"bin/{name}": f"tools/{name}.py" for name in sorted(tools)}}


def code_files(ctx: Context, spec: PackSpec, build: PackBuild) -> dict[str, str]:
    shipped, missing = import_closure(ctx.root, [*spec.hooks, *RUNTIME_MODULES])
    wanted = bin_files(_python_sources(ctx, shipped))
    bins = {name: src for name, src in wanted.items() if (ctx.root / src).is_file()}
    missing |= {src for src in wanted.values() if src not in bins.values()}
    extra, more_missing = import_closure(ctx.root, sorted(bins.values()))
    shipped |= {path for path in extra if path.startswith(f"{LIB}/")}
    build.problems.extend(
        f"{spec.name}: import target {path} does not exist"
        for path in sorted(missing | more_missing)
    )
    modules = _python_sources(ctx, shipped)
    constants = set().union(*(string_constants(s) for s in modules.values()))
    copies = {path: path for path in shipped | data_files(ctx.tracked, constants)}
    return {**copies, **bins}


def reference_files(ctx: Context, spec: PackSpec, code: Iterable[str]) -> set[str]:
    found: set[str] = set()
    for path in code:
        text = _read(ctx, path)
        found |= placeholder_targets(text)
        found |= cited_targets(text) if path.endswith(".py") else set()
    for document in listed_documents(ctx, spec):
        if document.endswith(".md"):
            found |= linked_files(document, _read(ctx, document), ctx.tracked)
    return found


def _ships_under(directory: str, shipped: set[str]) -> bool:
    prefix = directory.rstrip("/") + "/"
    return any(path.startswith(prefix) for path in shipped)


def rewrite_links(
    document: str, text: str, shipped: set[str], tracked: frozenset[str]
) -> str:
    lines = text.split("\n")
    for number, link in reversed(markdown_links(text)):
        resolved = relative_target(document, link.url)
        if resolved is None or resolved[0].startswith("../") or resolved[0] in shipped:
            continue
        if _ships_under(resolved[0], shipped):
            continue
        target, fragment = resolved
        base = GITHUB_BLOB if target in tracked else GITHUB_TREE
        line = lines[number - 1]
        lines[number - 1] = (
            f"{line[: link.start]}{base}{target}{fragment}{line[link.end :]}"
        )
    return "\n".join(lines)


def copy_documents(ctx: Context, paths: Iterable[str], build: PackBuild) -> None:
    shipped = set(paths)
    for path in sorted(shipped):
        raw = (ctx.root / path).read_bytes()
        if path.endswith(".md"):
            text = rewrite_links(path, raw.decode("utf-8"), shipped, ctx.tracked)
            raw = text.encode("utf-8")
        build.files[path] = GeneratedFile(raw, _mode(ctx, path))


def rule_parts(rules: Sequence[tuple[str, str]], build: PackBuild) -> list[list[str]]:
    ordered = sorted(rules, key=lambda item: posixpath.dirname(item[0]))
    parts: list[list[tuple[str, str]]] = []
    for item in ordered:
        if parts and len(render(PATH_ALLOWANCE, [*parts[-1], item])) <= PART_BUDGET:
            parts[-1].append(item)
            continue
        if len(render(PATH_ALLOWANCE, [item])) > PART_BUDGET:
            build.problems.append(
                f"{build.name}: {item[0]} alone exceeds the rule part cap"
            )
        parts.append([item])
    return [[path for path, _text in part] for part in parts]


def launch_entry(event: str, matcher: str, entry: object) -> LaunchEntry | None:
    if not isinstance(entry, dict):
        return None
    command = entry.get("command")
    words = shlex.split(command) if isinstance(command, str) else []
    if len(words) < 2 or words[0] != "python3" or not words[1].startswith(SETUP_HOOKS):
        return None
    script = posixpath.basename(words[1])
    hook: dict[str, object] = {
        "type": "command",
        "command": "python3",
        "args": [LAUNCHER, event, matcher, script, *words[2:]],
    }
    hook.update({key: entry[key] for key in PASSED_KEYS if key in entry})
    return LaunchEntry(script, hook)


def _group(
    event: str, group: object, scripts: set[str]
) -> tuple[dict[str, object] | None, set[str]]:
    if not isinstance(group, dict) or not isinstance(group.get("hooks"), list):
        return None, set()
    matcher = group.get("matcher")
    entries = (launch_entry(event, str(matcher or ""), e) for e in group["hooks"])
    mine = [e for e in entries if e is not None and e.script in scripts]
    if not mine:
        return None, set()
    head = {"matcher": matcher} if matcher is not None else {}
    return {**head, "hooks": [e.hook for e in mine]}, {e.script for e in mine}


def _rule_groups(part_count: int) -> list[dict[str, object]]:
    return [
        {
            "hooks": [
                {"type": "command", "command": "python3", "args": [INJECTOR, str(n)]}
            ]
        }
        for n in range(1, part_count + 1)
    ]


def hooks_config(
    ctx: Context, spec: PackSpec, part_count: int, build: PackBuild
) -> dict[str, object]:
    scripts = {posixpath.basename(path) for path in spec.hooks}
    events: dict[str, list[dict[str, object]]] = {}
    if part_count:
        events["SessionStart"] = _rule_groups(part_count)
    wired: set[str] = set()
    settings_hooks = ctx.settings.get("hooks")
    for event, groups in (
        settings_hooks.items() if isinstance(settings_hooks, dict) else ()
    ):
        for group in groups if isinstance(groups, list) else ():
            built, names = _group(event, group, scripts)
            if built is not None:
                events.setdefault(event, []).append(built)
                wired |= names
    build.problems.extend(
        f"{spec.name}: hook {s} has no settings.json entry"
        for s in sorted(scripts - wired)
    )
    return {"hooks": events}


def _is_repo_reach(node: ast.AST, floor: int) -> bool:
    if not (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute)):
        return False
    index = node.slice.value if isinstance(node.slice, ast.Constant) else None
    if node.value.attr != "parents" or not isinstance(index, int) or index < floor:
        return False
    return "__file__" in ast.unparse(node.value)


def reaches_repo(source: str, in_lib: bool) -> bool:
    floor = 2 if in_lib else 1
    return any(_is_repo_reach(node, floor) for node in ast.walk(ast.parse(source)))


def _hook_notes(ctx: Context, hook: str, env_keys: set[str]) -> list[str]:
    closure, _missing = import_closure(ctx.root, [hook])
    sources = _python_sources(ctx, closure)
    constants = set().union(*(string_constants(s) for s in sources.values()))
    link = f"[`{hook}`]({hook})"
    notes = [
        f"{link} reads `{key}`, which only the setup's [`settings.json`](../../settings.json) sets."
        for key in sorted(env_keys & constants)
    ]
    if any(
        reaches_repo(source, path.startswith(f"{LIB}/"))
        for path, source in sources.items()
        if path not in PACK_RUNTIME
    ):
        notes.append(
            f"{link} finds files outside [`hooks/`](hooks/) through its own location."
        )
    return notes


def inactive_hooks(ctx: Context, spec: PackSpec) -> list[str]:
    env = ctx.settings.get("env")
    env_keys = set(env) if isinstance(env, dict) else set()
    return [
        note
        for hook in spec.hooks
        if hook in ctx.tracked
        for note in _hook_notes(ctx, hook, env_keys)
    ]


def readme_block(spec: PackSpec, marketplace: str, inactive: Sequence[str]) -> str:
    lines = [
        README_START,
        "## Install",
        "",
        "```text",
        f"/plugin marketplace add {GITHUB_SLUG}",
        f"/plugin install {spec.name}@{marketplace}",
        "```",
    ]
    if inactive:
        lines += [
            "",
            "These hooks need the full setup and stay inactive in this pack:",
            "",
        ]
        lines += [f"- {note}" for note in inactive]
    return "\n".join([*lines, README_END])


def json_file(data: object) -> GeneratedFile:
    return GeneratedFile((json.dumps(data, indent=2) + "\n").encode("utf-8"), REGULAR)


def build_pack(ctx: Context, spec: PackSpec) -> PackBuild:
    build = PackBuild(spec.name)
    build.problems.extend(missing_listed(ctx, spec))
    code = code_files(ctx, spec, build)
    build.code = {target for target in code if target.endswith(".py")}
    for target, source in code.items():
        mode = EXECUTABLE if target.startswith("bin/") else _mode(ctx, source)
        build.files[target] = GeneratedFile((ctx.root / source).read_bytes(), mode)
    cited = reference_files(ctx, spec, code.values())
    build.problems.extend(
        f"{spec.name}: cited target {p} does not exist"
        for p in sorted(cited - ctx.tracked)
    )
    references = {p for p in cited & ctx.tracked if ships_as_reference(p)}
    references |= script_closure(ctx.root, ctx.tracked, sorted(references))
    copy_documents(ctx, {*listed_documents(ctx, spec), *references}, build)
    rules = [(p, _read(ctx, p)) for p in spec.rules if p in ctx.tracked]
    parts = rule_parts(rules, build)
    if parts:
        numbered = {str(n): part for n, part in enumerate(parts, 1)}
        build.files["rules/parts.json"] = json_file({"parts": numbered})
    build.files["hooks/hooks.json"] = json_file(
        hooks_config(ctx, spec, len(parts), build)
    )
    build.inactive = inactive_hooks(ctx, spec)
    return build
