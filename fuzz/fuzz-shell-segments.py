#!/usr/bin/env python3
"""Fuzz the shell command splitters that the command guards rely on.

Every public function of hooks/_lib/shell_segments.py takes command text the
model wrote and must return a value for any input. An exception, a hang or a
broken invariant here would make a guard crash or misread a command.
"""

from __future__ import annotations

import sys
from pathlib import Path

import atheris

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hooks"))

with atheris.instrument_imports():
    from _lib import shell_segments  # noqa: E402

OPERATORS = frozenset({"", "&&", "||", "|&", "&", ";", "|", "\n"})


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def check_segments(command: str) -> None:
    for segment in shell_segments.unquoted_segments(command):
        require(segment in command, "unquoted segment is not part of the command")
    for segment, operator in shell_segments.operator_segments(command):
        require(segment in command, "operator segment is not part of the command")
        require(operator in OPERATORS, f"unexpected operator {operator!r}")
    for tokens in shell_segments.quoted_segments(command):
        require(bool(tokens), "quoted_segments returned an empty segment")
        shell_segments.command_head(tokens)


def check_rewrites(command: str) -> None:
    shell_segments.strip_heredoc_bodies(command)
    shell_segments.strip_data_heredoc_bodies(command)
    shell_segments.mask_container_rm_flag(command)
    masked = shell_segments.mask_literal_text(command)
    require(
        masked.count("\n") == command.count("\n"),
        "mask_literal_text changed the number of lines",
    )


def test_one_input(data: bytes) -> None:
    provider = atheris.FuzzedDataProvider(data)
    command = provider.ConsumeUnicodeNoSurrogates(len(data))
    check_segments(command)
    check_rewrites(command)
    for line in command.splitlines():
        shell_segments.line_segments(line)


def main() -> None:
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
