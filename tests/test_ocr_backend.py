from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class RapidOcrConversionTests(unittest.TestCase):
    def test_output_is_mapped_to_screen_pixel_boxes(self) -> None:
        from nxoperator import ocr_rapid

        class Result:
            def to_json(self):
                return [
                    {
                        "box": [[10.4, 20.2], [50.4, 20.2], [50.4, 40.8], [10.4, 40.8]],
                        "txt": "Linear",
                        "score": 0.97,
                    },
                    {
                        "box": [[0, 0], [1, 0], [1, 1], [0, 1]],
                        "txt": "   ",
                        "score": 0.1,
                    },
                ]

        class Engine:
            def __call__(self, image, **kwargs):
                self.image = image
                self.kwargs = kwargs
                return Result()

        engine = Engine()
        with patch.object(ocr_rapid, "_ENGINE", engine):
            lines = ocr_rapid.recognize("shot.png")
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0]["text"], "Linear")
        self.assertEqual(
            (lines[0]["x"], lines[0]["y"], lines[0]["width"], lines[0]["height"]),
            (10, 20, 40, 21),
        )
        self.assertAlmostEqual(lines[0]["score"], 0.97)

    def test_unavailable_reports_import_hint(self) -> None:
        from nxoperator import ocr_rapid

        with patch.object(ocr_rapid, "_ENGINE", None), \
                patch.object(ocr_rapid, "available", return_value=False):
            with self.assertRaises(ocr_rapid.RapidOcrUnavailable) as caught:
                ocr_rapid.recognize("shot.png")
        self.assertIn("rapidocr", str(caught.exception))
        self.assertIn("onnxruntime", str(caught.exception))


class OcrEngineTests(unittest.TestCase):
    def test_line_keeps_optional_confidence(self) -> None:
        from nxoperator import OcrLine

        line = OcrLine("Linear", 10, 20, 40, 21, 0.97)
        self.assertEqual(line.center, (30, 30))
        self.assertEqual(line.to_dict()["score"], 0.97)
        self.assertNotIn("score", OcrLine("Windows", 1, 2, 3, 4).to_dict())

    @unittest.skipUnless(os.name == "nt", "Win32 only")
    def test_auto_uses_rapid_when_available(self) -> None:
        from nxoperator import NXOperator

        with patch("nxoperator.ocr_rapid.available", return_value=True):
            op = NXOperator("Designcenter")
            self.assertEqual(op.ocr_engine, "auto")
            self.assertEqual(op._resolve_ocr_engine(), "rapid")
        with patch("nxoperator.ocr_rapid.available", return_value=False):
            self.assertEqual(op._resolve_ocr_engine(), "windows")

    @unittest.skipUnless(os.name == "nt", "Win32 only")
    def test_explicit_rapid_requires_backend(self) -> None:
        from nxoperator import NXOperator

        op = NXOperator("Designcenter", ocr_engine="rapid")
        with patch("nxoperator.ocr_rapid.available", return_value=False):
            with self.assertRaises(RuntimeError) as caught:
                op._resolve_ocr_engine()
        self.assertIn("rapidocr", str(caught.exception))
        with self.assertRaises(ValueError):
            NXOperator("Designcenter", ocr_engine="tesseract")


if __name__ == "__main__":
    unittest.main()
