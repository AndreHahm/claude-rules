---
id: RUL-0056
name: typescript-strict
description: TypeScript compiler strictness (noUncheckedIndexedAccess, exactOptionalPropertyTypes, verbatimModuleSyntax), target/module settings to match runtime, TypeScript 5.x patterns (using/await using, NoInfer, Symbol.dispose), TypeScript 5.8 specifics (erasableSyntaxOnly, stable module node18, granular conditional-branch return checks)
kind: rule
tags: [typescript]
core: rules/lang/typescript-strict.md
triggers: [typescript, ts, tsxconfig, tsconfig, strict, compiler, strictness, "noUncheckedIndexedAccess", "exactOptionalPropertyTypes", "verbatimModuleSyntax", "noPropertyAccessFromIndexSignature", "noFallthroughCasesInSwitch", target, module, "moduleResolution", "@tsconfig/node", using, await using, "Symbol.dispose", "Symbol.asyncDispose", "NoInfer", ts 5, typescript 5, ts 5.8, typescript 5.8, "erasableSyntaxOnly", erasable-syntax-only, module node18]
enforced-by: []
version: 1.1.0
---

# TypeScript Strict Mode

## Compiler Strictness Baseline

`"strict": true` plus every additional flag not covered by `strict`: `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `noPropertyAccessFromIndexSignature`, `noFallthroughCasesInSwitch`, `forceConsistentCasingInFileNames`, `verbatimModuleSyntax`. When a new strictness flag is added to TypeScript, enable it.

The cross-language strictness principle and per-language requirements live in [`code-style.md`](code-style.md) under "Maximum Compiler and Checker Strictness". This file covers TypeScript specifics.

## Target and Module Settings

For Node.js projects, `target` and `module`/`moduleResolution` must match the runtime version. Use the `@tsconfig/node{version}/tsconfig.json` base or set equivalent values manually. Running ES2024+ features through downlevel compilation when the runtime supports them natively adds overhead and hides bugs.

Browser projects: target the lowest supported browser baseline. When using a build tool that handles transpilation, Vite, esbuild, swc, `target` in `tsconfig.json` controls type checking only; the bundler controls emission. Keep both aligned to avoid type-check passes claiming features the bundler will not emit.

## TypeScript 5.x Patterns

- Use `using` / `await using` for resource management instead of manual try/finally. Implement `Symbol.dispose` / `Symbol.asyncDispose` on classes that manage connections, file handles, or sessions
- Use `NoInfer<T>` on fallback parameters in generic functions to prevent type widening from the default value
- Enable `verbatimModuleSyntax` in all new projects. Require explicit `import type` declarations
- Enable every new strictness flag when upgrading TypeScript versions

## TypeScript 5.8 Specifics

TypeScript 5.8 introduced the flags and features below. Newer releases exist, such as 7.1.2, the current `latest` tag on the npm registry, so check each flag against the release notes of the version the project pins before adopting it.

| Flag or Feature | Behavior |
|----------------|----------|
| `--erasableSyntaxOnly` | Errors on TypeScript-specific constructs that have runtime behavior. Required when the project relies on Node.js direct `.ts` execution or any toolchain that strips types without compiling them |
| `--module node18` | Stabilized as a fixed reference point for Node.js 18 projects. Node.js 18 reached end of life on 2025-04-30, so use it only for a legacy runtime that cannot move yet. A supported project targets a current LTS line from the [Node.js release schedule](https://github.com/nodejs/Release#release-schedule), such as Node.js 24 or 26, with `nodenext` |
| `require()` of ESM under `--module nodenext` | TypeScript no longer errors when CommonJS files call `require()` on ESM siblings. Matches the Node.js runtime behavior |
| Granular conditional-branch return checks | Errors point at the specific branch with the wrong return type rather than the whole function. Acts as a verification surface for switch-style logic |

When direct execution of `.ts` files is part of the runtime path, pair `--erasableSyntaxOnly` with a tsconfig that targets the runtime's actual version. Build pipelines that compile to JavaScript do not need the flag.
