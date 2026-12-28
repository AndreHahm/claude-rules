from __future__ import annotations

import os
import re
import shlex
import shutil
import struct
import subprocess
import tempfile
from dataclasses import dataclass

MARKER_HEX = "#FACC15"
MARKER_BGR = (0x15, 0xCC, 0xFA)
CHANNEL_TOLERANCE = 48
MIN_MARKER_PIXELS = 20
SAMPLE_WIDTH_PX = 360
SIPS_ENV = "CHANGE_MARKER_SIPS"
MAGICK_ENV = "CHANGE_MARKER_MAGICK"
SIPS_BINARY = "sips"
MAGICK_BINARIES = ("magick", "convert")
SIPS_NAME = "sips"
MAGICK_NAME = "ImageMagick"
DOWNSCALE_TIMEOUT_SECONDS = 30
NO_DOWNSCALER = (
    "no image downscaler found: install ImageMagick, which provides magick or "
    f"convert, or name one in {SIPS_ENV} or {MAGICK_ENV}"
)
BMP_HEADER_BYTES = 34
BMP_DEPTHS = frozenset({24, 32})
BMP_COMPRESSIONS = frozenset({0, 3})


@dataclass(frozen=True, slots=True)
class MarkerCount:
    pixels: int


@dataclass(frozen=True, slots=True)
class MarkerFailure:
    reason: str


@dataclass(frozen=True, slots=True)
class Downscaler:
    name: str
    argv: tuple[str, ...]


def _byte_range(center: int) -> bytes:
    low = max(0, center - CHANNEL_TOLERANCE)
    high = min(0xFF, center + CHANNEL_TOLERANCE)
    return b"[" + re.escape(bytes([low])) + b"-" + re.escape(bytes([high])) + b"]"


MARKER_PIXEL = re.compile(
    b"(?=" + b"".join(_byte_range(channel) for channel in MARKER_BGR) + b")",
    re.DOTALL,
)


def _layout(data: bytes) -> tuple[int, int, int, int] | MarkerFailure:
    if len(data) < BMP_HEADER_BYTES or data[:2] != b"BM":
        return MarkerFailure("the downscaled copy is not a BMP image")
    offset = struct.unpack("<I", data[10:14])[0]
    width, height, _, depth, compression = struct.unpack("<iiHHI", data[18:34])
    if depth not in BMP_DEPTHS or compression not in BMP_COMPRESSIONS or width <= 0:
        return MarkerFailure(
            f"unsupported BMP layout: {depth} bits, mode {compression}"
        )
    return offset, width, abs(height), depth // 8


def count_marker_pixels(data: bytes) -> MarkerCount | MarkerFailure:
    layout = _layout(data)
    if isinstance(layout, MarkerFailure):
        return layout
    offset, width, rows, size = layout
    stride = (width * size + 3) & ~3
    end = min(len(data), offset + stride * rows)
    found = 0
    for match in MARKER_PIXEL.finditer(data, offset, end):
        column = (match.start() - offset) % stride
        if column % size == 0 and column < width * size:
            found += 1
    return MarkerCount(found)


def _sips(prefix: list[str], path: str, target: str) -> Downscaler:
    return Downscaler(
        SIPS_NAME,
        (
            *prefix,
            "-s",
            "format",
            "bmp",
            "--resampleWidth",
            str(SAMPLE_WIDTH_PX),
            path,
            "--out",
            target,
        ),
    )


def _magick(prefix: list[str], path: str, target: str) -> Downscaler:
    return Downscaler(
        MAGICK_NAME,
        (
            *prefix,
            path,
            "-resize",
            f"{SAMPLE_WIDTH_PX}x",
            "-type",
            "TrueColor",
            f"BMP3:{target}",
        ),
    )


def _downscaler(path: str, target: str) -> Downscaler | None:
    sips = os.environ.get(SIPS_ENV)
    if sips:
        return _sips(shlex.split(sips), path, target)
    magick = os.environ.get(MAGICK_ENV)
    if magick:
        return _magick(shlex.split(magick), path, target)
    if shutil.which(SIPS_BINARY):
        return _sips([SIPS_BINARY], path, target)
    found = next((name for name in MAGICK_BINARIES if shutil.which(name)), None)
    return _magick([found], path, target) if found else None


def _downscale(tool: Downscaler) -> str | None:
    try:
        result = subprocess.run(
            tool.argv,
            capture_output=True,
            text=True,
            timeout=DOWNSCALE_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return f"cannot downscale with {tool.name}: {error}"
    if result.returncode != 0:
        return f"{tool.name} exited {result.returncode}: {result.stderr.strip()[:200]}"
    return None


def read_marker(path: str) -> MarkerCount | MarkerFailure:
    with tempfile.TemporaryDirectory(prefix="change-marker-") as scratch:
        target = os.path.join(scratch, "sample.bmp")
        tool = _downscaler(path, target)
        if tool is None:
            return MarkerFailure(NO_DOWNSCALER)
        failure = _downscale(tool)
        if failure is not None:
            return MarkerFailure(failure)
        try:
            with open(target, "rb") as handle:
                data = handle.read()
        except OSError as error:
            return MarkerFailure(
                f"{tool.name} wrote no image: {error.strerror or error}"
            )
    return count_marker_pixels(data)
