# python-pack

Python defaults: the Python language rule and standard, and the mutation guard for Python sources.

<!-- BEGIN GENERATED: install -->
## Install

```text
/plugin marketplace add AndreHahm/claude-rules
/plugin install python-pack@andres-claude-rules
```
<!-- END GENERATED: install -->

## How it runs

Installing this pack adds its rules to the session context at start, runs its hooks through the pack launcher, and ships the standards and other files those cite.

The symlink setup from [`SETUP.md`](../../SETUP.md) covers everything this pack does. When both are active, the setup wins: a hook script or rule file that the setup runs or holds byte for byte loads only from the setup. [`plugins/README.md`](../README.md) explains how packs load and lists their limits.

## What is included

| Kind | Files |
|:-----|:------|
| Rules | [`python.md`](../../rules/lang/python.md) |
| Standards | [`python.md`](../../standards/python.md) |
| Hooks | [`python-mutation-guard.py`](../../hooks/python-mutation-guard.py) |

## Cross-references

- [`ts-strictness-pack`](../ts-strictness-pack/README.md) is the TypeScript counterpart.
