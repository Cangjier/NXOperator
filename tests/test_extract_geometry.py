from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class ExtractGeometryObjectTests(unittest.TestCase):
    def test_open_extract_geometry_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_extract_geometry", None)))

    def test_observed_constants(self) -> None:
        from nxoperator import (
            EXTRACT_GEOMETRY_BODY_RULES,
            EXTRACT_GEOMETRY_CURVE_RULES,
            EXTRACT_GEOMETRY_FACE_OPTIONS,
            EXTRACT_GEOMETRY_FEATURE_OPTIONS,
            EXTRACT_GEOMETRY_GEAR_ITEMS,
            EXTRACT_GEOMETRY_INPUT_CURVES,
            EXTRACT_GEOMETRY_JOIN_CURVES,
            EXTRACT_GEOMETRY_SHORTCUTS,
            EXTRACT_GEOMETRY_SURFACE_TYPES,
            EXTRACT_GEOMETRY_TITLE,
            EXTRACT_GEOMETRY_TYPES,
        )

        self.assertEqual(EXTRACT_GEOMETRY_TITLE, "Extract Geometry")
        self.assertEqual(
            EXTRACT_GEOMETRY_TYPES,
            ("Composite Curve", "Point", "Datum", "Sketch", "Face",
             "Region of Faces", "Body", "Mirror Body"))
        self.assertEqual(
            EXTRACT_GEOMETRY_SHORTCUTS,
            ("Composite Curve", "Point", "Datum", "Sketch", "Face"))
        self.assertEqual(
            EXTRACT_GEOMETRY_FACE_OPTIONS,
            ("Single Face", "Face and Adjacent Faces", "Body Faces",
             "Face Chain"))
        self.assertEqual(
            EXTRACT_GEOMETRY_SURFACE_TYPES,
            ("Same as Original", "Polynomial Cubic", "General B-surface"))
        self.assertEqual(
            EXTRACT_GEOMETRY_INPUT_CURVES, ("Keep", "Hide", "Delete"))
        self.assertEqual(
            EXTRACT_GEOMETRY_JOIN_CURVES,
            ("No", "Cubic", "General", "Quintic"))
        self.assertEqual(
            EXTRACT_GEOMETRY_FEATURE_OPTIONS,
            ("One Feature for All Bodies", "Separate Feature for Each Body"))
        self.assertEqual(
            EXTRACT_GEOMETRY_CURVE_RULES,
            ("Single Curve", "Connected Curves", "Tangent Curves",
             "Feature Curves", "Face Edges", "Feature Intersection Edges",
             "Sheet Edges"))
        self.assertEqual(
            EXTRACT_GEOMETRY_BODY_RULES,
            ("Single Body", "Feature Bodies", "Bodies in Group",
             "Tangent Sheet Bodies", "Adjacent Sheet Bodies",
             "Connected Sheet Bodies",
             "Sheet and Adjacent Sheet Bodies"))
        self.assertEqual(
            EXTRACT_GEOMETRY_GEAR_ITEMS,
            ("Extract Geometry (Less)", "Extract Geometry (More)",
             "Save Favorite", "Save Favorite As...", "Collapse Dialog",
             "Reset", "Help"))

    def test_classes_are_exported(self) -> None:
        from nxoperator import (
            ExtractGeometryBody,
            ExtractGeometryCheck,
            ExtractGeometryCurve,
            ExtractGeometryDatum,
            ExtractGeometryDialog,
            ExtractGeometryDialogOptions,
            ExtractGeometryFace,
            ExtractGeometryFold,
            ExtractGeometryHud,
            ExtractGeometryMirrorBody,
            ExtractGeometryPoint,
            ExtractGeometryRegion,
            ExtractGeometrySelection,
            ExtractGeometrySettings,
            ExtractGeometrySketch,
            ExtractGeometryType,
        )

        for cls in (ExtractGeometryBody, ExtractGeometryCurve,
                    ExtractGeometryDatum, ExtractGeometryDialog,
                    ExtractGeometryDialogOptions, ExtractGeometryFace,
                    ExtractGeometryFold, ExtractGeometryHud,
                    ExtractGeometryMirrorBody, ExtractGeometryPoint,
                    ExtractGeometryRegion, ExtractGeometrySelection,
                    ExtractGeometrySettings, ExtractGeometrySketch,
                    ExtractGeometryType, ExtractGeometryCheck):
            self.assertTrue(isinstance(cls, type))


if __name__ == "__main__":
    unittest.main()
