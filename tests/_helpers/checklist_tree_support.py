from __future__ import annotations

from pathlib import Path

TAGS = "---\ntags:\n  security: Threats\n  testing: Tests\n"
SCOPES = "---\nscopes:\n  auth: Auth code\n  tests: Test files\n"
README = (
    "# Checklists\n\nRoutes reviews to documents.\n\n"
    "<!-- checklist-index:start -->\n<!-- checklist-index:end -->\n"
)
DROP = "<drop>"


def frontmatter(**overrides: str) -> str:
    fields = {
        "id": "CHK-0001",
        "name": "checklist-alpha",
        "description": "Alpha concerns, beta concerns",
        "categories": "[1, 2]",
        "scopes": "[tests]",
        "always-load": "false",
        "triggers": "[alpha]",
        "tags": "[testing]",
        "enforced-by": "[]",
        "version": "1.0.0",
    }
    fields.update({key.replace("_", "-"): value for key, value in overrides.items()})
    lines = [f"{key}: {value}" for key, value in fields.items() if value != DROP]
    return "---\n" + "\n".join(lines) + "\n---\n"


def category(number: int, title: str, body: str = "- [ ] item") -> str:
    return f"### {number}. {title}\n\n{body}\n"


def body(
    categories: str,
    title: str = "Alpha Checklist",
    purpose: str = "Covers alpha. Load it for alpha changes.",
    verification: str | None = None,
) -> str:
    parts = [f"# {title}\n", f"{purpose}\n" if purpose else ""]
    parts.append("## How to Apply\n\nCheck the diff.\n")
    parts.append(f"## Categories\n\n{categories}")
    parts.append("## Neighbours\n\nNone.\n")
    if verification is not None:
        parts.append(f"## Verification\n\n{verification}")
    parts.append("## Related Standards\n\n- none\n")
    return "\n".join(part for part in parts if part)


ALPHA_CATEGORIES = (
    category(
        1,
        "One",
        "**Applies when:** always\n\n- [ ] a\n- [x] b\n\n**Reference:** [x](x.md)",
    )
    + "\n"
    + category(2, "Two", "- [ ] c")
)


def alpha(**overrides: str) -> str:
    return frontmatter(**overrides) + "\n" + body(ALPHA_CATEGORIES)


def beta(**overrides: str) -> str:
    fields = {
        "id": "CHK-0002",
        "name": "checklist-beta",
        "description": "Beta concerns",
        "categories": "[3]",
        "scopes": "[auth]",
        "triggers": '[beta, "beta login"]',
        "tags": "[security]",
    }
    fields.update(overrides)
    return (
        frontmatter(**fields)
        + "\n"
        + body(category(3, "Three"), title="Beta Checklist")
    )


def write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def tree(root: Path, documents: dict[str, str] | None = None) -> Path:
    write(root, "rules/tags.yml", TAGS)
    write(root, "checklists/scopes.yml", SCOPES)
    write(root, "checklists/README.md", README)
    chosen = (
        {"checklist-alpha": alpha(), "checklist-beta": beta()}
        if documents is None
        else documents
    )
    for name, text in chosen.items():
        write(root, f"checklists/{name}.md", text)
    return root
