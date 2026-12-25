# Tools

**TL;DR:** Command-line checkers that skills, standards and CI call. Each tool has its own test folder under [`tests/`](../tests/) with the same name. Every tool except `score-hardware-agents.py` prints its flags with `--help`; that one prints its usage line when called without arguments.

| Tool | What it does | Used by |
|:-----|:-------------|:--------|
| [`figure-check.py`](figure-check.py) | Fails a figure PDF that holds a raster plot, a bad font, small text or loose margins | [`standards/figures.md`](../standards/figures.md) |
| [`lint-skills.py`](lint-skills.py) | Lints every `SKILL.md` against the six-section template and parses its frontmatter as strict YAML | `make lint-skills`, CI, `/skill-new` |
| [`machine-leak-scan.py`](machine-leak-scan.py) | Reports machine identifiers in tracked files | [`standards/machine-agnostic.md`](../standards/machine-agnostic.md) |
| [`protocol-parity.py`](protocol-parity.py) | Fails when an opcode is missing from any source of a protocol | [`standards/hw-sw-protocol.md`](../standards/hw-sw-protocol.md) |
| [`readme-badges.py`](readme-badges.py) | Computes and applies the standard README badge block | [`/readme`](../skills/readme/SKILL.md) |
| [`score-hardware-agents.py`](score-hardware-agents.py) | Stages a corpus of seeded defects for a hardware agent, then scores the agent's report against it | [`docs/agents.md`](../docs/agents.md) |
| [`slop-scan.py`](slop-scan.py) | Scans Markdown files and commit messages for AI slop tells | [`/assessment`](../skills/assessment/SKILL.md), [`/readme`](../skills/readme/SKILL.md) |
| [`test-isolation-proof.py`](test-isolation-proof.py) | Proves that test files pass alone, shuffled, repeated, beside their neighbours, in parallel and under load | [`/test`](../skills/test/SKILL.md), [`rules/testing.md`](../rules/testing.md) |

The validation scripts that CI runs on every pull request live in [`.github/scripts/`](../.github/scripts/), not here. Release and session helpers live in [`scripts/`](../scripts/).
