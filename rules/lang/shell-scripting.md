---
paths:
  - "**/*.{sh,bash,zsh}"
  - "**/.githooks/**"
  - "**/.husky/**"
  - "**/bin/**"
  - "**/scripts/**"
---

# Shell Scripting

**Rule-ID:** RUL-0062

Applies to shell scripts kept in a repository. Commands Claude runs itself follow the External Tools section of [`CLAUDE.md`](../../CLAUDE.md).

- Choose `#!/usr/bin/env bash` or a POSIX `#!/bin/sh` on purpose; bash scripts start with `set -euo pipefail`.
- `set -e` does not stop a script inside `if` or `while` conditions, `&&` or `||` lists, or functions called from them; check critical commands explicitly.
- Quote every expansion; arrays for argument lists; `mktemp` with `trap ... EXIT` cleanup; `${var:?}` before every recursive delete of a variable path.
- ShellCheck clean, each directive on one command with a reason; shfmt from project config.
- Test with bats-core, failure paths included.

Full rule, examples, and rationale: [`standards/shell-scripting.md`](../../standards/shell-scripting.md). Read it before writing a shell script.
