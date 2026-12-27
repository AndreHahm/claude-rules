# Scripts

Helpers for a live session, and the setup scripts. Their tests live in [`tests/scripts/`](../tests/scripts/) and [`tests/statusline/`](../tests/statusline/).

| Script | What it does | Called by |
|:-------|:-------------|:----------|
| [`bypass.py`](bypass.py) | Manages the in-session hook bypass registry: `set <hook> --ttl <seconds> --reason "<why>"`, `clear [<hook>]` and `list` | Claude, from a live session |
| [`statusline.py`](statusline.py) | Prints the status line: project, model, cache hit rate, context fill and session cost | `statusLine` in [`settings.json`](../settings.json) |
| [`setup/install-macos.sh`](setup/install-macos.sh) | Installs or updates the tools, the config links, the MCP servers named with `--mcp` and, with `--dev`, the toolchain on macOS | A person setting up a machine, per [`SETUP.md`](../SETUP.md) |
| [`setup/install-linux.sh`](setup/install-linux.sh) | The same on Debian or Ubuntu | A person setting up a machine, per [`SETUP.md`](../SETUP.md) |
| [`setup/setup-common.sh`](setup/setup-common.sh) | The steps both install scripts share: arguments, pins, checksums, links, MCP servers, verify | Sourced by the two install scripts |
| [`setup/mcp-catalog.py`](setup/mcp-catalog.py) | Prints each MCP server named with `--mcp` that the [`settings.json`](../settings.json) catalog holds and `$HOME/.claude.json` does not register yet, as a name and its entry, for `claude mcp add-json --scope user` | `ensure_mcp_servers` in `setup-common.sh` |

The bypass channels and their time limits are described in [`docs/hooks.md`](../docs/hooks.md).
