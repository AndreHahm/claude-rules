---
id: CHK-0002
name: checklist-change-impact
description: Backward compatibility, dependencies, cross-file consistency, cascading fix analysis, API contract design
categories: [12, 13, 15, 16, 34]
scopes: []
always-load: true
triggers: ["backward compatibility", dependency, "cross-file", cascade, "api contract"]
tags: [contract, review]
enforced-by: []
version: 1.0.0
---

# Change Impact Checklist

Covers what a change does to everything around it: compatibility, dependencies, consistency across files, the knock-on effects of a fix, and API contracts. Always loaded, whatever the scope of the change. The routing tables are in [`README.md`](README.md).

## How to Apply

- **Completion gates:** read the whole diff as one change and check how it affects callers, contracts and other files.
- **`/review`:** check each item against the diff.
- **`/assessment`:** check each item against the public interfaces and dependency set of the implementation.

Category 34 is skipped when the change adds or alters no API surface.

## Categories

### 12. Backward Compatibility

- [ ] Change does not break existing callers, consumers, or clients. Function signatures, API responses, event payloads, and configuration formats checked
- [ ] If a public function signature changed, all callers in the codebase are updated
- [ ] If an API response shape changed, frontend consumers and external integrations are updated
- [ ] If a database column was renamed, removed, or retyped, the migration follows the safe pattern such as add new, dual-write, migrate readers, or drop old
- [ ] If a message or event schema changed, existing consumers can still process old messages in flight
- [ ] If environment variables were renamed or removed, deployment configs, CI pipelines, and documentation are updated
- [ ] If a feature was removed, a deprecation path or migration guide exists

### 13. Dependencies

- [ ] New dependency justified. Could this be done with existing code or stdlib?
- [ ] Dependency actively maintained with recent commits and no known vulnerabilities
- [ ] Version pinned exactly in lockfile
- [ ] License compatible with the project such as no GPL in MIT projects, or no AGPL in SaaS without compliance
- [ ] Bundle size impact acceptable for frontend dependencies
- [ ] Dev dependencies correctly separated from production dependencies
- [ ] Transitive dependencies audited: no known vulnerabilities in the dependency tree
- [ ] No duplicate packages solving the same problem such as two HTTP clients, or two date libraries
- [ ] Type definitions available, native or via `@types/*`, for TypeScript projects
- [ ] License compatible with all project dependencies. No transitive GPL in MIT projects
- [ ] Bundle size delta measured for frontend dependencies. No single dependency adds more than 50KB gzipped without justification
- [ ] Installed with pnpm or uv against a committed `pnpm-lock.yaml` or `uv.lock`; no `package-lock.json`, `yarn.lock`, or bare `pip install` left in scripts, docs, or CI

### 15. Cross-File Consistency

Review the diff as a whole after per-file checks. Look for contradictions between files.

- [ ] Design assumptions consistent across files. No file assumes graceful degradation while another enforces a hard dependency on the same resource
- [ ] Module-level side effects traced. New imports do not trigger connections, env validation throws, or scheduled tasks that change startup behavior
- [ ] Configuration complete. Every new env var, dependency, or infrastructure requirement is also added to `.env.example`, Docker configs, CI pipelines, and documentation
- [ ] Contracts aligned across boundaries. Frontend sends data in the exact format backend expects: header names, field names, parameter types, and positions all match
- [ ] Error types flow correctly. Errors thrown in one module are caught and handled correctly by callers
- [ ] Symmetry maintained. Resources acquired are released on all paths. Features enabled can be disabled
- [ ] Shared types aligned. DTOs, enums, and interfaces used across module boundaries have a single definition, not copies
- [ ] Feature flag states consistent. If a flag guards behavior in one file, all related files respect the same flag
- [ ] Env var completeness. Every env var referenced in code exists in `.env.example`, Docker Compose, CI/CD, and Terraform with matching names
- [ ] Error type consistency. Domain error classes used across modules share a common base or discriminant, not ad-hoc strings
- [ ] Delivery path consistency. When the same data is served via REST, WebSocket, background job, or other paths, the business logic, pricing, permissions, formatting is identical across all paths. No path reimplements the calculation inline. See [`standards/code-style.md`](../standards/code-style.md) "Delivery Path Consistency"

### 16. Cascading Fix Analysis

For every issue found in all other categories, evaluate the downstream effects of the fix.

- [ ] Would the fix introduce a new dependency, env var, or startup requirement?
- [ ] Would the fix change a function signature or public interface, breaking callers not in this diff?
- [ ] Would the fix require coordinated changes in files not touched by this PR?
- [ ] Would the fix change error behavior that other code relies on?
- [ ] Would the fix need new tests that are not mentioned?

When any answer is yes, the fix must include a note about downstream effects. The goal: every issue and its cascading consequences are addressed in a single iteration.

### 34. API Contract Design

- [ ] Resources are plural nouns, actions use HTTP methods, max 2 levels of nesting?
- [ ] Status codes correct: 201 for creates with Location header, 204 for no-content, 409 for conflicts, 422 for validation?
- [ ] Error response shape consistent: machine-readable code, human message, requestId, optional field details?
- [ ] No stack traces or internal paths exposed in production error responses?
- [ ] Request/response shapes consistent with existing endpoints?
- [ ] Pagination on all list endpoints? Strategy chosen such as cursor-based default, or offset-based for random access?
- [ ] Default and maximum page size set?
- [ ] Filtering and sorting on list endpoints?
- [ ] Versioning strategy: URL path (`/v1/...`), at most two major versions active?
- [ ] Deprecation lifecycle: `Deprecation` and `Sunset` headers, monitoring, documented migration path?
- [ ] Rate limiting headers on every response, `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`?
- [ ] `Retry-After` header on 429 responses?
- [ ] POST endpoints that create resources support `Idempotency-Key` header?
- [ ] Bulk operations return per-item results with individual status codes?
- [ ] ISO 8601 dates, UTC timestamps, `Content-Type` header set?
- [ ] Collections wrapped in `data` field? Consistent response envelope?
- [ ] Response includes only necessary data? No over-fetching?

**Reference:** [`standards/api-design.md`](../standards/api-design.md)

## Neighbours

| Concern | Owner |
|---------|-------|
| Supply chain risk of new dependencies | [`checklist-security.md`](checklist-security.md) |
| Schema evolution and migrations | [`checklist-schema-change.md`](checklist-schema-change.md) |
| Documentation accuracy | [`checklist-writing.md`](checklist-writing.md) |

## Related Standards

- [`standards/api-design.md`](../standards/api-design.md): API contract rules behind category 34
- [`standards/graphql-api-design.md`](../standards/graphql-api-design.md): GraphQL specifics for category 34
- [`standards/contract-testing.md`](../standards/contract-testing.md): how contracts are verified
- [`rules/surgical-edits.md`](../rules/surgical-edits.md): keeping a change scoped to what it must touch
