# MCP Servers

**TL;DR:** `mcpServers` in [`settings.json`](../../settings.json) lists 34 MCP servers, but Claude Code does not load MCP servers from a settings file. It reads them from `$HOME/.claude.json` for the local and user scopes and from `.mcp.json` for the project scope. The list is therefore an optional catalog. Nothing in this config needs any of these servers, so the setup script registers none of them by default; `--mcp` names the ones to register at user scope. Credentials come from environment variables and are never written into either file.

## Where Claude Code Reads MCP Servers

The official [MCP page](https://code.claude.com/docs/en/mcp) names three scopes, and none of them is a settings file:

| Scope | Applies to | Stored in |
|:------|:-----------|:----------|
| Local | The current project, private to you | `$HOME/.claude.json`, under the project's path |
| User | All your projects | `$HOME/.claude.json` |
| Project | Everyone who clones the repository | `.mcp.json` in the project root |

`mcpServers` is not in the official settings reference or in the published settings schema. A one-server probe confirms it: a server under `mcpServers` in a file passed with `--settings` never appears in the session's server list, while the same file passed with `--mcp-config` registers the server.

## How the Setup Script Registers Them

No rule, skill, hook or agent in this repository calls an MCP tool it cannot do without. The deploy skill checks Vercel through its MCP server or the `vercel` CLI, and checks Sentry and the browser console only when such a server is there. The render gate uses the `agent-browser` CLI. So `install` and `update` in [`scripts/setup/`](../../scripts/setup/) register no server unless you name them:

```bash
scripts/setup/install-linux.sh install --mcp github,playwright
```

1. [`mcp-catalog.py`](../../scripts/setup/mcp-catalog.py) checks each name against `mcpServers` in [`settings.json`](../../settings.json), compares the named servers with the user-scope servers in `$HOME/.claude.json`, and prints each one that is not registered yet.
2. The script lists those servers in its check pass, asks once before the first change, and then runs `claude mcp add-json --scope user <name> <entry>` for each of them. `--dry-run` prints the commands instead.
3. A server already registered under the same name is kept as it is, so a local change to a server survives every rerun.

A name outside the catalog, `--mcp` without the `claude` CLI on `PATH`, and a `$HOME/.claude.json` that is not valid JSON each stop the script before it changes anything. [`SETUP.md`](../../SETUP.md#register-the-mcp-servers) gives the same steps as commands to run by hand.

To add a single server by hand, pass its entry, the object under the server's name without the `mcpServers` wrapper:

```bash
claude mcp add-json --scope user github \
  '{"type":"http","url":"https://api.githubcopilot.com/mcp","headers":{"Authorization":"Bearer ${GITHUB_TOKEN}"}}'
claude mcp list
```

In a session, `/mcp` shows the same list with each server's status. `claude mcp remove --scope user <name>` drops a server, and the script adds it back only when a later run names it in `--mcp` again. To keep a server off in one project only, disable it in `/mcp`; Claude Code records that choice per project.

## The Catalog

### Stdio, no credentials

10 servers start a local process and need no environment variable: Docker, Filesystem, Kubernetes, Lighthouse, Memory, Ollama, Playwright, Railway, Semgrep and Sequential Thinking.

- **Filesystem** is limited to `/tmp`.
- **Memory** keeps its knowledge graph in `~/.mcp-memory.jsonl`, set through `MEMORY_FILE_PATH` in the file. The server expands the `~` itself. Without the variable the graph sits inside the pnpm download cache, and a cache cleanup or a version change loses it.
- **Railway** runs `railway mcp` from the Railway CLI, which must be on `PATH`. It bridges to Railway's remote server with the login that `railway login` stored.

### Stdio with environment variables

12 servers read a token, a path or a connection setting from the environment:

| Server | Variables |
|:-------|:----------|
| Browserbase | `BROWSERBASE_API_KEY` |
| Cloudflare | `CLOUDFLARE_API_TOKEN` |
| Discord | `DISCORD_TOKEN` |
| Exa Web Search | `EXA_API_KEY` |
| fal.ai | `FAL_KEY` |
| Firecrawl | `FIRECRAWL_API_KEY` |
| LangSmith | `LANGSMITH_API_KEY` |
| Obsidian | `OBSIDIAN_VAULT_PATH` |
| Perplexity | `PERPLEXITY_API_KEY` |
| Qdrant | `QDRANT_URL` set to `http://localhost:6333` and `COLLECTION_NAME` set to `code-search`, both written in the file, so nothing to set |
| Resend | `RESEND_API_KEY` |
| Todoist | `TODOIST_API_TOKEN` |

[`SETUP.md`](../../SETUP.md) lists the same variables. Set only the ones for the servers you use.

### Remote HTTP

12 servers run at the vendor and start no local process: Asana, Atlassian, Browser Use, ClickHouse, Figma, GitHub, Linear, Mermaid Chart, Notion, Sentry, Supabase and Vercel. Each entry sets `"type": "http"`, which `claude mcp add-json` requires next to a `url`. Browser Use sends `BROWSER_USE_API_KEY` in a request header, and GitHub sends `GITHUB_TOKEN` as a bearer token. The others carry no credential in the file; a server that needs an account asks you to authenticate from `/mcp`.

## How the Stdio Servers Start

Most stdio servers run through `pnpm --silent dlx <package>@<version>`, which keeps pnpm's own output off the stdout that carries the MCP messages, Qdrant and Semgrep through `uvx <package>==<version>`, and Railway through its own CLI. Every package is pinned to an exact version, so a start never fetches a release nobody reviewed; moving a pin is a change to [`settings.json`](../../settings.json). The catalog holds no package that its registry marks deprecated or archived. The catalog is a menu, not a set to register in full: [`standards/mcp-security.md`](../../standards/mcp-security.md) caps the servers active at once at 5 to 6. [`docs/maintenance.md`](../maintenance.md) includes a supply-chain review of these packages.

## Checks

- [`validate-settings.py`](../../.github/scripts/validate-settings.py) fails CI when an entry is not an object, has neither `command` nor `url`, has an `args` value that is not a list, or has a `url` without `type` set to `http`, `sse` or `ws`.
- [`settings-hygiene.py`](../../hooks/settings-hygiene.py) blocks an edit that writes a literal credential into the file, so every secret stays a `${VAR}` reference.
- [`mcp-server-probe.py`](../../.github/scripts/mcp-server-probe.py) reads `mcpServers` from `$HOME/.claude/settings.json`, starts each stdio server for up to 3 seconds and reports which ones come up. It tests the commands, not whether Claude Code loads them.
- [`mcp-health-check.py`](../../hooks/mcp-health-check.py) tracks failures per server during a session and stops calling a server that keeps failing.
