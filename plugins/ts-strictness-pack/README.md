# ts-strictness-pack

Maximum TypeScript strictness bundle: immutability by default, branded types, ORM migration parity, and a 90+ pattern mutation blocker.

<!-- BEGIN GENERATED: install -->
## Install

```text
/plugin marketplace add AndreHahm/claude-rules
/plugin install ts-strictness-pack@andres-claude-rules
```
<!-- END GENERATED: install -->

## How it runs

Installing this pack adds its rules to the session context at start, runs its hooks through the pack launcher, offers its agents, and ships the standards and other files those cite.

The symlink setup from [`SETUP.md`](../../SETUP.md) covers everything this pack does. When both are active, the setup wins: a hook script or rule file that the setup runs or holds byte for byte loads only from the setup. [`plugins/README.md`](../README.md) explains how packs load and lists their limits.

## Highlights

- **Immutability is the default.** `const` over `let`. Spread over `.push()`. `.toSorted()` over `.sort()`. ES2024+ replacements for every mutating method. Mechanical enforcement via the mutation-method-blocker hook covering Array, Object, Map, Set, TypedArray, DataView, Date setters, `Atomics`, Proxy traps, WeakRef chains, and FinalizationRegistry callbacks.
- **Branded types prevent ID confusion.** `UserId` and `OrderId` are both strings; the type system makes mixing them a compile error.
- **Discriminated unions for state.** No boolean blindness. Exhaustive matching enforced with `satisfies never`.
- **Type-state pattern for workflows.** Each state is a distinct type; methods return the next valid state; invalid transitions do not exist in the API.
- **Maximum compiler strictness.** Every TypeScript strictness flag enabled, including `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `noPropertyAccessFromIndexSignature`, `verbatimModuleSyntax`.
- **ORM migration parity.** Schema source and migration history are two views of the same state. Per-ORM hooks for Drizzle, Prisma, Sequelize, TypeORM block raw-SQL escape hatches and check schema-migration sync on every write.

## Compatibility

- TypeScript 5.7+
- Node 18+
- All four major SQL ORMs covered (Prisma, Drizzle, Sequelize, TypeORM)

## Cross-references

- [`compliance-pack`](../compliance-pack/) covers the orthogonal compliance baseline (privacy, accessibility, cybersecurity).
