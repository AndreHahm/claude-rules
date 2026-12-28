# knowledge-vault-pack

A second-brain vault as the source of truth for agent memory: knowledge notes, superseding stale memories, project glossaries, and the capture queue, compile, recall, and session capture hooks.

<!-- BEGIN GENERATED: install -->
## Install

```text
/plugin marketplace add AndreHahm/claude-rules
/plugin install knowledge-vault-pack@andres-claude-rules
```

These hooks need the full setup and stay inactive in this pack:

- [`hooks/vault-session-capture.py`](hooks/vault-session-capture.py) reads `VAULT_AUTO_CAPTURE`, which only the setup's [`settings.json`](../../settings.json) sets.
<!-- END GENERATED: install -->

## How it runs

Installing this pack adds its rules to the session context at start, runs its hooks through the pack launcher, offers its skills, and ships the standards and other files those cite.

The symlink setup from [`SETUP.md`](../../SETUP.md) covers everything this pack does. When both are active, the setup wins: a hook script or rule file that the setup runs or holds byte for byte loads only from the setup. [`plugins/README.md`](../README.md) explains how packs load and lists their limits.

## What is included

| Kind | Files |
|:-----|:------|
| Rules | [`knowledge-notes.md`](../../rules/knowledge-notes.md), [`memory-supersede.md`](../../rules/memory-supersede.md), [`project-glossary.md`](../../rules/project-glossary.md) |
| Standards | [`knowledge-notes.md`](../../standards/knowledge-notes.md), [`knowledge-single-source.md`](../../standards/knowledge-single-source.md), [`memory-supersede.md`](../../standards/memory-supersede.md), [`project-glossary.md`](../../standards/project-glossary.md) |
| Hooks | [`vault-capture-queue.py`](../../hooks/vault-capture-queue.py), [`vault-compile.py`](../../hooks/vault-compile.py), [`vault-context-loader.py`](../../hooks/vault-context-loader.py), [`vault-recall.py`](../../hooks/vault-recall.py), [`vault-session-capture.py`](../../hooks/vault-session-capture.py), [`memory-write-guard.py`](../../hooks/memory-write-guard.py), [`knowledge-note-guard.py`](../../hooks/knowledge-note-guard.py) |
| Skills | [`brain`](../../skills/brain/SKILL.md) |

The vault behavior applies only when `SECOND_BRAIN_VAULT` resolves to a directory.
