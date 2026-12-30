#!/usr/bin/env python3
"""Report the pins that no Dependabot ecosystem keeps current.

Three pins have no Dependabot ecosystem: the actionlint version in
.mise.toml, the uv range in the required-version of pyproject.toml, and the
Ubuntu runner label in every workflow's runs-on. This script compares each
with its upstream and prints a Markdown report.

Exit code 0 means every pin is current and 3 means at least one is behind.
2 means an upstream or a pin could not be read, so the check failed closed.
Any other code is a crash, which a caller must treat as a failure too.
"""

from __future__ import annotations

import http.client
import json
import os
import re
import ssl
import sys
import urllib.parse
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

ACTIONLINT_RELEASE_URL = "https://api.github.com/repos/rhysd/actionlint/releases/latest"
UV_PYPI_URL = "https://pypi.org/pypi/uv/json"
RUNNER_IMAGES_README_URL = (
    "https://raw.githubusercontent.com/actions/runner-images/main/README.md"
)

ACTIONLINT_PIN = re.compile(r'^"aqua:rhysd/actionlint" = "(\d+\.\d+\.\d+)"$', re.M)
UV_RANGE_PIN = re.compile(
    r'^required-version = ">=(\d+\.\d+\.\d+),<(\d+\.\d+\.\d+)"$', re.M
)
RUNS_ON_UBUNTU = re.compile(
    r"^\s*runs-on:\s*([\"']?)ubuntu-(?P<year>\d\d)\.(?P<month>\d\d)\1\s*(?:#.*)?$",
    re.M,
)
SEMVER = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")
LTS_LABEL = re.compile(r"`ubuntu-(\d\d)\.04`")

Fetch = Callable[[str], str]


class FreshnessError(Exception):
    """A pin or an upstream could not be read."""


@dataclass(frozen=True)
class Result:
    name: str
    location: str
    current: bool
    detail: str


def version_tuple(text: str) -> tuple[int, int, int]:
    match = SEMVER.match(text.strip())
    if match is None:
        raise FreshnessError(f"not an X.Y.Z version: {text!r}")
    major, minor, patch = (int(part) for part in match.groups())
    return major, minor, patch


def single_match(pattern: re.Pattern[str], text: str, where: str) -> re.Match[str]:
    matches = list(pattern.finditer(text))
    if len(matches) != 1:
        raise FreshnessError(f"{where}: expected one pin, found {len(matches)}")
    return matches[0]


def https_target(url: str) -> tuple[str, str]:
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or not parts.path:
        raise FreshnessError(f"only https URLs with a path are fetched, not {url}")
    target = f"{parts.path}?{parts.query}" if parts.query else parts.path
    return parts.hostname, target


def request_headers(hostname: str) -> dict[str, str]:
    headers = {"Accept": "application/json", "User-Agent": "pin-freshness-check"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and hostname == "api.github.com":
        headers["Authorization"] = f"Bearer {token}"
    return headers


def http_fetch(url: str) -> str:
    hostname, target = https_target(url)
    connection = http.client.HTTPSConnection(  # nosemgrep: python.lang.security.audit.httpsconnection-detected.httpsconnection-detected
        hostname, timeout=30, context=ssl.create_default_context()
    )
    try:
        connection.request("GET", target, headers=request_headers(hostname))
        response = connection.getresponse()
        body = response.read()
        if response.status != 200:
            raise FreshnessError(f"{url} answered HTTP {response.status}")
        return body.decode("utf-8")
    except (OSError, http.client.HTTPException, UnicodeDecodeError) as error:
        raise FreshnessError(f"cannot fetch {url}: {error}") from error
    finally:
        connection.close()


def fetch_json_field(fetch: Fetch, url: str, *path: str) -> str:
    try:
        value: object = json.loads(fetch(url))
    except json.JSONDecodeError as error:
        raise FreshnessError(f"{url} returned no JSON: {error}") from error
    for key in path:
        value = value.get(key) if isinstance(value, dict) else None
    if not isinstance(value, str):
        raise FreshnessError(f"{url} has no {'.'.join(path)} string")
    return value


def check_actionlint(root: Path, fetch: Fetch) -> Result:
    location = ".mise.toml"
    pinned = single_match(
        ACTIONLINT_PIN, (root / location).read_text(encoding="utf-8"), location
    ).group(1)
    latest = fetch_json_field(fetch, ACTIONLINT_RELEASE_URL, "tag_name").lstrip("v")
    if version_tuple(latest) <= version_tuple(pinned):
        return Result("actionlint", location, True, f"{pinned} is the latest release")
    return Result(
        "actionlint", location, False, f"pinned {pinned}, latest release {latest}"
    )


def check_uv_range(root: Path, fetch: Fetch) -> Result:
    location = "pyproject.toml"
    floor, ceiling = single_match(
        UV_RANGE_PIN, (root / location).read_text(encoding="utf-8"), location
    ).groups()
    latest = fetch_json_field(fetch, UV_PYPI_URL, "info", "version")
    major, minor, _ = version_tuple(latest)
    if version_tuple(latest) < version_tuple(ceiling):
        return Result(
            "uv",
            location,
            True,
            f"latest release {latest} is inside >={floor},<{ceiling}",
        )
    return Result(
        "uv",
        location,
        False,
        f"latest release {latest} reaches the ceiling of >={floor},<{ceiling}; "
        f"review it, then widen the range to >={floor},<{major}.{minor + 1}.0",
    )


def newest_lts_label(readme: str) -> tuple[int, int]:
    _, found, rest = readme.partition("## Available Images")
    if not found:
        raise FreshnessError("runner-images README has no Available Images section")
    table = rest.split("\n## ", 1)[0]
    years = [
        int(year)
        for row in table.splitlines()
        if row.startswith("|") and "beta" not in row.lower()
        for year in LTS_LABEL.findall(row)
        if int(year) % 2 == 0
    ]
    if not years:
        raise FreshnessError("runner-images README lists no GA Ubuntu LTS label")
    return max(years), 4


def check_runner_labels(root: Path, fetch: Fetch) -> Result:
    location = ".github/workflows"
    newest = newest_lts_label(fetch(RUNNER_IMAGES_README_URL))
    newest_label = f"ubuntu-{newest[0]}.{newest[1]:02d}"
    used: dict[str, tuple[int, int]] = {}
    workflows = [*(root / location).glob("*.yml"), *(root / location).glob("*.yaml")]
    for workflow in sorted(workflows):
        text = workflow.read_text(encoding="utf-8")
        labels = [
            (int(match.group("year")), int(match.group("month")))
            for match in RUNS_ON_UBUNTU.finditer(text)
        ]
        if labels:
            used[f"{location}/{workflow.name}"] = min(labels)
    if not used:
        raise FreshnessError(f"{location}: no runs-on names an ubuntu-YY.MM label")
    behind = sorted(name for name, label in used.items() if label < newest)
    if not behind:
        return Result(
            "runner label", location, True, f"every workflow runs on {newest_label}"
        )
    return Result(
        "runner label",
        location,
        False,
        f"newest GA Ubuntu LTS is {newest_label}; behind: {', '.join(behind)}",
    )


CHECKS = (check_actionlint, check_uv_range, check_runner_labels)


def report(results: list[Result]) -> str:
    lines = [
        "Pins that no Dependabot ecosystem covers, compared with their upstream.",
        "",
        "| Pin | File | State | Detail |",
        "|:----|:-----|:------|:-------|",
    ]
    lines += [
        f"| {r.name} | `{r.location}` | {'current' if r.current else 'behind'} "
        f"| {r.detail} |"
        for r in results
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str], root: Path = REPO_ROOT, fetch: Fetch = http_fetch) -> int:
    if argv:
        print("usage: check-pin-freshness.py", file=sys.stderr)
        return 2
    try:
        results = [check(root, fetch) for check in CHECKS]
    except (FreshnessError, OSError) as error:
        print(f"FAILED: {error}", file=sys.stderr)
        return 2
    sys.stdout.write(report(results))
    return 0 if all(r.current for r in results) else 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
