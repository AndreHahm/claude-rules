---
id: CHK-0009
name: checklist-schema-change
description: Schema evolution, migration strategy, zero-downtime deployment, schema-migration sync
categories: [29, 44, 55, 69]
scopes: [migrations]
always-load: false
triggers: [migration, schema, prisma, "expand-contract", ddl]
tags: [database, reliability]
enforced-by: [hooks/migration-idempotency.py, hooks/prisma-schema-sync.py, hooks/drizzle-schema-sync.py]
version: 1.0.0
---

# Schema Change Checklist

Covers changes to a schema and how they ship: evolution, migration strategy, zero-downtime rollout and schema-migration parity. Load it for every migration or schema file change. The routing tables are in [`README.md`](README.md).

## How to Apply

- **Completion gates:** run the schema parity checks before declaring done.
- **`/review`:** check each migration in the diff against its schema and its rollout plan.
- **`/assessment`:** check the migration history and rollout strategy of the implementation.

Category 69 is skipped for a project that does not use Prisma.

## Categories

### 29. Schema Evolution

- [ ] Events and messages include a `schemaVersion` field?
- [ ] All schema changes backward and forward compatible?
- [ ] No removed or renamed fields without migration plan?
- [ ] No changed field types, new field with new type added instead?
- [ ] Consumers handle at least current and previous schema version?

**Reference:** [`standards/distributed-systems.md`](../standards/distributed-systems.md) covering Schema Evolution

### 44. Migration Strategy

- [ ] Migration approach chosen? Strangler fig, gradual replacement, parallel run, old + new simultaneously, or big bang, with rollback plan?
- [ ] Feature parity validated? Automated comparison between old and new system outputs for the same inputs.
- [ ] Data migration plan defined? Backfill strategy, data transformation, validation checksums, rollback path for data.
- [ ] Dark launching used for high-risk migrations? New path runs in shadow mode, results compared but not served to users.
- [ ] Cutover criteria explicit? What metrics must hold for the migration to be considered complete?
- [ ] Rollback during migration possible? Can traffic be routed back to the old system at any point without data loss?
- [ ] Migration progress observable? Percentage of traffic or data migrated, error rates on old vs new, latency comparison.
- [ ] Old system decommission planned? Timeline for shutting down the previous implementation after migration completes.

**Reference:** [`standards/distributed-systems.md`](../standards/distributed-systems.md) covering Zero-Downtime Deployments, [`standards/database.md`](../standards/database.md) covering Safe Migrations

### 55. Zero-Downtime Deployment

**Applies when:** database migrations and deployment changes.

- [ ] Database migrations use expand-contract pattern, never combining both in one deploy
- [ ] Schema changes are backward-compatible with the previous application version
- [ ] Canary verification performed after deployment
- [ ] Rollback plan documented with specific commands
- [ ] Progressive delivery uses feature flags for gradual rollout

**Reference:** [`standards/database.md`](../standards/database.md) Expand-Contract section, [`standards/zero-downtime-deployments.md`](../standards/zero-downtime-deployments.md).

### 69. Schema-Migration Sync (Prisma)

**Applies when:** a PR adds, edits, or removes a file under `prisma/migrations/` or modifies `schema.prisma`.

#### Static parity, offline

- [ ] Every `CREATE INDEX` in migration SQL has a matching `@@index([...], map: "<exact name>")` on the target model
- [ ] Every `CREATE UNIQUE INDEX` has a matching `@@unique([...], map: "<exact name>")`
- [ ] Every `ALTER TABLE ... ADD COLUMN` has the column declared as a field on the model with matching type and nullability
- [ ] Every `ALTER TABLE ... DROP COLUMN` removes the corresponding field from the model
- [ ] Every `DROP INDEX` removes the corresponding `@@index` from the model
- [ ] Every `CREATE TABLE` has a matching `model` block; every `DROP TABLE` removes it
- [ ] Every index name follows `<Model>_<col>(_<col>)*_<purpose>_idx` and is passed via explicit `map:`
- [ ] Unmanaged objects such as extensions, materialized views, triggers, or GIN/GiST trgm indexes are documented in the PR description or an ADR explaining why no schema entry exists, never in a comment in the migration file

#### Authoritative drift, requires DB

- [ ] `prisma migrate diff --from-schema-datamodel <schema> --to-migrations <dir> --exit-code` returns 0
- [ ] `prisma migrate dev` against a fresh DB after deploying all migrations produces no follow-up migration

#### Cross-checks

- [ ] Migration timestamp is later than every migration on the base branch. Cross-reference with [`standards/git-workflow.md`](../standards/git-workflow.md) "Migration Ordering"
- [ ] Migration file uses `IF NOT EXISTS` / `IF EXISTS` per [`standards/git-workflow.md`](../standards/git-workflow.md) "Migration Idempotency"
- [ ] If the migration creates indexes on tables with significant row counts, `CREATE INDEX CONCURRENTLY` is used
- [ ] New model passes the [`standards/orm-migrations.md`](../standards/orm-migrations.md) "Schema Completeness in Prisma" gate such as createdAt, updatedAt, companyId index, or FK indexes

#### Verification evidence

- [ ] Output of `prisma migrate diff --exit-code` pasted in PR description
- [ ] If non-trivial schema change: screenshot or log of fresh-DB `prisma migrate dev` showing zero follow-up migrations

**Reference:** [`standards/orm-migrations.md`](../standards/orm-migrations.md) Prisma section, core rule [`rules/lang/orm-migrations.md`](../rules/lang/orm-migrations.md).

## Neighbours

| Concern | Owner |
|---------|-------|
| Data modeling and integrity | [`checklist-data.md`](checklist-data.md) |
| Deployment readiness | [`checklist-delivery.md`](checklist-delivery.md) |

## Related Standards

- [`standards/orm-migrations.md`](../standards/orm-migrations.md): ORM migration rules and the Prisma gate
- [`standards/zero-downtime-deployments.md`](../standards/zero-downtime-deployments.md): expand-contract rollout
- [`standards/distributed-systems.md`](../standards/distributed-systems.md): schema evolution across services
- [`standards/git-workflow.md`](../standards/git-workflow.md): migration ordering and idempotency
