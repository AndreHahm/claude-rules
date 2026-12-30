# Changelog

## 1.0.0-alpha.0 (2026-12-30)


### Added

* add a clippy analyzer for Rust with its own build directory ([977fde1](https://github.com/AndreHahm/claude-rules/commit/977fde139560b4b00e128eeeaea51617b294cddd))
* add a ShellCheck analyzer with shebang-aware file selection ([a77df83](https://github.com/AndreHahm/claude-rules/commit/a77df83cdbfd422fbb36ac44abe728b25626c4ba))
* add a skipped advisory result to the analyzer hook ([32ddcef](https://github.com/AndreHahm/claude-rules/commit/32ddcef5e1c845a83d5818d512a7f578bfbf7ce8))
* add a sqlfluff analyzer that takes only the dialect from the project ([a39da2a](https://github.com/AndreHahm/claude-rules/commit/a39da2adf20a9c13755caa9bf10e7158cf069f08))
* add eight skeleton plugin packs ([149afe3](https://github.com/AndreHahm/claude-rules/commit/149afe34c08e5c1069ef048d15f18e0884abeb55))
* add oxfmt, clang-format, ktlint, swift-format and sqlfluff fix to the Stop hook ([9372a53](https://github.com/AndreHahm/claude-rules/commit/9372a53629d5601b81857eb7a0909a2e2bcb09df))
* add oxlint syntax and type-aware passes to the analyzer hook ([16d636d](https://github.com/AndreHahm/claude-rules/commit/16d636d05329b28a2cc3656e6da772e229be5ad6))
* add SETUP.md and the install scripts ([eb0f2fd](https://github.com/AndreHahm/claude-rules/commit/eb0f2fde60ac3644d1d27901a327bcfcfe8264cd))
* configure CodeRabbit and Codex reviewers ([#9](https://github.com/AndreHahm/claude-rules/issues/9)) ([c5ff5bb](https://github.com/AndreHahm/claude-rules/commit/c5ff5bb34cc535d540cb93030948244288d67544))
* detect ktlint applied through a Gradle version catalog ([98af189](https://github.com/AndreHahm/claude-rules/commit/98af1899575b5341ab74db2c9db30c3432316cc3))
* find clang-format in an LLVM install that is not on PATH ([19c2ed2](https://github.com/AndreHahm/claude-rules/commit/19c2ed29579a4c9fb0ed5dbadd1626c4e3e573a6))
* **plugins:** make the plugin packs installable ([#6](https://github.com/AndreHahm/claude-rules/issues/6)) ([1bec54f](https://github.com/AndreHahm/claude-rules/commit/1bec54f4188fab1f43fc695eeb481a714aaac463))
* protect the oxfmt, clang-format, swift-format and sqlfluff configs ([0bd73b3](https://github.com/AndreHahm/claude-rules/commit/0bd73b31d5ae0b2a260bc88082421c3999a5f94c))
* protect ty configuration from weakening edits ([ba4aaee](https://github.com/AndreHahm/claude-rules/commit/ba4aaee8e5659f65a335e5e7eb6223cb55ea191c))
* replace pyright with ty and move the constant check into the Python guard ([d1497f0](https://github.com/AndreHahm/claude-rules/commit/d1497f09640a9cd31bf2d1b53787cb4b72507768))
* **rules:** add path-scoped C/C++ and shell script rules ([b484dfd](https://github.com/AndreHahm/claude-rules/commit/b484dfdb8747c150ebd0ba54b43fa76d842f6752))
* **rules:** add path-scoped Go, Rust and Kotlin rules ([872ba4d](https://github.com/AndreHahm/claude-rules/commit/872ba4da3a9efd832e8c8f03c0f5c4163d10bbae))
* **rules:** load language rules only for matching files ([8942a5e](https://github.com/AndreHahm/claude-rules/commit/8942a5ee3cdc9859480f0658a2f009f22c81f97c))
* **setup:** register named MCP servers via --mcp ([ede180c](https://github.com/AndreHahm/claude-rules/commit/ede180c486b864544c22cad1c35536bd91de21fa))
* **setup:** start stdio MCP servers with pnpm dlx ([0ce3ed1](https://github.com/AndreHahm/claude-rules/commit/0ce3ed1048fcab00d5f22032003ddbb696bd26da))


### Fixed

* make the git hook run pass on the whole tree ([81e2b96](https://github.com/AndreHahm/claude-rules/commit/81e2b96256b4cac01dd1afb9b78e0998ac570c06))
* run the workspace tsc binary instead of npx in the Stop hook ([db2a47c](https://github.com/AndreHahm/claude-rules/commit/db2a47c4352ab9815e69e1d6ff8feb2f2056cb10))
* **settings:** check hook wiring, pin MCP catalog ([9fb2f6e](https://github.com/AndreHahm/claude-rules/commit/9fb2f6e9c3b1891bfe08902725be223a0309233d))
* **settings:** store MCP memory outside the cache ([4afa1ab](https://github.com/AndreHahm/claude-rules/commit/4afa1ab1b632676974c9a866ac3f61e058cca23e))
* **settings:** type the remote MCP servers as http ([f24eca6](https://github.com/AndreHahm/claude-rules/commit/f24eca6d7d74459c2556c05c43f101e6c8597b4b))


### Documentation

* add settings.json docs and rework the README ([df792eb](https://github.com/AndreHahm/claude-rules/commit/df792eb93f53aeab236bfc136ed10e9a2918dfbf))
* describe language rules as path-scoped everywhere ([43c9e67](https://github.com/AndreHahm/claude-rules/commit/43c9e67c25057656341cb4a1aaaaf26a39ce1d4a))
* drop the user-level settings.local claim ([#12](https://github.com/AndreHahm/claude-rules/issues/12)) ([da13329](https://github.com/AndreHahm/claude-rules/commit/da1332988b87e7f8a37ec8a8933e223132974dbe))
* name ty as a Python type checker in the Python rule ([6b1bd66](https://github.com/AndreHahm/claude-rules/commit/6b1bd6629ff0535cda05813234fae7ea3d8927f1))
* **plugins:** mark the packs as not installable ([b7ce032](https://github.com/AndreHahm/claude-rules/commit/b7ce0329f937bbcd9a924e968a5f72f0943223d1))
* **setup:** explain which Chrome agent-browser uses ([73dc5ac](https://github.com/AndreHahm/claude-rules/commit/73dc5ac8bd98e82430911972b8c0ec2c993c68a7))
* **standards:** add Safari to the native Temporal support list ([0c1e98c](https://github.com/AndreHahm/claude-rules/commit/0c1e98cea3c0e9ceebe9e654f8d8e925115ae0fb))
* **standards:** correct the C/C++ compiler and CMake versions ([f4e5ded](https://github.com/AndreHahm/claude-rules/commit/f4e5ded4198c97ab2631867051bce1f36ffbd2fc))
* **standards:** correct the dash pipefail claim ([d4f917c](https://github.com/AndreHahm/claude-rules/commit/d4f917c9bed8011537e1a7c3431f7846bb1c0b01))
* **standards:** correct the Python, TypeScript and Temporal versions ([c463b11](https://github.com/AndreHahm/claude-rules/commit/c463b1177a024ac8fffd2d48146d8160f5a127d8))
* **standards:** name the LTS JDK for new Kotlin projects ([014183a](https://github.com/AndreHahm/claude-rules/commit/014183a356e239979322da74c808160bd5fe1837))
* **standards:** name the Rust edition and minimum toolchain ([fdb617c](https://github.com/AndreHahm/claude-rules/commit/fdb617c5f2fa199e7e6a707d3295fc0fa4c3e120))
* **standards:** update the Go and Kotlin version examples ([8d8e197](https://github.com/AndreHahm/claude-rules/commit/8d8e1979612860f6364b2336a1b1360cd11ec963))

## Changelog

All notable changes to this Claude Code configuration are documented here.
