#!/usr/bin/env python3
"""Hamster vs. Croissant: The Wordless Rescue.

Writes the bundled wordless comedy illustration to /output/entry.png.

The picture tells the whole story without a single word: a tiny,
determined hamster leans back against a checkered-napkin harness,
straining to drag an enormous flaky croissant across a cozy kitchen
counter toward its burrow door -- a door the croissant could never
fit through. Crumbs, slide marks and flying sweat drops carry the
joke; there is no speech, caption or sound-effect lettering.

Before copying, the program checks the bundled image against the
gate with the standard library alone: a whole JPEG, exactly
1024 by 1024 pixels, at most 1 MiB.
"""

import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "entry.jpg")
DEST = "/output/entry.png"
MAX_BYTES = 1_048_576  # the gate's 1 MiB cap
WANT = (1024, 1024)

# JPEG markers that carry a frame header with the image dimensions.
_SOF_MARKERS = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
# Markers with no length field and no payload.
_STANDALONE = {0x01, 0xD8} | set(range(0xD0, 0xD8))


def jpeg_size(data: bytes) -> tuple[int, int]:
    """Return (width, height) parsed from a JPEG's frame header."""
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG (missing start-of-image marker)")
    if data[-2:] != b"\xff\xd9":
        raise ValueError("not a whole JPEG (missing end-of-image marker)")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError(f"corrupt JPEG segment at byte {pos}")
        marker = data[pos + 1]
        if marker in _STANDALONE:
            pos += 2
            continue
        (length,) = struct.unpack_from(">H", data, pos + 2)
        if length < 2 or pos + 2 + length > len(data):
            raise ValueError("corrupt JPEG segment length")
        if marker in _SOF_MARKERS:
            height, width = struct.unpack_from(">HH", data, pos + 5)
            return width, height
        if marker == 0xDA:  # start of scan: header ended, no frame found
            break
        pos += 2 + length
    raise ValueError("no JPEG frame header found")


def load_checked_image(path: str) -> bytes:
    """Read the bundled image and hold it to the gate's caps."""
    with open(path, "rb") as fh:
        data = fh.read()
    if not data:
        raise ValueError("bundled image is empty")
    if len(data) > MAX_BYTES:
        raise ValueError(f"bundled image is {len(data)} bytes, over 1 MiB")
    size = jpeg_size(data)
    if size != WANT:
        raise ValueError(f"bundled image is {size[0]}x{size[1]}, want 1024x1024")
    return data


def write_atomically(dest: str, data: bytes) -> None:
    """Write via a sibling temp file so /output never holds a partial image."""
    folder = os.path.dirname(dest)
    os.makedirs(folder, exist_ok=True)
    tmp = os.path.join(folder, ".entry.png.tmp")
    with open(tmp, "wb") as fh:
        fh.write(data)
    os.replace(tmp, dest)


def main() -> int:
    try:
        data = load_checked_image(SOURCE)
    except (OSError, ValueError) as exc:
        print(f"entry image check failed: {exc}", file=sys.stderr)
        return 1
    write_atomically(DEST, data)
    print(f"wrote {DEST}: 1024x1024 JPEG, {len(data)} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
