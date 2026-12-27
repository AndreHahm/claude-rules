---
id: CHK-0008
name: checklist-data
description: Data integrity, caching, consistency model, data modeling, multi-tenancy
categories: [5, 21, 22, 39, 43]
scopes: [backend, migrations]
always-load: false
triggers: [data, schema, cache, consistency, tenant, model]
tags: [database]
enforced-by: [hooks/dedup-store-guard.py]
version: 1.0.0
---

# Data Checklist

Covers how data is stored, cached and kept correct: integrity, caching, consistency, modeling and tenant isolation. Load it for backend and schema changes. The routing tables are in [`README.md`](README.md).

## How to Apply

- **Completion gates:** verify the schema behind every write before declaring done.
- **`/review`:** check each item against the diff.
- **`/assessment`:** check the data model, cache strategy and tenant isolation of the implementation.

Category 21 is skipped when nothing is cached. Category 43 is skipped for a single-tenant system.

## Categories

### 5. Data Integrity

- [ ] **Idempotent:** every write operation safe to execute twice with the same input. If not naturally idempotent, a guard prevents duplicate effects
- [ ] **Deduplicated:** natural dedup key identified with durable check-before-process. In-memory-only dedup is not acceptable
- [ ] **The dedup record and the business write share one transaction.** Committed separately, a crash between them either loses the work or repeats it. See [`standards/idempotency.md`](../standards/idempotency.md)
- [ ] **Atomic:** related writes wrapped in a transaction or conditional expression. No partial writes left to corrupt state
- [ ] Validation present at every system boundary, syntactic and semantic: positive amounts, valid date ranges, enum membership
- [ ] Database constraints match application-level validation: unique constraints, foreign keys, check constraints
- [ ] Async processors have DLQ, partial batch failure reporting, dedup by message ID, and monitoring

#### Schema verification (MANDATORY, do not skip)

- [ ] **Every application-level uniqueness check has a DB constraint.** For every `findFirst`/`findUnique` + `create` pattern, read the actual schema file, Prisma schema, migration SQL, or ORM model definition and verify a corresponding `@@unique`, `UNIQUE INDEX`, or `UNIQUE` constraint exists on the same columns. An application check without a DB constraint is a race condition. Never assume a constraint exists because the code checks for it
- [ ] **Every application-level NOT NULL check has a DB constraint.** If the code throws when a field is null, the column must be `NOT NULL` in the schema. An application check without a DB constraint allows corrupt data from other code paths such as migrations, manual SQL, or other services
- [ ] **Batch transactions use interactive mode for dependent writes.** `$transaction([...])`, batch array executes independent statements. If statement B depends on statement A succeeding (e.g., detach token then delete bonus), use `$transaction(async, tx => { ... })`, interactive so a failure in A prevents B from executing. Batch mode + dependent writes = partial corruption on failure

### 21. Caching

- [ ] Reads from slow or expensive sources: caching considered?
- [ ] Cache strategy chosen explicitly such as cache-aside, write-through, or read-through?
- [ ] Invalidation strategy explicit such as TTL, event-driven, or explicit on write?
- [ ] TTL set with jitter to prevent synchronized expiration?
- [ ] Popular keys protected from thundering herd such as lock-based recomputation, or stale-while-revalidate?
- [ ] Cache warming strategy for cold starts after deploy?
- [ ] Max memory limit set? Eviction policy chosen such as LRU, or LFU?
- [ ] Hit rate monitored?

**Reference:** [`standards/caching.md`](../standards/caching.md)

### 22. Consistency Model

- [ ] Consistency model chosen explicitly such as strong, eventual, read-your-writes, or causal?
- [ ] Weakest tolerable model used such as strong only for finance, auth, or inventory?
- [ ] Read-your-writes implemented where users mutate and immediately read their own data?
- [ ] Implementation of read-your-writes explicit such as read from primary after write, version token, or optimistic UI update?
- [ ] Eventual consistency communicated to consumers, not silently stale?

**Reference:** [`standards/distributed-systems.md`](../standards/distributed-systems.md) covering Consistency Models

### 39. Data Modeling

- [ ] Aggregate boundaries defined? Each aggregate is the unit of consistency and transactional integrity.
- [ ] Entity vs value object distinction clear? Entities have identity, value objects are compared by attributes.
- [ ] Normalization level chosen deliberately? 3NF for write-heavy, denormalized for read-heavy, with documented trade-offs.
- [ ] Relationship ownership explicit? One side owns the FK, the other side queries through it.
- [ ] Domain events identified? State transitions that other parts of the system need to react to.
- [ ] Natural keys vs surrogate keys: chosen per table with justification? Natural keys where stable, surrogate where not.
- [ ] Schema designed for access patterns, not just data structure? Indexes, partitions, and key design serve the queries.
- [ ] Enums and status fields use explicit string values, not magic integers? Readable in raw queries and logs.
- [ ] Bounded contexts identified? Each context has its own model of shared concepts, no single "God object" used everywhere.
- [ ] Anti-corruption layer at context boundaries? Translation between external models and internal domain models happens at the edge, not throughout the codebase.
- [ ] Ubiquitous language consistent? The same term means the same thing in code, database, API, and conversation. No synonyms for the same concept.

**Reference:** [`standards/database.md`](../standards/database.md) covering Access Pattern Design, Schema Rules

### 43. Multi-Tenancy

- [ ] Tenant data isolation enforced? Row-level, shared DB, tenant_id column, schema-level, tenant per schema, or instance-level, tenant per DB?
- [ ] Every query scoped to the tenant? No accidental cross-tenant data leakage through missing WHERE clauses or cache key collisions?
- [ ] Noisy neighbor prevention? One tenant's heavy usage cannot degrade performance for others, per-tenant rate limits, queue isolation, connection limits.
- [ ] Per-tenant resource limits defined? Storage quotas, API rate limits, concurrent connection caps.
- [ ] Tenant context propagated across service boundaries? Every downstream call carries the tenant identifier.
- [ ] Tenant-aware caching? Cache keys include tenant ID. Invalidation scoped to the affected tenant.
- [ ] Tenant onboarding and offboarding automated? Provisioning and deprovisioning do not require manual steps or code changes.
- [ ] Tenant-specific configuration supported? Feature flags, plan limits, and custom settings per tenant without code deploys.

**Reference:** [`standards/security.md`](../standards/security.md) covering Access Control, [`standards/database.md`](../standards/database.md) covering Access Pattern Design

## Neighbours

| Concern | Owner |
|---------|-------|
| Migrations and schema evolution | [`checklist-schema-change.md`](checklist-schema-change.md) |
| Transactions and locks | [`checklist-concurrency.md`](checklist-concurrency.md) |
| Personal data | [`checklist-privacy.md`](checklist-privacy.md) |

## Related Standards

- [`standards/database.md`](../standards/database.md): access patterns, schema design and integrity
- [`standards/caching.md`](../standards/caching.md): cache rules behind category 21
- [`standards/distributed-systems.md`](../standards/distributed-systems.md): consistency models
- [`standards/postgresql.md`](../standards/postgresql.md): PostgreSQL specifics
