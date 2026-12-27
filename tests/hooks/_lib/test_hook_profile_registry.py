from __future__ import annotations

from pathlib import Path

from hooks._lib.hook_profile import ALWAYS_ON_HOOKS, PROFILES

HOOKS_DIR = Path(__file__).resolve().parents[3] / "hooks"
GATE_CALLS = ("should_run(", "run_guard(")


def _scripts() -> dict[str, str]:
    return {
        path.stem: path.read_text(encoding="utf-8")
        for path in sorted(HOOKS_DIR.glob("*.py"))
    }


def _profiled() -> frozenset[str]:
    return frozenset().union(*PROFILES.values())


def test_every_hook_is_profiled_or_always_on():
    # Arrange
    scripts = frozenset(_scripts())

    # Act
    unregistered = scripts - _profiled() - ALWAYS_ON_HOOKS

    # Assert
    assert unregistered == frozenset()


def test_profiles_and_always_on_name_only_existing_hooks():
    # Arrange
    scripts = frozenset(_scripts())

    # Act
    unknown = (_profiled() | ALWAYS_ON_HOOKS) - scripts

    # Assert
    assert unknown == frozenset()


def test_no_hook_is_both_profiled_and_always_on():
    # Arrange
    profiled = _profiled()

    # Act
    overlap = profiled & ALWAYS_ON_HOOKS

    # Assert
    assert overlap == frozenset()


def test_profiled_hooks_check_the_profile_and_always_on_hooks_do_not():
    # Arrange
    scripts = _scripts()

    # Act
    mismatched = sorted(
        hook_id
        for hook_id, text in scripts.items()
        if any(call in text for call in GATE_CALLS) != (hook_id in _profiled())
    )

    # Assert
    assert mismatched == []
