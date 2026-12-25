# Scripts

Helpers for a live session. Their tests live in [`tests/scripts/`](../tests/scripts/) and [`tests/statusline/`](../tests/statusline/).

| Script | What it does | Called by |
|:-------|:-------------|:----------|
| [`bypass.py`](bypass.py) | Manages the in-session hook bypass registry: `set <hook> --ttl <seconds> --reason "<why>"`, `clear [<hook>]` and `list` | Claude, from a live session |
| [`statusline.py`](statusline.py) | Prints the status line: project, model, cache hit rate, context fill and session cost | `statusLine` in [`settings.json`](../settings.json) |

The bypass channels and their time limits are described in [`docs/hooks.md`](../docs/hooks.md).
