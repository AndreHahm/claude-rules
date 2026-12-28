# verification-pack

Evidence before done: verification and completion gates, found-fix scope, the render gate for visible changes, the TDD gate, test isolation, and guards against weakened tests and coverage exclusions.

<!-- BEGIN GENERATED: install -->
## Install

```text
/plugin marketplace add AndreHahm/claude-rules
/plugin install verification-pack@andres-claude-rules
```
<!-- END GENERATED: install -->

## How it runs

Installing this pack adds its rules to the session context at start, runs its hooks through the pack launcher, offers its skills, and ships the standards and other files those cite.

The symlink setup from [`SETUP.md`](../../SETUP.md) covers everything this pack does. When both are active, the setup wins: a hook script or rule file that the setup runs or holds byte for byte loads only from the setup. [`plugins/README.md`](../README.md) explains how packs load and lists their limits.

## What is included

| Kind | Files |
|:-----|:------|
| Rules | [`verification.md`](../../rules/verification.md), [`found-fix.md`](../../rules/found-fix.md), [`frontend-render-gate.md`](../../rules/frontend-render-gate.md), [`testing.md`](../../rules/testing.md) |
| Standards | [`verification.md`](../../standards/verification.md), [`confidence-and-evidence.md`](../../standards/confidence-and-evidence.md), [`completion-gates.md`](../../standards/completion-gates.md), [`found-fix.md`](../../standards/found-fix.md), [`frontend-render-gate.md`](../../standards/frontend-render-gate.md), [`testing.md`](../../standards/testing.md) |
| Hooks | [`tdd-gate.py`](../../hooks/tdd-gate.py), [`commit-test-weakening.py`](../../hooks/commit-test-weakening.py), [`coverage-exclusion-guard.py`](../../hooks/coverage-exclusion-guard.py), [`found-fix-rationalization-blocker.py`](../../hooks/found-fix-rationalization-blocker.py), [`frontend-render-gate.py`](../../hooks/frontend-render-gate.py), [`test-isolation-guard.py`](../../hooks/test-isolation-guard.py), [`test-isolation-push-gate.py`](../../hooks/test-isolation-push-gate.py), [`mock-internal-blocker.py`](../../hooks/mock-internal-blocker.py), [`test-aaa-markers.py`](../../hooks/test-aaa-markers.py) |
| Skills | [`test`](../../skills/test/SKILL.md), [`tdd`](../../skills/tdd/SKILL.md) |
