from __future__ import annotations

import ast
import json
import re
from collections.abc import Iterator
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
HOOKS = REPO_ROOT / "hooks"

PREFIXED = re.compile(
    r"~/\.claude/(?:(?:rules|standards|checklists|tools)/|CLAUDE\.md)"
)
BARE = re.compile(r"(?<![\w/.~-])(?:rules|standards|checklists)/")
PATH_MATCHING_MODULES = frozenset(
    {
        "_lib/checklist_index.py",
        "_lib/standards_index.py",
        "_lib/markdown_link_detector.py",
        "_lib/internal_config_leakage_patterns.py",
        "rule-index-sync.py",
    }
)


def _resolver_arguments(tree: ast.AST) -> set[int]:
    return {
        id(argument)
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "cited"
        for argument in node.args
    }


def _python_strings(path: Path) -> Iterator[tuple[int, str, bool]]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    allowed = _resolver_arguments(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            yield node.lineno, node.value, id(node) in allowed


def _json_strings(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _json_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _json_strings(item)


def _violations() -> list[str]:
    found: list[str] = []
    for path in sorted(HOOKS.rglob("*.py")):
        relative = path.relative_to(HOOKS).as_posix()
        if "__pycache__" in path.parts:
            continue
        for line, text, via_resolver in _python_strings(path):
            if PREFIXED.search(text):
                found.append(f"hooks/{relative}:{line} cites a literal ~/.claude path")
            elif (
                BARE.search(text)
                and not via_resolver
                and relative not in PATH_MATCHING_MODULES
            ):
                found.append(
                    f"hooks/{relative}:{line} cites a bare path outside cited()"
                )
    for path in sorted((HOOKS / "i18n").glob("*.json")):
        bundle = json.loads(path.read_text(encoding="utf-8"))
        found.extend(
            f"hooks/i18n/{path.name} cites a literal path instead of {{rule_root}}"
            for text in _json_strings(bundle)
            if PREFIXED.search(text) or BARE.search(text)
        )
    return found


def test_hooks_cite_rules_only_through_the_resolver() -> None:
    # Arrange
    expected: list[str] = []

    # Act
    found = _violations()

    # Assert
    assert found == expected


def test_the_guard_patterns_catch_both_citation_forms() -> None:
    # Arrange
    samples = (
        "Rule: ~/.claude/rules/testing.md",
        "See ~/.claude/tools/test-isolation-proof.py",
        "Rule: ~/.claude/CLAUDE.md",
        "See: standards/git-identity.md",
    )

    # Act
    caught = [bool(PREFIXED.search(s) or BARE.search(s)) for s in samples]

    # Assert
    assert caught == [True, True, True, True]


def test_the_guard_patterns_skip_resolved_and_placeholder_forms() -> None:
    # Arrange
    samples = (
        "{rule_root}/rules/code-style.md",
        "~/.claude/hooks/foo.py",
        "/repo/standards/testing.md",
    )

    # Act
    caught = [bool(PREFIXED.search(s) or BARE.search(s)) for s in samples]

    # Assert
    assert caught == [False, False, False]
