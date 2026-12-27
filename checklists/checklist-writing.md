---
id: CHK-0004
name: checklist-writing
description: Documentation, question and communication quality
categories: [14, 70]
scopes: [docs]
always-load: false
triggers: [documentation, readme, changelog, question, report, "pull request comment", brief]
tags: [documentation, writing]
enforced-by: [hooks/pr-comment-discipline.py, hooks/subagent-brief-quality.py, hooks/banned-phrases-blocker.py]
version: 1.0.0
---

# Writing Checklist

Covers documentation and the messages written while working: questions, reports, briefs and pull request comments. Load it when a change touches docs or when a message is about to be sent. The routing tables are in [`README.md`](README.md).

## How to Apply

- **Completion gates:** check every doc the change affects, and every question or report before it is sent.
- **`/review`:** check the documentation in the diff and every comment published on the pull request.
- **`/assessment`:** check whether the documentation matches the implementation.

Category 70 is skipped for a change that sends no message.

## Categories

### 14. Documentation

- [ ] README updated if setup, env vars, API, or architecture changed
- [ ] New env vars documented in `.env.example`
- [ ] Breaking changes documented with migration steps
- [ ] API documentation updated for new or changed endpoints, generated from decorators, types, or schemas rather than from doc comments
- [ ] Changelog entry added for user-facing changes
- [ ] Migration guide provided when upgrading dependencies with breaking changes
- [ ] Non-obvious decisions are recorded outside the code: an ADR, the PR description, or the commit body. Never an inline comment
- [ ] PR description explains what changed and why. Review mode only
- [ ] PR scope focused: one logical change, not a grab-bag of unrelated fixes. Review mode only
- [ ] Public API purpose and constraints are expressed in the types, not in JSDoc or doc comments
- [ ] No inline comments. Rationale for a non-obvious decision goes in the ADR, the PR description, or the commit body

### 70. Question and Communication Quality

**Applies when:** a message asks a clarifying question, briefs a subagent, reports status or an error, or closes a loop.

- [ ] Pre-flight investigation was exhausted before asking; the message states what was read, grepped, or checked, with file paths and line numbers when relevant
- [ ] Clarifying questions to the user are single, one blocking question per turn, specific, and present the viable options with one decisive trade-off each
- [ ] The first line of the message contains the actual question or report, not a meta-question, "Can I ask you something?", "Quick question" or hello-only opener
- [ ] If the user request was narrow, the underlying goal was verified before execution, XY check; the broader goal is named in the response when it differs from the literal request
- [ ] Status and error reports lead with the symptom, what happened, then chronology, what was attempted, then hypothesis, what I think; short updates use Object-Deviation form. `<object> - <deviation>`
- [ ] Bug reports include exact error text verbatim, with codes, paths, and hashes, plus environment and reproduction steps; patching is deferred until the report is captured. Antelope rule
- [ ] Subagent prompts include scope, file:line references from prior investigation, prior attempts with errors, expected output shape, and a response-length cap
- [ ] Loop closure: every completed task ends with a one-line resolution tagged `FIXED:`, `RESOLVED:`, or `DONE:` that names what changed, where, file:line, and the verification evidence command
- [ ] Every comment published on a pull request is a reply inside a thread a person opened. No review summary body, no conversation comment, no commit-comment reply, no reply of any length to a bot
- [ ] Every reply is four sentences or fewer, leads with what changed or with the answer, restates nothing, and ends without an offer of further help
- [ ] No finding was answered with a tracker item, a follow-up change, or a code marker. Anything fixable in the open change was fixed there, and anything blocked outside it names the blocker in one sentence
- [ ] One task has one pull request per repository. A follow-up from the same delivery sits on the open pull request's branch, whose title and body name every tracker key it carries
- [ ] A pull request reported done has a counted zero: no unresolved review thread and no unminimized bot review body. Bot status comments such as previews, coverage reports, approval markers and tracker links stay visible

**Reference:** rule [`rules/smart-questions.md`](../rules/smart-questions.md).

## Neighbours

| Concern | Owner |
|---------|-------|
| Visual evidence in published text | [`checklist-frontend.md`](checklist-frontend.md) |
| Stale references across files | [`checklist-change-impact.md`](checklist-change-impact.md) |

## Related Standards

- [`standards/documentation.md`](../standards/documentation.md): documentation rules behind category 14
- [`rules/smart-questions.md`](../rules/smart-questions.md): the question and report rules behind category 70
- [`standards/pr-comment-discipline.md`](../standards/pr-comment-discipline.md): where pull request comments may go
- [`standards/tone-and-writing.md`](../standards/tone-and-writing.md): tone and banned phrases
