from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SKIP_REASON = (
    "needs a git checkout: the code under test lists tracked files with git ls-files"
)


def lacks_git_checkout(repo_root: Path, env: Mapping[str, str]) -> bool:
    """True when the tree has no .git and the run is local.

    CI always runs from a checkout, so a missing .git there is a broken setup
    that must fail the tests instead of skipping them.
    """
    return not (repo_root / ".git").exists() and not env.get("CI")


requires_git_checkout = pytest.mark.skipif(
    lacks_git_checkout(REPO_ROOT, os.environ), reason=SKIP_REASON
)
