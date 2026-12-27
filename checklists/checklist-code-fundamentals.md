---
id: CHK-0001
name: checklist-code-fundamentals
description: Correctness, error handling, code quality and design, naming and readability, architecture and patterns
categories: [1, 3, 9, 10, 11]
scopes: []
always-load: true
triggers: [correctness, "error handling", naming, readability, "code quality", architecture]
tags: [architecture, review]
enforced-by: [hooks/todo-marker-blocker.py]
version: 1.0.0
---

# Code Fundamentals Checklist

Covers the checks every code change needs: correctness, error handling, design, naming and architecture. Always loaded, whatever the scope of the change. The routing tables are in [`README.md`](README.md).

## How to Apply

- **Completion gates:** trace every changed function through these categories before declaring done.
- **`/review`:** check each item against the diff.
- **`/assessment`:** check each item against the full implementation and rate it present, partial or missing.

A category whose concern the change does not touch is skipped, and the skip is stated.

## Categories

### 1. Correctness

- [ ] Every function does exactly what its name promises
- [ ] Traced logic with at least three inputs: normal case, edge case, invalid case
- [ ] No off-by-one errors in loops, slices, or array access
- [ ] Null, undefined, and empty values handled on every code path
- [ ] Boolean logic correct: no inverted conditions, missing negations, or wrong operator precedence
- [ ] Return values checked on every call that can fail
- [ ] No type coercion traps: strict equality, `===` where needed
- [ ] No unreachable code after early returns, throws, or breaks
- [ ] Switch statements have `break` and `default` where required
- [ ] Regex patterns correct, anchored, and safe from ReDoS
- [ ] Date/time handling timezone-aware with daylight saving edge cases considered
- [ ] Floating point comparisons use epsilon tolerance
- [ ] String handling encoding-safe with Unicode edge cases considered
- [ ] Recursive functions guaranteed to terminate with bounded stack depth

### 3. Error Handling

Retry parameters and HTTP status mapping: category 20.

- [ ] Every error path covered with context, not silently swallowed
- [ ] Error messages helpful for debugging without leaking internals
- [ ] Error propagation strategy consistent across modules
- [ ] No thrown exception that could crash a request handler unhandled
- [ ] Errors classified: transient, retry with backoff, permanent, fail immediately, or ambiguous such as retry with limit, or then fail
- [ ] Error handler self-protecting: logging failure inside handler falls back to stdout

**Reference:** [`standards/code-style.md`](../standards/code-style.md) covering Error Classification, Typed Error Returns

### 9. Code Quality and Design

- [ ] Functions under 30 lines. If not, decomposable
- [ ] Single responsibility: each function does one thing
- [ ] No code duplication. DRY respected without premature abstraction
- [ ] No magic numbers or hardcoded strings. Constants named and extracted
- [ ] No dead code, commented-out code, or leftover debug statements
- [ ] Dependencies flow inward. Business logic does not import framework-specific modules
- [ ] Composition over inheritance
- [ ] Side effects isolated and explicit
- [ ] No over-engineering: no unnecessary abstractions, factories, or patterns for a single use case
- [ ] No under-engineering: no inline SQL strings, no god functions, no 500-line files
- [ ] All loops and retries have explicit upper bounds
- [ ] No ignored return values. Every non-void result used or explicitly discarded with justification
- [ ] Preconditions asserted before irreversible operations and at trust boundaries
- [ ] Single export per file. One module, one responsibility, one export
- [ ] No module-level side effects: no I/O, network calls, global state mutations, or event listener registration at import time. Redis/database connections created at module scope are a common violation. If a module exports both pure functions and I/O functions, split or lazy-init
- [ ] Command-query separation: functions either change state or return data, never both
- [ ] No raw SQL when the project has an ORM or query builder
- [ ] Parse, don't validate: validation returns a typed value, not a boolean
- [ ] No deep nesting: max 3 levels of indentation. Guard clauses and early returns to flatten

### 10. Naming and Readability

- [ ] Variable names describe what the value IS, not how it was computed
- [ ] Function names describe what the function DOES, using verbs
- [ ] Boolean variables use `is`, `has`, `can`, `should` prefixes
- [ ] No single-letter variables outside of trivial loops such as `i`, or `j`
- [ ] No misleading names (e.g. `getUser` that also modifies state)
- [ ] Abbreviations avoided unless universally understood where `url`, `id`, `html` are fine; `usr`, `mgr`, `cfg` are not)
- [ ] File and module names consistent with the project's naming convention
- [ ] Code readable without comments. Every prose comment is a defect; the intent belongs in the name, the extracted function, or the type
- [ ] File ordering: main export first, then subcomponents, helpers, static content, types
- [ ] File naming follows domain convention: `name-of-content.type.ext`

### 11. Architecture and Patterns

- [ ] Change follows existing patterns in the codebase, except when existing patterns violate rules in `~/.claude/`. Rules always win over existing code style
- [ ] If a new pattern is introduced, it is justified and better than the existing one
- [ ] Coupling between modules appropriate. Changed code testable in isolation
- [ ] No circular dependencies introduced
- [ ] Configuration externalized. No environment-specific behavior hardcoded
- [ ] Decision reversibility considered: one-way doors, public API shape, database schema, data deletion get extra scrutiny
- [ ] Fan-out low: module depends only on abstractions it needs
- [ ] Law of Demeter: only call methods on direct dependencies, parameters, and objects you create
- [ ] Use-case functions for multi-step business flows: zero conditionals, zero loops, flat sequential calls to domain services
- [ ] No environment conditionals: never branch business logic on `NODE_ENV` or equivalent
- [ ] Domain exception boundary: domain logic throws domain-specific errors, not framework HTTP exceptions. Mapping happens at the boundary

## Neighbours

| Concern | Owner |
|---------|-------|
| Security of inputs, secrets and routes | [`checklist-security.md`](checklist-security.md) |
| Retry and HTTP status mapping for errors | [`checklist-resilience.md`](checklist-resilience.md) |
| Impact on callers, dependencies and other files | [`checklist-change-impact.md`](checklist-change-impact.md) |
| Tests and warnings | [`checklist-verification.md`](checklist-verification.md) |

## Related Standards

- [`standards/code-style.md`](../standards/code-style.md): error classification, typed error returns and the code style rules
- [`standards/design-philosophy.md`](../standards/design-philosophy.md): the design principles behind categories 9 and 11
- [`standards/software-complexity.md`](../standards/software-complexity.md): complexity limits for functions and modules
- [`rules/architecture-defaults.md`](../rules/architecture-defaults.md): the architecture choices a change starts from
