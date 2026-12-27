---
id: RUL-0062
name: shell-scripting
description: Writing bash and POSIX sh scripts. Deliberate shebang, strict mode with set -euo pipefail and where set -e does not stop a script, quoting every expansion, mktemp with a cleanup trap, guarded recursive deletes, ShellCheck clean with narrow directives, shfmt from project config, GNU versus BSD tools, bats-core tests
kind: rule
tags: [shell]
core: rules/lang/shell-scripting.md
triggers: [shell script, bash script, sh script, .sh, shebang, "#!/usr/bin/env bash", set -e, set -euo pipefail, pipefail, errexit, nounset, shellcheck, shellcheckrc, SC2086, shfmt, bats, bats-core, trap, mktemp, posix sh, dash, word splitting, quoting]
enforced-by: [hooks/stop-format-typecheck.py, hooks/immutability-analyzers.py]
version: 1.0.1
---

# Shell Scripting

This file covers writing shell scripts that live in a repository. How Claude runs commands in its own session is a different subject, covered in [`shell-and-tools.md`](shell-and-tools.md). Commands handed to the user to run follow [`user-commands-one-line.md`](user-commands-one-line.md).

## Shebang and Shell

- Choose the shell on purpose. `#!/usr/bin/env bash` when the script uses bash features; `#!/bin/sh` only when the script is strict POSIX and is tested under `dash`.
- A script never depends on the user's interactive shell, aliases or profile.

## Strict Mode

- Every bash script starts with `set -euo pipefail`. In bash 5.2, `help set` describes the three: `-e` exits "immediately if a command exits with a non-zero status", `-u` treats "unset variables as an error when substituting", and with `pipefail` "the return value of a pipeline is the status of the last command to exit with a non-zero status".
- `set -e` does not stop the script everywhere. A failing command keeps the script running inside an `if` or `while` condition, in a `&&` or `||` list, and anywhere inside a function called from such a context. Check the exit status of a critical command explicitly.
- Not every `sh` supports `pipefail`: dash 0.5.12, the `/bin/sh` of Ubuntu 24.04, rejects `set -o pipefail`, while dash 0.5.13 accepts it. A POSIX script runs on whichever `sh` the host ships, so it cannot rely on `pipefail`: avoid pipelines whose failure matters, or check each step.

## Quoting

- Quote every expansion: `"$var"`, `"$@"`, `"$(command)"`. An unquoted expansion is split into words and expanded as a glob, which is ShellCheck's SC2086.
- Use arrays for argument lists in bash, never a space-joined string.
- In bash use `[[ ]]` for tests; in POSIX sh use `[ ]` with every operand quoted.

Source: <https://github.com/koalaman/shellcheck/wiki/SC2086>.

## Temporary Files and Cleanup

- Create temporary files and directories with `mktemp` or `mktemp -d`, never a fixed path.
- Register cleanup right after creation with `trap 'rm -rf -- "$tmp"' EXIT`. In bash, an `EXIT` trap runs "on exit from the shell".
- Guard every recursive delete of a variable path with `${var:?}` so an empty value aborts instead of deleting the wrong tree: `rm -rf -- "${build_dir:?}/"`.

## ShellCheck

- Every script is ShellCheck clean. The end-of-turn analyzer runs ShellCheck on changed scripts.
- Disable a finding only for the one command it concerns, with `# shellcheck disable=SCxxxx` on the line above and a reason. A directive applies only to the first command in a `;` series. A file-wide directive, placed on the first non-comment line after the shebang, needs a recorded waiver; `disable=all` is never used.
- Shared settings go in `.shellcheckrc`.

Source: <https://github.com/koalaman/shellcheck/wiki/Ignore>.

## Formatting

- shfmt runs only from the project's own configuration. The Stop hook formats with shfmt only in a project that configures it.
- Keep shfmt options in `.editorconfig`, for example `indent_style = space`, `indent_size = 4` and `simplify = true`. shfmt ignores the EditorConfig options when any parser or printer flag such as `-i` or `-s` is passed on the command line, so pass none.

Source: <https://github.com/mvdan/sh/blob/master/cmd/shfmt/shfmt.1.scd>.

## Portability

- macOS ships BSD tools and Linux ships GNU tools, and the same flag can mean different things on each, as with `sed -i`; [`shell-and-tools.md`](shell-and-tools.md) lists the known splits. A script meant for both uses only the common subset, or detects the platform once.
- Resolve a tool with `command -v`, never by assuming a path.

## Testing

- Test scripts with bats-core, a TAP-compliant testing framework for Bash 3.2 or above. Tests live in `*.bats` files and each case is an `@test "name" { ... }` block.
- Cover the failure paths: missing arguments, a missing tool, and a failing command under strict mode.

Source: <https://bats-core.readthedocs.io/en/stable/tutorial.html>.
