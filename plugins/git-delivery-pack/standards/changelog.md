---
id: STD-0021
name: changelog
description: User-facing changelog entries, lead with actions, separate internal changes, version tagging convention, release-please as the release automation tool
kind: domain
tags: [documentation, git]
core: null
triggers: [changelog, release notes, version, "what's new", release, release-please, semantic-release, release automation, release pr, release pull request, version bump, release cadence, merge the release, initial version, prerelease]
enforced-by: [hooks/release-surface-guard.py]
version: 1.2.0
---

# Changelog

## Core Rule

Changelogs are for users, not developers. Every entry must describe what changed from the user's perspective. Implementation details belong in commit messages and PR descriptions, not in the changelog.

## Entry Format

Lead with what users can now DO. The verb comes first.

```
# Good: user-centric, action-first
- Create quotes directly from the job detail page
- Filter invoices by date range and payment status
- Export dispatch board data as CSV

# Bad: developer-centric, implementation-focused
- Added QuoteService.createFromJob() method
- Implemented date range filter component
- Refactored export module to support CSV
```

## Entry Quality Test

Each entry must pass this test: would a user who reads this line want to try the feature? If the answer is no, rewrite it or move it to the internal section.

## Sections

Separate user-facing changes from internal changes. Users scan the top section. Developers check the bottom when debugging.

```markdown
## [1.4.0] - 2026-04-04

### What's New
- Create quotes directly from the job detail page
- Filter invoices by date range and payment status

### Improvements
- Job list loads 40% faster on accounts with 10,000+ records
- Date picker respects the account's locale setting

### Fixes
- Fixed: PDF export no longer cuts off long address lines
- Fixed: dispatch board shows correct timezone for remote teams

### Internal
- Migrated quote service to hexagonal architecture
- Upgraded date-fns from 3.x to 4.x
- Added database indexes for invoice date range queries
```

## Section Definitions

| Section | Content | Audience |
|---------|---------|----------|
| What's New | New capabilities users did not have before | Users |
| Improvements | Existing features that work better now | Users |
| Fixes | Bugs that are resolved | Users |
| Breaking Changes | Changes that require user action to upgrade | Users |
| Deprecated | Features that will be removed in a future version | Users |
| Internal | Refactors, dependency upgrades, infrastructure changes | Developers |

## Version Tagging

Follow semantic versioning strictly.

| Change type | Version bump | Example |
|-------------|-------------|---------|
| Breaking API or behavior change | Major | 2.0.0 |
| New feature, backward compatible | Minor | 1.4.0 |
| Bug fix, no new features | Patch | 1.3.1 |

Tag format: `v1.4.0`. Always prefix with `v`. Always use three numbers.

## Release Automation

A repository that automates its releases uses [release-please](https://github.com/googleapis/release-please) through `googleapis/release-please-action`, pinned to a commit SHA. semantic-release, release-it and hand-rolled tag scripts are not used for a new setup.

| Concern | Setting |
|---------|---------|
| Configuration | [`release-please-config.json`](https://github.com/AndreHahm/claude-rules/blob/main/release-please-config.json) and [`.release-please-manifest.json`](https://github.com/AndreHahm/claude-rules/blob/main/.release-please-manifest.json) at the root, linked here to this repository's own as an example. The manifest holds the last released version and is the single source of truth for it. Before the first release the manifest is `{}` and `initial-version` in the config names the first version |
| Initial version | A new setup starts at `1.0.0-alpha.0` with a fresh changelog: `initial-version: "1.0.0-alpha.0"`, `versioning: "prerelease"`, `prerelease: true` and `prerelease-type: "alpha"`, with the manifest at `{}`. Every release then raises only the alpha number. Leaving alpha is the user's decision: remove the three prerelease keys and land a commit with a `Release-As: 1.0.0` footer. A project that already has releases keeps its version line |
| Release type | `simple` unless a language strategy such as `python` or `node` updates the version file the project already has |
| Tag | `include-component-in-tag: false`, so a single-package repository tags `v1.4.0` |
| Other version fields | Listed under `extra-files` with a `json`, `toml` or `yaml` type and a `jsonpath`. A script that rewrites version fields is never added |
| Token | A GitHub App token from `actions/create-github-app-token`, limited to the repository. A pull request opened with `GITHUB_TOKEN` starts no workflow, so CI would never run on the release pull request |
| Trigger | A push to the release branch and `workflow_dispatch`. The job is guarded by `github.repository`, so a fork never releases |

The flow has two steps. Every push to the release branch opens or updates one release pull request that raises the version, updates every `extra-files` entry and prepends the new section to [`CHANGELOG.md`](https://github.com/AndreHahm/claude-rules/blob/main/CHANGELOG.md). Merging that pull request tags the version and publishes the GitHub release. The release pull request must pass the same CI as any other pull request before it is merged.

A commit opens a release pull request when its type is visible in `changelog-sections`, or when it is a breaking change of a listed type. release-please skips the release pull request only when the generated notes are empty, and hidden types never reach the notes. Under the default versioning strategy a breaking change raises the major, `feat` raises the minor, and every other visible type raises the patch. A repository on the `prerelease` strategy with `prerelease: true` and a version of the form `X.0.0-alpha.N` raises only the prerelease number for every commit type, until a `Release-As` footer and a config change move it to a stable version. Making a type visible is therefore a decision that it releases, not only that it is listed.

In a repository that uses release-please, the changelog is generated, so [Maintenance](#maintenance) and the hand-written cases under [Release Notes](#release-notes) do not apply. A generated entry is the squash-merged commit subject, so the pull request title must be written as a user-facing entry per [Entry Format](#entry-format). An entry that still reads wrong is corrected in the release pull request before it is merged.

### Release Cadence

A release is its own decision, never the last step of shipping a feature. Shipping a feature ends when its pull request is merged. The release pull request stays open and collects every merge that follows, so one release summarizes a batch of changes instead of repeating one.

- The user merges the release pull request. An agent never merges it, and [`release-surface-guard.py`](../hooks/release-surface-guard.py) blocks `gh pr merge` and the merge API for any pull request whose head branch starts with `release-please--` or that carries the `autorelease: pending` label.
- The release pull request should be merged at most once a week. A fix that users need sooner may be released earlier.
- `changelog-sections` keeps only user-facing types visible: `feat`, `fix`, `perf` and `revert`, plus `docs` where the documentation is the product. `build`, `refactor`, `ci`, `test`, `style` and `chore` stay hidden, so dependency bumps and internal restructuring never grow the changelog.

A JavaScript monorepo that publishes its packages to a registry uses `@changesets/cli` per [`monorepo.md`](monorepo.md) in place of release-please.

A repository hosted outside GitHub may use semantic-release, because release-please supports GitHub only.

## Date Format

Use ISO 8601: `YYYY-MM-DD`. No other format.

## Writing Rules

- One line per entry. No multi-line descriptions in the changelog.
- Start with a present-tense verb: "Create", "Filter", "Export", not "Added ability to" or "Users can now". Fix entries take the "Fixed:" prefix below.
- No ticket IDs in the changelog. Link them in the PR description.
- No author names or attribution.
- Keep entries under 100 characters. If it needs more, the scope is too broad for one entry.
- Prefix fix entries with "Fixed:" to distinguish them visually from features.

## Maintenance

- Update the changelog in the same PR as the code change, not retroactively.
- The "Unreleased" section at the top collects changes between releases.
- When cutting a release, move entries from "Unreleased" to the new version section.

## Release Notes

The release notes for a version are that version's changelog section. `/deliver release` builds them in this order:

1. When the changelog has Unreleased entries, those entries are the notes. Move them under the new version heading, using the heading format the file already uses.
2. When the changelog is hand-written, a tool never regenerates it or rewrites its existing entries.
3. When no changelog exists or Unreleased is empty, draft from the commits since the last tag. Conventional commit types pick the version bump and locate the changes, and every entry is then written fresh for users per [Entry Format](#entry-format).

Three rules govern a draft:

- **User-facing only.** An internal refactor, a test, or a CI change goes in Internal, or nowhere when nobody outside the team would read it.
- **Related changes grouped.** Five commits that build one feature are one entry, never five.
- **Never a list of commit subjects.** A commit subject is written for maintainers and names how something was made. An entry names what a user can now do and why it changed.
