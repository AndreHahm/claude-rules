from __future__ import annotations
from pathlib import Path
import pytest
from faker import Faker
from _stop_format_typecheck_helpers import _format_calls

WEB_STUBS = ("oxfmt", "prettier")


@pytest.mark.parametrize(
    "marker",
    [".oxfmtrc.json", ".oxfmtrc.jsonc", "oxfmt.config.ts", "oxfmt.config.mts"],
)
def test_an_oxfmt_config_formats_web_files_with_oxfmt(
    tmp_path: Path, faker: Faker, marker: str
) -> None:
    # Arrange
    config = {marker: "{}\n"}

    # Act
    result, calls = _format_calls(tmp_path, config, ("a.ts",), WEB_STUBS, faker.word())

    # Assert
    assert (result.returncode, calls) == (
        0,
        [{"tool": "oxfmt", "args": ["--write", str(tmp_path / "a.ts")]}],
    )


def test_an_oxfmt_config_the_runtime_ignores_does_not_count(
    tmp_path: Path, faker: Faker
) -> None:
    # Arrange
    config = {"oxfmt.config.js": "export default {};\n"}

    # Act
    result, calls = _format_calls(tmp_path, config, ("a.ts",), WEB_STUBS, faker.word())

    # Assert
    assert (result.returncode, calls) == (0, [])


def test_a_prettier_config_alone_formats_web_files_with_prettier(
    tmp_path: Path, faker: Faker
) -> None:
    # Arrange
    config = {".prettierrc": "{}\n"}

    # Act
    result, calls = _format_calls(tmp_path, config, ("a.ts",), WEB_STUBS, faker.word())

    # Assert
    assert (result.returncode, calls) == (
        0,
        [{"tool": "prettier", "args": ["--write", str(tmp_path / "a.ts")]}],
    )


def test_oxfmt_wins_when_both_configs_share_a_directory(
    tmp_path: Path, faker: Faker
) -> None:
    # Arrange
    config = {".prettierrc": "{}\n", ".oxfmtrc.json": "{}\n"}

    # Act
    _, calls = _format_calls(tmp_path, config, ("a.ts",), WEB_STUBS, faker.word())

    # Assert
    assert calls == [{"tool": "oxfmt", "args": ["--write", str(tmp_path / "a.ts")]}]


def test_a_prettier_config_nearer_the_file_beats_a_root_oxfmt_config(
    tmp_path: Path, faker: Faker
) -> None:
    # Arrange
    config = {".oxfmtrc.json": "{}\n", "pkg/.prettierrc": "{}\n"}

    # Act
    _, calls = _format_calls(tmp_path, config, ("pkg/a.ts",), WEB_STUBS, faker.word())

    # Assert
    assert calls == [
        {"tool": "prettier", "args": ["--write", str(tmp_path / "pkg" / "a.ts")]}
    ]


def test_a_prettier_mention_nearer_the_file_beats_a_root_oxfmt_config(
    tmp_path: Path, faker: Faker
) -> None:
    # Arrange
    config = {
        "oxfmt.config.ts": "export default {};\n",
        "pkg/package.json": '{"devDependencies": {"prettier": "3.6.2"}}\n',
    }

    # Act
    _, calls = _format_calls(tmp_path, config, ("pkg/a.ts",), WEB_STUBS, faker.word())

    # Assert
    assert calls == [
        {"tool": "prettier", "args": ["--write", str(tmp_path / "pkg" / "a.ts")]}
    ]


def test_an_oxfmt_config_nearer_the_file_beats_a_root_prettier_config(
    tmp_path: Path, faker: Faker
) -> None:
    # Arrange
    config = {".prettierrc": "{}\n", "pkg/.oxfmtrc.jsonc": "{}\n"}

    # Act
    _, calls = _format_calls(tmp_path, config, ("pkg/a.ts",), WEB_STUBS, faker.word())

    # Assert
    assert calls == [
        {"tool": "oxfmt", "args": ["--write", str(tmp_path / "pkg" / "a.ts")]}
    ]


def test_web_files_are_left_alone_when_neither_tool_is_configured(
    tmp_path: Path, faker: Faker
) -> None:
    # Arrange
    edited = ("a.ts", "b.toml", "c.vue")

    # Act
    result, calls = _format_calls(tmp_path, {}, edited, WEB_STUBS, faker.word())

    # Assert
    assert (result.returncode, calls) == (0, [])


def test_a_configured_oxfmt_that_is_not_installed_is_skipped_silently(
    tmp_path: Path, faker: Faker
) -> None:
    # Arrange
    config = {".oxfmtrc.json": "{}\n"}

    # Act
    result, calls = _format_calls(
        tmp_path, config, ("a.ts",), ("prettier",), faker.word()
    )

    # Assert
    assert (result.returncode, result.stderr, calls) == (0, "", [])


@pytest.mark.parametrize(
    "name",
    ["b.toml", "c.vue", "d.xhtml", "e.mts", "f.graphql", "g.less", "h.markdown"],
)
def test_oxfmt_formats_its_native_suffixes(
    tmp_path: Path, faker: Faker, name: str
) -> None:
    # Arrange
    config = {".oxfmtrc.json": "{}\n"}

    # Act
    _, calls = _format_calls(tmp_path, config, (name,), WEB_STUBS, faker.word())

    # Assert
    assert calls == [{"tool": "oxfmt", "args": ["--write", str(tmp_path / name)]}]


@pytest.mark.parametrize("name", ["b.astro", "c.svelte", "d.mdx", "e.hbs"])
def test_oxfmt_leaves_prettier_backed_suffixes_alone(
    tmp_path: Path, faker: Faker, name: str
) -> None:
    # Arrange
    config = {".oxfmtrc.json": "{}\n"}

    # Act
    _, calls = _format_calls(tmp_path, config, (name,), WEB_STUBS, faker.word())

    # Assert
    assert calls == []


def test_a_prettier_project_formats_only_the_suffixes_prettier_had_before(
    tmp_path: Path, faker: Faker
) -> None:
    # Arrange
    config = {".prettierrc": "{}\n"}

    # Act
    _, calls = _format_calls(
        tmp_path, config, ("a.ts", "b.toml", "c.vue"), WEB_STUBS, faker.word()
    )

    # Assert
    assert calls == [{"tool": "prettier", "args": ["--write", str(tmp_path / "a.ts")]}]


def test_one_oxfmt_call_covers_every_file_in_an_oxfmt_project(
    tmp_path: Path, faker: Faker
) -> None:
    # Arrange
    config = {".oxfmtrc.json": "{}\n"}

    # Act
    _, calls = _format_calls(
        tmp_path, config, ("a.ts", "b.toml"), WEB_STUBS, faker.word()
    )

    # Assert
    assert calls == [
        {
            "tool": "oxfmt",
            "args": ["--write", str(tmp_path / "a.ts"), str(tmp_path / "b.toml")],
        }
    ]
