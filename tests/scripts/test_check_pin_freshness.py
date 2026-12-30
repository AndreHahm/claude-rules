from __future__ import annotations

import importlib.util
import io
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path
from types import ModuleType

import pytest

from _helpers.cov_env import apply_coverage_env

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / ".github" / "scripts" / "check-pin-freshness.py"


def _load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("check_pin_freshness", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


pins = _load_script()

README_TABLE = """# runner-images

## Available Images

| Image | Architecture | YAML Label | Included Software |
| --- | --- | --- | --- |
| Ubuntu 28.04 beta | x64 | `ubuntu-28.04` | [ubuntu-28.04] |
| Ubuntu 27.04 | x64 | `ubuntu-27.04` | [ubuntu-27.04] |
| Ubuntu 26.04 | x64 | `ubuntu-latest` or `ubuntu-26.04` | [ubuntu-26.04] |
| Ubuntu 24.04 | x64 | `ubuntu-24.04` | [ubuntu-24.04] |

### Label scheme

## Announcements

| Ubuntu 30.04 | x64 | `ubuntu-30.04` | [ubuntu-30.04] |
"""


def _repo(
    tmp_path: Path,
    *,
    actionlint: str = "1.7.12",
    uv_range: str = ">=0.13.15,<0.15.0",
    workflows: dict[str, str] | None = None,
) -> Path:
    (tmp_path / ".mise.toml").write_text(
        f'[tools]\npython = "3.14"\n"aqua:rhysd/actionlint" = "{actionlint}"\n',
        encoding="utf-8",
    )
    (tmp_path / "pyproject.toml").write_text(
        f'[tool.uv]\nrequired-version = "{uv_range}"\n', encoding="utf-8"
    )
    workflow_dir = tmp_path / ".github" / "workflows"
    workflow_dir.mkdir(parents=True)
    default = {"ci.yml": "jobs:\n  lint:\n    runs-on: ubuntu-26.04\n"}
    for name, text in (default if workflows is None else workflows).items():
        (workflow_dir / name).write_text(text, encoding="utf-8")
    return tmp_path


def _fetch(
    *, actionlint: str = "v1.7.12", uv: str = "0.14.0", readme: str = README_TABLE
):
    pages = {
        pins.ACTIONLINT_RELEASE_URL: json.dumps({"tag_name": actionlint}),
        pins.UV_PYPI_URL: json.dumps({"info": {"version": uv}}),
        pins.RUNNER_IMAGES_README_URL: readme,
    }
    return pages.__getitem__


def test_version_tuple_reads_a_plain_and_a_v_prefixed_version() -> None:
    # Act
    versions = [pins.version_tuple("1.7.12"), pins.version_tuple("v0.15.0")]

    # Assert
    assert versions == [(1, 7, 12), (0, 15, 0)]


def test_version_tuple_rejects_a_pre_release() -> None:
    # Act / Assert
    with pytest.raises(pins.FreshnessError, match="not an X.Y.Z version"):
        pins.version_tuple("1.8.0rc1")


@pytest.mark.parametrize("text", ["", "a = 1\na = 1\n"])
def test_single_match_requires_exactly_one_pin(text: str) -> None:
    # Arrange
    pattern = pins.re.compile(r"^a = 1$", pins.re.M)

    # Act / Assert
    with pytest.raises(pins.FreshnessError, match="expected one pin"):
        pins.single_match(pattern, text, "file")


class _Response(io.BytesIO):
    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


@pytest.mark.parametrize(
    ("token", "url", "authorized"),
    [
        ("secret-value", pins.ACTIONLINT_RELEASE_URL, True),
        ("secret-value", pins.UV_PYPI_URL, False),
        ("", pins.ACTIONLINT_RELEASE_URL, False),
    ],
)
def test_http_fetch_sends_the_token_only_to_the_github_api(
    monkeypatch: pytest.MonkeyPatch, token: str, url: str, authorized: bool
) -> None:
    # Arrange
    seen: list[urllib.request.Request] = []

    def fake_urlopen(request: urllib.request.Request, timeout: int) -> _Response:
        seen.append(request)
        return _Response(b"body")

    monkeypatch.setenv("GITHUB_TOKEN", token)
    monkeypatch.setattr(pins.urllib.request, "urlopen", fake_urlopen)

    # Act
    body = pins.http_fetch(url)

    # Assert
    assert body == "body"
    assert seen[0].has_header("Authorization") is authorized


def test_http_fetch_turns_a_network_error_into_a_freshness_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Arrange
    def failing_urlopen(request: urllib.request.Request, timeout: int) -> _Response:
        raise OSError("connection refused")

    monkeypatch.setattr(pins.urllib.request, "urlopen", failing_urlopen)

    # Act / Assert
    with pytest.raises(pins.FreshnessError, match="cannot fetch"):
        pins.http_fetch(pins.UV_PYPI_URL)


@pytest.mark.parametrize(
    ("body", "message"),
    [("not json", "returned no JSON"), ('{"info": []}', "has no info.version")],
)
def test_fetch_json_field_fails_closed(body: str, message: str) -> None:
    # Act / Assert
    with pytest.raises(pins.FreshnessError, match=message):
        pins.fetch_json_field(lambda _url: body, "https://x", "info", "version")


@pytest.mark.parametrize(
    ("latest", "current", "detail"),
    [
        ("v1.7.12", True, "1.7.12 is the latest release"),
        ("v1.8.0", False, "pinned 1.7.12, latest release 1.8.0"),
    ],
)
def test_check_actionlint(
    tmp_path: Path, latest: str, current: bool, detail: str
) -> None:
    # Arrange
    root = _repo(tmp_path)

    # Act
    result = pins.check_actionlint(root, _fetch(actionlint=latest))

    # Assert
    assert (result.current, result.detail) == (current, detail)


def test_check_uv_range_accepts_a_release_below_the_ceiling(tmp_path: Path) -> None:
    # Arrange
    root = _repo(tmp_path)

    # Act
    result = pins.check_uv_range(root, _fetch(uv="0.14.9"))

    # Assert
    assert result.current is True


def test_check_uv_range_names_the_next_ceiling_once_a_release_reaches_it(
    tmp_path: Path,
) -> None:
    # Arrange
    root = _repo(tmp_path)

    # Act
    result = pins.check_uv_range(root, _fetch(uv="0.15.2"))

    # Assert
    assert result.current is False
    assert result.detail.endswith("widen the range to >=0.13.15,<0.16.0")


def test_newest_lts_label_skips_beta_and_interim_releases_and_other_sections() -> None:
    # Act
    label = pins.newest_lts_label(README_TABLE)

    # Assert
    assert label == (26, 4)


@pytest.mark.parametrize(
    ("readme", "message"),
    [
        ("# runner-images\n", "no Available Images section"),
        (
            "## Available Images\n| Ubuntu 28.04 beta | x64 | `ubuntu-28.04` |\n",
            "no GA Ubuntu LTS label",
        ),
    ],
)
def test_newest_lts_label_fails_closed(readme: str, message: str) -> None:
    # Act / Assert
    with pytest.raises(pins.FreshnessError, match=message):
        pins.newest_lts_label(readme)


def test_check_runner_labels_passes_when_every_workflow_is_on_the_newest_lts(
    tmp_path: Path,
) -> None:
    # Arrange
    root = _repo(
        tmp_path,
        workflows={
            "ci.yml": "jobs:\n  a:\n    runs-on: ubuntu-26.04\n",
            "notes.yml": "jobs:\n  b:\n    runs-on: macos-26\n",
        },
    )

    # Act
    result = pins.check_runner_labels(root, _fetch())

    # Assert
    assert (result.current, result.detail) == (
        True,
        "every workflow runs on ubuntu-26.04",
    )


def test_check_runner_labels_names_each_workflow_behind(tmp_path: Path) -> None:
    # Arrange
    root = _repo(
        tmp_path,
        workflows={
            "ci.yml": "jobs:\n  a:\n    runs-on: ubuntu-26.04\n  b:\n    runs-on: ubuntu-24.04\n",
            "lint.yml": "jobs:\n  a:\n    runs-on: ubuntu-26.04\n",
        },
    )

    # Act
    result = pins.check_runner_labels(root, _fetch())

    # Assert
    assert result.current is False
    assert result.detail.endswith("behind: .github/workflows/ci.yml")


def test_check_runner_labels_fails_closed_without_an_ubuntu_label(
    tmp_path: Path,
) -> None:
    # Arrange
    root = _repo(tmp_path, workflows={"ci.yml": "jobs:\n  a:\n    runs-on: macos-26\n"})

    # Act / Assert
    with pytest.raises(pins.FreshnessError, match="no runs-on names"):
        pins.check_runner_labels(root, _fetch())


def test_main_prints_the_report_and_exits_0_when_every_pin_is_current(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    root = _repo(tmp_path)

    # Act
    code = pins.main([], root, _fetch())

    # Assert
    out = capsys.readouterr().out
    assert code == 0
    assert out.count("| current |") == 3


def test_main_exits_1_when_a_pin_is_behind(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Arrange
    root = _repo(tmp_path)

    # Act
    code = pins.main([], root, _fetch(actionlint="v1.9.0"))

    # Assert
    assert code == 1
    assert "| actionlint | `.mise.toml` | behind |" in capsys.readouterr().out


@pytest.mark.parametrize("broken", ["upstream", "pin file"])
def test_main_exits_2_when_a_check_cannot_run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], broken: str
) -> None:
    # Arrange
    root = _repo(tmp_path)
    fetch = _fetch(readme="# moved\n")
    if broken == "pin file":
        (root / ".mise.toml").unlink()
        fetch = _fetch()

    # Act
    code = pins.main([], root, fetch)

    # Assert
    captured = capsys.readouterr()
    assert (code, captured.out) == (2, "")
    assert captured.err.startswith("FAILED: ")


def test_the_script_rejects_arguments_with_exit_code_2() -> None:
    # Act
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "extra"],
        capture_output=True,
        text=True,
        env=apply_coverage_env(dict(os.environ)),
        timeout=30,
        check=False,
    )

    # Assert
    assert (proc.returncode, proc.stdout, proc.stderr) == (
        2,
        "",
        "usage: check-pin-freshness.py\n",
    )


@pytest.mark.parametrize(
    ("pattern", "path"),
    [
        (pins.ACTIONLINT_PIN, ".mise.toml"),
        (pins.UV_RANGE_PIN, "pyproject.toml"),
    ],
)
def test_this_repository_has_exactly_one_pin_for_each_pattern(
    pattern: pins.re.Pattern[str], path: str
) -> None:
    # Act
    match = pins.single_match(
        pattern, (REPO_ROOT / path).read_text(encoding="utf-8"), path
    )

    # Assert
    assert match.group(1)


def test_every_workflow_of_this_repository_names_an_ubuntu_label() -> None:
    # Arrange
    workflows = sorted((REPO_ROOT / ".github" / "workflows").glob("*.yml"))

    # Act
    unlabelled = [
        w.name
        for w in workflows
        if not pins.RUNS_ON_UBUNTU.search(w.read_text(encoding="utf-8"))
    ]

    # Assert
    assert unlabelled == []
