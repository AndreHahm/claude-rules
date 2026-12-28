from __future__ import annotations

from pathlib import Path

from hooks._lib import knowledge_notes

VAULT_HEALTH_RELATIVE = Path(".ci") / "vault_health.py"
MISSING_REASON = (
    "vault linter not found: set SECOND_BRAIN_VAULT to a vault with "
    f"{VAULT_HEALTH_RELATIVE.as_posix()}"
)


def vault_health_path() -> Path | None:
    """The vault's structural linter, or None when this machine has none.

    The vault is resolved the way the hooks resolve it: SECOND_BRAIN_VAULT,
    falling back to the default vault folder.
    """
    root = knowledge_notes.vault_root()
    if root is None:
        return None
    linter = root / VAULT_HEALTH_RELATIVE
    return linter if linter.is_file() else None
