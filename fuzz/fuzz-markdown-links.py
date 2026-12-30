#!/usr/bin/env python3
"""Fuzz the Markdown link detectors behind the markdown-link-discipline hook.

The detectors read Markdown that the model wrote and must return findings for
any text. Path checks run against this repository read-only, with an empty
tracked set, so the run never writes a file.
"""

from __future__ import annotations

import sys
from pathlib import Path

import atheris

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "hooks"))

with atheris.instrument_imports():
    from _lib import markdown_link_detector as detector  # noqa: E402

DOC_PATHS = ["README.md", "docs/guide.md", "rules/new-rule.md", "specs/draft.md"]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def check_ranges(text: str) -> None:
    line_count = len(text.split("\n"))
    for start, end in detector.find_code_block_ranges(text):
        require(1 <= start <= end <= line_count, "code block range out of bounds")
    for line in text.split("\n"):
        for start, end in detector.find_link_url_ranges(line):
            require(0 <= start <= end <= len(line), "link range out of bounds")
        for match in detector.INLINE_CODE_SPAN.finditer(line):
            detector.is_already_linked(line, match.start(), match.end())
            detector.is_file_path_token(match.group(1))


def test_one_input(data: bytes) -> None:
    provider = atheris.FuzzedDataProvider(data)
    doc_path = provider.PickValueInList(DOC_PATHS)
    text = provider.ConsumeUnicodeNoSurrogates(len(data))
    check_ranges(text)
    detector.detect_findings(text, doc_path, REPO_ROOT, tracked=set())
    detector.detect_broken_link_targets(text, doc_path, REPO_ROOT, tracked=set())


def main() -> None:
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
