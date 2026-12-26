from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
HOOKS_DIR = REPO_ROOT / "hooks"
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

from _lib.analyzer_parsers import (  # noqa: E402
    RawFinding,
    parse_cargo_json,
    parse_checkstyle,
    parse_clang_tidy,
    parse_golangci,
    parse_oxlint,
    parse_ruff,
    parse_shellcheck,
    parse_sqlfluff,
    parse_swiftlint,
    parse_ty,
)


def test_parse_clang_tidy_reads_check_names():
    # Arrange
    output = (
        "/r/a.c:1:10: error: 'nds.h' file not found [clang-diagnostic-error]\n"
        "/r/a.c:7:14: warning: pointer parameter 'values' can be pointer to const "
        "[readability-non-const-parameter,-warnings-as-errors]\n"
        "6 warnings generated.\n"
    )

    # Act
    findings = parse_clang_tidy(output)

    # Assert
    assert findings == (
        RawFinding("/r/a.c", 1, "clang-diagnostic-error", "'nds.h' file not found"),
        RawFinding(
            "/r/a.c",
            7,
            "readability-non-const-parameter",
            "pointer parameter 'values' can be pointer to const",
        ),
    )


def test_parse_golangci_reads_the_json_line():
    # Arrange
    output = (
        json.dumps(
            {
                "Issues": [
                    {
                        "FromLinter": "reassign",
                        "Text": "reassigning variable",
                        "Pos": {"Filename": "a.go", "Line": 16},
                    }
                ]
            }
        )
        + "\n0 issues.\n"
    )

    # Act
    findings = parse_golangci(output)

    # Assert
    assert findings == (RawFinding("a.go", 16, "reassign", "reassigning variable"),)


def test_parse_ruff_reads_codes():
    # Arrange
    output = json.dumps(
        [
            {
                "code": "B006",
                "filename": "/r/a.py",
                "location": {"row": 12},
                "message": "Do not use mutable",
            }
        ]
    )

    # Act
    findings = parse_ruff(output)

    # Assert
    assert findings == (RawFinding("/r/a.py", 12, "B006", "Do not use mutable"),)


def _ty_entry(check: str, description: str, line: int) -> dict[str, object]:
    return {
        "check_name": check,
        "description": description,
        "location": {"path": "a.py", "positions": {"begin": {"line": line}}},
    }


def test_parse_ty_reads_gitlab_output_and_splits_final_assignments():
    # Arrange
    output = json.dumps(
        [
            _ty_entry(
                "invalid-assignment",
                "invalid-assignment: Reassignment of `Final` symbol `X` is not allowed",
                3,
            ),
            _ty_entry(
                "invalid-assignment",
                "invalid-assignment: Cannot assign to final attribute `X` on type `A`",
                6,
            ),
            _ty_entry(
                "invalid-assignment",
                "invalid-assignment: Object of type `str` is not assignable to `int`",
                9,
            ),
            _ty_entry("final-without-value", "final-without-value: no value", 12),
        ]
    )

    # Act
    findings = parse_ty(output)

    # Assert
    assert findings is not None
    assert [(f.path, f.line, f.rule) for f in findings] == [
        ("a.py", 3, "invalid-assignment-final"),
        ("a.py", 6, "invalid-assignment-final"),
        ("a.py", 9, "invalid-assignment"),
        ("a.py", 12, "final-without-value"),
    ]


def test_parse_ty_rejects_output_that_is_not_json():
    # Arrange
    output = "ty failed"

    # Act
    findings = parse_ty(output)

    # Assert
    assert findings is None


def test_parse_checkstyle_reads_detekt_xml():
    # Arrange
    output = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<checkstyle version="4.3">\n'
        '<file name="/r/A.kt">\n'
        '\t<error line="1" column="33" severity="warning" message="name is var" source="detekt.DataClassShouldBeImmutable" />\n'
        "</file>\n</checkstyle>\n"
    )

    # Act
    findings = parse_checkstyle(output)

    # Assert
    assert findings == (
        RawFinding("/r/A.kt", 1, "DataClassShouldBeImmutable", "name is var"),
    )


def test_parse_swiftlint_reads_rule_ids():
    # Arrange
    output = json.dumps(
        [
            {
                "file": "/r/a.swift",
                "line": 3,
                "rule_id": "shared_static_var",
                "reason": "static var",
            }
        ]
    )

    # Act
    findings = parse_swiftlint(output)

    # Assert
    assert findings == (RawFinding("/r/a.swift", 3, "shared_static_var", "static var"),)


def test_parsers_reject_unparsable_json():
    # Arrange
    output = "not json"

    # Act
    findings = parse_ruff(output)

    # Assert
    assert findings is None


def test_parse_checkstyle_rejects_broken_xml():
    # Arrange
    output = "<checkstyle><file"

    # Act
    findings = parse_checkstyle(output)

    # Assert
    assert findings is None


def _oxlint_entry(code: str, filename: str, line: int) -> dict[str, object]:
    return {
        "message": f"{code} message",
        "code": code,
        "filename": filename,
        "labels": [{"span": {"offset": 0, "length": 1, "line": line, "column": 1}}],
    }


def test_parse_oxlint_maps_plugin_codes_and_file_uris():
    # Arrange
    output = json.dumps(
        {
            "diagnostics": [
                _oxlint_entry("eslint(no-import-assign)", "file:///r/a%20b.ts", 2),
                _oxlint_entry("react(immutability)", "file:///r/a.tsx", 3),
                _oxlint_entry("typescript(prefer-readonly)", "/r/c.ts", 4),
                {"message": "bare", "code": "parse-error", "filename": "/r/d.ts"},
            ],
            "number_of_files": 4,
        }
    )

    # Act
    findings = parse_oxlint(output)

    # Assert
    assert findings == (
        RawFinding(
            "/r/a b.ts", 2, "no-import-assign", "eslint(no-import-assign) message"
        ),
        RawFinding("/r/a.tsx", 3, "react/immutability", "react(immutability) message"),
        RawFinding(
            "/r/c.ts",
            4,
            "typescript/prefer-readonly",
            "typescript(prefer-readonly) message",
        ),
        RawFinding("/r/d.ts", 0, "parse-error", "bare"),
    )


def test_parse_oxlint_rejects_the_ignored_file_notice():
    # Arrange
    output = 'No files found to lint. Please check your paths and ignore patterns.\n{ "diagnostics": [] }'

    # Act
    findings = parse_oxlint(output)

    # Assert
    assert findings is None


def _shellcheck_comment(code: object, line: object, file: object) -> dict[str, object]:
    return {
        "file": file,
        "line": line,
        "endLine": line,
        "column": 6,
        "endColumn": 8,
        "level": "info",
        "code": code,
        "message": "Double quote to prevent globbing and word splitting.",
        "fix": None,
    }


def test_parse_shellcheck_reads_json1_comments():
    # Arrange
    output = json.dumps(
        {
            "comments": [
                _shellcheck_comment(2086, 3, "/r/deploy"),
                _shellcheck_comment(2034, 5, "/r/deploy"),
            ]
        }
    )

    # Act
    findings = parse_shellcheck(output)

    # Assert
    assert findings == (
        RawFinding(
            "/r/deploy",
            3,
            "SC2086",
            "Double quote to prevent globbing and word splitting.",
        ),
        RawFinding(
            "/r/deploy",
            5,
            "SC2034",
            "Double quote to prevent globbing and word splitting.",
        ),
    )


def test_parse_shellcheck_reads_an_empty_report():
    # Arrange
    output = '{"comments":[]}'

    # Act
    findings = parse_shellcheck(output)

    # Assert
    assert findings == ()


@pytest.mark.parametrize(
    "output",
    [
        "not json",
        "[]",
        "{}",
        '{"comments": {}}',
        '{"comments": ["x"]}',
        json.dumps({"comments": [_shellcheck_comment("2086", 3, "/r/a")]}),
        json.dumps({"comments": [_shellcheck_comment(2086, "3", "/r/a")]}),
        json.dumps({"comments": [_shellcheck_comment(2086, 3, None)]}),
        json.dumps({"comments": [_shellcheck_comment(True, 3, "/r/a")]}),
    ],
)
def test_parse_shellcheck_rejects_malformed_output(output):
    # Arrange
    raw = output

    # Act
    findings = parse_shellcheck(raw)

    # Assert
    assert findings is None


def _cargo_message(code: object, spans: list[dict[str, object]]) -> str:
    return json.dumps(
        {
            "reason": "compiler-message",
            "package_id": "path+file:///r#probe@0.1.0",
            "manifest_path": "/r/Cargo.toml",
            "message": {
                "message": "this parameter is a mutable reference but is not used mutably",
                "code": None if code is None else {"code": code, "explanation": None},
                "level": "warning",
                "spans": spans,
                "children": [],
                "rendered": "warning: ...",
            },
        }
    )


def _span(file_name: str, line: int, primary: bool) -> dict[str, object]:
    return {"file_name": file_name, "line_start": line, "is_primary": primary}


def test_parse_cargo_json_reads_compiler_messages():
    # Arrange
    output = "\n".join(
        (
            "   Compiling probe v0.1.0",
            _cargo_message(
                "clippy::needless_pass_by_ref_mut",
                [_span("src/other.rs", 9, False), _span("src/lib.rs", 3, True)],
            ),
            _cargo_message("static_mut_refs", [_span("src/lib.rs", 7, True)]),
            _cargo_message(None, [_span("src/lib.rs", 8, True)]),
            _cargo_message("clippy::mut_mut", [_span("src/lib.rs", 9, False)]),
            _cargo_message("clippy::mut_mut", []),
            json.dumps({"reason": "compiler-artifact", "fresh": True}),
            json.dumps(["not", "a", "message"]),
            json.dumps({"reason": "build-finished", "success": True}),
        )
    )

    # Act
    findings = parse_cargo_json(output)

    # Assert
    message = "this parameter is a mutable reference but is not used mutably"
    assert findings == (
        RawFinding("src/lib.rs", 3, "needless_pass_by_ref_mut", message),
        RawFinding("src/lib.rs", 7, "static_mut_refs", message),
    )


@pytest.mark.parametrize("output", ["", "error: no such command: `clippy`\n"])
def test_parse_cargo_json_rejects_output_without_json(output):
    # Arrange
    raw = output

    # Act
    findings = parse_cargo_json(raw)

    # Assert
    assert findings is None


def _sqlfluff_violation(code: object, line_key: str, line: object) -> dict[str, object]:
    return {
        "code": code,
        "description": "Ambiguous use of 'DISTINCT' in a 'SELECT' statement with 'GROUP BY'.",
        "name": "ambiguous.distinct",
        "warning": False,
        line_key: line,
        "start_line_pos": 1,
    }


def test_parse_sqlfluff_reads_violations_of_every_file():
    # Arrange
    output = json.dumps(
        [
            {
                "filepath": "/r/a.sql",
                "violations": [
                    _sqlfluff_violation("AM01", "start_line_no", 1),
                    _sqlfluff_violation("PRS", "line_no", 4),
                ],
            },
            {"filepath": "/r/b.sql", "violations": []},
        ]
    )

    # Act
    findings = parse_sqlfluff(output)

    # Assert
    description = "Ambiguous use of 'DISTINCT' in a 'SELECT' statement with 'GROUP BY'."
    assert findings == (
        RawFinding("/r/a.sql", 1, "AM01", description),
        RawFinding("/r/a.sql", 4, "PRS", description),
    )


@pytest.mark.parametrize(
    "output",
    [
        "not json",
        "{}",
        '["x"]',
        '[{"filepath": "/r/a.sql", "violations": {}}]',
        '[{"filepath": 3, "violations": []}]',
        '[{"filepath": "/r/a.sql", "violations": ["x"]}]',
        json.dumps(
            [
                {
                    "filepath": "/r/a.sql",
                    "violations": [_sqlfluff_violation(1, "start_line_no", 1)],
                }
            ]
        ),
        json.dumps(
            [
                {
                    "filepath": "/r/a.sql",
                    "violations": [_sqlfluff_violation("AM01", "start_line_no", "1")],
                }
            ]
        ),
        json.dumps(
            [
                {
                    "filepath": "/r/a.sql",
                    "violations": [_sqlfluff_violation("AM01", "end_line_no", 1)],
                }
            ]
        ),
    ],
)
def test_parse_sqlfluff_rejects_malformed_output(output):
    # Arrange
    raw = output

    # Act
    findings = parse_sqlfluff(raw)

    # Assert
    assert findings is None
