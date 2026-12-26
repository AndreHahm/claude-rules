from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ElementTree
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from urllib.parse import unquote, urlparse


@dataclass(frozen=True, slots=True)
class RawFinding:
    path: str
    line: int
    rule: str
    message: str


Parsed = tuple[RawFinding, ...] | None
OXLINT_CODE = re.compile(r"^(?P<plugin>[\w-]+)\((?P<rule>[^)]+)\)$")
TY_FINAL_ASSIGNMENT = re.compile(
    r"Reassignment of `Final` symbol|Cannot assign to final attribute"
)

CLANG_TIDY_LINE = re.compile(
    r"^(?P<path>.+?):(?P<line>\d+):\d+: (?:warning|error): (?P<message>.+?) \[(?P<rule>[\w.\-]+)(?:,[^\]]*)?\]$",
    re.MULTILINE,
)


def _json(output: str) -> object | None:
    try:
        parsed: object = json.loads(output)
    except ValueError:
        return None
    return parsed


def _mapping(value: object) -> dict[str, object]:
    return value if isinstance(value, dict) else {}


def _sequence(value: object) -> list[object]:
    return value if isinstance(value, list) else []


def _from_json(
    output: str, extract: Callable[[object], Iterable[RawFinding]]
) -> Parsed:
    data = _json(output)
    if data is None:
        return None
    return tuple(extract(data))


def parse_clang_tidy(output: str) -> Parsed:
    return tuple(
        RawFinding(
            m.group("path"), int(m.group("line")), m.group("rule"), m.group("message")
        )
        for m in CLANG_TIDY_LINE.finditer(output)
    )


def _golangci_issues(data: object) -> Iterable[RawFinding]:
    for issue in _sequence(_mapping(data).get("Issues")):
        item = _mapping(issue)
        position = _mapping(item.get("Pos"))
        yield RawFinding(
            str(position.get("Filename")),
            int(str(position.get("Line"))),
            str(item.get("FromLinter")),
            str(item.get("Text")),
        )


def parse_golangci(output: str) -> Parsed:
    first = output.strip().splitlines()[0] if output.strip() else ""
    return _from_json(first, _golangci_issues)


def _ruff_items(data: object) -> Iterable[RawFinding]:
    for entry in _sequence(data):
        item = _mapping(entry)
        location = _mapping(item.get("location"))
        yield RawFinding(
            str(item.get("filename")),
            int(str(location.get("row"))),
            str(item.get("code")),
            str(item.get("message")),
        )


def parse_ruff(output: str) -> Parsed:
    return _from_json(output, _ruff_items)


def _ty_rule(check: str, description: str) -> str:
    if check == "invalid-assignment" and TY_FINAL_ASSIGNMENT.search(description):
        return "invalid-assignment-final"
    return check


def _ty_items(data: object) -> Iterable[RawFinding]:
    for entry in _sequence(data):
        item = _mapping(entry)
        location = _mapping(item.get("location"))
        begin = _mapping(_mapping(location.get("positions")).get("begin"))
        description = str(item.get("description"))
        yield RawFinding(
            str(location.get("path")),
            int(str(begin.get("line"))),
            _ty_rule(str(item.get("check_name")), description),
            description,
        )


def parse_ty(output: str) -> Parsed:
    return _from_json(output, _ty_items)


def _oxlint_rule(code: str) -> str:
    match = OXLINT_CODE.match(code)
    if match is None:
        return code
    plugin, rule = match.group("plugin"), match.group("rule")
    return rule if plugin == "eslint" else f"{plugin}/{rule}"


def _oxlint_path(filename: str) -> str:
    parsed = urlparse(filename)
    return unquote(parsed.path) if parsed.scheme == "file" else filename


def _oxlint_items(data: object) -> Iterable[RawFinding]:
    for entry in _sequence(_mapping(data).get("diagnostics")):
        item = _mapping(entry)
        labels = _sequence(item.get("labels"))
        span = _mapping(_mapping(labels[0]).get("span")) if labels else {}
        yield RawFinding(
            _oxlint_path(str(item.get("filename"))),
            int(str(span.get("line", 0))),
            _oxlint_rule(str(item.get("code"))),
            str(item.get("message")),
        )


def parse_oxlint(output: str) -> Parsed:
    return _from_json(output, _oxlint_items)


def _swiftlint_items(data: object) -> Iterable[RawFinding]:
    for entry in _sequence(data):
        item = _mapping(entry)
        yield RawFinding(
            str(item.get("file")),
            int(str(item.get("line"))),
            str(item.get("rule_id")),
            str(item.get("reason")),
        )


def parse_swiftlint(output: str) -> Parsed:
    return _from_json(output, _swiftlint_items)


def parse_checkstyle(output: str) -> Parsed:
    try:
        root = ElementTree.fromstring(output)
    except ElementTree.ParseError:
        return None
    return tuple(
        RawFinding(
            file.get("name", ""),
            int(error.get("line", "0")),
            error.get("source", "").removeprefix("detekt."),
            error.get("message", ""),
        )
        for file in root.iter("file")
        for error in file.iter("error")
    )


def _shellcheck_finding(entry: object) -> RawFinding | None:
    item = _mapping(entry)
    file, line, code = item.get("file"), item.get("line"), item.get("code")
    if not isinstance(file, str) or type(line) is not int or type(code) is not int:
        return None
    return RawFinding(file, line, f"SC{code}", str(item.get("message")))


def parse_shellcheck(output: str) -> Parsed:
    comments = _mapping(_json(output)).get("comments")
    if not isinstance(comments, list):
        return None
    findings = tuple(_shellcheck_finding(entry) for entry in comments)
    if any(finding is None for finding in findings):
        return None
    return tuple(finding for finding in findings if finding is not None)


def _cargo_finding(data: object) -> RawFinding | None:
    record = _mapping(data)
    message = _mapping(record.get("message"))
    code = _mapping(message.get("code")).get("code")
    spans = (_mapping(span) for span in _sequence(message.get("spans")))
    primary = next((span for span in spans if span.get("is_primary") is True), None)
    if record.get("reason") != "compiler-message" or not code or primary is None:
        return None
    return RawFinding(
        str(primary.get("file_name")),
        int(str(primary.get("line_start"))),
        str(code).removeprefix("clippy::"),
        str(message.get("message")),
    )


def parse_cargo_json(output: str) -> Parsed:
    records = [
        data
        for line in output.splitlines()
        if line.startswith("{") and (data := _json(line)) is not None
    ]
    if not records:
        return None
    findings = (_cargo_finding(data) for data in records)
    return tuple(finding for finding in findings if finding is not None)


def _sqlfluff_finding(filepath: str, entry: object) -> RawFinding | None:
    item = _mapping(entry)
    code, description = item.get("code"), item.get("description")
    line = item.get("start_line_no", item.get("line_no"))
    if not isinstance(code, str) or type(line) is not int:
        return None
    return RawFinding(filepath, line, code, str(description))


def _sqlfluff_file(entry: object) -> tuple[RawFinding | None, ...] | None:
    item = _mapping(entry)
    filepath, violations = item.get("filepath"), item.get("violations")
    if not isinstance(filepath, str) or not isinstance(violations, list):
        return None
    return tuple(_sqlfluff_finding(filepath, v) for v in violations)


def parse_sqlfluff(output: str) -> Parsed:
    files = _json(output)
    if not isinstance(files, list):
        return None
    groups = (_sqlfluff_file(entry) for entry in files)
    findings = tuple(
        f for group in groups for f in (group if group is not None else (None,))
    )
    if any(finding is None for finding in findings):
        return None
    return tuple(finding for finding in findings if finding is not None)
