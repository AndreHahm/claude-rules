---
id: STD-0023
name: rules-vs-standards
description: Two-tier configuration taxonomy explaining when to add to rules/ (always loaded) vs standards/ (on demand), trigger design, splitting/merging criteria, MCP server triage
kind: domain
tags: [documentation]
core: null
triggers: [rules, standards, taxonomy, tier, two-tier, on-demand, always-loaded, trigger, mcp triage, config layout, where to put, rule vs standard]
enforced-by: [hooks/rule-index-sync.py]
version: 1.4.0
---

# Rules vs Standards Taxonomy

How the two-tier configuration system in `~/.claude/` organizes guidance, and how to decide where new content belongs.

## The Two Tiers

| Tier | Directory | Loading | Token cost |
|------|-----------|---------|------------|
| Tier 1 | [`rules/`](../rules) | Always loaded into every conversation, as short cores | Fixed, every session |
| Tier 1, path-scoped | [`rules/lang/`](../rules/lang) | Loaded when Claude reads, writes or edits a file its `paths:` patterns match | Zero until a matching file is touched |
| Tier 2 | [`standards/`](.) | Loaded on demand when triggers match | Zero unless invoked |

Tier 1 content shapes how every response is produced. Tier 2 content provides domain-specific depth that only matters when the task touches that domain.

## Core and Full Text

Claude Code finds every Markdown file under [`rules/`](../rules) recursively. A file without `paths:` frontmatter loads at session start, together with [`CLAUDE.md`](../CLAUDE.md) and its imports, and Claude Code warns once that total passes 150,000 characters. A file with `paths:` loads only when Claude touches a matching file. Full rule text loaded on every session would pass that limit several times over, so the always-loaded tier holds short cores and the full text lives in standards.

Each `rules/<name>.md` is a core of roughly 500 to 7,000 characters: the obligations, bans, and thresholds that change behavior on an ordinary task, then a link to `standards/<name>.md`, which holds the full text. The long sections of [`CLAUDE.md`](../CLAUDE.md) moved the same way, to [`confidence-and-evidence.md`](confidence-and-evidence.md), [`tone-and-writing.md`](tone-and-writing.md), [`hook-bypass.md`](hook-bypass.md), [`shell-and-tools.md`](shell-and-tools.md), [`completion-gates.md`](completion-gates.md), and [`knowledge-single-source.md`](knowledge-single-source.md).

A new rule ships as two files in the same change: the full text in `standards/<name>.md`, and a core in `rules/<name>.md` holding only the obligations an ordinary task needs, ending with a link to the full text and carrying the standard's id on a `**Rule-ID:**` line. The standard's frontmatter names the core in its `core` key, and `make index` writes both into [`rules/index.yml`](../rules/index.yml). When editing a rule, change the full text in [`standards/`](.) first, then update the core only if an always-needed obligation changed.

CI enforces a 120,000-character budget on the always-loaded set, leaving headroom under the 150,000-character harness limit, through [`validate-instruction-budget.py`](../.github/scripts/validate-instruction-budget.py). It counts [`CLAUDE.md`](../CLAUDE.md), every file it imports with an `@` line, and every Markdown file under [`rules/`](../rules) without `paths:` frontmatter, and names the largest files when the budget is exceeded. It reports the path-scoped rules as a separate total that does not count against the budget.

## Language Rules

A rule that applies to one programming language, or to tools for one language family such as ORMs, lives in [`rules/lang/`](../rules/lang). Every other rule stays directly in [`rules/`](../rules).

| Place a rule in rules/lang/ | Place a rule in rules/ |
|------------------|------------------------------|
| Applies to one language, such as TypeScript, Rust, Go or Python | Applies to multiple languages |
| Names a language-specific tool, such as cargo, gofmt or ruff | Names cross-cutting concepts, such as security, testing or performance |
| Encodes idioms, syntax, or runtime semantics | Encodes process, design, or workflow |

A language rule opens with `paths:` frontmatter, so it loads only when Claude touches a file of that language. Language guidance matters only while such a file is open, and loading every language at session start spends context on languages the session never touches. Each pattern sits on its own line as a quoted list item and starts with `**/`, because Claude Code resolves the patterns of a user-level rule against the session's working directory, which differs per project:

```markdown
---
paths:
  - "**/*.py"
  - "**/pyproject.toml"
---

# Python
```

The file name equals the standard's name: lowercase, kebab-case for multi-word names, such as [`python.md`](../rules/lang/python.md) or [`c-cpp.md`](../rules/lang/c-cpp.md). [`standards_index.py`](../hooks/_lib/standards_index.py) rejects a core in [`rules/lang/`](../rules/lang) that lacks the frontmatter, has an empty list, or holds a pattern without the `**/` prefix.

## Decision Matrix

Use this matrix to decide where new content belongs.

| Question | If yes | If no |
|----------|---------|---------|
| Does this apply to every task regardless of domain? | rules/ | standards/ |
| Would skipping this guidance cause harm in code I write today, even if the task is unrelated? | rules/ | standards/ |
| Is this guidance specific to one technology, framework, or workflow? | standards/ | rules/ |
| Does this guidance exceed 200 lines? | standards/ | either |
| Is the trigger set narrower than 10 keywords? | standards/ | rules/ |
| Is this a reference document the model only needs occasionally? | standards/ | not rules/ |

When two answers conflict: prefer standards/. The cost of an unloaded standard is one missed trigger. The cost of a loaded rule that does not apply is permanent token tax on every conversation.

## Tier 1 Membership Criteria

A file belongs in [`rules/`](../rules) only if it meets every criterion:

1. **Universal applicability.** The guidance shapes every coding task. Examples: error classification, surgical edits, response language, completion gates.
2. **Behavioral, not informational.** It tells the model what to do, not what something is. Standards reference material belongs in standards/.
3. **Token budget justified.** Loaded into every conversation, every turn. The cost must be worth it.
4. **No technology coupling.** Rules apply across languages, frameworks, and runtimes. Technology-specific guidance is a standard.
5. **Stable.** Rules change rarely. Frequent edits indicate the content is closer to a standard or a skill.

Current Tier 1 files: every core listed under `always_loaded` and `lang` in [`rules/index.yml`](../rules/index.yml).

## Tier 2 Membership Criteria

A file belongs in [`standards/`](.) if any of the following hold:

1. **Domain-specific.** Applies only to a technology, framework, or workflow. Example: [`postgresql.md`](postgresql.md), [`redis.md`](redis.md), [`rust.md`](rust.md).
2. **Reference material.** A lookup the model consults rather than guidance it always carries. Example: [`llm-docs.md`](llm-docs.md), [`identifiers.md`](identifiers.md).
3. **Optional depth.** Adds nuance beyond what [`rules/`](../rules) covers but is unnecessary for unrelated work.
4. **Trigger-friendly.** A clear keyword set identifies when the standard is needed.

## Trigger Design

Standards are loaded by matching task descriptions against the `triggers` field in [`rules/index.yml`](../rules/index.yml). Triggers must be:

- **Specific enough** to avoid loading the standard for unrelated tasks
- **General enough** to fire when the standard genuinely applies
- **Stable** across renaming and refactors of related code

| Anti-pattern | Why it fails | Fix |
|--------------|--------------|-----|
| Single-word triggers like `db` | Match too broadly, load standard for unrelated tasks | Use compound terms: `database schema`, `query optimization` |
| Triggers that overlap with another standard | Two standards load when one would suffice | Pick the more specific standard, narrow the broader one |
| Triggers that mirror the filename | Only matches if the user names the file | Add domain language users actually type |
| One trigger set spanning two unrelated domains | The standard loads for tasks that need only half of it | Split into focused standards. Trigger count alone is never the signal: a focused standard such as [`typescript-immutability.md`](typescript-immutability.md) lists every mutating API it covers |

## Splitting and Merging

**Split a standard when:**

- It exceeds 500 lines and covers multiple distinct concerns
- Its triggers must be split into two non-overlapping sets to be precise
- Two unrelated subsystems would benefit independently

**Merge standards when:**

- Two standards share more than 50% of their triggers
- The combined content is under 300 lines
- The split forces the model to load both files for every task in the area

**Promote a standard to a rule when:**

- It has been triggered by a majority of tasks for an extended period
- Its guidance is referenced by other rules
- Skipping it caused recurring defects across unrelated domains

**Demote a rule to a standard when:**

- Its content is technology-specific
- It rarely shapes responses in practice
- Its trigger surface naturally narrows

Document every promotion and demotion in `decisions.md` of the relevant spec folder.

## Skills vs Rules vs Standards

A separate dimension: skills are workflows the user invokes, not passive guidance.

| Concept | Where | Loaded when | Purpose |
|---------|-------|------------|---------|
| Rule | `rules/*.md` | Always | Behavior shaping |
| Standard | `standards/*.md` | On trigger match | Domain knowledge |
| Skill | `skills/*/SKILL.md` | User invokes via `/<name>` | Multi-step workflow |
| Agent | `agents/*.md` | Orchestrator delegates | Specialized task execution |
| Hook | `hooks/*.{py,sh}` | Tool invocation | Pre/post tool enforcement |
| Checklist | [`checklists/README.md`](../checklists/README.md) | Verification phases | Review categories in scoped documents |

When designing new guidance, ask: is this content as a rule or standard, workflow, skill, delegated work as an agent, or runtime enforcement as a hook?

## Maintenance Discipline

- Every new file in [`standards/`](.) must carry the frontmatter described in [`docs/templates/STANDARDS.md`](../docs/templates/STANDARDS.md). [`rules/index.yml`](../rules/index.yml) is generated from it by `make index` and never edited by hand
- [`hooks/rule-index-sync.py`](../hooks/rule-index-sync.py) regenerates and stages the index on `git add` and `git commit`, and CI fails a stale index
- Every changed standard must raise its `version`
- Run `python3 .github/scripts/validate-counts.py` and `python3 .github/scripts/validate-cross-refs.py` before committing changes to either tier
- Trigger words are part of the public API of a standard. Treat trigger changes as breaking changes
- Cross-references between standards belong in the body, not in the `description` key

## MCP Server Triage

MCP servers consume runtime context and rate budget. Treat them like Tier 1: every active server costs every session. Apply these rules:

| Rule | Rationale |
|------|-----------|
| Maximum 5-6 active MCP servers | Context window pressure, output schema bloat |
| Scope each server to specific skills or agents | Avoid loading data-heavy servers for unrelated work |
| Disable servers that have not been used for an extended period | Dead weight in every session |
| Prefer per-skill MCP scoping over global activation | Smaller token footprint per task |
| Document each MCP server's purpose and trigger set in [`mcp-security.md`](mcp-security.md) | Otherwise nobody remembers what it does |

When evaluating a new MCP server: would a periodic CLI fetch satisfy the same need? If yes, prefer the CLI. MCP is for capabilities that need persistent connection, structured tool calls, or cross-session state.

## Quick Reference

When unsure, walk this checklist:

1. Is the content universal? Use rules/
2. Is the content domain-specific? Use standards/
3. Is the content a workflow? Use skills/
4. Is the content delegated work? Use agents/
5. Is the content runtime enforcement? Use hooks/
6. Is the content a verification list? Use checklists/

If two categories fit, choose the one with the smaller default load.
