# Examples

Templates for the machine-local config files. Copy a template to the config root without the `.example` part of its name, then add your own entries. The copies name paths and devices on one workstation, so [`.gitignore`](../.gitignore) keeps them out of every commit.

| Template | Copy to | Read by | What an entry does |
|:---------|:--------|:--------|:-------------------|
| [`comment-waivers.example.txt`](comment-waivers.example.txt) | `comment-waivers.txt` | [`hooks/comment-blocker.py`](../hooks/comment-blocker.py) | An fnmatch glob, matched against the full path, for files whose added comments are not checked |
| [`hardware-profile.example.json`](hardware-profile.example.json) | `hardware-profile.json` | [`hooks/hardware-action-guard.py`](../hooks/hardware-action-guard.py) | Describes a script gated by `--ack`: the verb, the kind of action, its artifacts and the device it reaches |
| [`machine-identifiers.example.txt`](machine-identifiers.example.txt) | `machine-identifiers.txt` | [`hooks/machine-leak-guard.py`](../hooks/machine-leak-guard.py), [`tools/machine-leak-scan.py`](../tools/machine-leak-scan.py) | An extra machine-local name to block, or an exemption, on top of the identifiers both discover on their own |
| [`solo-repos.example.txt`](solo-repos.example.txt) | `solo-repos.txt` | [`hooks/dangerous-command-blocker.py`](../hooks/dangerous-command-blocker.py) | An absolute path or fnmatch glob for a repository with no pull-request workflow, where a push to the default branch is allowed |
