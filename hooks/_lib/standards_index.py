from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Final

FIELDS: Final[tuple[str, ...]] = (
    "id",
    "name",
    "description",
    "kind",
    "tags",
    "core",
    "triggers",
    "enforced-by",
    "version",
)
CORE_DESCRIPTION: Final[str] = "core-description"
OPTIONAL_FIELDS: Final[frozenset[str]] = frozenset({CORE_DESCRIPTION})
LIST_FIELDS: Final[frozenset[str]] = frozenset({"tags", "triggers", "enforced-by"})
KIND_PREFIX: Final[dict[str, str]] = {"rule": "RUL", "domain": "STD"}
ID_PATTERN: Final[re.Pattern[str]] = re.compile(r"(RUL|STD)-\d{4}")
VERSION_PATTERN: Final[re.Pattern[str]] = re.compile(r"\d+\.\d+\.\d+")
NAME_PATTERN: Final[re.Pattern[str]] = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
DATE_PATTERN: Final[re.Pattern[str]] = re.compile(r"\b(?:19|20)\d\d-\d\d-\d\d\b")
PLAIN_ITEM: Final[re.Pattern[str]] = re.compile(r"[a-z0-9_][a-z0-9_ ./()+=-]*")
YAML_RESERVED: Final[frozenset[str]] = frozenset(
    {"y", "n", "yes", "no", "true", "false", "on", "off", "null", "~"}
)
NUMERIC: Final[re.Pattern[str]] = re.compile(r"[-+]?(?:\d[\d_]*)?\.?\d*(?:e[-+]?\d+)?")
PLAIN_SCALAR: Final[re.Pattern[str]] = re.compile(r"[A-Za-z0-9`(][^\n]*")
RULE_ID_LINE: Final[str] = "**Rule-ID:** {id}"
NULL: Final[str] = "null"
FRONTMATTER_FENCE: Final[str] = "---"
INDEX_PATH: Final[str] = "rules/index.yml"
TAGS_PATH: Final[str] = "rules/tags.yml"
SOURCE_GLOBS: Final[tuple[str, ...]] = ("standards/*.md", "skills/*/*.md")
SKIPPED_NAMES: Final[frozenset[str]] = frozenset({"README.md", "SKILL.md"})
OPTIONAL_SOURCE_PREFIX: Final[str] = "skills/"
LANG_PREFIX: Final[str] = "rules/lang/"
PATHS_KEY: Final[str] = "paths:"
PATH_ITEM: Final[re.Pattern[str]] = re.compile(r'  - "([^"]+)"')
PATTERN_PREFIX: Final[str] = "**/"


class StandardsIndexError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class Standard:
    path: str
    id: str
    name: str
    description: str
    kind: str
    tags: tuple[str, ...]
    core: str | None
    core_description: str | None
    triggers: tuple[str, ...]
    enforced_by: tuple[str, ...]
    version: str

    @property
    def core_entry_description(self) -> str:
        return (
            self.description if self.core_description is None else self.core_description
        )


def split_flow_list(raw: str, where: str) -> tuple[str, ...]:
    if not (raw.startswith("[") and raw.endswith("]")):
        raise StandardsIndexError(f"{where}: expected a [flow, list], got {raw!r}")
    body = raw[1:-1]
    items: list[str] = []
    current: list[str] = []
    in_quote = False
    escaped = False
    for char in body:
        if in_quote:
            current.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_quote = False
        elif char == '"':
            in_quote = True
            current.append(char)
        elif char == ",":
            items.append("".join(current))
            current = []
        else:
            current.append(char)
    if in_quote:
        raise StandardsIndexError(f"{where}: unterminated quote in {raw!r}")
    items.append("".join(current))
    stripped = [item.strip() for item in items]
    if stripped == [""]:
        return ()
    if "" in stripped:
        raise StandardsIndexError(f"{where}: empty item in {raw!r}")
    return tuple(unquote(item, where) for item in stripped)


def unquote(raw: str, where: str) -> str:
    if raw.startswith('"'):
        try:
            value = json.loads(raw)
        except json.JSONDecodeError as error:
            raise StandardsIndexError(f"{where}: bad quoted value {raw!r}") from error
        return str(value)
    return raw


def frontmatter_block(text: str) -> list[str] | None:
    lines = text.splitlines()
    if not lines or lines[0] != FRONTMATTER_FENCE:
        return None
    for number, line in enumerate(lines[1:], start=1):
        if line == FRONTMATTER_FENCE:
            return lines[1:number]
    return None


def rule_paths(text: str) -> tuple[str, ...]:
    block = frontmatter_block(text)
    if not block or block[0] != PATHS_KEY:
        return ()
    matches = (PATH_ITEM.fullmatch(line) for line in block[1:])
    return tuple(match.group(1) for match in matches if match)


def lang_paths_errors(core: str, text: str) -> list[str]:
    block = frontmatter_block(text)
    if not block or block[0] != PATHS_KEY:
        return [f"{core}: a language rule needs paths: frontmatter"]
    entries = block[1:]
    if not entries:
        return [f"{core}: paths is empty"]
    malformed = [line for line in entries if not PATH_ITEM.fullmatch(line)]
    if malformed:
        return [f"{core}: malformed paths entry {line!r}" for line in malformed]
    return [
        f"{core}: pattern {pattern!r} must start with {PATTERN_PREFIX}"
        for pattern in rule_paths(text)
        if not pattern.startswith(PATTERN_PREFIX)
    ]


def parse_fields(
    block: list[str],
    where: str,
    required: tuple[str, ...] = FIELDS,
    optional: frozenset[str] = OPTIONAL_FIELDS,
) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in block:
        key, separator, value = line.partition(": ")
        if not separator or key != key.strip() or not key:
            raise StandardsIndexError(f"{where}: malformed frontmatter line {line!r}")
        if key in fields:
            raise StandardsIndexError(f"{where}: duplicate key {key!r}")
        fields[key] = value.strip()
    unknown = sorted(set(fields) - set(required) - optional)
    missing = [field for field in required if field not in fields]
    if unknown:
        raise StandardsIndexError(f"{where}: unknown keys {unknown}")
    if missing:
        raise StandardsIndexError(f"{where}: missing keys {missing}")
    return fields


def check_no_dates(fields: dict[str, str], where: str) -> None:
    for key, value in fields.items():
        if DATE_PATTERN.search(value):
            raise StandardsIndexError(
                f"{where}: {key} carries a date; standards state no history"
            )


def parse_standard(path: str, text: str) -> Standard:
    block = frontmatter_block(text)
    if block is None:
        raise StandardsIndexError(f"{path}: missing frontmatter")
    fields = parse_fields(block, path)
    check_no_dates(fields, path)
    lists = {key: split_flow_list(fields[key], f"{path} {key}") for key in LIST_FIELDS}
    core_raw = fields["core"]
    core_description_raw = fields.get(CORE_DESCRIPTION)
    return Standard(
        path=path,
        id=fields["id"],
        name=fields["name"],
        description=unquote(fields["description"], f"{path} description"),
        kind=fields["kind"],
        tags=lists["tags"],
        core=None if core_raw == NULL else core_raw,
        core_description=(
            None
            if core_description_raw is None
            else unquote(core_description_raw, f"{path} {CORE_DESCRIPTION}")
        ),
        triggers=lists["triggers"],
        enforced_by=lists["enforced-by"],
        version=fields["version"],
    )


def parse_mapping(text: str, section: str, where: str) -> dict[str, str]:
    entries: dict[str, str] = {}
    in_section = False
    for line in text.splitlines():
        if line == f"{section}:":
            in_section = True
        elif in_section and line.startswith("  ") and ":" in line:
            key, _, value = line.strip().partition(":")
            entries[key] = value.strip()
        elif line.strip() and line != FRONTMATTER_FENCE:
            in_section = False
    if not entries:
        raise StandardsIndexError(f"{where}: no {section} defined")
    return entries


def parse_tags(text: str) -> frozenset[str]:
    return frozenset(parse_mapping(text, "tags", TAGS_PATH))


def standard_errors(standard: Standard, root: Path, tags: frozenset[str]) -> list[str]:
    where = standard.path
    errors: list[str] = []
    expected_prefix = KIND_PREFIX.get(standard.kind)
    if expected_prefix is None:
        errors.append(f"{where}: kind must be rule or domain, got {standard.kind!r}")
    if not ID_PATTERN.fullmatch(standard.id):
        errors.append(
            f"{where}: id must look like RUL-0001 or STD-0001, got {standard.id!r}"
        )
    elif expected_prefix and not standard.id.startswith(expected_prefix):
        errors.append(f"{where}: kind {standard.kind} needs a {expected_prefix} id")
    if standard.name != Path(standard.path).stem or not NAME_PATTERN.fullmatch(
        standard.name
    ):
        errors.append(f"{where}: name must equal the file name, got {standard.name!r}")
    if not standard.description:
        errors.append(f"{where}: description is empty")
    if not standard.tags:
        errors.append(f"{where}: tags is empty")
    errors.extend(
        f"{where}: unknown tag {tag!r}" for tag in standard.tags if tag not in tags
    )
    if not standard.triggers:
        errors.append(f"{where}: triggers is empty")
    if not VERSION_PATTERN.fullmatch(standard.version):
        errors.append(f"{where}: version must be semver, got {standard.version!r}")
    errors.extend(
        f"{where}: enforced-by names a missing {hook}"
        for hook in standard.enforced_by
        if not (root / hook).is_file()
    )
    errors.extend(core_errors(standard, root))
    errors.extend(core_description_errors(standard))
    return errors


def core_description_errors(standard: Standard) -> list[str]:
    where = standard.path
    value = standard.core_description
    if value is None:
        return []
    if standard.kind != "rule":
        return [f"{where}: only a rule has a {CORE_DESCRIPTION}"]
    if not value:
        return [f"{where}: {CORE_DESCRIPTION} is empty"]
    if value == standard.description:
        return [f"{where}: {CORE_DESCRIPTION} repeats description; drop the key"]
    return []


def core_errors(standard: Standard, root: Path) -> list[str]:
    where = standard.path
    if standard.kind != "rule":
        return (
            []
            if standard.core is None
            else [f"{where}: a domain standard has core: null"]
        )
    if standard.core is None:
        return [f"{where}: a rule needs a core path"]
    core = root / standard.core
    if not core.is_file():
        return [f"{where}: core names a missing {standard.core}"]
    expected = (f"rules/{standard.name}.md", f"{LANG_PREFIX}{standard.name}.md")
    if standard.core not in expected:
        return [
            f"{where}: core must be rules/{standard.name}.md or rules/lang/{standard.name}.md"
        ]
    text = core.read_text(encoding="utf-8")
    if RULE_ID_LINE.format(id=standard.id) not in text.splitlines():
        return [
            f"{standard.core}: missing the line {RULE_ID_LINE.format(id=standard.id)}"
        ]
    if standard.core.startswith(LANG_PREFIX):
        return lang_paths_errors(standard.core, text)
    return []


def duplicate_errors(standards: list[Standard]) -> list[str]:
    errors: list[str] = []
    for label, values in (
        ("id", [standard.id for standard in standards]),
        ("name", [standard.name for standard in standards]),
    ):
        seen: set[str] = set()
        for value in values:
            if value in seen:
                errors.append(f"duplicate {label} {value!r}")
            seen.add(value)
    return errors


def source_paths(root: Path) -> list[str]:
    paths: list[str] = []
    for pattern in SOURCE_GLOBS:
        for path in sorted(root.glob(pattern)):
            if path.name in SKIPPED_NAMES:
                continue
            relative = path.relative_to(root).as_posix()
            if (
                relative.startswith(OPTIONAL_SOURCE_PREFIX)
                and frontmatter_block(path.read_text(encoding="utf-8")) is None
            ):
                continue
            paths.append(relative)
    return paths


def load_standards(root: Path) -> list[Standard]:
    tags = parse_tags((root / TAGS_PATH).read_text(encoding="utf-8"))
    standards: list[Standard] = []
    errors: list[str] = []
    for relative in source_paths(root):
        try:
            standard = parse_standard(
                relative, (root / relative).read_text(encoding="utf-8")
            )
        except StandardsIndexError as error:
            errors.append(str(error))
            continue
        errors.extend(standard_errors(standard, root, tags))
        standards.append(standard)
    errors.extend(duplicate_errors(standards))
    if errors:
        raise StandardsIndexError("\n".join(errors))
    return standards


def render_item(item: str) -> str:
    plain = (
        PLAIN_ITEM.fullmatch(item)
        and item == item.strip()
        and item not in YAML_RESERVED
        and not NUMERIC.fullmatch(item)
    )
    return item if plain else json.dumps(item)


def render_scalar(value: str) -> str:
    plain = (
        PLAIN_SCALAR.fullmatch(value)
        and ": " not in value
        and " #" not in value
        and not value.endswith(":")
        and value == value.strip()
    )
    return value if plain else json.dumps(value)


def render_entry(
    name: str, path: str | None, description: str, standard: Standard
) -> list[str]:
    lines = [f"  {name}:"]
    if path is not None:
        lines.append(f"    path: {path}")
    lines.append(f"    description: {render_scalar(description)}")
    lines.append(
        f"    triggers: [{', '.join(render_item(t) for t in standard.triggers)}]"
    )
    return lines


def render_index(standards: list[Standard]) -> str:
    ordered = sorted(standards, key=lambda standard: standard.name)
    lang = [s for s in ordered if s.core is not None and s.core.startswith(LANG_PREFIX)]
    rules = [
        s for s in ordered if s.core is not None and not s.core.startswith(LANG_PREFIX)
    ]
    lines = ["always_loaded:"]
    for standard in rules:
        lines.extend(
            render_entry(standard.name, None, standard.core_entry_description, standard)
        )
    lines.append("")
    lines.append("lang:")
    for standard in lang:
        lines.extend(
            render_entry(
                standard.name, standard.core, standard.core_entry_description, standard
            )
        )
    lines.append("")
    lines.append("on_demand:")
    for standard in ordered:
        lines.extend(
            render_entry(standard.name, standard.path, standard.description, standard)
        )
    return "\n".join(lines) + "\n"


def generate(root: Path) -> str:
    return render_index(load_standards(root))
