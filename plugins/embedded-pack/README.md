# embedded-pack

Firmware and hardware work: embedded C, ESP-IDF, RTL and FPGA, hardware-software protocols, safe firmware updates, hardware fidelity, and guards on actions that touch real hardware.

## Status

**Skeleton.** The manifest at [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) lists the files this plugin would distribute under its `metadata` key. The files still live in the top-level config tree, so this folder holds only the manifest and this README.

## What is included

| Kind | Files |
|:-----|:------|
| Standards | [`embedded-c.md`](../../standards/embedded-c.md), [`embedded-testing.md`](../../standards/embedded-testing.md), [`esp-idf.md`](../../standards/esp-idf.md), [`firmware-update-safety.md`](../../standards/firmware-update-safety.md), [`hardware-fidelity.md`](../../standards/hardware-fidelity.md), [`hw-sw-protocol.md`](../../standards/hw-sw-protocol.md), [`rtl-fpga.md`](../../standards/rtl-fpga.md) |
| Hooks | [`hardware-action-guard.py`](../../hooks/hardware-action-guard.py), [`hardware-session-context.py`](../../hooks/hardware-session-context.py) |
| Agents | [`firmware-reviewer.md`](../../agents/firmware-reviewer.md), [`rtl-reviewer.md`](../../agents/rtl-reviewer.md), [`protocol-parity-checker.md`](../../agents/protocol-parity-checker.md) |

The bundle has no always-loaded rule. Its standards load on demand through the triggers in [`rules/index.yml`](../../rules/index.yml).

## Migration plan

When the flat-to-plugin migration ships:

1. Move the files listed under `metadata` in [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) into this directory under matching subpaths.
2. Update the top-level rule loader to discover via the plugin manifest.
3. Register the moved hooks in `hooks/hooks.json`, and point the manifest's `agents` and `skills` fields at the moved files with `./` paths.
4. Remove `status` from `metadata`. The version stays as release-please writes it.
