# Skills

**TL;DR:** 43 slash-command skills in [`skills/`](../skills/). The first table says what each skill does. The Workflow Decision Guide below it picks the skill for a task, and its last table settles the cases where two skills could apply.

43 skills in [`skills/`](../skills/). Each is a folder with a `SKILL.md` that documents steps, output format, and rules, in the six-section template that [`tools/lint-skills.py`](../tools/lint-skills.py) enforces with `--strict` in CI: Overview, When to Use, Process, Common Rationalizations, Red Flags, Verification. The linter also parses frontmatter as strict YAML and rejects a description that a ` #` would silently truncate.

**Two kinds of skill.** A model-invoked skill keeps its description, with trigger phrases, in every session's context, so Claude can reach it on its own. A user-invoked skill sets `disable-model-invocation: true`: its description leaves the context, it costs nothing until typed, and only the user can start it. The hand-fired ones are user-invoked: `/deploy`, `/cleanup`, `/hotfix`, `/guard`, `/setup`, `/skill-new`, `/incident`, `/readme`, `/gan`, `/migrate`, `/assessment`, `/module-audit`, `/benchmark`, `/bench`, and `/session-log`. A skill that another skill must call stays model-invoked, which is why `/pr-summary` and `/fix-issue` do: `/morning` hands work to them.

| Skill | What it does |
|:------|:-------------|
| [`/deliver`](../skills/deliver/SKILL.md) | Delivery pipeline: commit, PR, release, CI checks, worktrees |
| [`/review`](../skills/review/SKILL.md) | Three-pass code review, QA analysis, visual audit |
| [`/respond`](../skills/respond/SKILL.md) | Handle incoming review comments: classify, verify, draft replies, validate locally, post, resolve, monitor CI. Read-only on a repository the account cannot push to |
| [`/assessment`](../skills/assessment/SKILL.md) | Architecture completeness audit. Finds missing patterns, planted defects, and standout opportunities. Grades AI slop with [`tools/slop-scan.py`](../tools/slop-scan.py), which runs the `ai-slop-blocker` detectors over every Markdown file and a commit range, and removes it by deletion. Outputs a machine-readable findings table that `/respond` can consume. Flags README badges that differ from the standard block |
| [`/plan`](../skills/plan/SKILL.md) | Spec folders with discovery, scope review, ADRs, scaffolding |
| [`/audit`](../skills/audit/SKILL.md) | Security audit, threat modeling, supply chain checks. `/audit trust` adds untrusted-project safety scanning with IOC catalog at [`trust-patterns.md`](../skills/audit/trust-patterns.md) |
| [`/test`](../skills/test/SKILL.md) | Test execution, perf, lint, CI smoke, stub generation, test isolation proof |
| [`/deploy`](../skills/deploy/SKILL.md) | Post-merge landing and canary monitoring |
| [`/investigate`](../skills/investigate/SKILL.md) | Systematic debugging with hypothesis testing, 3-strike limit |
| [`/research`](../skills/research/SKILL.md) | Multi-source research with entity resolution and citation discipline |
| [`/design`](../skills/design/SKILL.md) | Design consultation, variants, design-system work |
| [`/refactor`](../skills/refactor/SKILL.md) | Guided refactoring with behavior preservation |
| [`/migrate`](../skills/migrate/SKILL.md) | Framework or library migration with incremental testing |
| [`/infra`](../skills/infra/SKILL.md) | Container orchestration, IaC, database migrations |
| [`/hotfix`](../skills/hotfix/SKILL.md) | Emergency production fix with expedited workflow |
| [`/incident`](../skills/incident/SKILL.md) | Incident context gathering, blameless postmortem |
| [`/resolve`](../skills/resolve/SKILL.md) | Merge conflict resolution with verification |
| [`/cleanup`](../skills/cleanup/SKILL.md) | Stale branch, PR, and worktree cleanup |
| [`/checkpoint`](../skills/checkpoint/SKILL.md) | Save and resume state across sessions. Inside a repository it writes the workspace `PROMPT.md` |
| [`/explain`](../skills/explain/SKILL.md) | Code explanation with Mermaid diagrams |
| [`/fix-issue`](../skills/fix-issue/SKILL.md) | Fix a GitHub issue by number with tests |
| [`/guard`](../skills/guard/SKILL.md) | Directory freeze and scope enforcement |
| [`/bench`](../skills/bench/SKILL.md) | One hardware action on a board: preflight, operator acknowledgement, action, lab record |
| [`/benchmark`](../skills/benchmark/SKILL.md) | Performance regression detection with baselines |
| [`/profile`](../skills/profile/SKILL.md) | N+1 queries, missing indexes, complexity hot spots |
| [`/onboard`](../skills/onboard/SKILL.md) | Codebase onboarding: architecture map, "Start Here". Phase 0 prompts before running the trust scan. Flags `--trust` and `--verify` pre-decide non-interactively |
| [`/gan`](../skills/gan/SKILL.md) | Generator-Evaluator iteration loop for building features against a scored rubric. Iterates planner, generator, and evaluator subagents until the threshold is met |
| [`/pr-summary`](../skills/pr-summary/SKILL.md) | PR summary with reviewer suggestions |
| [`/readme`](../skills/readme/SKILL.md) | README generation from codebase analysis. Every claim comes from the code, the README is written in English and must pass [`tools/slop-scan.py`](../tools/slop-scan.py). The header badges come from [`tools/readme-badges.py`](../tools/readme-badges.py): CI, release, coverage, OpenSSF Scorecard and license, in that order, flat-square |
| [`/retro`](../skills/retro/SKILL.md) | Session retrospective with pattern extraction |
| [`/morning`](../skills/morning/SKILL.md) | Cross-account work triage. Sweeps every authenticated git identity and its organizations, ranks by who is blocked, reports, then works the queue with per-item consent. Merging is blocked mechanically for the run |
| [`/session-log`](../skills/session-log/SKILL.md) | Session activity logger for handoff |
| [`/setup`](../skills/setup/SKILL.md) | Interactive project environment setup |
| [`/tdd`](../skills/tdd/SKILL.md) | Test-driven development loop. Vertical slices, no horizontal write-tests-then-all-impl |
| [`/zoom-out`](../skills/zoom-out/SKILL.md) | Step back from tactical work to strategic view |
| [`/spike`](../skills/spike/SKILL.md) | Throwaway artifact that answers one design question, two routes (state-branch terminal program, view-branch side-by-side variations) |
| [`/module-audit`](../skills/module-audit/SKILL.md) | Codebase audit for shallow modules with before-and-after Mermaid recommendations and deletion-test classification |
| [`/concise-mode`](../skills/concise-mode/SKILL.md) | Opt-in terse-reply mode. Drops filler and pleasantries while preserving code blocks, error strings, and destructive-action confirmations |
| [`/cross-model`](../skills/cross-model/SKILL.md) | Consult a different model for orthogonal reasoning on a consequential decision, especially when confident. Discovers whichever model CLI is installed rather than assuming a vendor, and treats the answer as a relay to re-verify |
| [`/brain`](../skills/brain/SKILL.md) | Read from and write to the second-brain vault. Capture, ingest, ask, link, health, refresh, falsify, wrong, compile, eval. `falsify` hunts facts that are wrong rather than merely old; `wrong` logs a miss with its cause so the dominant failure mode becomes visible. `ingest` converts documents with markitdown and recordings with whisper-cli; `ask` checks rejected decisions before recommending a tool |
| [`/interview-me`](../skills/interview-me/SKILL.md) | One-question-at-a-time intent clarification for an underspecified ask, driven to high confidence before any implementation |
| [`/aside`](../skills/aside/SKILL.md) | Freeze the active task, answer a side question with no state mutation, then resume exactly where it stopped |
| [`/skill-new`](../skills/skill-new/SKILL.md) | Scaffold a new skill with the enforced frontmatter and section template, then validate with the skill linter |

## Workflow Decision Guide

Pick the skill by what you are trying to do, not by what the skill is called. Scenarios are grouped by intent. When two skills could apply, the final subsection shows how to pick.

### Building, planning, and prototyping

| Scenario | Start with |
|:---------|:-----------|
| "I need to build X" | `/plan --discover` then implement |
| "Think through this before coding" | `/plan` |
| "Record an architecture decision" | `/plan adr new <title>` |
| "Generate boilerplate matching project patterns" | `/plan scaffold <type> <name>` |
| "Set up this project for the first time" | `/setup` |
| "Spin up Docker or database for local dev" | `/infra docker` or `/infra db` |
| "First-time codebase walkthrough" | `/onboard` |
| "Write the test first, then code" | `/tdd` |
| "Explain how this code works" | `/explain` |
| "I am lost in unfamiliar code" | `/zoom-out` |

### Reviewing, validating, and responding

| Scenario | Start with |
|:---------|:-----------|
| "Review this PR" | `/review <PR>` |
| "Review my local branch before pushing" | `/review --local` |
| "Test coverage gaps and QA scenarios" | `/review qa` |
| "Accessibility, performance, SEO audit on the UI" | `/review design` |
| "Run tests, coverage, lint, build" | `/test` |
| "Load test or HTTP perf benchmark" | `/test perf` |
| "Design consultation before implementing UI" | `/design` |
| "Generate UI design variants for comparison" | `/design variants` |
| "Reviewer left comments on my PR" | `/respond` |
| "Pre-submission audit or take-home check" | `/assessment` |
| "Find what is missing the way an interviewer would" | `/assessment --focus <area>` |
| "Remove AI slop from a project" | `/assessment --focus slop` |
| "Summarize this PR for reviewers" | `/pr-summary` |
| "Are we secure" | `/audit` |
| "Threat model or STRIDE analysis" | `/audit threat` |
| "Dependency vulnerability scan" | `/audit deps` |

### Shipping and delivery

| Scenario | Start with |
|:---------|:-----------|
| "Commit and push" | `/deliver commit --push` |
| "Open a PR" | `/deliver pr` |
| "Create a tagged release" | `/deliver release` |
| "Is my code ready to ship" | `/review --local` then `/deliver` |
| "CI is failing" | `/deliver checks` |
| "Watch CI to green and address AI bot threads" | `/deliver commit --pipeline` |
| "Land the PR after approval" | `/deploy land` |
| "Canary deploy and monitor" | `/deploy canary` |
| "Parallel work across branches" | `/deliver worktree init` |

### Debugging and incident response

| Scenario | Start with |
|:---------|:-----------|
| "Something is broken" | `/investigate` |
| "Why is this slow" | `/profile` |
| "Performance regression vs baseline" | `/benchmark` |
| "Flash or program a board and record it" | `/bench` |
| "Prod is broken, fix NOW" | `/hotfix` |
| "Write a postmortem" | `/incident` |
| "Fix a GitHub issue by number" | `/fix-issue <number>` |

### Refactoring and migration

| Scenario | Start with |
|:---------|:-----------|
| "This code needs restructuring" | `/refactor` |
| "Upgrade framework or library version" | `/migrate` |
| "Replace library A with library B" | `/migrate` |
| "Resolve merge conflicts" | `/resolve` |

### Documentation and discovery

| Scenario | Start with |
|:---------|:-----------|
| "Write or update a README" | `/readme` |
| "Generate an assessment-style README" | `/readme --variant assessment` |
| "What does the community say about X" | `/research X` |
| "X vs Y, which is better" | `/research X vs Y` |
| "Find prior art for an idea" | `/research <topic>` |

### Operations and housekeeping

| Scenario | Start with |
|:---------|:-----------|
| "Clean up stale branches, PRs, and worktrees" | `/cleanup` |
| "Save session state to resume later" | `/checkpoint save` |
| "Resume where I left off" | `/checkpoint resume` |
| "Lock down before a risky operation" | `/guard` |
| "Standup or handoff notes" | `/session-log` |
| "Session retrospective" | `/retro` |
| "Discover codebase patterns and extract rules" | `/retro discover` |

### Recurring and scheduled work

| Scenario | Start with |
|:---------|:-----------|
| "Poll something every N minutes" | `/loop <interval> /<command>` |
| "Self-paced repeat of a task" | `/loop /<command>` |
| "Cron-style scheduled remote agent" | `/schedule` |

### When two skills could apply

| Ambiguity | Choose | Because |
|:----------|:-------|:--------|
| `/review` vs `/assessment` | `/review` for diff-level findings; `/assessment` for whole-system audit | `/review` catches bugs in what was written; `/assessment` finds patterns that should be present but are not |
| `/review` vs `/audit` | `/audit` for security focus; `/review` for general quality | `/audit` runs STRIDE, dependency scans, and secret detection; `/review` runs the 76-category checklist |
| `/respond` vs `/deliver --pipeline` | `/respond` for an attended pass over human and AI-bot threads, bots included by default, `--humans-only` to skip them; `/deliver --pipeline` for unattended AI-bot threads | Set `RESPOND_DRIVES_PIPELINE=1` to delegate the bot loop to `/respond` and unify the vocabulary across both flows |
| `/investigate` vs `/profile` | `/investigate` for correctness; `/profile` for performance | `/investigate` debugs why something fails; `/profile` finds bottlenecks in working code |
| `/refactor` vs `/migrate` | `/refactor` for internal restructure; `/migrate` for framework or version change | `/refactor` preserves behavior in your own code; `/migrate` follows the upstream's official upgrade docs |
| `/explain` vs `/onboard` | `/explain` for a single file or function; `/onboard` for a whole project | `/explain` traces data flow with Mermaid; `/onboard` produces a "start here" guide with architecture map |
| `/explain` vs `/zoom-out` | `/explain` for "what does this do"; `/zoom-out` for "where does this fit" | `/explain` goes deep into one piece; `/zoom-out` traces callers and surfaces the architectural role |
| `/loop` vs `/schedule` | `/loop` for one terminal session; `/schedule` for a remote cron-style agent | `/loop` self-paces or polls inside the current session; `/schedule` runs an agent on a server on a recurring schedule |
| `/cleanup` vs `/refactor` | `/cleanup` for git artifacts; `/refactor` for code quality | `/cleanup` deletes stale branches, PRs, worktrees; `/refactor` improves code structure without changing behavior |
| `/test` vs `/review qa` | `/test` to execute; `/review qa` to analyze | `/test` runs the test suite, coverage, lint, perf; `/review qa` finds coverage gaps and writes scenarios |
