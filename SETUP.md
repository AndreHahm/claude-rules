# Setup

Everything a machine needs to use this Claude Code config, and everything a contributor needs to develop it, on macOS and Linux. This file owns every install step. [`README.md`](README.md) and [`CONTRIBUTING.md`](CONTRIBUTING.md) link here and keep no copy.

## TL;DR

To use the config, install Claude Code, then run the install script for your platform from a clone:

```bash
git clone https://github.com/AndreHahm/claude-rules.git
cd claude-rules
scripts/setup/install-macos.sh install     # macOS
scripts/setup/install-linux.sh install     # Debian or Ubuntu
```

To develop the repository, add `--dev`. It installs the pinned toolchain, runs `make install` and registers the git hooks. Then run `make test-all`.

Rerun the same script with `update` to pull the repository and bring every managed tool back to its pin.

## Quick path

| Command | What it does |
|:--------|:-------------|
| `install` | Installs every missing tool of [Use the config](#use-the-config) except Claude Code itself, links the repository into `$HOME/.claude` and runs the [Verify](#verify) command. It registers no MCP server unless `--mcp` names some |
| `update` | Refuses a dirty tree and runs `git pull --ff-only` first, because the pull can move a pin; then upgrades the tools the script manages, relinks and verifies again |
| `--dev` | Adds every tool of [Develop the repository](#develop-the-repository), then `make install` and `prek install` |
| `--mcp NAMES` | Registers the named servers of the MCP catalog at user scope, comma-separated, such as `--mcp github,playwright`. See [Register the MCP servers](#register-the-mcp-servers) |
| `--dry-run` | Prints every command it would run and changes nothing |
| `--yes` | Skips the one confirmation before the first change |

Neither script installs an [optional tool](#optional-tools); both list the missing ones at the end. Neither installs Homebrew, and the Linux script never calls it. A real file or folder already in `$HOME/.claude` is moved to a timestamped backup folder before a link takes its place, and the script prints that folder. uv and mise come from their versioned GitHub release and are checked against the checksum file of that release.

The tables below are the manual path, and the reference for what the scripts do.

## Supported platforms

macOS and Linux. The Linux commands name the Debian and Ubuntu package; other distributions use their own package manager. Never install Homebrew on Linux. Windows is not supported.

## Use the config

| Tool | Version | macOS | Linux |
|:-----|:--------|:------|:------|
| Claude Code | Latest | [Claude Code setup](https://code.claude.com/docs/en/setup) | [Claude Code setup](https://code.claude.com/docs/en/setup) |
| Git | Any current release | `xcode-select --install` | `sudo apt install git` |
| Python as `python3` on `PATH` | `requires-python` in [`pyproject.toml`](pyproject.toml) | `brew install python`, since the system `python3` is older | `uv python install <version> --default`, with the version from [`.mise.toml`](.mise.toml), when the system `python3` is older |
| Node with `npm` | Any current release | `brew install node` | `sudo apt install nodejs npm` |
| pnpm | `packageManager` in [`package.json`](package.json) or newer; in the clone pnpm switches itself to that exact version | `npm install --global --prefix ~/.local pnpm@<version>` | `npm install --global --prefix ~/.local pnpm@<version>`, so the apt `npm` never writes to `/usr/local` |
| uv with `uvx` | The range in `required-version` of [`pyproject.toml`](pyproject.toml); the script installs its floor when uv is missing or outside it | The release archive from [astral-sh/uv](https://github.com/astral-sh/uv/releases), unpacked into `~/.local/bin` | The release archive from [astral-sh/uv](https://github.com/astral-sh/uv/releases), unpacked into `~/.local/bin` |

Every hook and the status line run as `python3` from [`settings.json`](settings.json), so the `python3` that comes first on `PATH` is the one that counts. Ubuntu 24.04 ships Python 3.12, which is below the minimum; `uv python install --default` puts a newer `python3` into `~/.local/bin`, which must come before `/usr/bin` on `PATH`.

pnpm and uv start the stdio MCP servers of the catalog, through `pnpm --silent dlx` and `uvx`; `--silent` keeps pnpm's progress output off the server's stdout, which carries the MCP messages. pnpm runs on the Node above, so Node stays a requirement. The script installs pnpm into `~/.local/bin`, next to uv, which must come before `/usr/bin` on `PATH`.

### Link the config

Claude Code reads its config from `$HOME/.claude`. Link every tracked top-level entry of the clone except the dotfiles into it, so a `git pull` updates the config and build output stays out. Move anything already there out of the way first, because `ln -sf` replaces a real file without asking; a file whose backup fails stays in place and keeps no link. Run this in the clone:

```bash
mkdir -p "$HOME/.claude"
backup="$HOME/.claude-backup-$(date -u +%Y%m%dT%H%M%SZ)"
if [ "$(cd "$HOME/.claude" && pwd -P)" = "$(pwd -P)" ]; then
  echo "skipped: $HOME/.claude is the clone itself"
else
  for name in $(git ls-tree --name-only HEAD | grep -v '^[.]'); do
    target="$HOME/.claude/$name"
    if [ -e "$target" ] && [ ! -L "$target" ] &&
      ! { mkdir -p "$backup" && mv "$target" "$backup/"; }; then
      echo "backup failed, kept $target"
      continue
    fi
    ln -sfn "$(pwd)/$name" "$target"
  done
fi
```

The rules and skills load in the next Claude Code session you open.

[`AGENTS.md`](AGENTS.md) in the clone holds the tool-neutral rules for Codex. Codex reads its global instructions from a file of that name in its home folder, `$CODEX_HOME` or `$HOME/.codex` by default, so link it there too. The scripts do this when Codex is installed or its folder exists, and move a real file to the backup folder first. By hand, in the clone:

```bash
codex_home="${CODEX_HOME:-$HOME/.codex}"
backup="${backup:-$HOME/.claude-backup-$(date -u +%Y%m%dT%H%M%SZ)}"
target="$codex_home/AGENTS.md"
mkdir -p "$codex_home"
if [ "$(cd "$codex_home" && pwd -P)" = "$(pwd -P)" ]; then
  echo "skipped: $codex_home is the clone itself"
elif [ -e "$target" ] && [ ! -L "$target" ] &&
  ! { mkdir -p "$backup/codex" && mv "$target" "$backup/codex/"; }; then
  echo "backup failed, kept $target"
else
  ln -sfn "$(pwd)/AGENTS.md" "$target"
fi
```

Codex reads the file when a session starts. Codex prefers an `AGENTS.override.md` in the same folder, so remove that file if one exists.

### Register the MCP servers

Nothing in this config needs an MCP server: the rules, skills, hooks and agents work without one. `mcpServers` in [`settings.json`](settings.json) is an optional catalog of 34 servers, and Claude Code does not load MCP servers from a settings file. It reads servers for all your projects from `$HOME/.claude.json`, where `claude mcp add-json --scope user` puts them.

The scripts register no server by default. Name the ones you want with `--mcp`, on `install` or `update`:

```bash
scripts/setup/install-linux.sh install --mcp github,playwright
```

The script adds each named server that is not registered yet and leaves one you already have under the same name as it is. A name outside the catalog stops the script before it changes anything, and so does `--mcp` without the `claude` CLI on `PATH`. `${VAR}` references are stored as written, so no credential reaches the file.

To do the same by hand, run this in the clone:

```bash
python3 scripts/setup/mcp-catalog.py settings.json "$HOME/.claude.json" github,playwright |
  while IFS="$(printf '\t')" read -r name entry; do
    claude mcp add-json --scope user "$name" "$entry"
  done
claude mcp list
```

[`docs/settings-json/mcp-servers.md`](docs/settings-json/mcp-servers.md) lists every server and the variables it reads. Each stdio server starts its own process in every session, so register only the ones you use. `claude mcp remove --scope user <name>` drops one again.

## Develop the repository

| Tool | Version | macOS | Linux |
|:-----|:--------|:------|:------|
| make | Any | `xcode-select --install` | `sudo apt install make` |
| mise, recommended | Latest | `brew install mise` | The release archive from [jdx/mise](https://github.com/jdx/mise/releases) |
| Python, Node and actionlint | [`.mise.toml`](.mise.toml) | `mise install` in the clone | `sudo apt install libatomic1`, which the Node build needs, then `mise install` in the clone |
| uv | The range in `required-version` of [`pyproject.toml`](pyproject.toml) | `uv self update <version>`, with any version inside the range | `uv self update <version>`, with any version inside the range |
| poppler | Any current release | `brew install poppler` | `sudo apt install poppler-utils` |
| Image downscaler | Any | Not needed, `sips` is built in | `sudo apt install imagemagick` |
| ShellCheck | Any current release | `brew install shellcheck` | `sudo apt install shellcheck` |
| ssh-keygen | Any | Not needed, it is built in | `sudo apt install openssh-client` |
| Python tools: pytest, ruff, mypy, yamllint, zizmor, prek | The `dev` group of [`pyproject.toml`](pyproject.toml) | `make install` | `make install` |

[`.mise.toml`](.mise.toml) is the only pin for Python, Node and actionlint, and CI reads its versions from there. Activate mise in your shell profile with the `mise activate` line for your shell, so `make` finds the pinned Node and the pnpm from [Use the config](#use-the-config); without it, prefix each command with `mise exec --`. Without mise, `uv python install <version>` gives the Python, Node comes from any source that matches the major version, and actionlint is the release binary from [rhysd/actionlint](https://github.com/rhysd/actionlint/releases); `make lint-actions` skips with a notice when actionlint is missing.

`make install` runs `uv sync --locked` on the Python that `.mise.toml` names and `pnpm install --frozen-lockfile --ignore-scripts`, so `.venv` and `node_modules` match [`uv.lock`](uv.lock) and [`pnpm-lock.yaml`](pnpm-lock.yaml) exactly. It then runs `pnpm rebuild @anthropic-ai/claude-code`, the one package whose install script runs, because that script puts the native `claude` binary in place. [`pnpm-workspace.yaml`](pnpm-workspace.yaml) allows that build under `allowBuilds`. The Node toolchain runs `markdownlint-cli2` for `make lint-md` and the pinned `claude` for `make plugins-validate`.

poppler serves [`tools/figure-check.py`](tools/figure-check.py) and its tests. The image downscaler serves the change-marker check of [`hooks/frontend-render-gate.py`](hooks/frontend-render-gate.py). ShellCheck serves `make lint-sh` over the setup scripts. ssh-keygen serves the commit-signing tests of [`hooks/git-author-guard.py`](hooks/git-author-guard.py).

### Git hooks

[prek](https://github.com/j178/prek) runs [`.pre-commit-config.yaml`](.pre-commit-config.yaml), the same hooks CI runs. `make install` puts it into `.venv`. Register it once per clone:

```bash
uv run prek install
uv run prek run --all-files
```

One `prek install` registers both the `pre-commit` and the `commit-msg` hook, because the config sets `default_install_hook_types`. The `commit-msg` hook rejects a message that is not a [Conventional Commit](CONTRIBUTING.md#commit-messages).

## Optional tools

Each tool enables one hook, analyzer or skill step. A missing one is skipped with a notice and never blocks. None is installed by the scripts.

| Tool | Enables | macOS | Linux |
|:-----|:--------|:------|:------|
| gh, then `gh auth login` per account | The GitHub hooks and the delivery skills | `brew install gh` | `sudo apt install gh`, or the [GitHub CLI apt repository](https://github.com/cli/cli/blob/trunk/docs/install_linux.md) for a current release |
| Codacy CLIs, `codacy` and `codacy-analysis`, then `codacy login` once for both | The skills of the `codacy-skills` plugin that [`settings.json`](settings.json) enables | `pnpm add --global @codacy/codacy-cloud-cli @codacy/analysis-cli` | `pnpm add --global @codacy/codacy-cloud-cli @codacy/analysis-cli` |
| ast-grep, as `sg` or `ast-grep` | Structural search in the hooks that look it up | `brew install ast-grep` | `uv tool install ast-grep-cli` |
| agent-browser | Rendered-output checks | `brew install agent-browser`, then `agent-browser install` | `pnpm add --global agent-browser`, then `agent-browser install --with-deps` |
| notify-send | The desktop notification at the end of a turn | Not needed, `osascript` is built in | `sudo apt install libnotify-bin` |
| End-of-turn analyzers: ruff, ty, oxlint, ShellCheck, clippy, sqlfluff, golangci-lint, detekt, swiftlint, clang-tidy | One analyzer each, in [`hooks/_lib/analyzer_runs.py`](hooks/_lib/analyzer_runs.py) | The install hint the hook prints | The install hint the hook prints |
| Formatters: ruff or black, oxfmt or prettier, gofmt, rustfmt, shfmt, clang-format, ktlint, swift-format, sqlfluff | The Stop-hook formatting in [`hooks/stop-format-typecheck.py`](hooks/stop-format-typecheck.py), only in a project that configures the tool | From the project's own setup | From the project's own setup |
| `tsc` in the project's `node_modules/.bin` | The Stop-hook type check of TypeScript | `pnpm install` in that project | `pnpm install` in that project |

agent-browser needs a Chrome browser. You do not have to install Google Chrome yourself. `agent-browser install` downloads its own copy, Chrome for Testing, into `~/.agent-browser/browsers`. It does this whether or not Google Chrome is already installed. agent-browser does not use an installed Google Chrome unless you point it there with `--executable-path` or `AGENT_BROWSER_EXECUTABLE_PATH`. If you skip the `install` step, `agent-browser doctor` reports Chrome as missing, and `agent-browser doctor --fix` runs the download.

Guards for docker, kubectl, gcloud, aws, terraform, mise and colima act only on commands that use those tools. Nothing needs installing for them.

## Settings and environment

| Item | Where |
|:-----|:------|
| Machine-local settings | Claude Code reads no user-level local file. A setting for one project goes in that project's `.claude/settings.local.json`, which overrides [`settings.json`](settings.json) there only |
| Machine-local lists: comment waivers, machine identifiers, solo repositories | Copy the templates in [`examples/`](examples/README.md) |
| Git identity | `user.name` and `user.email` from `~/.gitconfig`, per repository through `includeIf`, as [`standards/git-identity.md`](standards/git-identity.md) describes. [`hooks/git-author-guard.py`](hooks/git-author-guard.py) rejects a placeholder or host-derived address, an identity set on the command line, and an unsigned commit where `commit.gpgsign` is true |
| Knowledge vault, optional | `SECOND_BRAIN_VAULT`, the path of the vault folder |
| MCP credentials, only for the servers you use | `GITHUB_TOKEN`, `BROWSERBASE_API_KEY`, `BROWSER_USE_API_KEY`, `CLOUDFLARE_API_TOKEN`, `DISCORD_TOKEN`, `EXA_API_KEY`, `FAL_KEY`, `FIRECRAWL_API_KEY`, `LANGSMITH_API_KEY`, `OBSIDIAN_VAULT_PATH`, `PERPLEXITY_API_KEY`, `RESEND_API_KEY`, `TODOIST_API_TOKEN` |
| Hook switches and profiles | [`docs/hooks.md`](docs/hooks.md) |

Set credentials in your shell profile. For one project only, the `env` block of that project's `.claude/settings.local.json` works too. Claude Code keeps that file out of git only when it creates the file itself, so add a file you make by hand to that project's git ignore rules. Never put a value in a tracked file.

## Verify

Feed a hook the force-push fixture. It refuses and exits 2, the code Claude Code reads as a block:

```bash
python3 ~/.claude/hooks/dangerous-command-blocker.py < ~/.claude/tests/fixtures/bash-force-push.json; echo "exit $?"
```

Expected output:

```text
BLOCKED: Use --force-with-lease instead of --force
Command: git push --force origin main
exit 2
```

A contributor then runs `make test-all`, the same gate CI runs.

## Troubleshooting

| Symptom | Cause and fix |
|:--------|:--------------|
| `Required uv version ... does not match the running version` | uv is outside the range in `required-version` of `pyproject.toml`. Run `uv self update <version>` with a version inside it, such as its floor; a uv from Homebrew updates through `brew upgrade uv` when the newest release is inside the range |
| `pnpm: command not found` | Node 26 no longer bundles corepack, and the stdio MCP servers fail to start without pnpm. Rerun the install script, or run `npm install --global --prefix ~/.local pnpm@<version>` with the `packageManager` version, and put `~/.local/bin` on `PATH` |
| A hook fails with a syntax or import error on macOS | The system `python3` is first on `PATH`. Put the Homebrew `bin` folder before `/usr/bin` |
| A hook fails the same way on Ubuntu | `/usr/bin/python3` is 3.12. Run `uv python install <version> --default` and put `~/.local/bin` before `/usr/bin` |
| `make lint-actions` prints a skip notice | actionlint is missing. Run `mise install` in the clone |
