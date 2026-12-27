---
id: CHK-0016
name: checklist-licensing-audit
description: Clean room verification, licensing and SPDX compliance, compliance and audit trail
categories: [50, 58, 67]
scopes: [external-source, deps]
always-load: false
triggers: ["clean room", license, spdx, audit, third-party]
tags: [compliance]
enforced-by: []
version: 1.0.0
---

# Licensing and Audit Checklist

Covers where code comes from and the record of what it does: clean room independence, licensing and audit trails. Load it when an external source was consulted, a license is involved, or an audit record is required. The routing tables are in [`README.md`](README.md).

## How to Apply

- **Completion gates:** state whether any external source was consulted, and run category 50 when one was.
- **`/review`:** check the license headers and audit records in the diff.
- **`/assessment`:** check the licensing, provenance and audit trail of the implementation.

Category 50 is skipped, with an explicit statement, when no external source was consulted.

## Categories

### 50. Clean Room Verification

**Applies when:** any external project, codebase, article, or third-party source was consulted during planning or implementation, when the work rebuilds a vendor's API or protocol, or when it handles a ROM, BIOS, firmware, or other artifact the project does not own. If none applies, state that explicitly and skip this category.

Full process and similarity thresholds: [`standards/clean-room.md`](../standards/clean-room.md), sections Verification Checklist and Similarity Thresholds.

#### Structural independence (section A)

- [ ] File and module organization differs from the source
- [ ] Functions split and grouped differently from the source
- [ ] Class/module hierarchy independently designed
- [ ] Data flow and transformation sequence differs from the source
- [ ] Public interfaces, routes, exports, method signatures independently designed

#### Naming independence (section B)

- [ ] No variable or constant names copied from the source
- [ ] Function and method names independently chosen such as standard names like `get`, `set`, or `parse` exempt
- [ ] Type, interface, class, and enum names independently chosen
- [ ] File names independently chosen such as conventional names like `index.ts`, or `main.go` exempt
- [ ] Error messages, log messages, and user-facing text are original
- [ ] No comments copied or closely paraphrased from the source

#### Logic independence (section C)

- [ ] Algorithms expressed independently, even when the abstract algorithm is the same
- [ ] Control flow, branching, guards, loops differs from the source
- [ ] Error types, messages, and recovery strategies independently designed
- [ ] Edge cases handled based on own analysis, not copied from the source
- [ ] Validation logic derived from requirements, not copied
- [ ] State shape, transitions, and storage independently designed

#### Configuration and infrastructure independence (section D)

- [ ] Configuration files use own structure and key names
- [ ] Database schema, table names, column names, relationships independently designed
- [ ] Tests verify the same requirements but are structured independently

#### License and legal compliance (section E)

- [ ] Source license permits learning from it. No restriction on derivative works for ideas
- [ ] No copyleft contamination: if source is GPL/AGPL, implementation is structurally independent
- [ ] No patented algorithms reproduced such as check source README, LICENSE, or PATENTS files
- [ ] Source was publicly available, not accessed through NDA or restricted channel
- [ ] No function, class, or block of 4+ lines copied from the source
- [ ] A source with no licence file was used for facts only

#### Contract and observation (section H, compatibility mode)

- [ ] Every vendor account, trial, or developer edition used as a test oracle passed the contract and terms gate: restricting clauses quoted with agreement version and date, owner's risk acceptance recorded
- [ ] Observation touched only accounts the owner holds
- [ ] Observation notes hold no verbatim messages, credentials, tenant identifiers, or personal data
- [ ] Observer and implementer were separate sessions, or the policy says otherwise and no public text claims separation
- [ ] Every exact vendor message in code has a decision-log entry naming the client that compares it; text a person reads is original

#### Source records and distribution (section I)

- [ ] Every source consulted is recorded with its licence, what was taken, and how it was confirmed
- [ ] Contract operations and imported fixtures carry provenance that a test verifies
- [ ] No artifact image, partial dump, listing, or binary patch is tracked or released
- [ ] No tracked file or commit names where to obtain an artifact or a patch
- [ ] Every copied file keeps its notices and has a NOTICE entry

#### Names and public claims (section J)

- [ ] Marks appear only to describe compatibility, with the owner named and non-affiliation stated
- [ ] No vendor logo, artwork, template, or stylesheet is in the repository
- [ ] Every public statement about the process matches each covered project's policy
- [ ] No tracked file or commit message frames the work as unauthorized copying or defeating a protection

#### Remediation process (when a check fails)

A failing check does not mean delete the work. The functionality is correct; only the expression is too close to the source:

1. Identify the specific similarity: which names, structures, or patterns match
2. Redesign that specific aspect independently: different names, different decomposition, different data flow
3. Rewrite preserving the same functionality but with independent expression
4. Re-run the failing check to confirm it passes

**Reference:** [`standards/clean-room.md`](../standards/clean-room.md)

### 58. Licensing and SPDX Compliance

**Applies when:** creating or modifying source files.

#### File Headers

- [ ] Every new source file has `SPDX-FileCopyrightText` and `SPDX-License-Identifier` on the first comment lines
- [ ] Modified files that lack the header receive one in the same commit
- [ ] SPDX identifier matches the project's root LICENSE file
- [ ] `SPDX-FileCopyrightText` format used, not bare `Copyright (c)`
- [ ] C headers and assembly use `/* */` block comments, not `//`
- [ ] Shebang scripts place the SPDX header on line 2, not line 1

#### Uncommentable Files

- [ ] Binary files, images, fonts, PDFs have `.license` sidecar files
- [ ] JSON, .env, and other commentless formats covered by REUSE.toml or sidecar
- [ ] Generated files and build artifacts excluded. Covered by .gitignore

#### License Expressions

- [ ] GNU licenses use `-only` or `-or-later` suffix, never bare identifiers
- [ ] License expressions are single-line, no line breaks mid-expression
- [ ] AND/OR/WITH operators use correct case. All upper or all lower
- [ ] Parentheses used when precedence override is needed

#### Third-Party and Mixed Licensing

- [ ] Third-party vendored files preserve their original license headers
- [ ] Snippet tags via `SPDX-SnippetBegin` and `SPDX-SnippetEnd` used when a file section has a different license
- [ ] License compatibility verified when mixing permissive and copyleft code
- [ ] LICENSES/ directory contains full text for every referenced license identifier

#### Configuration and CI

- [ ] REUSE.toml used for bulk licensing, not deprecated `.reuse/dep5`
- [ ] `reuse lint` passes in CI when REUSE compliance is adopted
- [ ] CI workflow configured. GitHub Actions `fsfe/reuse-action@v6` or equivalent

**Reference:** [`standards/licensing.md`](../standards/licensing.md).

### 67. Compliance and Audit Trail

#### Audit Log

- [ ] Every sensitive action logged with actor, target, timestamp, IP, user agent
- [ ] Logs append-only and tamper-evident. Hash chain or write-once storage
- [ ] Retention period meets the regulatory requirement

#### Personal Data

- [ ] Data subject access request fulfilled within the regulatory window
- [ ] Right to erasure honored across primary, replicas, backups, analytics
- [ ] Lawful basis recorded for every data category

#### Controls

- [ ] Separation of duties: production access requires a second approver
- [ ] Production data access logged and reviewed
- [ ] Access reviews run quarterly

## Neighbours

| Concern | Owner |
|---------|-------|
| Supply chain security | [`checklist-security.md`](checklist-security.md) |
| Personal data in audit logs | [`checklist-privacy.md`](checklist-privacy.md) |

## Related Standards

- [`standards/clean-room.md`](../standards/clean-room.md): the clean room process and similarity thresholds
- [`standards/licensing.md`](../standards/licensing.md): SPDX headers and license expressions
- [`rules/clean-room.md`](../rules/clean-room.md): the always-loaded clean room core
