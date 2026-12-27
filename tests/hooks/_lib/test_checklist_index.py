from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "hooks"))

from _helpers.checklist_tree_support import (  # noqa: E402
    ALPHA_CATEGORIES,
    DROP,
    README,
    alpha,
    beta,
    body,
    category,
    frontmatter,
    tree,
    write,
)
from _lib.checklist_index import (  # noqa: E402
    ChecklistIndexError,
    checklist_paths,
    generate,
    load_checklists,
    splice,
)
from _lib.standards_index import StandardsIndexError  # noqa: E402


def errors_of(root: Path) -> str:
    with pytest.raises(StandardsIndexError) as caught:
        generate(root)
    return str(caught.value)


def test_lists_only_prefixed_documents_in_sorted_order(tmp_path: Path) -> None:
    # Arrange
    root = tree(tmp_path)
    write(root, "checklists/notes.md", "# Notes\n")

    # Act
    paths = checklist_paths(root)

    # Assert
    assert paths == ["checklists/checklist-alpha.md", "checklists/checklist-beta.md"]


def test_loads_a_valid_tree(tmp_path: Path) -> None:
    # Arrange
    root = tree(tmp_path)

    # Act
    checklists = load_checklists(root)

    # Assert
    assert [(c.name, [h.number for h in c.headings]) for c in checklists] == [
        ("checklist-alpha", [1, 2]),
        ("checklist-beta", [3]),
    ]


def test_generates_routing_tables_between_the_markers(tmp_path: Path) -> None:
    # Arrange
    root = tree(tmp_path)
    write(
        root,
        "checklists/checklist-gamma.md",
        frontmatter(
            id="CHK-0003",
            name="checklist-gamma",
            description="Gamma",
            categories="[5]",
            scopes="[]",
            always_load="true",
        )
        + "\n"
        + body(category(5, "Five"), title="Gamma Checklist", verification="Run it.\n"),
    )
    write(root, "checklists/retired.yml", "---\nretired:\n  4: 5\n")

    # Act
    text = generate(root)

    # Assert
    assert text.startswith("# Checklists\n\nRoutes reviews to documents.\n\n")
    assert text.endswith("<!-- checklist-index:end -->\n")
    assert (
        "| [`checklist-alpha.md`](checklist-alpha.md) | 1, 2 | `tests` | alpha "
        "| Alpha concerns, beta concerns |" in text
    )
    assert "| [`checklist-gamma.md`](checklist-gamma.md) | 5 | all changes |" in text
    assert "- [`checklist-gamma.md`](checklist-gamma.md): Gamma" in text
    assert "| `auth` | Auth code | [`checklist-beta.md`](checklist-beta.md) |" in text
    assert (
        "| 4 | Retired, merged into 5. Five | [`checklist-gamma.md`](checklist-gamma.md) |"
        in text
    )
    assert "| 3 | Three | [`checklist-beta.md`](checklist-beta.md) |" in text


def test_no_document_fails_closed(tmp_path: Path) -> None:
    # Arrange
    root = tree(tmp_path, {})

    # Act
    errors = errors_of(root)

    # Assert
    assert errors == "no checklist document matches checklists/checklist-*.md"


@pytest.mark.parametrize("missing", ["checklists/scopes.yml", "checklists/README.md"])
def test_a_missing_support_file_fails(tmp_path: Path, missing: str) -> None:
    # Arrange
    root = tree(tmp_path)
    (root / missing).unlink()

    # Act
    errors = errors_of(root)

    # Assert
    assert errors == f"{missing}: not found"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("# No frontmatter\n", "checklist-alpha.md: missing frontmatter"),
        (frontmatter(version=DROP), "missing keys ['version']"),
        (frontmatter(extra="x"), "unknown keys ['extra']"),
        (
            "---\nname: checklist-alpha\nid: CHK-0001\n"
            + frontmatter().split("\n", 3)[3],
            "frontmatter keys must be in order",
        ),
        (frontmatter(description="Added 2026-01-01"), "description carries a date"),
        (frontmatter(triggers="alpha"), "expected a [flow, list]"),
    ],
)
def test_frontmatter_that_cannot_be_read_is_rejected(
    tmp_path: Path, text: str, expected: str
) -> None:
    # Arrange
    root = tree(tmp_path, {"checklist-alpha": text, "checklist-beta": beta()})

    # Act
    errors = errors_of(root)

    # Assert
    assert expected in errors


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        ({"id": "STD-0001"}, "id must look like CHK-0001, got 'STD-0001'"),
        ({"name": "checklist-other"}, "name must equal the file name"),
        ({"description": '""'}, "description is empty"),
        ({"categories": "[1, x]"}, "categories must be positive integers, got ['x']"),
        ({"categories": "[]"}, "categories is empty"),
        ({"categories": "[2, 1]"}, "categories must be ascending without repeats"),
        ({"categories": "[1]"}, "categories [1] differ from the headings [1, 2]"),
        ({"always-load": "yes"}, "always-load must be true or false, got 'yes'"),
        ({"scopes": "[]"}, "scopes is empty and always-load is not true"),
        ({"scopes": "[tests, nope]"}, "unknown scope 'nope'"),
        ({"triggers": "[]"}, "triggers is empty"),
        ({"tags": "[]"}, "tags is empty"),
        ({"tags": "[nope]"}, "unknown tag 'nope'"),
        (
            {"enforced-by": "[hooks/missing.py]"},
            "enforced-by names a missing hooks/missing.py",
        ),
        ({"version": "1.0"}, "version must be semver, got '1.0'"),
    ],
)
def test_invalid_frontmatter_values_are_rejected(
    tmp_path: Path, overrides: dict[str, str], expected: str
) -> None:
    # Arrange
    root = tree(
        tmp_path, {"checklist-alpha": alpha(**overrides), "checklist-beta": beta()}
    )

    # Act
    errors = errors_of(root)

    # Assert
    assert expected in errors


def test_more_than_five_categories_in_one_document_fail(tmp_path: Path) -> None:
    # Arrange
    six = "\n".join(category(n, f"C{n}") for n in range(1, 7))
    text = frontmatter(categories="[1, 2, 3, 4, 5, 6]") + "\n" + body(six)
    root = tree(tmp_path, {"checklist-alpha": text})

    # Act
    errors = errors_of(root)

    # Assert
    assert "holds 6 categories, the limit is 5" in errors


def test_a_name_without_the_prefix_is_rejected(tmp_path: Path) -> None:
    # Arrange
    root = tree(tmp_path, {})
    write(root, "checklists/checklist-alpha.md", alpha(name="alpha"))

    # Act
    errors = errors_of(root)

    # Assert
    assert "name must equal the file name and start with 'checklist-'" in errors


def test_an_enforced_by_path_that_exists_passes(tmp_path: Path) -> None:
    # Arrange
    root = tree(tmp_path)
    write(root, "hooks/real.py", "")
    write(root, "checklists/checklist-alpha.md", alpha(enforced_by="[hooks/real.py]"))

    # Act
    checklists = load_checklists(root)

    # Assert
    assert checklists[0].enforced_by == ("hooks/real.py",)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            body(ALPHA_CATEGORIES, title="Wrong Words"),
            "the heading lacks the name words ['alpha']",
        ),
        (
            body(ALPHA_CATEGORIES).replace("# Alpha Checklist\n", "Intro\n"),
            "the top-level heading must follow the frontmatter",
        ),
        (body(ALPHA_CATEGORIES, purpose=""), "a purpose line must follow the heading"),
        (
            body(ALPHA_CATEGORIES).replace("## Neighbours\n\nNone.\n", ""),
            "sections must be ['How to Apply', 'Categories', 'Neighbours', 'Related Standards']",
        ),
        (
            body(ALPHA_CATEGORIES).replace("## How to Apply", "## Usage"),
            "found ['Usage', 'Categories', 'Neighbours', 'Related Standards']",
        ),
        (
            body(ALPHA_CATEGORIES, verification=""),
            "optional section 'Verification' is empty; delete it",
        ),
        (
            body(ALPHA_CATEGORIES).replace("None.\n", "### 9. Stray\n"),
            "category heading outside Categories: '### 9. Stray'",
        ),
        (
            body("Stray prose.\n\n" + ALPHA_CATEGORIES),
            "text before the first category: 'Stray prose.'",
        ),
        (
            body(ALPHA_CATEGORIES + "### Untitled\n"),
            "malformed category heading '### Untitled'",
        ),
        (
            body(ALPHA_CATEGORIES.replace("- [ ] c", "Only prose.")),
            "category 2 has no checklist item",
        ),
        (
            body(
                ALPHA_CATEGORIES.replace("- [ ] c", "- [ ] c\n\n**Applies when:** late")
            ),
            "category 2: one **Applies when:** line, first in the category",
        ),
        (
            body(
                ALPHA_CATEGORIES.replace("- [ ] c", "**Reference:** early\n\n- [ ] c")
            ),
            "category 2: one **Reference:** line, last in the category",
        ),
    ],
)
def test_document_structure_is_enforced(
    tmp_path: Path, text: str, expected: str
) -> None:
    # Arrange
    root = tree(
        tmp_path,
        {"checklist-alpha": frontmatter() + "\n" + text, "checklist-beta": beta()},
    )

    # Act
    errors = errors_of(root)

    # Assert
    assert expected in errors


def test_an_optional_section_with_content_passes(tmp_path: Path) -> None:
    # Arrange
    text = frontmatter() + "\n" + body(ALPHA_CATEGORIES, verification="Run it.\n")
    root = tree(tmp_path, {"checklist-alpha": text, "checklist-beta": beta()})

    # Act
    checklists = load_checklists(root)

    # Assert
    assert checklists[0].structure_errors == ()


def test_ids_are_unique_across_documents(tmp_path: Path) -> None:
    # Arrange
    root = tree(
        tmp_path, {"checklist-alpha": alpha(), "checklist-beta": beta(id="CHK-0001")}
    )

    # Act
    errors = errors_of(root)

    # Assert
    assert "duplicate id 'CHK-0001'" in errors


def test_a_category_number_in_two_documents_fails(tmp_path: Path) -> None:
    # Arrange
    text = (
        frontmatter(
            id="CHK-0002", name="checklist-beta", categories="[2, 3]", scopes="[auth]"
        )
        + "\n"
        + body(category(2, "Again") + "\n" + category(3, "Three"), title="Beta")
    )
    root = tree(tmp_path, {"checklist-alpha": alpha(), "checklist-beta": text})

    # Act
    errors = errors_of(root)

    # Assert
    assert "category 2 appears in more than one document" in errors


def test_a_gap_in_the_numbering_fails(tmp_path: Path) -> None:
    # Arrange
    text = (
        frontmatter(
            id="CHK-0002", name="checklist-beta", categories="[4]", scopes="[auth]"
        )
        + "\n"
        + body(category(4, "Four"), title="Beta")
    )
    root = tree(tmp_path, {"checklist-alpha": alpha(), "checklist-beta": text})

    # Act
    errors = errors_of(root)

    # Assert
    assert (
        "category 3 is missing; restore it or retire it in checklists/retired.yml"
        in errors
    )


@pytest.mark.parametrize(
    ("retired", "expected"),
    [
        ("  3: 1\n", "category 3 is retired and is never reused"),
        ("  9: 8\n", "category 9 was retired into 8, which no document holds"),
        ("  x: 1\n", "entries must map a number to a number, got ['x: 1']"),
        ("", "checklists/retired.yml: no retired defined"),
    ],
)
def test_retired_numbers_are_checked(
    tmp_path: Path, retired: str, expected: str
) -> None:
    # Arrange
    root = tree(tmp_path)
    write(root, "checklists/retired.yml", "---\nretired:\n" + retired)

    # Act
    errors = errors_of(root)

    # Assert
    assert expected in errors


def test_a_scope_no_document_uses_fails(tmp_path: Path) -> None:
    # Arrange
    root = tree(tmp_path, {"checklist-alpha": alpha()})

    # Act
    errors = errors_of(root)

    # Assert
    assert (
        "checklists/scopes.yml: scope 'auth' routes to no checklist document" in errors
    )


@pytest.mark.parametrize(
    ("extra", "expected"),
    [
        ("### 1. Copy\n", "holds a `### N.` heading, which is counted twice"),
        ("- [ ] copied\n", "holds a `- [ ]` item, which is counted twice"),
    ],
)
def test_the_readme_holds_no_countable_lines(
    tmp_path: Path, extra: str, expected: str
) -> None:
    # Arrange
    root = tree(tmp_path)
    write(root, "checklists/README.md", README + extra)

    # Act
    errors = errors_of(root)

    # Assert
    assert expected in errors


@pytest.mark.parametrize(
    ("readme", "expected"),
    [
        ("# Checklists\n", "needs exactly one <!-- checklist-index:start -->"),
        (
            "<!-- checklist-index:end -->\n<!-- checklist-index:start -->\n",
            "<!-- checklist-index:end --> comes before <!-- checklist-index:start -->",
        ),
    ],
)
def test_splice_needs_ordered_markers(readme: str, expected: str) -> None:
    # Arrange
    generated = "<!-- checklist-index:start -->\nx\n<!-- checklist-index:end -->"

    # Act
    with pytest.raises(ChecklistIndexError) as caught:
        splice(readme, generated)

    # Assert
    assert expected in str(caught.value)
