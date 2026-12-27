# Standards, loaded on demand

**TL;DR:** This folder holds the full text of every rule and every domain standard. None of it loads by default. [`rules/index.yml`](../rules/index.yml) maps each standard to trigger keywords, and a task that matches loads only those files.

147 standards in this folder. Each file declares its trigger keywords in its frontmatter, and `make index` writes them into [`rules/index.yml`](../rules/index.yml). When a task matches, only those standards load. The frontmatter keys are described in [`docs/templates/STANDARDS.md`](../docs/templates/STANDARDS.md), and the allowed tags in [`rules/tags.yml`](../rules/tags.yml).

Topics: API design, authentication, caching, code review, concurrency and race conditions, container security, contract testing, database, DDD, debugging, distributed systems, idempotency and deduplication, immutability across languages, documentation, frontend, GraphQL, hexagonal architecture, i18n, infrastructure, low-latency engineering, message queues, mobile, monorepo, observability, authoring agent instruction files, OpenTelemetry, performance, postgres, PR comment channels, print design, figures and tables, academic writing, privacy, redis, resilience, secrets management, SRE, state machines, twelve-factor, TypeScript 5.x, WebSocket, zero-downtime deployments, and more.

[`figures.md`](figures.md) comes with [`tools/figure-check.py`](../tools/figure-check.py), which fails a figure PDF that holds a raster plot, an unembedded, Type 3 or serif font, text under 6 pt at its printed scale, or whitespace past the ink.

## Catalog

[`rules/index.yml`](../rules/index.yml) is the catalog, generated from the frontmatter and never edited by hand. Its `on_demand` section lists every standard with its path, a one-line description and its triggers, so this README does not repeat the list.

Every `*.md` file here except this README needs an `on_demand` entry. `validate-registry-drift.py` in [`.github/scripts/`](../.github/scripts/) fails the build on a standard that no trigger can load.

## Rules and their standards

Each core in [`rules/`](../rules/) and [`rules/lang/`](../rules/lang/) links to the standard here that carries its full text, examples and rationale. [`docs/rules.md`](../docs/rules.md) lists the cores.
