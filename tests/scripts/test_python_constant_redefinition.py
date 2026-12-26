from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
HOOKS_DIR = REPO_ROOT / "hooks"
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

from _lib import python_constant_redefinition as redefinition  # noqa: E402
from _lib.python_mutation_detectors import find  # noqa: E402

CASES: dict[str, tuple[str, tuple[int, ...]]] = {
    "plain": ("LIMIT = 1\nLIMIT = 2\n", (2,)),
    "three plain": ("LIMIT = 1\nLIMIT = 2\nLIMIT = 3\n", (2, 3)),
    "annotated first": ("LIMIT: int = 1\nLIMIT = 2\n", (2,)),
    "annotated later": ("LIMIT = 1\nLIMIT: int = 2\nLIMIT = 3\n", (2, 3)),
    "two annotated": ("LIMIT: int = 1\nLIMIT: int = 2\n", (2,)),
    "bare annotation": ("LIMIT: int\nLIMIT = 2\n", (2,)),
    "augmented": ("LIMIT = 1\nLIMIT += 2\n", (2,)),
    "tuple unpacking": ("LIMIT, OTHER = 1, 2\nLIMIT = 3\n", (2,)),
    "starred": ("LIMIT = 1\n*LIMIT, OTHER = [1, 2]\n", (2,)),
    "for target": ("for LIMIT in range(3):\n    pass\nLIMIT = 5\n", (3,)),
    "while body": ("while True:\n    LIMIT = 1\n    break\nLIMIT = 2\n", (4,)),
    "with block": ('with open("x"):\n    LIMIT = 1\nLIMIT = 2\n', (3,)),
    "with as": ('LIMIT = 1\nwith open("x") as LIMIT:\n    pass\n', (2,)),
    "walrus": ("LIMIT = 1\nif (LIMIT := 2):\n    pass\n", (2,)),
    "comprehension": (
        "LIMIT = 1\nX = [LIMIT for LIMIT in range(3)]\n"
        "Y = [(LIMIT := v) for v in range(3)]\n",
        (3,),
    ),
    "lambda walrus stays local": ("LIMIT = 1\nf = lambda: (LIMIT := 2)\n", ()),
    "import as": ("import os as LIMIT\nLIMIT = 2\n", (2,)),
    "plain import": ("import LIMIT\nLIMIT = 2\n", (2,)),
    "dotted import": ("import LIMIT.path\nLIMIT = 2\n", (2,)),
    "from import": ("from os import LIMIT\nLIMIT = 2\n", (2,)),
    "star import": ("from os import *\nLIMIT = 2\n", ()),
    "import then annotation": ("import os as LIMIT\nLIMIT: int = 2\n", (2,)),
    "except as": (
        "LIMIT = 1\ntry:\n    pass\nexcept ValueError as LIMIT:\n    pass\n",
        (4,),
    ),
    "try and except": (
        "try:\n    LIMIT = 1\nexcept ValueError:\n    LIMIT = 2\n",
        (4,),
    ),
    "try else and finally": (
        "try:\n    pass\nexcept ValueError:\n    pass\nelse:\n    LIMIT = 1\n"
        "finally:\n    LIMIT = 2\n",
        (8,),
    ),
    "del then rebind": ("LIMIT = 1\ndel LIMIT\nLIMIT = 2\n", (3,)),
    "match capture": ("LIMIT = 1\nmatch 3:\n    case LIMIT:\n        pass\n", (3,)),
    "match star and rest": (
        "LIMIT = 1\nOTHER = 1\nmatch [1]:\n    case [*LIMIT]:\n        pass\n"
        "    case {**OTHER}:\n        pass\n",
        (4, 6),
    ),
    "match cases": (
        'import sys\nmatch sys.platform:\n    case "linux":\n        LIMIT = 1\n'
        "    case _:\n        LIMIT = 2\n",
        (6,),
    ),
    "runtime if and else": (
        'import os\nif os.environ.get("X"):\n    LIMIT = 1\nelse:\n    LIMIT = 2\n',
        (5,),
    ),
    "assignment then if": ("LIMIT = 1\nif LIMIT:\n    LIMIT = 2\n", (3,)),
    "function body": (
        "def f() -> int:\n    LIMIT = 1\n    LIMIT = 2\n    return LIMIT\n",
        (3,),
    ),
    "function if and else": (
        "def f(a: bool) -> int:\n    if a:\n        LIMIT = 1\n    else:\n"
        "        LIMIT = 2\n    return LIMIT\n",
        (5,),
    ),
    "async function body": (
        "async def f() -> None:\n    LIMIT = 1\n    async for LIMIT in g():\n"
        "        pass\n    async with g() as LIMIT:\n        pass\n",
        (3, 5),
    ),
    "class body": ("class A:\n    LIMIT = 1\n    LIMIT = 2\n", (3,)),
    "shadowing in a function": (
        "LIMIT = 1\ndef f() -> int:\n    LIMIT = 2\n    return LIMIT\n",
        (),
    ),
    "global rebinding": (
        "LIMIT = 1\ndef f() -> None:\n    global LIMIT\n    LIMIT = 2\n",
        (4,),
    ),
    "nonlocal rebinding": (
        "def f() -> None:\n    LIMIT = 1\n    def g() -> None:\n"
        "        nonlocal LIMIT\n        LIMIT = 2\n",
        (5,),
    ),
    "attribute": ("class A:\n    LIMIT = 1\nA.LIMIT = 2\n", ()),
    "variable beside def and class": (
        "LIMIT = 1\ndef LIMIT() -> None: ...\nOTHER = 1\nclass OTHER: ...\n",
        (1, 3),
    ),
    "def then variable": ("def LIMIT() -> None: ...\nLIMIT = 1\n", (2,)),
    "two defs": ("def LIMIT() -> None: ...\ndef LIMIT() -> None: ...\n", ()),
    "lower case": ("x = 1\nx = 2\n", ()),
    "name patterns": (
        "Limit = 1\nLimit = 2\n_LIMIT = 1\n_LIMIT = 2\nA1 = 1\nA1 = 2\n"
        "_1 = 1\n_1 = 2\n__ = 1\n__ = 2\n_ = 1\n_ = 2\n__ALL = 1\n__ALL = 2\n",
        (4, 6, 8, 14),
    ),
    "platform if and else": (
        'import sys\nif sys.platform == "linux":\n    LIMIT = 1\nelse:\n    LIMIT = 2\n',
        (),
    ),
    "platform elif chain": (
        'import sys\nif sys.platform == "linux":\n    LIMIT = 1\n'
        'elif sys.platform == "darwin":\n    LIMIT = 2\nelse:\n    LIMIT = 3\n',
        (),
    ),
    "two platform ifs": (
        'import sys\nif sys.platform == "linux":\n    LIMIT = 1\n'
        'if sys.platform == "darwin":\n    LIMIT = 2\n',
        (),
    ),
    "unreachable platform branch": (
        'import sys\nif sys.platform == "win32":\n    LIMIT = 1\nLIMIT = 2\n',
        (),
    ),
    "platform startswith and not equal": (
        'import sys\nif sys.platform.startswith("linux"):\n    LIMIT = 1\nelse:\n'
        '    LIMIT = 2\nif sys.platform != "linux":\n    OTHER = 1\nelse:\n'
        "    OTHER = 2\nOTHER = 3\n",
        (5, 10),
    ),
    "type checking branches": (
        "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    LIMIT = 1\n"
        "else:\n    LIMIT = 2\n",
        (),
    ),
    "typing attribute and not": (
        "import typing\nif typing.TYPE_CHECKING:\n    LIMIT = 1\nLIMIT = 2\n"
        "if not typing.TYPE_CHECKING:\n    OTHER = 1\nOTHER = 2\n",
        (4,),
    ),
    "version branches": (
        "import sys\nif sys.version_info >= (3, 11):\n    LIMIT = 1\nelse:\n"
        "    LIMIT = 2\n",
        (),
    ),
    "version forms": (
        "import sys\nif sys.version_info < (3, 0):\n    LIMIT = 1\nLIMIT = 2\n"
        "if sys.version_info[0] == 2:\n    OTHER = 1\nOTHER = 2\n",
        (),
    ),
    "literal tests": (
        'if 1:\n    A = 1\nelse:\n    A = 2\nif "":\n    B = 1\nB = 2\n'
        "if None:\n    C = 1\nC = 2\nif 0.0:\n    D = 1\nD = 2\n"
        'if "x":\n    E = 1\nelse:\n    E = 2\n',
        (),
    ),
    "unknown static forms": (
        "import sys\nfrom typing import TYPE_CHECKING\nPLAT = 1\nif sys.argv[0]:\n    A = 1\nA = 2\n"
        "if sys.platform == PLAT:\n    B = 1\nB = 2\n"
        "if (3, 0) < sys.version_info < (4, 0):\n    C = 1\nC = 2\n"
        'if sys.platform < "linux":\n    D = 1\nD = 2\n'
        "if TYPE_CHECKING and sys.argv:\n    E = 1\nE = 2\n"
        "if not sys.argv:\n    F = 1\nF = 2\n"
        "if sys.version_info in [(3, 14)]:\n    G = 1\nG = 2\n"
        'if sys.version_info >= (3, "x"):\n    H = 1\nH = 2\n'
        "if sys.platform:\n    J = 1\nJ = 2\n"
        "if sys.version_info[PLAT] == 3:\n    K = 1\nK = 2\n"
        "if sys.version_info[7] == 3:\n    L = 1\nL = 2\n"
        "if sys.maxsize > 1:\n    M = 1\nM = 2\n",
        (6, 9, 12, 15, 18, 21, 24, 27, 30, 33, 36, 39),
    ),
    "boolean and literal tests": (
        "import sys, os\nfrom typing import TYPE_CHECKING\nif False:\n    A = 1\n"
        'A = 2\nif TYPE_CHECKING and sys.platform == "win32":\n    B = 1\nB = 2\n'
        'if sys.platform == "win32" or sys.version_info < (3, 0):\n    C = 1\n'
        'C = 2\nif os.name == "nt":\n    D = 1\nD = 2\n'
        "if sys.version_info >= (3, 8) and sys.version_info < (3, 9):\n"
        "    E = 1\nE = 2\nif sys.version_info[:2] == (2, 7):\n    F = 1\nF = 2\n",
        (20,),
    ),
}


@pytest.fixture(autouse=True)
def _linux_host(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(redefinition, "PLATFORM", "linux")
    monkeypatch.setattr(redefinition, "OS_NAME", "posix")
    monkeypatch.setattr(redefinition, "VERSION_INFO", (3, 14, 0))


@pytest.mark.parametrize(("source", "expected"), CASES.values(), ids=CASES.keys())
def test_redefinitions_match_pyright(source: str, expected: tuple[int, ...]) -> None:
    # Arrange
    tree = ast.parse(source)

    # Act
    findings = redefinition.constant_redefinition_findings(tree)

    # Assert
    assert tuple(f.line for f in findings) == expected


def test_the_message_names_the_constant() -> None:
    # Arrange
    tree = ast.parse("LIMIT = 1\nLIMIT = 2\n")

    # Act
    findings = redefinition.constant_redefinition_findings(tree)

    # Assert
    assert [(f.message, f.blocking) for f in findings] == [
        ("constant LIMIT is reassigned; a constant is assigned once", True)
    ]


def test_the_guard_detector_reports_a_redefinition() -> None:
    # Arrange
    source = "LIMIT = 1\nLIMIT = 2\n"

    # Act
    findings = find(source)

    # Assert
    assert [f.line for f in findings] == [2]


def test_a_suppression_comment_silences_a_redefinition() -> None:
    # Arrange
    source = "LIMIT = 1\nLIMIT = 2  # noqa: constant reset for the test\n"

    # Act
    findings = find(source)

    # Assert
    assert findings == ()
