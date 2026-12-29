from __future__ import annotations

import importlib.util
import json
import runpy
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = REPO_ROOT / ".github" / "scripts"
SCRIPT = SCRIPTS / "generate-plugins.py"
LIB_FILES = (
    "__init__.py",
    "audit_log.py",
    "bypass.py",
    "bypass_writer.py",
    "config_root.py",
    "hook_warning.py",
    "output.py",
    "pack_launch.py",
    "pack_rules.py",
)
GUARD = (
    "import sys\n"
    "from _lib.output import block\n"
    "from _lib.config_root import cited, tool_command\n"
    "LOCALES = 'i18n'\n"
    "RULE = cited('rules/a.md#top')\n"
    "TOOL = tool_command('proof')\n"
    "KEY = 'ONLY_SETUP'\n"
    "if __name__ == '__main__':\n"
    "    sys.exit(0)\n"
)
RULE_A = (
    "# A\n\nSee [B](../standards/b.md), [docs](../docs/), [C](../docs/c.md#x),\n"
    "[web](https://example.com), [self](#a) and `[code](../x.md)`.\n\n"
    "```\n[fenced](../y.md)\n```\n"
)
SETTINGS = {
    "env": {"ONLY_SETUP": "1"},
    "hooks": {
        "PreToolUse": [
            {
                "matcher": "Bash",
                "hooks": [
                    {
                        "type": "command",
                        "command": "python3 ~/.claude/hooks/guard.py pre",
                        "timeout": 5,
                        "if": "Bash(git *)",
                    },
                    {"type": "command", "command": "echo done"},
                    "not-an-entry",
                ],
            },
            {
                "hooks": [
                    {"type": "command", "command": "python3 ~/.claude/hooks/guard.py"}
                ]
            },
            {
                "matcher": "Edit",
                "hooks": [{"command": "python3 ~/.claude/hooks/other.py"}],
            },
            "not-a-group",
            {"hooks": "not-a-list"},
        ],
        "Stop": "not-a-list",
    },
}
MANIFEST = {
    "$schema": "https://json.schemastore.org/claude-code-plugin.json",
    "name": "demo-pack",
    "version": "1.0.0",
    "description": "Demo.",
    "author": {"name": "AndreHahm"},
    "metadata": {
        "rules": ["rules/a.md", "rules/lang/py.md"],
        "standards": ["standards/b.md"],
        "hooks": ["hooks/guard.py"],
        "agents": ["agents/helper.md"],
        "skills": ["skills/demo"],
    },
}


@pytest.fixture(scope="module")
def gen() -> ModuleType:
    spec = importlib.util.spec_from_file_location("generate_plugins", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def pack_sources(gen: ModuleType) -> ModuleType:
    return sys.modules["plugin_pack_sources"]


@pytest.fixture(scope="module")
def pack_build(gen: ModuleType) -> ModuleType:
    return sys.modules["plugin_pack_build"]


def write(root: Path, relative: str, text: str) -> Path:
    target = root / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


def track(root: Path) -> None:
    subprocess.run(
        ["git", "-C", str(root), "add", "-A"], check=True, capture_output=True
    )


def manifest(root: Path, **changes: object) -> None:
    data = {**MANIFEST, **changes}
    write(
        root,
        "plugins/demo/.claude-plugin/plugin.json",
        json.dumps(data, indent=2) + "\n",
    )


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    for name in LIB_FILES:
        target = root / "hooks" / "_lib" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO_ROOT / "hooks" / "_lib" / name, target)
    shutil.copyfile(
        REPO_ROOT / "scripts" / "bypass.py", write(root, "scripts/bypass.py", "")
    )
    write(root, "tools/proof.py", "print('proof')\n").chmod(0o755)
    write(root, "hooks/guard.py", GUARD).chmod(0o755)
    write(root, "hooks/i18n/en.json", '{"h": "Rule: {rule_root}/rules/lang/py.md"}\n')
    write(root, "hooks/unrelated.json", "{}\n")
    write(root, "rules/a.md", RULE_A)
    write(root, "rules/lang/py.md", "# Py\n")
    write(
        root,
        "standards/b.md",
        "# B\n\n[A](../rules/a.md) and [far](../rules/far.md).\n",
    )
    write(root, "rules/far.md", "# Far\n\n[top](../README.md)\n")
    write(root, "agents/helper.md", "# Helper\n\n[shared](_shared.md)\n")
    write(root, "agents/_shared.md", "# Shared\n")
    write(root, "skills/demo/SKILL.md", "# Demo\n\n[A](../../rules/a.md)\n")
    write(root, "docs/c.md", "# C\n")
    write(root, "README.md", "# Repo\n")
    write(root, "settings.json", json.dumps(SETTINGS))
    write(root, ".claude-plugin/marketplace.json", json.dumps({"name": "demo-market"}))
    manifest(root)
    write(
        root, "plugins/demo/README.md", "# demo-pack\n\nIntro.\n\n## Status\n\nReady.\n"
    )
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    track(root)
    return root


@pytest.fixture()
def generated(gen: ModuleType, repo: Path) -> Path:
    assert gen.run(repo, check=False) == 0
    track(repo)
    return repo / "plugins" / "demo"


def test_generates_a_pack_that_then_passes_the_check(
    gen: ModuleType, generated: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    repo = generated.parents[1]

    # Act
    code = gen.run(repo, check=True)

    # Assert
    out = capsys.readouterr().out
    assert code == 0
    assert "PASSED: plugin packs match the repository." in out
    assert "inactive hook: [`hooks/guard.py`](hooks/guard.py) reads `ONLY_SETUP`" in out


def test_ships_listed_files_one_hop_of_references_and_runtime(generated: Path) -> None:
    # Arrange
    expected = {
        "agents/helper.md",
        "bin/claude-rules-bypass",
        "bin/proof",
        "docs/c.md",
        "hooks/_lib/pack_launch.py",
        "hooks/guard.py",
        "hooks/hooks.json",
        "hooks/i18n/en.json",
        "rules/a.md",
        "rules/far.md",
        "rules/lang/py.md",
        "rules/parts.json",
        "skills/demo/SKILL.md",
        "standards/b.md",
    }

    # Act
    files = {
        p.relative_to(generated).as_posix() for p in generated.rglob("*") if p.is_file()
    }

    # Assert
    assert expected <= files
    assert not {"agents/_shared.md", "hooks/unrelated.json", "CLAUDE.md"} & files
    assert (generated / "bin" / "proof").stat().st_mode & 0o111
    assert (generated / "bin" / "claude-rules-bypass").stat().st_mode & 0o111


def test_rewrites_links_that_leave_the_pack(generated: Path) -> None:
    # Arrange
    blob = "https://github.com/AndreHahm/claude-rules/blob/main/"

    # Act
    rule = (generated / "rules" / "a.md").read_text(encoding="utf-8")
    far = (generated / "rules" / "far.md").read_text(encoding="utf-8")
    agent = (generated / "agents" / "helper.md").read_text(encoding="utf-8")

    # Assert
    assert "[B](../standards/b.md)" in rule
    assert "[C](../docs/c.md#x)" in rule
    assert "[docs](../docs/)" in rule
    assert "`[code](../x.md)`" in rule and "[fenced](../y.md)" in rule
    assert f"[top]({blob}README.md)" in far
    assert f"[shared]({blob}agents/_shared.md)" in agent


def test_rewrites_a_directory_link_to_a_tree_url(pack_build: ModuleType) -> None:
    # Arrange
    text = "[gone](../nowhere/) and [kept](../rules/)"

    # Act
    result = pack_build.rewrite_links(
        "standards/b.md", text, {"rules/a.md"}, frozenset()
    )

    # Assert
    assert result == (
        "[gone](https://github.com/AndreHahm/claude-rules/tree/main/nowhere) "
        "and [kept](../rules/)"
    )


def test_wires_each_setup_entry_through_the_launcher(generated: Path) -> None:
    # Arrange
    config = json.loads(
        (generated / "hooks" / "hooks.json").read_text(encoding="utf-8")
    )

    # Act
    groups = config["hooks"]["PreToolUse"]

    # Assert
    assert config["hooks"]["SessionStart"][0]["hooks"][0]["args"][-1] == "1"
    assert groups[0]["matcher"] == "Bash"
    assert groups[0]["hooks"] == [
        {
            "type": "command",
            "command": "python3",
            "args": [
                "${CLAUDE_PLUGIN_ROOT}/hooks/_lib/pack_launch.py",
                "PreToolUse",
                "Bash",
                "guard.py",
                "pre",
            ],
            "if": "Bash(git *)",
            "timeout": 5,
        }
    ]
    assert "matcher" not in groups[1]
    assert len(groups) == 2


def test_writes_the_install_block_before_the_first_section(generated: Path) -> None:
    # Arrange
    readme = generated / "README.md"

    # Act
    text = readme.read_text(encoding="utf-8")

    # Assert
    assert text.startswith(
        "# demo-pack\n\nIntro.\n\n<!-- BEGIN GENERATED: install -->\n## Install"
    )
    assert "/plugin install demo-pack@demo-market" in text
    assert text.endswith("<!-- END GENERATED: install -->\n\n## Status\n\nReady.\n")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (
            lambda r, p: write(r, "standards/b.md", "# B changed\n"),
            "standards/b.md differs",
        ),
        (lambda r, p: write(p, "hooks/hooks.json", "{}\n"), "hooks/hooks.json differs"),
        (
            lambda r, p: write(p, "rules/extra.md", "x\n"),
            "unexpected file rules/extra.md",
        ),
        (lambda r, p: (p / "docs" / "c.md").unlink(), "missing file docs/c.md"),
        (
            lambda r, p: (p / "bin" / "proof").chmod(0o644),
            "bin/proof has the wrong executable bit",
        ),
        (
            lambda r, p: manifest(r, mcpServers={}),
            "plugin.json key 'mcpServers' is not allowed",
        ),
        (
            lambda r, p: write(p, "README.md", "# demo-pack\n"),
            "README.md install block is stale",
        ),
    ],
    ids=["source", "hand-edit", "extra", "missing", "mode", "key", "readme"],
)
def test_check_fails_on_each_kind_of_drift(
    gen: ModuleType,
    generated: Path,
    capsys: pytest.CaptureFixture[str],
    change: Callable[[Path, Path], object],
    message: str,
) -> None:
    # Arrange
    repo = generated.parents[1]
    change(repo, generated)
    track(repo)
    capsys.readouterr()

    # Act
    code = gen.run(repo, check=True)

    # Assert
    assert code == 1
    assert message in capsys.readouterr().out


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (
            lambda r: write(r, "hooks/guard.py", GUARD + "from _lib import gone\n"),
            "import target hooks/_lib/gone.py does not exist",
        ),
        (
            lambda r: write(
                r, "hooks/guard.py", GUARD + "X = cited('rules/gone.md')\n"
            ),
            "cited target rules/gone.md does not exist",
        ),
        (
            lambda r: (r / "tools" / "proof.py").unlink(),
            "calls tool proof, which the pack does not ship",
        ),
        (
            lambda r: write(r, "rules/a.md", "x" * 9_600),
            "rules/a.md alone exceeds the rule part cap",
        ),
        (
            lambda r: write(r, "rules/a.md", "[out](../../outside.md)\n"),
            "which leaves the pack",
        ),
        (
            lambda r: manifest(
                r,
                metadata={
                    **MANIFEST["metadata"],
                    "hooks": ["hooks/guard.py", "hooks/lone.py"],
                },
            ),
            "listed file hooks/lone.py does not exist",
        ),
        (
            lambda r: manifest(
                r, metadata={**MANIFEST["metadata"], "skills": ["skills/empty"]}
            ),
            "listed file skills/empty does not exist",
        ),
        (
            lambda r: (
                write(r, "hooks/lone.py", "x = 1\n")
                and manifest(
                    r, metadata={**MANIFEST["metadata"], "hooks": ["hooks/lone.py"]}
                )
            ),
            "hook lone.py has no settings.json entry",
        ),
        (
            lambda r: write(r, "plugins/demo/hooks/__pycache__/x.pyc", "x"),
            "cache file plugins/demo/hooks/__pycache__/x.pyc is tracked",
        ),
    ],
    ids=[
        "import",
        "cited",
        "tool",
        "cap",
        "escape",
        "listed",
        "skill",
        "unwired",
        "cache",
    ],
)
def test_generate_reports_each_problem(
    gen: ModuleType,
    repo: Path,
    capsys: pytest.CaptureFixture[str],
    change: Callable[[Path], object],
    message: str,
) -> None:
    # Arrange
    change(repo)
    track(repo)

    # Act
    code = gen.run(repo, check=False)

    # Assert
    assert code == 1
    assert message in capsys.readouterr().out


def test_generate_removes_stale_files_and_empty_folders(
    gen: ModuleType, generated: Path
) -> None:
    # Arrange
    write(generated, "old/deep/file.md", "x\n")
    repo = generated.parents[1]

    # Act
    code = gen.run(repo, check=False)

    # Assert
    assert code == 0
    assert not (generated / "old").exists()
    assert (generated / "README.md").is_file()


def test_generate_replaces_an_existing_block_and_appends_without_sections(
    gen: ModuleType,
) -> None:
    # Arrange
    block = "<!-- BEGIN GENERATED: install -->\nnew\n<!-- END GENERATED: install -->"
    current = "# t\n\n<!-- BEGIN GENERATED: install -->\nold\n<!-- END GENERATED: install -->\n\ntail\n"

    # Act
    replaced = gen.readme_text(current, block)
    appended = gen.readme_text("# t\n", block)

    # Assert
    assert replaced == f"# t\n\n{block}\n\ntail\n"
    assert appended == f"# t\n\n{block}\n"


def test_generate_creates_a_missing_readme(gen: ModuleType, repo: Path) -> None:
    # Arrange
    (repo / "plugins" / "demo" / "README.md").unlink()
    track(repo)

    # Act
    code = gen.run(repo, check=False)

    # Assert
    assert code == 0
    assert (
        (repo / "plugins" / "demo" / "README.md")
        .read_text("utf-8")
        .startswith("# demo-pack\n\n<!--")
    )


def test_fails_when_the_generated_size_passes_the_limit(
    gen: ModuleType,
    repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Arrange
    monkeypatch.setattr(gen, "SIZE_LIMIT", 10)

    # Act
    code = gen.run(repo, check=False)

    # Assert
    assert code == 1
    assert "over 10" in capsys.readouterr().out


@pytest.mark.parametrize(
    "plugin_json",
    [
        "[]",
        '{"name": "demo-pack"}',
        '{"name": "demo-pack", "metadata": {"rules": "rules/a.md"}}',
    ],
)
def test_a_malformed_manifest_fails_the_run(
    gen: ModuleType, repo: Path, plugin_json: str, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    write(repo, "plugins/demo/.claude-plugin/plugin.json", plugin_json)

    # Act
    code = gen.run(repo, check=True)

    # Assert
    assert code == 1
    assert "FAILED: cannot generate plugin packs:" in capsys.readouterr().out


def test_a_folder_outside_git_fails_the_run(
    gen: ModuleType, repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    shutil.rmtree(repo / ".git")

    # Act
    code = gen.run(repo, check=True)

    # Assert
    assert code == 1
    assert "git ls-files failed" in capsys.readouterr().out


def test_flags_hooks_that_resolve_repo_paths_through_their_location(
    gen: ModuleType, repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    write(
        repo,
        "hooks/guard.py",
        GUARD + "from pathlib import Path\nROOT = Path(__file__).parents[1]\n",
    )
    track(repo)

    # Act
    gen.run(repo, check=False)

    # Assert
    assert (
        "finds files outside [`hooks/`](hooks/) through its own location"
        in capsys.readouterr().out
    )


def test_lib_imports_reads_every_import_form(pack_sources: ModuleType) -> None:
    # Arrange
    source = (
        "import os\nimport _lib.a\nfrom _lib import b\nfrom _lib.c import x\n"
        "from .d import y\nfrom . import e\nfrom os import path\n"
    )

    # Act
    in_lib = pack_sources.lib_imports(source, in_lib=True)
    outside = pack_sources.lib_imports(source, in_lib=False)

    # Assert
    names = {f"hooks/_lib/{n}.py" for n in "abcde"}
    assert in_lib == names
    assert outside == names - {"hooks/_lib/d.py", "hooks/_lib/e.py"}


def test_relative_target_skips_non_file_links(pack_sources: ModuleType) -> None:
    # Arrange
    urls = ["", "#a", "https://x", "/abs", "./b.md#c", "?q"]

    # Act
    results = [pack_sources.relative_target("rules/a.md", url) for url in urls]

    # Assert
    assert results == [None, None, None, None, ("rules/b.md", "#c"), ("rules/?q", "")]


def test_the_script_entry_checks_the_real_repository(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Arrange
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--check"])

    # Act
    with pytest.raises(SystemExit) as raised:
        runpy.run_path(str(SCRIPT), run_name="__main__")

    # Assert
    assert raised.value.code == 0


def test_a_pack_without_rules_injects_nothing_and_copies_skill_scripts(
    gen: ModuleType, repo: Path
) -> None:
    # Arrange
    write(repo, "skills/demo/run.sh", "echo run\n").chmod(0o755)
    manifest(repo, metadata={**MANIFEST["metadata"], "rules": []})
    track(repo)

    # Act
    code = gen.run(repo, check=False)

    # Assert
    pack = repo / "plugins" / "demo"
    config = json.loads((pack / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    assert code == 0
    assert "SessionStart" not in config["hooks"]
    assert not (pack / "rules" / "parts.json").exists()
    assert (pack / "skills" / "demo" / "run.sh").stat().st_mode & 0o111


def test_fails_when_two_packs_inject_the_same_rule(
    gen: ModuleType, repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    twin = {**MANIFEST, "name": "twin-pack", "metadata": {"rules": ["rules/a.md"]}}
    write(
        repo,
        "plugins/twin/.claude-plugin/plugin.json",
        json.dumps(twin, indent=2) + "\n",
    )
    track(repo)

    # Act
    code = gen.run(repo, check=False)

    # Assert
    out = capsys.readouterr().out
    assert code == 1
    assert (
        "FAILED: rule rules/a.md is injected by more than one pack: demo-pack, twin-pack"
        in out
    )


def test_check_accepts_the_directory_listing_keys(gen: ModuleType, repo: Path) -> None:
    # Arrange
    manifest(repo, icon="./.claude-plugin/icon.png", network={"hosts": []})
    track(repo)
    assert gen.run(repo, check=False) == 0
    track(repo)

    # Act
    code = gen.run(repo, check=True)

    # Assert
    assert code == 0


def test_a_linked_script_ships_with_the_sibling_modules_it_imports(
    gen: ModuleType, repo: Path
) -> None:
    # Arrange
    write(
        repo,
        ".github/scripts/audit.py",
        "import sys\nfrom pathlib import Path\n"
        "sys.path.insert(0, str(Path(__file__).resolve().parent))\n"
        "import shared\nfrom phrases import WORDS\nprint(WORDS)\n",
    )
    write(repo, ".github/scripts/phrases.py", "import shared\nWORDS = 'ok'\n")
    write(repo, ".github/scripts/shared.py", "")
    write(repo, ".github/scripts/unrelated.py", "")
    write(repo, "standards/b.md", "# B\n\nRun [audit](../.github/scripts/audit.py).\n")
    track(repo)

    # Act
    code = gen.run(repo, check=False)

    # Assert
    scripts = repo / "plugins" / "demo" / ".github" / "scripts"
    ran = subprocess.run(
        [sys.executable, "-I", "-B", str(scripts / "audit.py")],
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert code == 0
    assert sorted(p.name for p in scripts.iterdir()) == [
        "audit.py",
        "phrases.py",
        "shared.py",
    ]
    assert ran.stdout == "ok\n"


def test_sibling_imports_reads_every_top_level_import_form(
    pack_sources: ModuleType,
) -> None:
    # Arrange
    source = (
        "import os\nimport alpha.inner\nfrom beta import x\nfrom gamma.sub import y\n"
        "from . import delta\nfrom .epsilon import z\nimport absent\n"
    )
    tracked = frozenset(
        f"tools/{name}.py" for name in ("alpha", "beta", "gamma", "delta", "epsilon")
    )

    # Act
    found = pack_sources.sibling_imports("tools/run.py", source, tracked)

    # Assert
    assert found == {"tools/alpha.py", "tools/beta.py", "tools/gamma.py"}
