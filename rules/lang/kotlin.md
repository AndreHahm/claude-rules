---
paths:
  - "**/*.{kt,kts}"
  - "**/gradle/libs.versions.toml"
---

# Kotlin

**Rule-ID:** RUL-0060

Applies to Kotlin work or any project with a `build.gradle.kts`.

- Gradle with the Kotlin DSL; pin the JDK with `jvmToolchain`; `allWarningsAsErrors = true`; ktlint or Spotless and Detekt clean in CI.
- `!!` only where a tested invariant guarantees the value; treat platform types from JVM libraries as nullable.
- `data class` with `val` properties, changed through `copy()`; read-only collections by default.
- Structured concurrency with `coroutineScope` or `supervisorScope`, never `GlobalScope`; `use { }` on every `AutoCloseable`.
- Never catch `Exception` or `Throwable` outside framework boundaries; model expected failures in the return type.

Full rule, examples, and rationale: [`standards/kotlin.md`](../../standards/kotlin.md). Read it before writing Kotlin.
