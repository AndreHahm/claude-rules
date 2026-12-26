from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
HOOKS_DIR = REPO_ROOT / "hooks"
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

from _lib.analyzer_runs import ANALYZERS, run

RUST_LIB = (
    "use std::cell::{Cell, UnsafeCell};\n"
    "\n"
    "pub fn read_only(value: &mut u32) -> u32 {\n"
    "    *value + 1\n"
    "}\n"
    "\n"
    "pub struct Slot {\n"
    "    inner: UnsafeCell<u32>,\n"
    "}\n"
    "\n"
    "impl Slot {\n"
    "    pub fn widen(&self) -> &mut u32 {\n"
    "        unsafe { &mut *self.inner.get() }\n"
    "    }\n"
    "}\n"
    "\n"
    "pub const SHARED: Cell<u32> = Cell::new(0);\n"
    "\n"
    "pub fn borrow_shared() -> u32 {\n"
    "    SHARED.get()\n"
    "}\n"
    "\n"
    "pub static mut COUNTER: u32 = 0;\n"
    "\n"
    "pub fn counter_ref() -> &'static u32 {\n"
    "    unsafe { &COUNTER }\n"
    "}\n"
    "\n"
    "pub fn nested(value: &mut &mut u32) -> u32 {\n"
    "    **value\n"
    "}\n"
)
CARGO_MANIFEST = '[package]\nname = "probe"\nversion = "0.1.0"\nedition = "2021"\n'
SUPPORT_FILES: dict[str, dict[str, str]] = {
    "rust": {"Cargo.toml": CARGO_MANIFEST},
}

FIXTURES: dict[str, tuple[str, str]] = {
    "c": (
        "a.cpp",
        (
            "int counter = 0;\n"
            "int sum(int *values, int n) { int total = 0; for (int i = 0; i < n; i++) total += values[i]; return total; }\n"
            "void strip(const int *p) { int *q = const_cast<int *>(p); *q = 0; }\n"
            "struct S { int v; int get() { return v; } };\n"
        ),
    ),
    "c-bugs": (
        "a.c",
        (
            "#include <assert.h>\n"
            "#include <stdint.h>\n"
            "#include <stdio.h>\n"
            "#include <stdlib.h>\n"
            "#include <string.h>\n"
            "#define SQUARE(x) ((x) * (x))\n"
            "int *escape(void) { int local = 1; int *p = &local; return p; }\n"
            "void asserts(int i) { assert(i++ == 1); }\n"
            "long widen(int a, int b) { return a * b; }\n"
            "long cast(int a) { return (long)(a * 1000); }\n"
            "void forever(void) { int i = 0; while (i < 10) { } }\n"
            "double ratio(int a, int b) { double r = a / b; return r; }\n"
            "int repeat(int i) { return SQUARE(i++); }\n"
            "char *copy(const char *s) { char *d = malloc(strlen(s));"
            " memcpy(d, s, strlen(s)); return d; }\n"
            "int promote(signed char c) { int v = c; return v; }\n"
            "size_t size(const char *p) { return sizeof(p) / sizeof(p[0]) + sizeof(sizeof(p)); }\n"
            "void fill(int *p) { memset(p, '0', 4); }\n"
            "struct buf { char *p; };\n"
            "void grow(struct buf *b) { b->p = realloc(b->p, 10); }\n"
            'void semi(int a) { if (a); a = 2; printf("%d", a); }\n'
            'int compare(const char *a) { if (strcmp(a, "x")) return 1; return strcmp(a, "y") == 2; }\n'
            "int loop(size_t n) { int c = 0; for (uint8_t i = 0; i < n; i++) c++; return c; }\n"
            'void unused(const char *a) { strcmp(a, "x"); }\n'
            "int divide(void) { int z = 0; return 5 / z; }\n"
            "int null(void) { int *p = 0; return *p; }\n"
            "int assigned(void) { int x; int y = x; return y; }\n"
            'void dead(int a) { int b; b = a; b = 3; printf("%d", b); b = 4; }\n'
            "int bound(void) { int a[2] = {0, 1}; int i = 5; return a[i]; }\n"
            "void leak(void) { char *p = malloc(4); if (p) p[0] = 1; }\n"
        ),
    ),
    "go": (
        "a.go",
        (
            "package probe\n"
            "\n"
            'import "net/http"\n'
            "\n"
            "var seen = map[string]bool{}\n"
            "\n"
            "type Counter struct{ n int }\n"
            "\n"
            "func (c Counter) Inc() { c.n++ }\n"
            "\n"
            "func mark(id string, ids []string) []string {\n"
            "\tseen[id] = true\n"
            "\tout := []string{}\n"
            "\tout = append(ids, id)\n"
            "\thttp.DefaultClient = nil\n"
            "\treturn out\n"
            "}\n"
        ),
    ),
    "python-ruff": (
        "a.py",
        (
            "import dataclasses\n"
            "import time\n"
            "\n"
            "COUNT = 0\n"
            "\n"
            "def bump():\n"
            "    global COUNT\n"
            "    COUNT = COUNT + 1\n"
            "\n"
            "def peek():\n"
            "    global COUNT\n"
            "    return COUNT\n"
            "\n"
            "def collect(items=[], at=time.time()):\n"
            "    for item in items:\n"
            "        items.append(item)\n"
            "    return items\n"
            "\n"
            "def shadow(x):\n"
            "    for x in x:\n"
            "        print(x)\n"
            "\n"
            "def loop(rows):\n"
            "    for row in rows:\n"
            "        row = row.strip()\n"
            "        print(row)\n"
            "\n"
            "class Registry:\n"
            "    handlers: list[str] = []\n"
            "\n"
            "    def reset(self):\n"
            "        self = None\n"
            "\n"
            "@dataclasses.dataclass\n"
            "class P:\n"
            "    tags: list = []\n"
            "    at: list[int] = list(range(3))\n"
        ),
    ),
    "python-ty": (
        "a.py",
        (
            "from typing import Final\n"
            "MAX_SIZE: Final = 10\n"
            "MAX_SIZE = 11\n"
            "class Base:\n"
            "    LIMIT: Final = 1\n"
            "class Child(Base):\n"
            "    LIMIT = 2\n"
            "UNSET: Final[int]\n"
            'count: int = ""\n'
        ),
    ),
    "js": (
        "a.tsx",
        (
            'import { value } from "./b";\n'
            "value = 2;\n"
            "undefined = 3;\n"
            "export function Card(props: { user: { name: string } }) {\n"
            '  props.user.name = "x";\n'
            "  return <div>{props.user.name}</div>;\n"
            "}\n"
        ),
    ),
    "js-types": (
        "a.ts",
        (
            "export class Counter {\n"
            "  private count = 0;\n"
            "  read(): number {\n"
            "    return this.count;\n"
            "  }\n"
            "}\n"
            "export function total(values: number[]): number {\n"
            "  return values.length;\n"
            "}\n"
        ),
    ),
    "shell": (
        "deploy",
        (
            "#!/usr/bin/env bash\n"
            "rm $(ls)\n"
            "items=(a b)\n"
            "echo ${items[@]}\n"
            "echo $1\n"
            'rm -rf "$target/"\n'
            'stamp() { local now=$(date); echo "$now"; }\n'
            "cd /tmp\n"
            "unused=3\n"
        ),
    ),
    "rust": (
        "src/lib.rs",
        RUST_LIB,
    ),
    "sql": (
        "models/a.sql",
        (
            "SELECT DISTINCT a FROM t GROUP BY a;\n"
            "SELECT a FROM t UNION SELECT a FROM u;\n"
            "SELECT a, b FROM t ORDER BY a, b DESC;\n"
            "SELECT * FROM t;\n"
            "SELECT t.a FROM t JOIN u ON t.id = u.id;\n"
            "SELECT a FROM t UNION ALL SELECT a, b FROM u;\n"
            "SELECT v.a FROM t;\n"
            "SELECT a, u.b FROM t JOIN u ON t.id = u.id;\n"
            "SELECT a FROM t WHERE b @> c;\n"
            "SELECT {{ missing }} FROM t;\n"
        ),
    ),
    "kotlin": (
        "A.kt",
        ("data class User(val id: String, var name: String)\n"),
    ),
    "swift": (
        "a.swift",
        ("var counter = 0\nstruct Config {\n    static var shared = Config()\n}\n"),
    ),
}


def _expected(key: str) -> frozenset[str]:
    analyzer = ANALYZERS[key]
    return analyzer.blocking | analyzer.advisory


def _write(root: Path, files: dict[str, str]) -> None:
    for name, body in files.items():
        destination = root / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(body, encoding="utf-8")


@pytest.mark.parametrize("key", sorted(ANALYZERS))
def test_every_catalog_rule_fires_on_its_fixture(tmp_path, monkeypatch, key):
    # Arrange
    monkeypatch.setenv("CLAUDE_ANALYZER_CACHE", str(tmp_path / "cache"))
    name, text = FIXTURES[key]
    source = tmp_path / name
    _write(tmp_path, {**SUPPORT_FILES.get(key, {}), name: text})
    (tmp_path / "go.mod").write_text(
        "module example.com/probe\n\ngo 1.22\n", encoding="utf-8"
    )
    (tmp_path / "tsconfig.json").write_text(
        '{"compilerOptions": {"strict": true, "jsx": "react-jsx"}}\n',
        encoding="utf-8",
    )

    # Act
    result = run(ANALYZERS[key], source)

    # Assert
    fired = frozenset(f.rule for f in result.findings)
    assert (result.failure, _expected(key) - fired) == ("", frozenset())


def test_shellcheck_reads_a_plain_sh_file_as_bash(tmp_path):
    # Arrange
    source = tmp_path / "lib.sh"
    source.write_text("items=(a b)\necho ${items[@]}\n", encoding="utf-8")

    # Act
    result = run(ANALYZERS["shell"], source)

    # Assert
    assert (result.failure, {f.rule for f in result.findings}) == ("", {"SC2068"})


def test_shellcheck_skips_a_zsh_script(tmp_path):
    # Arrange
    source = tmp_path / "setup"
    source.write_text("#!/bin/zsh\nprint -r -- $1\n", encoding="utf-8")

    # Act
    result = run(ANALYZERS["shell"], source)

    # Assert
    assert (result.skipped, result.failure, result.findings) == (
        "shellcheck skipped: ShellCheck does not support Zsh",
        "",
        (),
    )


def test_project_settings_cannot_weaken_the_clippy_lints(tmp_path, monkeypatch):
    # Arrange
    monkeypatch.setenv("CLAUDE_ANALYZER_CACHE", str(tmp_path / "cache"))
    manifest = (
        CARGO_MANIFEST
        + "\n[lints.clippy]\n"
        + 'needless_pass_by_ref_mut = "allow"\n'
        + 'pedantic = { level = "deny", priority = -1 }\n'
    )
    source = tmp_path / "src" / "lib.rs"
    _write(
        tmp_path,
        {
            "Cargo.toml": manifest,
            "clippy.toml": "avoid-breaking-exported-api = true\n",
            "src/lib.rs": "pub fn read_only(value: &mut u32) -> u32 {\n    *value + 1\n}\n",
        },
    )

    # Act
    result = run(ANALYZERS["rust"], source)

    # Assert
    assert (
        result.failure,
        {f.rule for f in result.findings} >= {"needless_pass_by_ref_mut"},
    ) == (
        "",
        True,
    )


def test_a_crate_that_does_not_compile_fails_the_clippy_run(tmp_path, monkeypatch):
    # Arrange
    monkeypatch.setenv("CLAUDE_ANALYZER_CACHE", str(tmp_path / "cache"))
    source = tmp_path / "src" / "lib.rs"
    _write(
        tmp_path,
        {"Cargo.toml": CARGO_MANIFEST, "src/lib.rs": "pub fn broken() -> u32 {\n"},
    )

    # Act
    result = run(ANALYZERS["rust"], source)

    # Assert
    assert result.failure.startswith("clippy exited 101:")


@pytest.mark.parametrize(
    ("config", "codes"),
    [
        ({}, {"PRS"}),
        ({".sqlfluff": "[sqlfluff]\ndialect = postgres\n"}, set()),
        ({"pyproject.toml": '[tool.sqlfluff.core]\ndialect = "postgres"\n'}, set()),
    ],
)
def test_sqlfluff_parses_with_the_project_dialect(tmp_path, config, codes):
    # Arrange
    source = tmp_path / "models" / "upsert.sql"
    _write(
        tmp_path,
        {
            **config,
            "models/upsert.sql": "INSERT INTO t (a) VALUES (1) ON CONFLICT DO NOTHING;\n",
        },
    )

    # Act
    result = run(ANALYZERS["sql"], source)

    # Assert
    assert (result.failure, {f.rule for f in result.findings}) == ("", codes)


def test_a_local_sqlfluff_config_cannot_drop_a_rule(tmp_path):
    # Arrange
    source = tmp_path / "a.sql"
    _write(
        tmp_path,
        {
            ".sqlfluff": "[sqlfluff]\nexclude_rules = AM01\n",
            "a.sql": "SELECT DISTINCT a FROM t GROUP BY a;\n",
        },
    )

    # Act
    result = run(ANALYZERS["sql"], source)

    # Assert
    assert (result.failure, {f.rule for f in result.findings}) == ("", {"AM01"})
