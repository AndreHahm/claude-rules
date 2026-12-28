# writing-pack

Prose discipline for docs, commits, and pull requests: structural anti-slop bans, writing precision, normative keywords, tone, banned phrases and characters, and no AI attribution or process language.

<!-- BEGIN GENERATED: install -->
## Install

```text
/plugin marketplace add AndreHahm/claude-rules
/plugin install writing-pack@andres-claude-rules
```
<!-- END GENERATED: install -->

## How it runs

Installing this pack adds its rules to the session context at start, runs its hooks through the pack launcher, and ships the standards and other files those cite.

The symlink setup from [`SETUP.md`](../../SETUP.md) covers everything this pack does. When both are active, the setup wins: a hook script or rule file that the setup runs or holds byte for byte loads only from the setup. [`plugins/README.md`](../README.md) explains how packs load and lists their limits.

## What is included

| Kind | Files |
|:-----|:------|
| Rules | [`anti-slop.md`](../../rules/anti-slop.md), [`writing-precision.md`](../../rules/writing-precision.md), [`normative-keywords.md`](../../rules/normative-keywords.md), [`no-ai-process-leak.md`](../../rules/no-ai-process-leak.md), [`language.md`](../../rules/language.md) |
| Standards | [`tone-and-writing.md`](../../standards/tone-and-writing.md), [`anti-slop.md`](../../standards/anti-slop.md), [`ai-vocabulary.md`](../../standards/ai-vocabulary.md), [`writing-precision.md`](../../standards/writing-precision.md), [`normative-keywords.md`](../../standards/normative-keywords.md), [`no-ai-process-leak.md`](../../standards/no-ai-process-leak.md), [`language.md`](../../standards/language.md) |
| Hooks | [`ai-slop-blocker.py`](../../hooks/ai-slop-blocker.py), [`banned-phrases-blocker.py`](../../hooks/banned-phrases-blocker.py), [`banned-prose-chars.py`](../../hooks/banned-prose-chars.py), [`ai-attribution-blocker.py`](../../hooks/ai-attribution-blocker.py), [`ai-process-leak-blocker.py`](../../hooks/ai-process-leak-blocker.py), [`normative-keyword-discipline.py`](../../hooks/normative-keyword-discipline.py), [`english-only-reminder.py`](../../hooks/english-only-reminder.py) |
