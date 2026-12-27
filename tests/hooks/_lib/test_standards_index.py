from __future__ import annotations

import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "hooks"))

from _lib.standards_index import (  # noqa: E402
    StandardsIndexError,
    generate,
    parse_tags,
    render_item,
    render_scalar,
    rule_paths,
    split_flow_list,
)

TAGS = "---\ntags:\n  security: Threats\n  testing: Tests\n"
LANG_HEAD = '---\npaths:\n  - "**/*.py"\n---\n\n'


def frontmatter(**overrides: str) -> str:
    fields = {
        "id": "STD-0001",
        "name": "alpha",
        "description": "Alpha guidance",
        "kind": "domain",
        "tags": "[security]",
        "core": "null",
        "triggers": '[alpha, "beta, gamma"]',
        "enforced-by": "[]",
        "version": "1.0.0",
    }
    fields.update(overrides)
    body = "\n".join(
        f"{key}: {value}" for key, value in fields.items() if value != "<drop>"
    )
    return f"---\n{body}\n---\n\n# Title\n"


def write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def repo(root: Path, standards: dict[str, str]) -> Path:
    write(root, "rules/tags.yml", TAGS)
    for name, text in standards.items():
        write(root, f"standards/{name}.md", text)
    return root


def errors_of(root: Path) -> str:
    with pytest.raises(StandardsIndexError) as caught:
        generate(root)
    return str(caught.value)


def test_generates_all_three_sections(tmp_path: Path) -> None:
    # Arrange
    write(tmp_path, "rules/found.md", "# Found\n\n**Rule-ID:** RUL-0001\n")
    write(
        tmp_path,
        "rules/lang/python.md",
        LANG_HEAD + "# Python\n\n**Rule-ID:** RUL-0002\n",
    )
    write(tmp_path, "hooks/guard.py", "")
    write(tmp_path, "skills/audit/trust.md", frontmatter(id="STD-0009", name="trust"))
    write(tmp_path, "skills/audit/plain.md", "# Plain\n")
    write(tmp_path, "skills/audit/SKILL.md", frontmatter(id="STD-0010", name="SKILL"))
    write(tmp_path, "standards/README.md", "# Readme\n")
    repo(
        tmp_path,
        {
            "alpha": frontmatter(),
            "found": frontmatter(
                id="RUL-0001",
                name="found",
                kind="rule",
                core="rules/found.md",
                **{"enforced-by": "[hooks/guard.py]"},
            ),
            "python": frontmatter(
                id="RUL-0002", name="python", kind="rule", core="rules/lang/python.md"
            ),
        },
    )

    # Act
    index = yaml.safe_load(generate(tmp_path))

    # Assert
    entry = {"description": "Alpha guidance", "triggers": ["alpha", "beta, gamma"]}
    assert index == {
        "always_loaded": {"found": entry},
        "lang": {"python": {"path": "rules/lang/python.md", **entry}},
        "on_demand": {
            "alpha": {"path": "standards/alpha.md", **entry},
            "found": {"path": "standards/found.md", **entry},
            "python": {"path": "standards/python.md", **entry},
            "trust": {"path": "skills/audit/trust.md", **entry},
        },
    }


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"kind": "other"}, "kind must be rule or domain"),
        ({"id": "STD-1"}, "id must look like"),
        ({"id": "RUL-0001"}, "kind domain needs a STD id"),
        ({"name": "beta"}, "name must equal the file name"),
        ({"description": '""'}, "description is empty"),
        ({"tags": "[]"}, "tags is empty"),
        ({"tags": "[nope]"}, "unknown tag 'nope'"),
        ({"triggers": "[]"}, "triggers is empty"),
        ({"version": "1.0"}, "version must be semver"),
        (
            {"enforced-by": "[hooks/missing.py]"},
            "enforced-by names a missing hooks/missing.py",
        ),
        ({"core": "rules/alpha.md"}, "a domain standard has core: null"),
        ({"version": "<drop>"}, "missing keys ['version']"),
        ({"owner": "someone"}, "unknown keys ['owner']"),
        ({"description": "Changed 2026-10-14"}, "description carries a date"),
        ({"tags": "security"}, "expected a [flow, list]"),
        ({"triggers": '[a, "b]'}, "unterminated quote"),
        ({"triggers": "[a, , b]"}, "empty item"),
        ({"description": '"bad'}, "bad quoted value"),
        ({"core-description": "Alpha core"}, "only a rule has a core-description"),
    ],
)
def test_rejects_an_invalid_field(
    tmp_path: Path, overrides: dict[str, str], message: str
) -> None:
    # Arrange
    repo(tmp_path, {"alpha": frontmatter(**overrides)})

    # Act
    errors = errors_of(tmp_path)

    # Assert
    assert message in errors


def test_core_description_feeds_only_the_core_entries(tmp_path: Path) -> None:
    # Arrange
    write(tmp_path, "rules/found.md", "# Found\n\n**Rule-ID:** RUL-0001\n")
    write(
        tmp_path,
        "rules/lang/python.md",
        LANG_HEAD + "# Python\n\n**Rule-ID:** RUL-0002\n",
    )
    repo(
        tmp_path,
        {
            "found": frontmatter(
                id="RUL-0001",
                name="found",
                kind="rule",
                core="rules/found.md",
                **{"core-description": "Found core"},
            ),
            "python": frontmatter(
                id="RUL-0002",
                name="python",
                kind="rule",
                core="rules/lang/python.md",
                **{"core-description": '"Python core: short"'},
            ),
        },
    )

    # Act
    index = yaml.safe_load(generate(tmp_path))

    # Assert
    assert index["always_loaded"]["found"]["description"] == "Found core"
    assert index["lang"]["python"]["description"] == "Python core: short"
    assert index["on_demand"]["found"]["description"] == "Alpha guidance"
    assert index["on_demand"]["python"]["description"] == "Alpha guidance"


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ('""', "core-description is empty"),
        ("Alpha guidance", "core-description repeats description; drop the key"),
        ("Changed 2026-10-14", "core-description carries a date"),
        ('"bad', "core-description: bad quoted value"),
    ],
)
def test_rejects_an_invalid_core_description(
    tmp_path: Path, value: str, message: str
) -> None:
    # Arrange
    write(tmp_path, "rules/alpha.md", "# Alpha\n\n**Rule-ID:** RUL-0001\n")
    repo(
        tmp_path,
        {
            "alpha": frontmatter(
                id="RUL-0001",
                kind="rule",
                core="rules/alpha.md",
                **{"core-description": value},
            )
        },
    )

    # Act
    errors = errors_of(tmp_path)

    # Assert
    assert message in errors


@pytest.mark.parametrize(
    ("core", "core_text", "message"),
    [
        ("null", None, "a rule needs a core path"),
        ("rules/missing.md", None, "core names a missing rules/missing.md"),
        ("rules/other.md", "**Rule-ID:** RUL-0001\n", "core must be rules/alpha.md"),
        (
            "rules/alpha.md",
            "# Alpha\n",
            "rules/alpha.md: missing the line **Rule-ID:** RUL-0001",
        ),
    ],
)
def test_rejects_a_broken_rule_core(
    tmp_path: Path, core: str, core_text: str | None, message: str
) -> None:
    # Arrange
    if core_text is not None:
        write(tmp_path, core, core_text)
    repo(tmp_path, {"alpha": frontmatter(id="RUL-0001", kind="rule", core=core)})

    # Act
    errors = errors_of(tmp_path)

    # Assert
    assert message in errors


@pytest.mark.parametrize(
    ("core_text", "message"),
    [
        (
            "# Python\n",
            "rules/lang/python.md: a language rule needs paths: frontmatter",
        ),
        (
            "---\nname: python\n---\n",
            "rules/lang/python.md: a language rule needs paths: frontmatter",
        ),
        ("---\npaths:\n---\n", "rules/lang/python.md: paths is empty"),
        (
            "---\npaths:\n  - *.py\n---\n",
            "rules/lang/python.md: malformed paths entry '  - *.py'",
        ),
        (
            '---\npaths:\n  - "src/*.py"\n---\n',
            "rules/lang/python.md: pattern 'src/*.py' must start with **/",
        ),
    ],
)
def test_rejects_a_language_rule_without_valid_paths(
    tmp_path: Path, core_text: str, message: str
) -> None:
    # Arrange
    write(tmp_path, "rules/lang/python.md", core_text + "\n**Rule-ID:** RUL-0001\n")
    repo(
        tmp_path,
        {
            "python": frontmatter(
                id="RUL-0001", name="python", kind="rule", core="rules/lang/python.md"
            )
        },
    )

    # Act
    errors = errors_of(tmp_path)

    # Assert
    assert message in errors


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            '---\npaths:\n  - "**/*.py"\n  - "**/uv.lock"\n---\n# P\n',
            ("**/*.py", "**/uv.lock"),
        ),
        ("# No frontmatter\n", ()),
        ("---\nname: x\n---\n", ()),
    ],
)
def test_reads_rule_paths(text: str, expected: tuple[str, ...]) -> None:
    # Act
    paths = rule_paths(text)

    # Assert
    assert paths == expected


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("# No frontmatter\n", "missing frontmatter"),
        ("---\nid: STD-0001\n", "missing frontmatter"),
        ("---\nid STD-0001\n---\n", "malformed frontmatter line"),
        ("---\nid: STD-0001\nid: STD-0002\n---\n", "duplicate key 'id'"),
    ],
)
def test_rejects_a_malformed_block(tmp_path: Path, text: str, message: str) -> None:
    # Arrange
    repo(tmp_path, {"alpha": text})

    # Act
    errors = errors_of(tmp_path)

    # Assert
    assert message in errors


def test_rejects_duplicate_ids_and_names(tmp_path: Path) -> None:
    # Arrange
    repo(tmp_path, {"alpha": frontmatter()})
    write(tmp_path, "skills/x/alpha.md", frontmatter())

    # Act
    errors = errors_of(tmp_path)

    # Assert
    assert "duplicate id 'STD-0001'" in errors
    assert "duplicate name 'alpha'" in errors


def test_rejects_an_empty_tag_list_file() -> None:
    # Arrange
    text = "---\ntags:\nother:\n  x: y\n"

    # Act
    with pytest.raises(StandardsIndexError) as caught:
        parse_tags(text)

    # Assert
    assert "no tags defined" in str(caught.value)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("[]", ()),
        ('[a, "b, c", "d \\" e"]', ("a", "b, c", 'd " e')),
    ],
)
def test_splits_flow_lists(raw: str, expected: tuple[str, ...]) -> None:
    # Arrange
    where = "x"

    # Act
    result = split_flow_list(raw, where)

    # Assert
    assert result == expected


@pytest.mark.parametrize(
    ("item", "expected"),
    [
        ("mkdir -p", "mkdir -p"),
        ("on", '"on"'),
        ("1.0", '"1.0"'),
        ("a:b", '"a:b"'),
        ("Upper", '"Upper"'),
    ],
)
def test_renders_items_safely(item: str, expected: str) -> None:
    # Arrange
    value = item

    # Act
    result = render_item(value)

    # Assert
    assert result == expected
    assert yaml.safe_load(f"[{result}]") == [item]


@pytest.mark.parametrize(
    ("value", "quoted"),
    [
        ("Plain text, with commas", False),
        ("Two tiers: rules", True),
        ("Ends with:", True),
        ("Hash # inside", True),
        ("[starts with bracket", True),
    ],
)
def test_renders_scalars_safely(value: str, quoted: bool) -> None:
    # Arrange
    text = value

    # Act
    result = render_scalar(text)

    # Assert
    assert result.startswith('"') is quoted
    assert yaml.safe_load(f"k: {result}") == {"k": value}
