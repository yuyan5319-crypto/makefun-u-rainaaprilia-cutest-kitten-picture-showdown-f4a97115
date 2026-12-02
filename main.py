#!/usr/bin/env python3
"""Blanket Peekaboo — Cutest Kitten Picture Showdown entry.

A tiny cream-white kitten with huge blue eyes peeks over a chunky-knit
blush-pink blanket, one paw on the edge, in warm morning sunlight, with
a sprig of lavender beside it. The picture was generated for this bounty
and ships with the repository as assets/kitten.png.

This program delivers that picture to the judge. It loads the shipped
file, proves it is a complete image inside the competition gate (a whole
PNG or JPEG, at most 1 MiB and 1024 by 1024 pixels), and writes it
unchanged to /output/entry.png. Only the Python standard library is
used, so the program runs in any sandbox with no network access and no
extra packages installed.
"""

import struct
import sys
from pathlib import Path

# The gate, from the competition rules.
BYTE_LIMIT = 1_048_576
SIDE_LIMIT = 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_SOI = b"\xff\xd8"
JPEG_EOI = b"\xff\xd9"


class GateError(Exception):
    """The shipped picture fails one of the competition's gates."""


def png_dimensions(blob):
    """Return (width, height) of a PNG blob, or None if it is not one.

    Also insists the file ends with a proper IEND chunk, so a truncated
    download cannot slip through as a whole picture.
    """
    if not blob.startswith(PNG_SIGNATURE) or len(blob) < 33:
        return None
    chunk_len, chunk_kind = struct.unpack(">I4s", blob[8:16])
    if chunk_kind != b"IHDR" or chunk_len != 13:
        return None
    width, height = struct.unpack(">II", blob[16:24])
    # The file must end with a proper IEND chunk: 4 zero length bytes,
    # the type "IEND", then a 4-byte CRC.
    if len(blob) < 12 or blob[-12:-8] != b"\x00\x00\x00\x00" or blob[-8:-4] != b"IEND":
        return None
    return width, height


def jpeg_dimensions(blob):
    """Return (width, height) of a JPEG blob, or None if it is not one.

    Walks the marker segments until a Start Of Frame marker gives the
    size, and requires the End Of Image marker at the tail.
    """
    if not blob.startswith(JPEG_SOI) or len(blob) < 4:
        return None
    pos = 2
    while pos + 9 <= len(blob):
        if blob[pos] != 0xFF:
            return None
        marker = blob[pos + 1]
        if marker in (0xD8, 0xD9):
            pos += 2
            continue
        if 0xD0 <= marker <= 0xD7 or marker == 0x01:
            pos += 2
            continue
        seg_len = struct.unpack(">H", blob[pos + 2:pos + 4])[0]
        if seg_len < 2 or pos + 2 + seg_len > len(blob):
            return None
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", blob[pos + 5:pos + 9])
            if not blob.rstrip().endswith(JPEG_EOI):
                return None
            return width, height
        pos += 2 + seg_len
    return None


def describe(blob):
    """Identify the image kind and size, or raise GateError."""
    for kind, reader in (("PNG", png_dimensions), ("JPEG", jpeg_dimensions)):
        size = reader(blob)
        if size is not None:
            return kind, size
    raise GateError("not a whole PNG or JPEG file")


def deliver():
    root = Path(__file__).resolve().parent
    source = root / "assets" / "kitten.png"
    blob = source.read_bytes()

    if len(blob) > BYTE_LIMIT:
        raise GateError(f"{len(blob)} bytes exceeds the {BYTE_LIMIT} byte limit")
    kind, (width, height) = describe(blob)
    if width > SIDE_LIMIT or height > SIDE_LIMIT:
        raise GateError(
            f"{width}x{height} exceeds the {SIDE_LIMIT}x{SIDE_LIMIT} limit"
        )

    out_dir = Path("/output")
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"
    target.write_bytes(blob)

    # Read it back and compare: the judge must see exactly the picture
    # that passed the checks above, byte for byte.
    if target.read_bytes() != blob:
        raise GateError("written file differs from the checked picture")

    print(f"wrote {target}: {kind} {width}x{height}, {len(blob)} bytes")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(deliver())
    except GateError as problem:
        print(f"gate fail: {problem}", file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError as problem:
        print(f"missing file: {problem}", file=sys.stderr)
        sys.exit(1)
