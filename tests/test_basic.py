from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.png import encode_png, read_png_size


class PngTests(unittest.TestCase):
    def test_round_trip_header(self) -> None:
        rgb = bytes([255, 0, 0, 0, 255, 0, 0, 0, 255, 255, 255, 255])
        data = encode_png(2, 2, rgb)
        self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(read_png_size(data), (2, 2))

    def test_rejects_wrong_buffer(self) -> None:
        with self.assertRaises(ValueError):
            encode_png(2, 2, b"\x00")


class MeasureTests(unittest.TestCase):
    def test_decode_and_runs(self) -> None:
        from nxoperator.measure import find_color_box, read_png, row_runs

        # 3x2: first row red, second row green.
        rgb = bytes([255, 0, 0] * 3 + [0, 255, 0] * 3)
        image = read_png(encode_png(3, 2, rgb))
        self.assertEqual((image.width, image.height), (3, 2))
        self.assertEqual(image.pixel(2, 0), (255, 0, 0))
        self.assertEqual(row_runs(image), [
            (0, 0, (255, 0, 0)),
            (1, 1, (0, 255, 0)),
        ])
        self.assertEqual(find_color_box(image, (0, 255, 0)), (0, 1, 2, 1))
        self.assertIsNone(find_color_box(image, (0, 0, 255)))

    def test_run_lengths_merge_identical_rows(self) -> None:
        from nxoperator.measure import read_png, row_runs

        rgb = bytes([10, 20, 30] * 2 + [200, 200, 200] * 2)
        image = read_png(encode_png(2, 2, rgb))
        self.assertEqual(row_runs(image), [
            (0, 0, (10, 20, 30)),
            (1, 1, (200, 200, 200)),
        ])


class RecorderTests(unittest.TestCase):
    def test_render_markdown_from_timeline(self) -> None:
        from nxoperator import render_markdown

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            timeline = root / "timeline.json"
            timeline.write_text(json.dumps({
                "title": "demo",
                "started": "2026-01-01 00:00:00",
                "steps": [
                    {"n": 1, "label": "新建", "note": "菜单操作", "image": "01-new.png"},
                    {"n": 2, "label": "草图", "note": "", "image": "02-sketch.png"},
                ],
            }, ensure_ascii=False), encoding="utf-8")
            output = root / "walkthrough.md"
            render_markdown(timeline, output)
            text = output.read_text(encoding="utf-8")
            self.assertIn("# demo", text)
            self.assertIn("![新建](01-new.png)", text)
            self.assertIn("## 2. 草图", text)


class QuickStartTests(unittest.TestCase):
    def test_quick_start_launches_then_creates_named_part(self) -> None:
        from nxoperator import NXOperator

        class Fake(NXOperator):
            def __init__(self) -> None:
                super().__init__("Designcenter")
                self.calls: list[tuple] = []

            def launch_designcenter(self, *, timeout: float = 180.0, shortcut=None):
                self.calls.append(("launch", timeout, shortcut))
                return object()

            def new_part(self, name: str, folder: str | None = None, *,
                         template: str = "Model", timeout: float = 120.0,
                         settle: float = 8.0):
                self.calls.append(("new_part", name, folder, timeout, settle))
                return "modeling-window"

        op = Fake()
        result = op.quick_start(
            "origin_feature", r"C:\ProgramData", launch_timeout=7,
            timeout=9, settle=1, shortcut=r"C:\Start\Designcenter.lnk",
        )
        self.assertEqual(result, "modeling-window")
        self.assertEqual(op.calls[0], ("launch", 7, r"C:\Start\Designcenter.lnk"))
        self.assertEqual(op.calls[1], ("new_part", "origin_feature", r"C:\ProgramData", 9, 1))


@unittest.skipUnless(os.name == "nt", "Win32 only")
class OcrLabelTests(unittest.TestCase):
    def test_label_normalisation(self) -> None:
        from nxoperator import NXOperator

        self.assertEqual(NXOperator._ocr_key("Boolea n"), "boolean")
        self.assertEqual(NXOperator._ocr_key("Diameter"), "diameter")

    def test_find_ocr_line_and_number_field(self) -> None:
        from nxoperator import NXOperator, OcrLine

        class Fake(NXOperator):
            def __init__(self, lines):
                super().__init__()
                self.lines = lines
                self.events = []

            def ocr(self, **kwargs):
                return list(self.lines)

            def double_click(self, x, y):
                self.events.append(("double", x, y))

            def type_text(self, text):
                self.events.append(("type", text))

            def chord(self, keys, *, settle=0.05):
                self.events.append(("chord", keys))

            def wait(self, seconds):
                self.events.append(("wait", round(seconds, 2)))

        lines = [
            OcrLine("Axis, Diameter, a nd Height", 444, 285, 154, 14),
            OcrLine("Diameter", 420, 460, 52, 10),
            OcrLine("Boolea n", 420, 555, 47, 10),
        ]
        op = Fake(lines)
        self.assertEqual(op.find_ocr_line("Boolean").text, "Boolea n")
        self.assertEqual(op.find_ocr_line("diameter").center, (446, 465))
        label = op.set_number_field("Diameter", 72)
        self.assertEqual(label.text, "Diameter")
        self.assertEqual(op.events[0], ("double", 617, 465))
        self.assertIn(("type", "72"), op.events)
        self.assertIn(("chord", "enter"), op.events)
        with self.assertRaises(LookupError):
            op.find_ocr_line("Radius")


@unittest.skipUnless(os.name == "nt", "Win32 only")
class InputTests(unittest.TestCase):
    def test_chord_tokens(self) -> None:
        from nxoperator.input import _resolve_key

        self.assertEqual(_resolve_key("enter")[0], 0x0D)
        self.assertEqual(_resolve_key("space")[0], 0x20)
        self.assertEqual(_resolve_key("f12")[0], 0x7B)
        self.assertGreater(_resolve_key("a")[0], 0)

    def test_windows_enumeration(self) -> None:
        from nxoperator import windows

        found = windows()
        self.assertIsInstance(found, list)
        for window in found:
            self.assertTrue(window.handle)
            self.assertGreaterEqual(window.rect.width, 1)


if __name__ == "__main__":
    unittest.main()
