---
id: RUL-0061
name: c-cpp
description: C and C++ on GCC and Clang. C23 and C++23 as the default for new code, CMake with presets and an exported compilation database, warnings as errors, clang-format and clang-tidy from project config, ASan and UBSan in test builds with TSan in a separate build, RAII and smart pointers, undefined behavior, bounds and integer overflow, GoogleTest or Catch2
kind: rule
tags: [c-cpp]
core: rules/lang/c-cpp.md
triggers: [c, c++, cpp, cxx, c23, c++23, c17, c++20, gcc, g++, clang, clang++, cmake, cmakelists, CMakePresets.json, compile_commands.json, clang-format, clang-tidy, sanitizer, asan, ubsan, tsan, address sanitizer, undefined behavior, raii, unique_ptr, shared_ptr, header, googletest, gtest, catch2]
enforced-by: [hooks/stop-format-typecheck.py, hooks/immutability-analyzers.py]
version: 1.1.0
---

# C and C++

Cross-language baselines live in [`rules/code-style.md`](../rules/code-style.md). This file covers C and C++ built with GCC or Clang.

## Language Standard

- New code targets C23 and C++23. Set the standard in the build, never rely on the compiler default: `set(CMAKE_C_STANDARD 23)` and `set(CMAKE_CXX_STANDARD 23)` with `CMAKE_C_STANDARD_REQUIRED` and `CMAKE_CXX_STANDARD_REQUIRED` set to `ON`. CMake accepts `23` for `CXX_STANDARD` from 3.20 and for `C_STANDARD` from 3.21, so such a project declares `cmake_minimum_required(VERSION 3.21)` or later.
- Minimum compilers for these flags: GCC 14 adds `-std=c23` and `-std=gnu23`, replacing the deprecated `-std=c2x`, and GCC 15 makes `-std=gnu23` its default C dialect. GCC lists C++23 features from GCC 11 behind `-std=c++23`. Clang 18 accepts `-std=c23`. Both compilers mark their C++23 support as partial or experimental, so check the status page before using a newer library feature.
- An existing project keeps its declared standard. Raise it in a change of its own, never as a side effect.

Sources: <https://gcc.gnu.org/gcc-14/changes.html>, <https://gcc.gnu.org/gcc-15/changes.html>, <https://gcc.gnu.org/projects/cxx-status.html>, <https://clang.llvm.org/c_status.html>, <https://clang.llvm.org/cxx_status.html>.

## Build

- CMake is the default build system. Commit `CMakePresets.json` for the shared configure, build and test presets. `CMakeUserPresets.json` holds one developer's local settings and is never committed.
- Set `CMAKE_EXPORT_COMPILE_COMMANDS` to `ON` so the build writes `compile_commands.json`. Only the Makefile and Ninja generators write it; the other generators ignore the option.
- Out-of-source builds only, in a `build/` directory that git ignores.

Sources: <https://cmake.org/cmake/help/latest/manual/cmake-presets.7.html>, <https://cmake.org/cmake/help/latest/variable/CMAKE_EXPORT_COMPILE_COMMANDS.html>.

## Warnings

- Compile with `-Wall -Wextra -Wpedantic` and treat warnings as errors in CI with `-Werror`, or with `CMAKE_COMPILE_WARNING_AS_ERROR` on CMake 3.24 or later.
- Silence a single warning at the narrowest scope with a pragma and a reason, never by dropping a flag for the whole target.

## Formatting and Static Analysis

- clang-format and clang-tidy run only from the project's own `.clang-format` and `.clang-tidy`. The Stop hook formats with clang-format and the end-of-turn analyzer runs clang-tidy, each only in a project that configures the tool.
- clang-tidy reads the `.clang-tidy` in the closest parent directory of each file and its compile flags from `compile_commands.json`, found through `-p <build-dir>` or by searching the parent directories of the input file.
- Fix a clang-tidy finding. A `// NOLINT(check-name)` is a deviation and names the check and the reason.

Source: <https://clang.llvm.org/extra/clang-tidy/>.

## Sanitizers

- Test builds run with AddressSanitizer and UndefinedBehaviorSanitizer: `-fsanitize=address,undefined -fno-omit-frame-pointer`.
- ThreadSanitizer needs a build of its own. GCC rejects `-fsanitize=thread` together with `-fsanitize=address`, and ThreadSanitizer requires all code to be compiled with `-fsanitize=thread`.
- A sanitizer report fails the test run. Never suppress one without a recorded waiver.

Sources: <https://clang.llvm.org/docs/AddressSanitizer.html>, <https://clang.llvm.org/docs/ThreadSanitizer.html>.

## Memory and Resources

- C++: ownership lives in RAII types. `std::unique_ptr` by default, `std::shared_ptr` only for genuinely shared ownership, never a raw owning `new` or `delete`.
- C: every allocation has one owner and one release path; pair each acquire with its release in the same function or a documented cleanup routine.
- Prefer `std::span`, `std::string_view` and standard containers over pointer and length pairs.

## Undefined Behavior

- Undefined behavior is a bug, never a design tool: no signed overflow, no out-of-bounds access, no use after free, no data race, no strict-aliasing violation.
- Check integer arithmetic that can overflow before performing it, or use the C23 checked operations `ckd_add`, `ckd_sub` and `ckd_mul` from `<stdckdint.h>`, which GCC ships from GCC 14. GCC 13 has no such header.
- Validate every size and index that crosses a trust boundary.

## Testing

- GoogleTest or Catch2 for C++, registered with CTest so `ctest --preset <name>` runs the suite.
- Run the suite under the sanitizer builds in CI, not only the release build.
