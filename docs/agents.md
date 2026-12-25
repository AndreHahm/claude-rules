# Custom Agents

**TL;DR:** 23 subagents in [`agents/`](../agents/) take focused review tasks off the main session. Each agent file picks its own model tier, and every subagent without one runs on sonnet. The table below names each agent and its purpose.

23 specialized subagents in [`agents/`](../agents/). Each follows the agent template at [`TEMPLATE.md`](../agents/TEMPLATE.md) and inherits shared discipline from [`_shared-principles.md`](../agents/_shared-principles.md).

Subagents are on, and priced down. Each agent's `model` field picks its tier, and `CLAUDE_CODE_SUBAGENT_MODEL=sonnet` in [`settings.json`](../settings.json) covers every subagent that names no model, such as the built-in `general-purpose` and `Plan`, which would otherwise inherit the session model. A model named on the call or in an agent file wins over that variable. The four hardware agents run on opus, and [`tools/score-hardware-agents.py`](../tools/score-hardware-agents.py) stages a corpus of seeded defects for each and scores its report. To push every subagent onto one model, also set `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1`. The multi-agent features stay off to cut token use: the same file denies `Workflow`, `CronCreate`, `RemoteTrigger`, and `SendMessage`, and sets `disableWorkflows`, `enableWorkflows: false`, `workflowKeywordTriggerEnabled: false`, and `disableAgentView`. To turn subagents off again, add `Agent` to `permissions.deny`.

| Agent | Purpose |
|:------|:--------|
| [`accessibility-auditor`](../agents/accessibility-auditor.md) | WCAG 2.1 AA accessibility review |
| [`bench-evidence-checker`](../agents/bench-evidence-checker.md) | Hardware claims against their records: kind of claim, missing fields, digests recomputed, causes without a check |
| [`concurrency-auditor`](../agents/concurrency-auditor.md) | Actor timelines per write path, race conditions, idempotency and dedup durability |
| [`api-reviewer`](../agents/api-reviewer.md) | API backward compatibility and design review |
| [`blast-radius`](../agents/blast-radius.md) | Trace all consumers of changed interfaces |
| [`locator`](../agents/locator.md) | Returns `file:line` coordinates for a symbol, route, env var or pattern, never a verdict, so the main session reads only the lines it names |
| [`conversation-analyzer`](../agents/conversation-analyzer.md) | Read a session transcript and surface patterns worth capturing as instincts, hooks, or rule revisions |
| [`documentation-checker`](../agents/documentation-checker.md) | Documentation accuracy vs codebase |
| [`gan-planner`](../agents/gan-planner.md) | First step of the `/gan` loop. Expands a brief into acceptance criteria, a file list, and a five-row scoring rubric |
| [`gan-generator`](../agents/gan-generator.md) | Second step of the `/gan` loop. Implements the plan against the named files. Returns proposed diffs, never writes |
| [`gan-evaluator`](../agents/gan-evaluator.md) | Third step of the `/gan` loop. Scores the implementation against the planner's rubric. Returns per-row scores and concrete feedback |
| [`firmware-reviewer`](../agents/firmware-reviewer.md) | C for microcontrollers, ESP-IDF, boot and update flows: bricking paths, races, lifetimes, wrong success reports |
| [`i18n-validator`](../agents/i18n-validator.md) | Translation file validation |
| [`migration-planner`](../agents/migration-planner.md) | Database migration safety and ordering |
| [`opensource-sanitizer`](../agents/opensource-sanitizer.md) | Pre-public-push safety net. Scans diffs for leaked secrets, PII, internal references, and other artifacts that should not appear in a public repository |
| [`protocol-parity-checker`](../agents/protocol-parity-checker.md) | One wire protocol compared across firmware, RTL, host tools and its document |
| [`red-team`](../agents/red-team.md) | Adversarial analysis: attack happy paths |
| [`critic`](../agents/critic.md) | Final hostile pass on a near-complete change, focused on what is missing rather than what is wrong |
| [`privacy-auditor`](../agents/privacy-auditor.md) | Personal data flows, missing consent gates, retention violations, automated-decision transparency |
| [`rtl-reviewer`](../agents/rtl-reviewer.md) | Clocks, resets, crossings, handshakes, constraints and benches in Verilog, SystemVerilog and VHDL |
| [`scope-drift-detector`](../agents/scope-drift-detector.md) | Compare diff against plan for scope drift |
| [`test-scenario-generator`](../agents/test-scenario-generator.md) | Test scenarios with priority and traceability |
| [`type-design-analyzer`](../agents/type-design-analyzer.md) | Review TypeScript type design for encapsulation, invariant expression, and runtime safety |
