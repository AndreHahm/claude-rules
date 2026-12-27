# Checklist Template

**TL;DR:** Copy the skeleton at the end of this page to `checklists/checklist-<domain>.md`, fill every placeholder, including the frontmatter, and run `make index`. A document holds at most five numbered categories. The routing tables in [`checklists/README.md`](../../checklists/README.md) are generated from the frontmatter and are never edited by hand.

## Frontmatter

Every checklist document starts with a YAML frontmatter block holding these 10 keys in this order. [`generate-checklist-index.py`](../../.github/scripts/generate-checklist-index.py) and [`validate-checklist-counts.py`](../../.github/scripts/validate-checklist-counts.py) read it with the same strict subset of YAML as the standards: one `key: value` per line, and lists in flow style on a single line.

| Key | Value |
|:----|:------|
| `id` | `CHK-NNNN`. Unique, assigned once, never reused |
| `name` | The file name without `.md`, starting with `checklist-` |
| `description` | One line on what the document covers, as a comma-separated list of its concerns. Written into the index |
| `categories` | The numbers of the `### N.` headings in the file, ascending, at most five |
| `scopes` | Keys from [`checklists/scopes.yml`](../../checklists/scopes.yml). `[]` is allowed only when `always-load` is `true` |
| `always-load` | `true` or `false`. A `true` document is checked on every change, whatever the scope |
| `triggers` | The keywords that route a change to the document, at least one |
| `tags` | At least one tag from [`rules/tags.yml`](../../rules/tags.yml) |
| `enforced-by` | The hooks or validators that check items automatically, or `[]` |
| `version` | Semver, starting at `1.0.0`. Any change raises the minor version, a deliberate rewrite the major version |

No key holds a date or an item count, per [`rules/rule-provenance.md`](../../rules/rule-provenance.md).

## Sections

Sections appear in the order below. A section marked optional is deleted when it has nothing to say, never left empty.

| Section | Required | What it holds |
|:--------|:---------|:--------------|
| Top-level heading | Yes | The document title. Every word of `name` after `checklist-` appears in it |
| Purpose line | Yes | One sentence on what the document covers, and one on when to load it |
| `## How to Apply` | Yes | What review, assessment and the completion gates each check against, and what to skip |
| `## Categories` | Yes | One `### N. Title` per category, in ascending number |
| `## Neighbours` | Yes | Which checklist document owns each adjacent concern |
| `## Verification` | Optional | Commands or tools that check items mechanically |
| `## Related Standards` | Yes | Links to the standards and rules behind the items, with one line on each |

Inside each category, in this order:

1. An optional `**Applies when:**` line stating the condition under which the category is checked.
2. Optional context prose.
3. The `- [ ]` items, at least one, with optional `####` subsections to group them.
4. A closing `**Reference:**` line naming the standard or rule behind the category, when it has one.

## Numbering

Category numbers are global across all documents and stable. A number is assigned once and never reused. A category that is merged into another retires its number: [`checklists/retired.yml`](../../checklists/retired.yml) maps it to the category that absorbed it, and the index lists it as retired. A new category takes the next free number.

## Checks the File Must Pass

- The frontmatter is mandatory, complete and in key order, and `categories` matches the `### N.` headings. [`validate-checklist-counts.py`](../../.github/scripts/validate-checklist-counts.py) fails in CI otherwise.
- No category number and no `id` appears in two documents, and every number from 1 to the highest is either used or retired.
- The sections appear in the order above, and an optional section is never empty.
- [`checklists/README.md`](../../checklists/README.md) holds no `### N.` heading and no `- [ ]` item, since those would be counted twice.
- The routing tables are current. [`generate-checklist-index.py`](../../.github/scripts/generate-checklist-index.py) `--check` fails in CI on a stale index, and `make index` rewrites it.
- A changed document raises its `version`. [`validate-standard-versions.py`](../../.github/scripts/validate-standard-versions.py) fails it in CI otherwise.
- Every count of categories or items in the documentation matches the documents, per [`validate-counts.py`](../../.github/scripts/validate-counts.py).
- Prose follows [`rules/writing-precision.md`](../../rules/writing-precision.md) and [`standards/tone-and-writing.md`](../../standards/tone-and-writing.md): no em dash, no emoji, no parentheses outside the carve-outs.

## Skeleton

Copy everything inside the fence. Placeholders are in angle brackets. Delete the optional parts when they have nothing to say.

````markdown
---
id: CHK-<NNNN>
name: checklist-<domain>
description: <What the document covers, as a comma-separated list of its concerns>
categories: [<N>, <N>]
scopes: [<scope>, <scope>]
always-load: false
triggers: [<keyword>, "<compound keyword>"]
tags: [<tag>]
enforced-by: []
version: 1.0.0
---

# <Domain> Checklist

<One sentence on what this document covers.> <One sentence on when to load it.>

## How to Apply

- **Completion gates:** <what self-review checks against the diff>
- **`/review`:** <what review checks against the diff>
- **`/assessment`:** <what assessment checks against the full implementation>

<What to skip, and when.>

## Categories

### <N>. <Category Title>

**Applies when:** <the condition under which the category is checked>

- [ ] <Item>

#### <Subsection>

- [ ] <Item>

**Reference:** [`standards/<name>.md`](../standards/<name>.md)

## Neighbours

| Concern | Owner |
|---------|-------|
| <Adjacent concern> | [`checklist-<domain>.md`](checklist-<domain>.md) |

## Verification

<The command, test or tool that checks items mechanically.>

## Related Standards

- [`standards/<name>.md`](../standards/<name>.md): <what it adds to this checklist>
````

`make index` then writes the document into the routing tables of [`checklists/README.md`](../../checklists/README.md).
