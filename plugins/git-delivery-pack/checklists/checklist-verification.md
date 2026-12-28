---
id: CHK-0003
name: checklist-verification
description: Testing, zero warnings, testability
categories: [8, 17, 41]
scopes: [tests]
always-load: true
triggers: [test, coverage, warning, mock, testability]
tags: [testing, verification]
enforced-by: [hooks/test-aaa-markers.py, hooks/test-isolation-guard.py, hooks/mock-internal-blocker.py, hooks/commit-test-weakening.py, hooks/tdd-gate.py]
version: 1.0.0
---

# Verification Checklist

Covers the evidence that a change works: tests, warnings and the testability of the design. Always loaded, and checked in depth when test files change. The routing tables are in [`README.md`](README.md).

## How to Apply

- **Completion gates:** run the tests and checks that cover the change and confirm zero warnings before declaring done.
- **`/review`:** check the tests, mocks and suppressions in the diff.
- **`/assessment`:** check the test strategy, coverage and warning baseline of the implementation.

No category here is skipped for a code change. A change that alters only prose skips categories 8 and 41.

## Categories

### 8. Testing

#### Coverage

- [ ] Every new function/method has tests
- [ ] Every code branch tested: success, each error case, each edge case
- [ ] Coverage at 100% on every changed and related file, with no exclusion directive or omit entry for hand-written code
- [ ] Tests never depend on the developer's machine: a test that creates a git repository sets its identity, a test that reads a dotfile points `HOME` at a temp directory, and each platform branch is covered on a platform CI runs
- [ ] No existing test file deleted to make the change pass; a deleted test names the removed behavior or the place the test moved
- [ ] Every user-facing entry point and requirement scenario has an end-to-end test
- [ ] Integration tests for database operations, not mocked unit tests

#### Test quality

- [ ] The only comments in a test are the three bare markers `Arrange`, `Act`, `Assert` in the language's comment syntax. Every other comment in a test is a defect. See [`standards/testing.md`](../standards/testing.md) Test Structure for the full policy
- [ ] Every test body is three blocks in the order Arrange, Act, Assert, each opened by its marker and separated by one blank line. Nothing follows a marker on its line
- [ ] Exactly one call to the unit under test per test, with its result bound to a name. Two calls means two behaviors and two tests
- [ ] No assertion inside the arrange block, no setup between the act and the assertions
- [ ] Expected-throw tests keep all three blocks: Act binds the pending promise or a thunk, or wraps the call in `pytest.raises`, and Assert checks the binding. Shared arrangement hoisted to `beforeEach` or a fixture leaves an Arrange block that binds what the act uses
- [ ] Test names describe behavior, not implementation. Prefer `"should reject expired token"` over `"test validateToken"`
- [ ] Assertions specific enough to catch regressions. Not just `toBeTruthy()` when a specific value matters
- [ ] No test-only backdoors in production code
- [ ] Tests independent: no shared mutable state between tests, no ordering dependency
- [ ] Tests verify the behavior they claim to test, not just that no error was thrown
- [ ] Negative tests present: invalid input, unauthorized access, missing resources
- [ ] Boundary value tests: empty arrays, zero, max int, empty string, null
- [ ] Test data uses fake data generator with deterministic seed. No hardcoded static values. See [`standards/testing.md`](../standards/testing.md) Test Data for the library table and seeding guidelines
- [ ] Contract tests at service boundaries: consumer expectations verified against provider responses
- [ ] Property-based tests for complex logic: invariants hold across randomized inputs, not just hand-picked examples
- [ ] Every new or modified write path has a concurrent-duplicate test: N parallel identical calls, N at 10 or more, asserting one effect and a defined outcome for the losers
- [ ] Every new or modified write path has a sequential-duplicate test: call twice, assert one effect and a replayed response. Restart the process between the calls when a dedup store is involved. See [`standards/testing.md`](../standards/testing.md) Write-Path Tests

#### Determinism

- [ ] No dependency on current time, unseeded random values, network calls, shared database state, execution order, timing delays, or file system state. See [`standards/testing.md`](../standards/testing.md) Deterministic Tests for the full flakiness table
- [ ] Each test owns its data: rows created in the test or `beforeEach`, never shared from `beforeAll`; identities from `randomUUID`, never from the seed; every read, delete, and update scoped to rows the test owns. See [`standards/testing.md`](../standards/testing.md) Data Ownership
- [ ] Code that reads or writes a whole table or a singleton row runs in a database of its own
- [ ] No retries, no fixed sleep waiting for a condition, no fake timers over `nextTick` or `setImmediate` while real I/O runs
- [ ] Each changed test passes alone, shuffled, twice on the same database, and beside its neighbours
- [ ] Snapshot tests strip non-deterministic values: timestamps, UUIDs, random tokens

#### Mock policy (STRICT, blocking issue)

See [`standards/testing.md`](../standards/testing.md) Mocks Policy for the full mock policy with rationale.

- [ ] Database, Redis, queues, and caches use real connections via docker-compose, with each test seeding and removing its own rows
- [ ] Own services and modules tested with real implementations, not mocks
- [ ] Only external third-party APIs, time, and randomness are mocked
- [ ] Any mock of internal infrastructure is a **blocking issue**

#### Snapshot policy

- [ ] Snapshots used only for serialized output, rendered component trees, or generated code. Not for business logic
- [ ] Snapshot updates reviewed in the diff, not blindly accepted
- [ ] Snapshots small and focused. No 500-line snapshots
- [ ] Non-deterministic values stripped or masked before comparing

#### Scenario planning and isolation

- [ ] Test scenario planning: each requirement mapped to test scenarios with P0/P1/P2 priority before implementation
- [ ] Test tagging for selective execution: `@unit`, `@integration`, `@e2e`, `@slow`, `@smoke`
- [ ] Test resource isolation: random ports, per-worker databases, OS temp directories, env var restore after each test
- [ ] Hidden effect tests for write operations: failed operations do not mutate data. Assert both the error AND that the database is unchanged
- [ ] Overdoing tests for targeted operations: control records remain untouched after operating on a different record

**Reference:** [`standards/testing.md`](../standards/testing.md), the full testing philosophy, policies, and guidelines

### 17. Zero Warnings

Treat every warning as an error. A warning ignored today becomes a broken build after the next dependency update. Zero tolerance, no exceptions.

#### Strictness configuration

- [ ] Compiler, type checker, and linter configured at maximum strictness. See [`standards/code-style.md`](../standards/code-style.md) "Maximum Compiler and Checker Strictness" for per-language requirements
- [ ] No strictness flags intentionally disabled without a documented reason in the config file
- [ ] When joining an existing project with missing strictness flags, add them and fix resulting errors in the same PR

#### Tooling warnings

- [ ] Compiler and type checker output has zero warnings. `tsc`, `-Wall`, `mypy --strict`, `clippy`: all clean
- [ ] Linter output has zero warnings, not just zero errors. Warning-severity findings are findings
- [ ] Formatter reports zero changes needed. Run in check mode before committing
- [ ] Build output has zero warnings. Unused imports, implicit-any, deprecated API calls: all resolved
- [ ] Test runner output has zero warnings. Deprecation notices, experimental API notices, plugin compatibility warnings: all resolved
- [ ] CI pipeline output has zero non-fatal annotations. Deprecation notices, version warnings, action warnings: all resolved

#### Runtime warnings

- [ ] No `console.warn` calls from code under test or during development. If the code warns, either fix the cause or remove the warning if it is no longer relevant
- [ ] No framework or driver warnings during startup, test execution, or normal operation
- [ ] No deprecation warnings from dependencies used in the code being changed

#### Suppression policy

- [ ] No warning suppression without a documented justification. `// eslint-disable`, `@ts-ignore`, `#pragma warning disable`, `@SuppressWarnings`, `# type: ignore`: each carries the reason on the directive itself, in the trailing `-- reason` slot the tool provides
- [ ] Suppression justifications never say just "it works" or "not needed". State the specific reason
- [ ] When modifying a file with existing suppressions, verify each suppression is still necessary. Remove stale ones

#### Warning baseline

- [ ] Warning count in changed files is equal to or lower than before the change. Never increase it
- [ ] When modifying a file that already has warnings, fix the warnings in the code you touch. Existing warnings are not permission to add more
- [ ] After all tools run, scan the full output for: `warn`, `warning`, `deprecated`, `deprecation`, `notice`, `WARN`, `WARNING`. If any appear, the task is not done

### 41. Testability

- [ ] Dependencies injected, not instantiated inline? Every external dependency replaceable in tests without mocking frameworks.
- [ ] Pure functions extracted from I/O? Business logic testable without databases, networks, or file systems.
- [ ] Functional core, imperative shell? Core domain logic is pure and tested exhaustively, I/O is thin and tested via integration.
- [ ] Contract tests at service boundaries? Consumer-driven contracts verify that provider changes do not break consumers.
- [ ] Load test coverage for critical paths? Performance regressions caught before production, not after.
- [ ] Feature flags testable? Both sides of every flag exercised in tests.
- [ ] Test data builders or factories used? No brittle test setup with hardcoded object literals duplicated across tests.
- [ ] Time and randomness injectable? Tests do not depend on the current clock or random output.

**Reference:** [`standards/testing.md`](../standards/testing.md) covering Philosophy, Mocks Policy, [`standards/code-style.md`](../standards/code-style.md) covering Immutability

## Neighbours

| Concern | Owner |
|---------|-------|
| Visual evidence for visible changes | [`checklist-frontend.md`](https://github.com/AndreHahm/claude-rules/blob/main/checklists/checklist-frontend.md) |
| Deployment and post-deploy verification | [`checklist-delivery.md`](https://github.com/AndreHahm/claude-rules/blob/main/checklists/checklist-delivery.md) |

## Verification

`make test` runs the suite with branch coverage. `make lint` and `make typecheck` must finish with zero warnings.

## Related Standards

- [`standards/testing.md`](../standards/testing.md): the full testing philosophy, mock policy and coverage rules
- [`standards/verification.md`](https://github.com/AndreHahm/claude-rules/blob/main/standards/verification.md): what counts as evidence that work is done
- [`standards/completion-gates.md`](https://github.com/AndreHahm/claude-rules/blob/main/standards/completion-gates.md): the gates that run these checks before done
- [`rules/testing.md`](https://github.com/AndreHahm/claude-rules/blob/main/rules/testing.md): the always-loaded testing core
