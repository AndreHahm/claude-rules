from __future__ import annotations

import configparser
import tomllib
from functools import reduce
from pathlib import Path

DEFAULT_DIALECT = "ansi"
PYPROJECT = "pyproject.toml"
SQLFLUFF_CONFIG = ".sqlfluff"
PYPROJECT_DIALECT_KEYS = ("tool", "sqlfluff", "core", "dialect")


def _text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def _child(value: object, key: str) -> object:
    return value.get(key) if isinstance(value, dict) else None


def _from_pyproject(directory: Path) -> str:
    try:
        data: object = tomllib.loads(_text(directory / PYPROJECT))
    except tomllib.TOMLDecodeError:
        return ""
    dialect = reduce(_child, PYPROJECT_DIALECT_KEYS, data)
    return dialect if isinstance(dialect, str) else ""


def _from_sqlfluff(directory: Path) -> str:
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read_string(_text(directory / SQLFLUFF_CONFIG))
    except configparser.Error:
        return ""
    return parser.get("sqlfluff", "dialect", fallback="")


def project_dialect(path: Path) -> str:
    for directory in (path.parent, *path.parent.parents):
        dialect = _from_pyproject(directory) or _from_sqlfluff(directory)
        if dialect:
            return dialect
    return DEFAULT_DIALECT
