---
id: CHK-0011
name: checklist-resilience
description: Error classification and retry, back pressure and load management, bulkhead isolation, external dependency resilience, graceful degradation
categories: [20, 23, 24, 35, 38]
scopes: [backend, api]
always-load: false
triggers: [retry, timeout, "circuit breaker", backpressure, degradation, bulkhead]
tags: [reliability]
enforced-by: []
version: 1.0.0
---

# Resilience Checklist

Covers how a system behaves when a dependency fails or load rises: retry, back pressure, isolation and degradation. Load it for backend and API changes that call another system. The routing tables are in [`README.md`](README.md).

## How to Apply

- **Completion gates:** check every new external call for a timeout, a retry policy and a fallback.
- **`/review`:** check each item against the diff.
- **`/assessment`:** check the failure modes and load limits of the implementation.

A change that calls no external system skips categories 24 and 35.

## Categories

### 20. Error Classification and Retry

- [ ] Every `catch` classifies the error as transient or permanent?
- [ ] Transient errors, timeout, 429, 503, connection reset: logged as warn, retried with exponential backoff + jitter?
- [ ] Permanent errors, 400, 404, validation, auth: logged as error, failed immediately, never retried?
- [ ] Ambiguous errors, 500, unknown: retried up to 3 times, then treated as permanent?
- [ ] Classification propagated upstream so callers can make informed decisions?
- [ ] No bare catch blocks that log and rethrow without classification?
- [ ] Retry parameters explicit: base delay, 100-500ms, multiplier, 2x, jitter , 0 to 50 percent, max retries such as 3 sync, or 5 async?
- [ ] Max delay cap set, never exceeds 30s between retries?
- [ ] Total retry time fits within the caller's timeout budget?
- [ ] Caught errors include context: what operation failed, with what input, and why?
- [ ] Async errors handled? No unhandled promise rejections? No missing `await`?
- [ ] Error propagation consistent? Not mixing thrown exceptions with returned error codes in the same layer?
- [ ] HTTP status codes correct for each error type: 400, 401, 403, 404, 409, 422, or 500?
- [ ] Partial failure: if step 3 of 5 fails, are steps 1-2 rolled back or is the state consistent?
- [ ] Batch processing: individual item failures reported without aborting the batch?
- [ ] Errors in cleanup code, finally blocks, defer handled separately?

**Reference:** [`standards/code-style.md`](../standards/code-style.md) covering Error Classification, [`standards/resilience.md`](../standards/resilience.md) covering Error Classification, Retry Strategy

### 23. Back Pressure and Load Management

- [ ] Every in-memory queue and channel has a max size?
- [ ] Behavior defined when queue is full such as reject, drop oldest, or block?
- [ ] Load shedding strategy: requests classified by priority, critical > important > deferrable?
- [ ] Overload responses use 503 with `Retry-After` header?
- [ ] Rate limiting on public endpoints?
- [ ] Plan for 10x traffic explicitly considered?

**Reference:** [`standards/resilience.md`](../standards/resilience.md) covering Back Pressure

### 24. Bulkhead Isolation

- [ ] Separate connection pool per external dependency?
- [ ] One slow dependency cannot exhaust the shared pool?
- [ ] Critical and non-critical workloads isolated such as separate processes, queues, or deployments?
- [ ] Per-tenant or per-priority queue isolation where applicable?

**Reference:** [`standards/resilience.md`](../standards/resilience.md) covering Bulkhead

### 35. External Dependency Resilience

- [ ] Explicit timeout on every external call such as connect + read for HTTP, statement for DB, or visibility for queues?
- [ ] No reliance on framework defaults such as often 30-60s, or too generous?
- [ ] Circuit breakers for services that may be degraded such as closed, open, or half-open?
- [ ] Circuit breaker trips on sustained failure, not a single error?
- [ ] Connection pooling: separate pool per external dependency?
- [ ] Pool size based on expected concurrency, not defaults or guesses?
- [ ] Idle timeout configured to reclaim unused connections?
- [ ] For serverless: connection proxy, RDS Proxy, PgBouncer to prevent exhaustion from cold starts?
- [ ] Graceful degradation: fallback behavior defined when a dependency is unavailable?
- [ ] Non-critical Redis reads wrapped in try/catch with safe default? A price enhancement, view counter, or recommendation score must not crash the critical path if Redis is down. See [`standards/redis.md`](../standards/redis.md) "Non-Critical Redis Fallback"
- [ ] Health check readiness endpoint reflects dependency status?

**Reference:** [`standards/resilience.md`](../standards/resilience.md) covering Circuit Breakers, Timeouts, [`standards/database.md`](../standards/database.md) covering Connection Management, [`standards/redis.md`](../standards/redis.md) covering Non-Critical Redis Fallback

### 38. Graceful Degradation

- [ ] Each external dependency has a defined fallback UX when unavailable?
- [ ] Core user flows work without non-critical dependencies such as recommendations, analytics, or notifications?
- [ ] Fallback responses identified per dependency: cached data, default values, or reduced functionality?
- [ ] Degraded state communicated to the user? No silent failures that look like empty data.
- [ ] Degraded paths tested? Chaos testing or dependency kill switches exercised?
- [ ] Blast radius analyzed? A single dependency failure does not cascade to unrelated features.
- [ ] Timeout-based degradation: if a dependency is slow but not down, the system switches to fallback before the user notices?
- [ ] RTO, Recovery Time Objective and RPO, Recovery Point Objective defined per service? How fast must it recover, and how much data loss is tolerable?
- [ ] Backup strategy validated? Backups tested with actual restore, not just "backups run nightly."
- [ ] Cross-region failover plan exists for critical services? Traffic can shift to a secondary region if the primary is unavailable.
- [ ] Chaos engineering practiced? Failure injection tested in non-production or controlled production environments.
- [ ] Game days scheduled? Team exercises simulating outages to validate runbooks, monitoring, and incident response.

**Reference:** [`standards/resilience.md`](../standards/resilience.md) covering Circuit Breakers, Timeouts

## Neighbours

| Concern | Owner |
|---------|-------|
| Error handling in code | [`checklist-code-fundamentals.md`](checklist-code-fundamentals.md) |
| Async processing resilience | [`checklist-messaging.md`](checklist-messaging.md) |
| Capacity planning | [`checklist-capacity-continuity.md`](checklist-capacity-continuity.md) |

## Related Standards

- [`standards/resilience.md`](../standards/resilience.md): circuit breakers, timeouts, back pressure and bulkheads
- [`standards/code-style.md`](../standards/code-style.md): error classification
- [`standards/sre-practices.md`](../standards/sre-practices.md): SRE practice for failure handling
