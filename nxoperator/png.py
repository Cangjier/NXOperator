"""A small PNG encoder for the RGB buffers GDI returns.

Keeping this local avoids a Pillow dependency: the operator only needs to turn
a screenshot into a PNG file.
"""

from __future__ import annotations

import struct
import zlib


def _chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def encode_png(width: int, height: int, rgb: bytes) -> bytes:
    """Encode top-down 8-bit RGB into a PNG byte string."""
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive")
    if len(rgb) != width * height * 3:
        raise ValueError("rgb length does not match width*height*3")
    stride = width * 3
    raw = bytearray()
    for y in range(height):
        raw.append(0)  # filter type: none
        start = y * stride
        raw.extend(rgb[start:start + stride])
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", header)
        + _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
        + _chunk(b"IEND", b"")
    )


def read_png_size(data: bytes) -> tuple[int, int]:
    """Read width/height from a PNG header (used only for sanity checks)."""
    if len(data) < 24 or not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("not a PNG")
    width, height = struct.unpack(">II", data[16:24])
    return int(width), int(height)
