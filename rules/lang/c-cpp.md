---
paths:
  - "**/*.{c,h,cc,cpp,cxx,hh,hpp,hxx,ipp}"
  - "**/CMakeLists.txt"
  - "**/*.cmake"
  - "**/CMakePresets.json"
  - "**/.clang-format"
  - "**/.clang-tidy"
  - "**/compile_commands.json"
---

# C and C++

**Rule-ID:** RUL-0061

Applies to C or C++ work, or any project with a `CMakeLists.txt`.

- New code targets C23 and C++23, set in the build; an existing project keeps its declared standard until a change of its own raises it.
- CMake with a committed `CMakePresets.json`, never `CMakeUserPresets.json`; `CMAKE_EXPORT_COMPILE_COMMANDS` on.
- `-Wall -Wextra -Wpedantic` as errors in CI; clang-format and clang-tidy from project config only.
- Test builds run ASan and UBSan; TSan needs a build of its own.
- RAII and `std::unique_ptr` over owning `new` and `delete`; no undefined behavior, check overflow and every index that crosses a trust boundary.

Full rule, examples, and rationale: [`standards/c-cpp.md`](../../standards/c-cpp.md). Read it before writing C or C++.
