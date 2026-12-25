# Plugins

Installable bundles of files from this config, listed in the marketplace manifest [`.claude-plugin/marketplace.json`](../.claude-plugin/marketplace.json). Each plugin has its own README.

| Plugin | What it bundles |
|:-------|:----------------|
| [`compliance-pack`](compliance-pack/README.md) | GDPR-grade privacy, WCAG 2.2 AA+ accessibility, ePrivacy cookies, cybersecurity, anti-spam, and AI compliance defaults |
| [`ts-strictness-pack`](ts-strictness-pack/README.md) | Maximum TypeScript strictness: immutability by default, branded types, ORM migration parity, and a mutation blocker |

Each plugin's `.claude-plugin/plugin.json` lists the files it distributes. Those files still live in the top-level config tree, so a plugin folder holds only its manifest and README.

A release writes one version into the marketplace manifest and both plugin manifests through the `extra-files` list in [`release-please-config.json`](../release-please-config.json). [`validate-release-config.py`](../.github/scripts/validate-release-config.py) fails CI when any of them differs from the current version: the released version in [`.release-please-manifest.json`](../.release-please-manifest.json), or `initial-version` before the first release.
