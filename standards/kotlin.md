---
id: RUL-0060
name: kotlin
description: Kotlin on the JVM. Gradle with the Kotlin DSL, strictness, null handling with Kotlin types, immutability, coroutines, virtual threads, JUnit 5 and Kotest, Spring constructor injection
kind: rule
tags: [kotlin]
core: rules/lang/kotlin.md
triggers: [kotlin, jvm, gradle, spring, junit, kotest, coroutine, virtual thread, jmh, mockk]
enforced-by: []
version: 1.3.1
---

# Kotlin

Standards for Kotlin code targeting the JVM. Applies to Kotlin 2.0 or later on a JDK 17+ runtime. New projects start on the newest stable release from the [Kotlin releases](https://github.com/JetBrains/kotlin/releases), such as 2.5.0, and on the newest LTS JDK, such as JDK 25; the [Adoptium release list](https://api.adoptium.net/v3/info/available_releases) names the current LTS versions.

## Build and Tooling

- Gradle with the Kotlin DSL for every project
- Pin the JDK version with `jvmToolchain` in Gradle. Don't rely on whichever JDK the shell finds
- Treat compiler warnings as errors: `allWarningsAsErrors = true`
- Run ktlint or Spotless on every commit; CI fails on formatting drift

## Strictness

| Tool | Setting |
|------|---------|
| Kotlin compiler | `-Werror`, `-progressive`, `-Xexplicit-api=strict` for libraries |
| Linter | Detekt |

## Null Handling

- Nullable types are part of the type system. Use `!!` only when a runtime invariant guarantees the value, checked by a test; never for hopeful access
- A platform type from a JVM library is treated as nullable until its annotations or documentation say otherwise

## Immutability

- `data class` with `val` properties; copy with `copy()`
- `listOf`, `setOf`, `mapOf` for read-only views; `persistentListOf` from kotlinx.collections.immutable for structurally immutable collections

## Concurrency

- Coroutines with structured concurrency through `coroutineScope` and `supervisorScope`. Never `GlobalScope`
- Virtual threads on JDK 21+ for blocking I/O that cannot move to coroutines
- `Mutex` from kotlinx.coroutines inside coroutines; never block a coroutine thread on a JVM lock

## Resource Management

- `use { }` on every `AutoCloseable`
- Never leak an `InputStream`, a `Connection` or a `Channel`. Close it at the call site with `use { }`

## Exception Handling

- Don't catch `Exception` or `Throwable` except at framework boundaries
- Kotlin has no checked exceptions; encode expected failure modes in the return type with a sealed `Result` hierarchy, never in KDoc
- Wrap and rethrow with the cause attached. Never swallow

## Spring and Frameworks

- Constructor injection only. No `@Autowired` field injection
- `@ConfigurationProperties` over scattered `@Value` annotations
- Profile-specific beans via `@Profile`, not runtime conditionals
- Reactive, `Mono`, `Flux` or coroutine `Flow`, when the workload is I/O-bound and high-concurrency; imperative otherwise

## Testing

- JUnit 5 or Kotest as the runner
- MockK for mocks, but prefer real collaborators when feasible
- Testcontainers for database, message broker, and dependency tests
- Kotest property testing for invariants

## Performance

- JIT warmup matters: discard the first few iterations in benchmarks
- Use JMH through the Gradle plugin for microbenchmarks; never hand-timed loops
- GC tuning: G1 is the default for most workloads. ZGC for low-latency requirements
- Profile with async-profiler or JDK Flight Recorder; never assume

## Multi-Module Builds

- Multi-module Gradle projects: prefer convention plugins over copy-paste build scripts
- Mark declarations `internal` unless another module needs them
