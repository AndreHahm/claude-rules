# Docs

Reference pages for the config. The root [`README.md`](../README.md) links here for the detail it leaves out.

| File | What it covers |
|:-----|:---------------|
| [`rules.md`](rules.md) | Every always-loaded rule in [`rules/`](../rules/) and what it covers |
| [`skills.md`](skills.md) | Every slash-command skill in [`skills/`](../skills/), and the Workflow Decision Guide that picks one for a task |
| [`hooks.md`](hooks.md) | Every runtime hook in [`hooks/`](../hooks/), its trigger and what it does, plus the bypass channels, the block-message schema and the steps for adding a hook |
| [`agents.md`](agents.md) | Every subagent in [`agents/`](../agents/), its purpose, and how its model is chosen |
| [`maintenance.md`](maintenance.md) | The quarterly maintenance checklist |
| [`templates/CHECKLIST.md`](templates/CHECKLIST.md) | The template for a new document in [`checklists/`](../checklists/): its frontmatter, required sections, numbering, the checks it must pass, and a skeleton to copy |
| [`templates/STANDARDS.md`](templates/STANDARDS.md) | The template for a new file in [`standards/`](../standards/): its two variants, required sections, the checks it must pass, and a skeleton to copy |

`validate-registry-drift.py` in [`.github/scripts/`](../.github/scripts/) reads the tables in [`skills.md`](skills.md) and [`agents.md`](agents.md). A skill or agent on disk without a row there fails the build, and so does a row without a file.
