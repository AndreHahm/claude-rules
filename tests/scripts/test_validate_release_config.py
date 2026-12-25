from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

from _helpers.cov_env import apply_coverage_env

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / ".github" / "scripts" / "validate-release-config.py"
VERSION = "1.4.0"


@pytest.fixture
def validator() -> ModuleType:
    spec = importlib.util.spec_from_file_location("validate_release_config", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_json(root: Path, relative: str, value: object) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def repo(
    root: Path,
    extra_files: object = None,
    manifest: object = None,
    package: dict[str, object] | None = None,
) -> Path:
    extras = (
        [
            {"type": "json", "path": "package.json", "jsonpath": "$.version"},
            {"type": "json", "path": "market.json", "jsonpath": "$..version"},
            {"type": "json", "path": "market.json", "jsonpath": "$.plugins[*].version"},
        ]
        if extra_files is None
        else extra_files
    )
    write_json(
        root,
        "release-please-config.json",
        {
            "packages": {
                ".": {
                    "release-type": "simple",
                    "extra-files": extras,
                    **(package or {}),
                }
            }
        },
    )
    write_json(
        root,
        ".release-please-manifest.json",
        {".": VERSION} if manifest is None else manifest,
    )
    write_json(root, "package.json", {"name": "x", "version": VERSION})
    write_json(
        root,
        "market.json",
        {"version": VERSION, "plugins": [{"version": VERSION}, {"version": VERSION}]},
    )
    (root / "CHANGELOG.md").write_text("# Changelog\n", encoding="utf-8")
    return root


def test_a_consistent_setup_passes(
    validator: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    root = repo(tmp_path)

    # Act
    code = validator.run(root)

    # Assert
    assert (code, capsys.readouterr().out) == (
        0,
        "PASSED: every release-please version field matches the current version.\n",
    )


def test_an_unreleased_package_is_checked_against_its_initial_version(
    validator: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    root = repo(tmp_path, manifest={}, package={"initial-version": VERSION})

    # Act
    code = validator.run(root)

    # Assert
    assert (code, capsys.readouterr().out) == (
        0,
        "PASSED: every release-please version field matches the current version.\n",
    )


def test_a_field_that_drifts_from_the_initial_version_is_named(
    validator: ModuleType, tmp_path: Path
) -> None:
    # Arrange
    root = repo(tmp_path, manifest={}, package={"initial-version": "1.0.0-alpha.0"})

    # Act
    problems = validator.findings(root)

    # Assert
    assert (
        "package.json: $.version is '1.4.0', initial-version says 1.0.0-alpha.0"
        in problems
    )


@pytest.mark.parametrize(
    ("package", "message"),
    [
        (
            {},
            "release-please-config.json packages..: not in "
            ".release-please-manifest.json and has no initial-version",
        ),
        (
            {"initial-version": "alpha"},
            "release-please-config.json packages..: initial-version needs a semver "
            "version, got 'alpha'",
        ),
    ],
)
def test_an_unreleased_package_without_a_valid_initial_version_is_reported(
    validator: ModuleType, tmp_path: Path, package: dict[str, object], message: str
) -> None:
    # Arrange
    root = repo(tmp_path, manifest={}, package=package)

    # Act
    problems = validator.findings(root)

    # Assert
    assert problems == [message]


def test_a_plugin_manifest_missing_from_extra_files_is_named(
    validator: ModuleType, tmp_path: Path
) -> None:
    # Arrange
    root = repo(tmp_path)
    write_json(root, "plugins/pack/.claude-plugin/plugin.json", {"version": VERSION})

    # Act
    problems = validator.findings(root)

    # Assert
    assert problems == [
        "plugins/pack/.claude-plugin/plugin.json: not in any extra-files list, "
        "so a release leaves its version behind"
    ]


def test_a_plugin_manifest_listed_in_extra_files_passes(
    validator: ModuleType, tmp_path: Path
) -> None:
    # Arrange
    listed = "plugins/pack/.claude-plugin/plugin.json"
    root = repo(
        tmp_path,
        extra_files=[
            {"type": "json", "path": "package.json", "jsonpath": "$.version"},
            {"type": "json", "path": listed, "jsonpath": "$.version"},
        ],
    )
    write_json(root, listed, {"version": VERSION})

    # Act
    problems = validator.findings(root)

    # Assert
    assert problems == []


def test_a_drifted_version_is_named(validator: ModuleType, tmp_path: Path) -> None:
    # Arrange
    root = repo(tmp_path)
    write_json(
        root, "market.json", {"version": VERSION, "plugins": [{"version": "0.1.0"}]}
    )

    # Act
    problems = validator.findings(root)

    # Assert
    assert problems == [
        "market.json: $..version is '0.1.0', the manifest says 1.4.0",
        "market.json: $.plugins[*].version is '0.1.0', the manifest says 1.4.0",
    ]


@pytest.mark.parametrize(
    ("entry", "message"),
    [
        (
            {"type": "json", "path": "package.json", "jsonpath": "$.missing"},
            "package.json: $.missing matches nothing",
        ),
        (
            {"type": "toml", "path": "a.toml", "jsonpath": "$.version"},
            "extra-files[0]: type 'toml' is not checked; use json",
        ),
        (
            {"type": "json", "path": "package.json"},
            "extra-files[0]: needs a path and a jsonpath string",
        ),
        (
            {"type": "json", "jsonpath": "$.version"},
            "extra-files[0]: needs a path and a jsonpath string",
        ),
        (
            {"type": "json", "path": "package.json", "jsonpath": "$.plugins[*]"},
            "package.json: $.plugins[*] matches nothing",
        ),
    ],
)
def test_a_bad_extra_file_is_reported(
    validator: ModuleType, tmp_path: Path, entry: dict[str, str], message: str
) -> None:
    # Arrange
    root = repo(tmp_path, extra_files=[entry])

    # Act
    problems = validator.findings(root)

    # Assert
    assert any(message in problem for problem in problems), problems


@pytest.mark.parametrize("jsonpath", ["version", "$", "$.a[0]", "$.a.", "$['a']"])
def test_a_jsonpath_outside_the_subset_fails_closed(
    validator: ModuleType,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    jsonpath: str,
) -> None:
    # Arrange
    root = repo(
        tmp_path,
        extra_files=[{"type": "json", "path": "package.json", "jsonpath": jsonpath}],
    )

    # Act
    code = validator.run(root)

    # Assert
    output = capsys.readouterr().out
    assert code == 1
    assert output.startswith("FAILED: the release config check could not run: jsonpath")


@pytest.mark.parametrize(
    ("manifest", "message"),
    [
        (
            {".": "1.4"},
            ".release-please-manifest.json: . needs a semver version, got '1.4'",
        ),
        (
            {".": VERSION, "other": VERSION},
            ".release-please-manifest.json lists ['other'], which "
            "release-please-config.json packages ['.'] do not configure",
        ),
    ],
)
def test_a_bad_manifest_is_reported(
    validator: ModuleType, tmp_path: Path, manifest: dict[str, str], message: str
) -> None:
    # Arrange
    root = repo(tmp_path, manifest=manifest)

    # Act
    problems = validator.findings(root)

    # Assert
    assert message in problems


@pytest.mark.parametrize(
    ("package", "message"),
    [
        (
            {"changelog-path": "docs/CHANGES.md"},
            "release-please-config.json packages..: changelog-path 'docs/CHANGES.md' is not a file",
        ),
        (
            {"extra-files": "package.json"},
            "release-please-config.json packages..: extra-files must be a list",
        ),
    ],
)
def test_a_bad_package_setting_is_reported(
    validator: ModuleType, tmp_path: Path, package: dict[str, object], message: str
) -> None:
    # Arrange
    root = repo(tmp_path, package=package)

    # Act
    problems = validator.findings(root)

    # Assert
    assert message in problems


@pytest.mark.parametrize(
    ("relative", "content", "message"),
    [
        ("release-please-config.json", "{", "cannot read release-please-config.json"),
        (
            "release-please-config.json",
            "[]",
            "release-please-config.json: expected a JSON object",
        ),
        (
            "release-please-config.json",
            "{}",
            "release-please-config.json packages: expected a JSON object",
        ),
        (
            ".release-please-manifest.json",
            "[]",
            ".release-please-manifest.json: expected a JSON object",
        ),
        ("package.json", "{", "cannot read package.json"),
    ],
)
def test_unreadable_or_malformed_input_fails_closed(
    validator: ModuleType,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    relative: str,
    content: str,
    message: str,
) -> None:
    # Arrange
    root = repo(tmp_path)
    (root / relative).write_text(content, encoding="utf-8")

    # Act
    code = validator.run(root)

    # Assert
    output = capsys.readouterr().out
    assert code == 1
    assert output.startswith("FAILED: the release config check could not run: ")
    assert message in output


def test_an_entry_that_is_not_an_object_fails_closed(
    validator: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    root = repo(tmp_path, extra_files=["package.json"])

    # Act
    code = validator.run(root)

    # Assert
    assert code == 1
    assert "extra-files[0]: expected a JSON object" in capsys.readouterr().out


def test_findings_are_listed_and_exit_one(
    validator: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    root = repo(tmp_path)
    write_json(root, "package.json", {"version": "0.0.1"})

    # Act
    code = validator.run(root)

    # Assert
    assert (code, capsys.readouterr().out) == (
        1,
        "FAILED: the release-please config disagrees with the repository.\n"
        "  - package.json: $.version is '0.0.1', the manifest says 1.4.0\n",
    )


def test_the_script_passes_on_this_repository() -> None:
    # Arrange
    command = [sys.executable, str(SCRIPT)]

    # Act
    proc = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=30,
        env=apply_coverage_env(dict(os.environ)),
        cwd=str(REPO_ROOT),
        check=False,
    )

    # Assert
    assert (proc.returncode, proc.stdout) == (
        0,
        "PASSED: every release-please version field matches the current version.\n",
    )
