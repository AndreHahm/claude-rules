from __future__ import annotations

import sys
from pathlib import Path

import pytest
from faker import Faker

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "hooks"))

from _lib.install_hints import InstallHint, apt, brew, release  # noqa: E402

fake = Faker()
Faker.seed(4411)


@pytest.mark.parametrize(
    ("platform", "expected"),
    [("darwin", "mac"), ("linux", "lin"), ("freebsd14", "lin")],
)
def test_the_hint_follows_the_platform(platform, expected):
    # Arrange
    hint = InstallHint(macos="mac", linux="lin")

    # Act
    result = hint.for_platform(platform)

    # Assert
    assert result == expected


def test_the_helpers_name_each_install_route():
    # Arrange
    name = fake.word()
    url = fake.url()

    # Act
    phrases = (apt(name), brew(name), release(url))

    # Assert
    assert phrases == (
        f"run `sudo apt install {name}` or the equivalent package of your distribution",
        f"run `brew install {name}`",
        f"install the release binary from {url}",
    )
