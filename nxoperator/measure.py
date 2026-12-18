"""Pixel geometry of a captured screenshot, with no third-party dependency.

The operator can capture an NX dialog; measuring what the dialog looks like
(window width, row heights, the x of a label column) used to be a manual
inspection. ``read_png`` decodes the 8-bit PNG that the GDI capture path
produces (RGB / RGBA / grey / palette, non-interlaced), and ``row_runs`` /
``col_runs`` report the runs of dominant colour along rows or columns.
``find_color_box`` returns the bounding box of a colour — enough to read a
panel border, a selected-row fill or a button back to the pixel.

The codec mirrors ``nxoperator.png.encode_png`` (std-lib zlib only).
"""

from __future__ import annotations

import struct
import zlib
from pathlib import Path


class Image:
    """Decoded image: top-down 8-bit RGB plus width/height."""

    __slots__ = ("width", "height", "rgb")

    def __init__(self, width: int, height: int, rgb: bytes) -> None:
        if width <= 0 or height <= 0 or len(rgb) != width * height * 3:
            raise ValueError("invalid image dimensions or buffer")
        self.width = width
        self.height = height
        self.rgb = rgb

    def pixel(self, x: int, y: int) -> tuple[int, int, int]:
        if not (0 <= x < self.width and 0 <= y < self.height):
            raise IndexError("pixel out of range")
        i = (y * self.width + x) * 3
        return self.rgb[i], self.rgb[i + 1], self.rgb[i + 2]


def read_png(source: str | Path | bytes) -> Image:
    """Decode an 8-bit, non-interlaced PNG into an :class:`Image`."""
    data = source if isinstance(source, (bytes, bytearray)) else Path(source).read_bytes()
    if len(data) < 8 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos = 8
    width = height = bit_depth = color_type = None
    palette: bytes | None = None
    idat = bytearray()
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        kind = data[pos + 4:pos + 8]
        payload = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            width, height, bit_depth, color_type, _c, _f, interlace = struct.unpack(">IIBBBBB", payload)
            if interlace != 0:
                raise ValueError("interlaced PNG is not supported")
        elif kind == b"IDAT":
            idat.extend(payload)
        elif kind == b"PLTE":
            palette = payload
        elif kind == b"IEND":
            break
    if width is None or height is None or bit_depth != 8:
        raise ValueError("only 8-bit PNG is supported")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(color_type)
    if channels is None:
        raise ValueError(f"unsupported PNG colour type {color_type}")
    raw = zlib.decompress(bytes(idat))
    stride = width * channels
    out = bytearray(width * height * channels)
    previous = bytearray(stride)
    offset = 0
    for y in range(height):
        filter_type = raw[offset]
        offset += 1
        line = bytearray(raw[offset:offset + stride])
        offset += stride
        if filter_type == 1:
            for i in range(channels, stride):
                line[i] = (line[i] + line[i - channels]) & 0xFF
        elif filter_type == 2:
            for i in range(stride):
                line[i] = (line[i] + previous[i]) & 0xFF
        elif filter_type == 3:
            for i in range(stride):
                left = line[i - channels] if i >= channels else 0
                line[i] = (line[i] + ((left + previous[i]) >> 1)) & 0xFF
        elif filter_type == 4:
            for i in range(stride):
                left = line[i - channels] if i >= channels else 0
                up = previous[i]
                up_left = previous[i - channels] if i >= channels else 0
                estimate = left + up - up_left
                da, db, dc = abs(estimate - left), abs(estimate - up), abs(estimate - up_left)
                predictor = left if (da <= db and da <= dc) else (up if db <= dc else up_left)
                line[i] = (line[i] + predictor) & 0xFF
        elif filter_type != 0:
            raise ValueError(f"unsupported PNG filter {filter_type}")
        out[y * stride:(y + 1) * stride] = line
        previous = line

    rgb = bytearray(width * height * 3)
    if color_type == 2:
        rgb[:] = out
    elif color_type == 6:
        for i in range(width * height):
            rgb[i * 3:i * 3 + 3] = out[i * 4:i * 4 + 3]
    elif color_type == 0:
        for i in range(width * height):
            v = out[i]
            rgb[i * 3:i * 3 + 3] = bytes((v, v, v))
    elif color_type == 4:
        for i in range(width * height):
            v = out[i * 2]
            rgb[i * 3:i * 3 + 3] = bytes((v, v, v))
    else:  # palette
        if palette is None:
            raise ValueError("palette PNG without PLTE chunk")
        for i in range(width * height):
            j = out[i] * 3
            rgb[i * 3:i * 3 + 3] = palette[j:j + 3]
    return Image(width, height, bytes(rgb))


def _color_close(a: tuple[int, int, int], b: tuple[int, int, int], tolerance: int) -> bool:
    return abs(a[0] - b[0]) <= tolerance and abs(a[1] - b[1]) <= tolerance and abs(a[2] - b[2]) <= tolerance


def find_color_box(image: Image, color: tuple[int, int, int], tolerance: int = 8,
                   region: tuple[int, int, int, int] | None = None) -> tuple[int, int, int, int] | None:
    """Bounding box ``(x0, y0, x1, y1)`` (inclusive) of pixels close to ``color``."""
    x0, y0, w, h = region if region is not None else (0, 0, image.width, image.height)
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(image.width, x0 + w), min(image.height, y0 + h)
    left = top = None
    right = bottom = -1
    for y in range(y0, y1):
        row = y * image.width * 3
        for x in range(x0, x1):
            i = row + x * 3
            if (abs(image.rgb[i] - color[0]) <= tolerance
                    and abs(image.rgb[i + 1] - color[1]) <= tolerance
                    and abs(image.rgb[i + 2] - color[2]) <= tolerance):
                left = x if left is None else min(left, x)
                right = max(right, x)
                top = y if top is None else min(top, y)
                bottom = max(bottom, y)
    if left is None or top is None:
        return None
    return left, top, right, bottom


def _dominant(image: Image, xs: range, ys: range) -> tuple[int, int, int]:
    counts: dict[tuple[int, int, int], int] = {}
    rgb = image.rgb
    for y in ys:
        row = y * image.width * 3
        for x in xs:
            i = row + x * 3
            key = (rgb[i], rgb[i + 1], rgb[i + 2])
            counts[key] = counts.get(key, 0) + 1
    return max(counts.items(), key=lambda item: item[1])[0]


def row_runs(image: Image, region: tuple[int, int, int, int] | None = None) -> list[tuple[int, int, tuple[int, int, int]]]:
    """Runs of dominant colour along y, scanned over the region's full width.

    Each result is ``(y_start, y_end, rgb)`` with inclusive bounds. A run ends
    when the dominant colour of the row changes, which is how a panel border,
    a title bar and a group band appear in a screenshot.
    """
    x0, y0, w, h = region if region is not None else (0, 0, image.width, image.height)
    xs = range(max(0, x0), min(image.width, x0 + w))
    ys = range(max(0, y0), min(image.height, y0 + h))
    runs: list[tuple[int, int, tuple[int, int, int]]] = []
    for y in ys:
        color = _dominant(image, xs, range(y, y + 1))
        if runs and runs[-1][2] == color and runs[-1][1] == y - 1:
            runs[-1] = (runs[-1][0], y, color)
        else:
            runs.append((y, y, color))
    return runs


def col_runs(image: Image, region: tuple[int, int, int, int] | None = None) -> list[tuple[int, int, tuple[int, int, int]]]:
    """Runs of dominant colour along x, scanned over the region's full height."""
    x0, y0, w, h = region if region is not None else (0, 0, image.width, image.height)
    xs = range(max(0, x0), min(image.width, x0 + w))
    ys = range(max(0, y0), min(image.height, y0 + h))
    runs: list[tuple[int, int, tuple[int, int, int]]] = []
    for x in xs:
        color = _dominant(image, range(x, x + 1), ys)
        if runs and runs[-1][2] == color and runs[-1][1] == x - 1:
            runs[-1] = (runs[-1][0], x, color)
        else:
            runs.append((x, x, color))
    return runs
