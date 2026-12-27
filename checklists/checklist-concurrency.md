---
id: CHK-0007
name: checklist-concurrency
description: Concurrency, atomicity and transactions, concurrency control, distributed locking, immutability
categories: [4, 19, 25, 28, 30]
scopes: [backend, events, webhook]
always-load: false
triggers: [concurrency, race, transaction, lock, immutability, async]
tags: [concurrency]
enforced-by: [hooks/redis-atomicity.py, hooks/check-then-act-blocker.py, hooks/transaction-scope-guard.py, hooks/concurrent-fanout-guard.py, hooks/python-mutation-guard.py, hooks/polyglot-immutability-guard.py]
version: 1.0.0
---

# Concurrency Checklist

Covers what happens when code runs more than once at the same time: races, transactions, locks and shared mutable state. Load it for backend, event and webhook changes and for any write path. The routing tables are in [`README.md`](README.md).

## How to Apply

- **Completion gates:** trace every write path the change touches through the concurrent actor timeline.
- **`/review`:** check each item against the diff, naming the actors and the interleaving behind a finding.
- **`/assessment`:** check the locking, transaction and immutability strategy of the implementation.

Category 28 is skipped when no lock spans more than one process.

## Categories

### 4. Concurrency

- [ ] No shared mutable state without synchronization
- [ ] No missing `await` on async calls
- [ ] No fire-and-forget promises that should be awaited. If intentionally fire-and-forget, attach `.catch()` to prevent unhandled rejections
- [ ] No TOCTOU bugs: check-then-act sequences protected by database constraints, locks, or conditional writes
- [ ] No unhandled promise rejections
- [ ] Multi-command Redis operations use Lua scripts or `MULTI/EXEC`. Two sequential Redis commands (e.g., `INCRBY` then `EXPIRE`) are not atomic. See [`standards/redis.md`](../standards/redis.md)

#### Concurrent actor timeline (MANDATORY for write paths)

Do not check these items abstractly. For each write path, identify every actor that can trigger it and trace the interleaving.

- [ ] **All concurrent actors identified.** For every write path, list every source that can trigger it: user request, webhook delivery, webhook retry, cron job, queue consumer, another service. Two actors from the same source, two webhook deliveries with different timestamps count as distinct actors
- [ ] **Timeline drawn for 2+ concurrent actors.** Pick the two most likely concurrent actors and trace their execution step by step. At each step where one actor reads or writes shared state, ask: "what if the other actor just wrote to this same row/key/resource?" If any interleaving produces incorrect state, double bonus, orphaned token, lost update, the code needs a lock, transaction, or constraint
- [ ] **Every read-then-write in the same lock/transaction scope.** If a function reads a value, makes a decision, and writes based on that decision, the read and write must be inside the same transaction or protected by a row-level lock. An application-level check, `if exists, skip` without a database constraint or `FOR UPDATE` is a TOCTOU race
- [ ] **Multi-step mutations protected against interleaving.** If a function does void-then-create, delete-then-insert, or any sequence of writes that must happen together, verify a single actor cannot interleave between the steps. A per-entity mutex, Redis lock keyed on user ID or an interactive database transaction spanning all steps prevents interleaving
- [ ] **`Promise.all` with shared mutable state flagged.** Arrays, objects, or counters mutated from concurrent promises via `.push()`, `count++`, or property assignment are not safe. Use `Promise.allSettled` and classify results afterwards, or process sequentially when the item count is small
- [ ] **The guard is named, and it is a rung of the ladder.** For every write path, state which mechanism protects it: unique constraint, conditional write, row lock, version column, advisory lock, distributed lock with a fencing token, entity-keyed queue, or in-process mutex. "It is in a transaction" names a scope, not a guard. See [`standards/concurrency.md`](../standards/concurrency.md) Correctness Ladder
- [ ] **In-process coordination is not used in a scaled service.** A mutex, semaphore, or in-memory flag protects one process. With two replicas it protects half the traffic
- [ ] **Fan-out is bounded.** `Promise.all` over caller-supplied or query-supplied input has an explicit concurrency limit
- [ ] **Lock TTL exceeds the operation p99, and the caller timeout exceeds the lock TTL.** Inverted, the loser retries into a lock its own first attempt still holds. An expired lock without a fencing token checked at the write does not stop the stale writer
- [ ] **Raised isolation levels carry a retry loop.** Snapshot and serializable isolation raise serialization failures, `40001` in PostgreSQL, instead of blocking. Without the retry the error reaches the user

### 19. Atomicity and Transactions

- [ ] Related writes wrapped in a single transaction?
- [ ] Conditional writes used to prevent lost updates such as optimistic locking, or version field?
- [ ] Transaction scope kept short, with validation and I/O before, not inside?
- [ ] Explicit rollback on failure, not relying on implicit cleanup?
- [ ] NoSQL: `TransactWriteItems` or conditional expressions for multi-item atomicity?
- [ ] Conditional write failures classified: conflict, retry with fresh read vs duplicate, skip?
- [ ] Multi-step workflows handle partial failure with rollback or compensating actions?

**Reference:** [`standards/database.md`](../standards/database.md) covering Transactions and Atomic Writes, Conditional Writes

### 25. Concurrency Control

- [ ] Fan-out operations bounded by semaphore or worker pool?
- [ ] **Fan-out is bounded.** `Promise.all` over caller-supplied or query-supplied input has an explicit concurrency limit
- [ ] Worker pool size configured, not left at defaults?
- [ ] Timeout set on each unit of work, stuck worker does not permanently reduce capacity?
- [ ] Queue depth, active workers, and rejection count instrumented?
- [ ] Shared mutable state protected by locks, mutexes, or atomic operations?
- [ ] No TOCTOU bugs: check-then-act sequences protected by database constraints, locks, or conditional writes
- [ ] No fire-and-forget promises that should be awaited. If intentionally fire-and-forget, attach `.catch()` to prevent unhandled rejections
- [ ] No deadlock potential from acquiring multiple locks?

**Reference:** [`standards/resilience.md`](../standards/resilience.md) covering Concurrency Control

### 28. Distributed Locking

- [ ] Coordination required between instances such as scheduled jobs, leader election, or exclusive access?
- [ ] Lock implementation chosen, such as Redis, database advisory, ZooKeeper, or etcd?
- [ ] Lease expiry set so crashed holders release locks?
- [ ] Fencing tokens used to prevent stale writes after lease expiry?
- [ ] Every write includes the fencing token, storage rejects stale tokens?

**Reference:** [`standards/distributed-systems.md`](../standards/distributed-systems.md) covering Distributed Locking

### 30. Immutability

- [ ] Functions do not mutate their arguments? Copy-in, copy-out?
- [ ] `const` by default, `let` only when reassignment needed?
- [ ] State transitions produce new state, never mutate previous?
- [ ] Derived values computed from state via selectors, not cached as mutable fields?
- [ ] Audit-sensitive data append-only such as versioned rows, or not in-place updates?
- [ ] Events stored as immutable facts in event-driven systems?

**Reference:** [`standards/code-style.md`](../standards/code-style.md) covering Immutability

## Neighbours

| Concern | Owner |
|---------|-------|
| Idempotency and deduplication | [`checklist-messaging.md`](checklist-messaging.md) |
| Data integrity and consistency | [`checklist-data.md`](checklist-data.md) |

## Related Standards

- [`standards/concurrency.md`](../standards/concurrency.md): the full concurrency standard
- [`standards/database.md`](../standards/database.md): transactions and atomic writes
- [`standards/distributed-systems.md`](../standards/distributed-systems.md): distributed locking
- [`standards/immutability.md`](../standards/immutability.md): immutability rules behind category 30
- [`standards/redis.md`](../standards/redis.md): atomic Redis sequences
