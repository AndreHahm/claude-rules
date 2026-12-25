from __future__ import annotations

from dataclasses import dataclass
from typing import Final

MACOS_PLATFORM: Final[str] = "darwin"


@dataclass(frozen=True, slots=True)
class InstallHint:
    macos: str
    linux: str

    def for_platform(self, platform: str) -> str:
        return self.macos if platform == MACOS_PLATFORM else self.linux


def apt(package: str) -> str:
    return f"run `sudo apt install {package}` or the equivalent package of your distribution"


def brew(formula: str) -> str:
    return f"run `brew install {formula}`"


def release(url: str) -> str:
    return f"install the release binary from {url}"
