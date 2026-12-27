# Standard Template

**TL;DR:** Copy the skeleton at the end of this page to `standards/<name>.md`, pick the variant that fits, fill every placeholder, including the frontmatter, and run `make index`. [`rules/index.yml`](../../rules/index.yml) is generated from the frontmatter and is never edited by hand. A rule's full text also gets a short core in `rules/<name>.md`. [`rules-vs-standards.md`](../../standards/rules-vs-standards.md) decides whether the content is a standard at all.

## Two Variants

Every file in [`standards/`](../../standards/) is one of two kinds. Pick one before writing.

| Variant | Use it when | Paired with |
|:--------|:------------|:------------|
| Rule full text | The file holds the full text of an always-loaded rule | A core in `rules/<name>.md` that links back here |
| Domain standard | The file holds depth for one technology, workflow or domain | Nothing; only trigger keywords load it |

## Sections

Sections appear in the order below. A section marked optional is deleted when it has nothing to say, never left empty.

| Section | Rule full text | Domain standard | What it holds |
|:--------|:---------------|:----------------|:--------------|
| Frontmatter | Required | Required | The 9 required keys described under Frontmatter below, plus the optional one |
| Top-level heading | Required | Required | The topic name, matching the file name |
| Purpose line | Optional | Required | One sentence on what the file covers, plus the link to the triggers |
| Core Rule | Required | Optional | The obligations, bans and thresholds, stated with normative keywords |
| Why This Rule Exists | Required | Optional | The failure the rule prevents, stated as a current fact |
| Scope | Optional | Required | What this file owns and which standard owns each neighbouring concern |
| Topic sections | Optional | Required | The body: one `##` heading per concern |
| Forbidden Patterns | Required | Required | A table of banned patterns, why each fails, and the fix |
| Verification | Optional | Optional | How to prove compliance: a command, a test or a check |
| Enforcement | Required when a hook or validator exists | Required when a hook or validator exists | The hook or script, and its bypass variable |
| Related Standards | Required | Required | Links to neighbouring standards and rules, with one line on each |

Existing files use variant headings for the same content, such as "Cross-References" and "Anti-Patterns". A new file uses the names in this table. A file being edited should move to them when the edit already touches those sections.

## Frontmatter

Every standard starts with a YAML frontmatter block holding these 9 required keys in this order, plus `core-description` directly after `core` when it applies. [`generate-index.py`](../../.github/scripts/generate-index.py) builds the index from them and rejects a file that breaks any rule in the table. It reads a strict subset of YAML: one `key: value` per line, and lists in flow style on a single line.

| Key | Value |
|:----|:------|
| `id` | `RUL-NNNN` for a rule, `STD-NNNN` for a domain standard. Unique, assigned once, never reused |
| `name` | The file name without `.md` |
| `description` | One line on what the file covers, as a comma-separated list of its concerns. Written into the index |
| `kind` | `rule` or `domain` |
| `tags` | At least one tag from [`rules/tags.yml`](../../rules/tags.yml) |
| `core` | The matching core, `rules/<name>.md` or `rules/lang/<name>.md`, for a rule. `null` for a domain standard. A core in [`rules/lang/`](../../rules/lang) opens with `paths:` frontmatter, as [`rules-vs-standards.md`](../../standards/rules-vs-standards.md) describes |
| `core-description` | Optional, rule only. One line on what the core requires. Written into the `always_loaded` or `lang` entry in place of `description`, which still feeds the `on_demand` entry. Set it when the core's obligations differ from the full text's summary. It must not repeat `description` |
| `triggers` | The keywords that load the file. Written into the index |
| `enforced-by` | The hooks that enforce the file, or `[]` |
| `version` | Semver, starting at `1.0.0`. Any change raises the minor version, a deliberate rewrite the major version |

No key holds a date, per [`rules/rule-provenance.md`](../../rules/rule-provenance.md). A rule's core carries its id on the line `**Rule-ID:** RUL-NNNN` between its heading and its first sentence.

## Checks the File Must Pass

- The top-level heading is mandatory, directly after the frontmatter. [`validate-cross-refs.py`](../../.github/scripts/validate-cross-refs.py) fails a standard without one.
- The frontmatter is mandatory and valid. [`generate-index.py`](../../.github/scripts/generate-index.py) `--check` fails in CI on invalid frontmatter or a stale [`rules/index.yml`](../../rules/index.yml). [`hooks/rule-index-sync.py`](../../hooks/rule-index-sync.py) regenerates and stages the index on `git add` and `git commit`. Trigger design follows [`rules-vs-standards.md`](../../standards/rules-vs-standards.md).
- A changed standard raises its `version`. [`validate-standard-versions.py`](../../.github/scripts/validate-standard-versions.py) fails it in CI otherwise.
- Every normative statement uses one keyword from [`rules/normative-keywords.md`](../../rules/normative-keywords.md).
- Every mention of a file that exists in the repository is a Markdown link with a path relative to the standard.
- The file states only the current state. Dates, origins, a Provenance heading and the request behind a change belong in the work record, per [`rules/rule-provenance.md`](../../rules/rule-provenance.md). [`validate-public-content.py`](../../.github/scripts/validate-public-content.py) fails a Provenance heading.
- Prose follows [`rules/writing-precision.md`](../../rules/writing-precision.md) and [`standards/tone-and-writing.md`](../../standards/tone-and-writing.md): no em dash, no emoji, no parentheses outside the carve-outs, and Mermaid for any diagram.
- A file past 500 lines that covers several concerns should be split, per [`rules-vs-standards.md`](../../standards/rules-vs-standards.md).
- Cross-references belong in the body, never in the `description` key.

## Rule Core

A rule full text ships with a core in `rules/<name>.md`. The core holds only the obligations an ordinary task needs and ends with this line:

```markdown
Full rule, examples, and rationale: [`standards/<name>.md`](../standards/<name>.md). Read it before <the situation that needs the full text>.
```

The core's second line, after its heading, is `**Rule-ID:** RUL-NNNN` with the id from the standard's frontmatter.

[`rules/found-fix.md`](../../rules/found-fix.md) and [`standards/found-fix.md`](../../standards/found-fix.md) are a complete pair. [`validate-instruction-budget.py`](../../.github/scripts/validate-instruction-budget.py) fails the build when the always-loaded set passes its character budget, so detail stays in the standard.

## Skeleton

Copy everything inside the fence. Placeholders are in angle brackets. Delete the sections the chosen variant marks optional when they have nothing to say.

````markdown
---
id: <RUL-NNNN or STD-NNNN>
name: <name>
description: <What the file covers, as a comma-separated list of its concerns>
kind: <rule or domain>
tags: [<tag>, <tag>]
core: <rules/<name>.md or null>
triggers: [<keyword>, "<compound keyword>"]
enforced-by: [<hooks/hook-name.py>]
version: 1.0.0
---

# <Topic Name>

<One sentence on what this standard covers.> Loaded on demand. Triggers in [`../rules/index.yml`](../rules/index.yml).

## Core Rule

<The obligations, bans and thresholds. One normative keyword per statement.>

## Why This Rule Exists

<The failure this rule prevents and its cost, stated as a current fact.>

## Scope

| Concern | Owner |
|---------|-------|
| <Concern this file owns> | This file |
| <Neighbouring concern> | [`<other-standard>.md`](<other-standard>.md) |

## <Topic Section>

<One concern per section. Tables for comparisons, lists for steps, code blocks for commands and examples.>

## Forbidden Patterns

| Pattern | Why it fails | Fix |
|---------|--------------|-----|
| <Banned pattern> | <Consequence> | <What to do instead> |

## Verification

<The command, test or check that proves compliance, and the output that counts as a pass.>

## Enforcement

Enforced by [`hooks/<hook-name>.py`](../hooks/<hook-name>.py). Bypass `<HOOK_NAME>_DISABLE=1` only for <the named false positive>.

## Related Standards

- [`<other-standard>.md`](<other-standard>.md): <what it adds to this one>
- [`rules/<rule>.md`](../rules/<rule>.md): <what it adds to this one>
````

`make index` then writes the entry into [`rules/index.yml`](../../rules/index.yml). A rule's entry appears under `always_loaded` or `lang`, and every file appears under `on_demand`. The skeleton leaves out the optional `core-description` key; a rule that needs it adds the line directly after `core`.
