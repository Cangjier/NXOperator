from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class EmbossObjectTests(unittest.TestCase):
    def test_command_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_emboss", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.emboss import (
            EMBOSS_CONVEXITIES,
            EMBOSS_CURVE_RULES,
            EMBOSS_DRAFT_FROM,
            EMBOSS_DRAFT_METHODS,
            EMBOSS_ENDCAP_GEOMETRY,
            EMBOSS_ENDCAP_LOCATIONS,
            EMBOSS_ENTRY,
            EMBOSS_FACE_RULES,
            EMBOSS_FREE_EDGE_VECTORS,
            EMBOSS_GEAR_ITEMS,
            EMBOSS_GROUPS,
            EMBOSS_TITLE,
            EMBOSS_VECTOR_TYPES,
        )

        self.assertEqual(
            EMBOSS_GROUPS,
            ("Section", "Face to Emboss", "Emboss Direction", "End Cap",
             "Draft", "Free Edge Trimming", "Settings"),
        )
        self.assertEqual(
            EMBOSS_ENDCAP_GEOMETRY,
            ("Plane of Section", "Embossed Faces", "Datum Plane",
             "Selected Faces"),
        )
        self.assertEqual(EMBOSS_ENDCAP_LOCATIONS,
                         ("Offset", "Translate", "In Place"))
        self.assertEqual(
            EMBOSS_DRAFT_FROM,
            ("From End Cap", "From Embossed Faces", "From Selected Face",
             "From Selected Datum", "From Section", "None"),
        )
        self.assertEqual(EMBOSS_DRAFT_METHODS,
                         ("Isocline Draft", "True Draft", "Surface Draft"))
        self.assertEqual(EMBOSS_FREE_EDGE_VECTORS,
                         ("Draw Direction", "Normal to Surface",
                          "User Defined"))
        self.assertEqual(EMBOSS_CONVEXITIES,
                         ("Mixed", "Convex Pad", "Concave Pocket"))
        self.assertIn("Single Curve", EMBOSS_CURVE_RULES)
        self.assertIn("Connected Curves", EMBOSS_CURVE_RULES)
        self.assertIn("Infer Curves", EMBOSS_CURVE_RULES)
        self.assertEqual(
            EMBOSS_FACE_RULES,
            ("Single Face", "Tangent Faces", "Feature Faces", "Body Faces",
             "Region Faces"),
        )
        self.assertIn("Inferred Vector", EMBOSS_VECTOR_TYPES)
        self.assertIn("Face/Plane Normal", EMBOSS_VECTOR_TYPES)
        self.assertIn("Two Points", EMBOSS_VECTOR_TYPES)
        self.assertIn("Save Favorite As...", EMBOSS_GEAR_ITEMS)
        self.assertEqual(EMBOSS_TITLE, "Emboss")
        self.assertIn("Detail Feature", EMBOSS_ENTRY)

    def test_wrapper_classes_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            EmbossCheck,
            EmbossChoice,
            EmbossDialog,
            EmbossDialogOptions,
            EmbossDraft,
            EmbossEndCap,
            EmbossFavoriteDialog,
            EmbossFooter,
            EmbossFreeEdge,
            EmbossGroup,
            EmbossHud,
            EmbossMenu,
            EmbossSelection,
            EmbossSettings,
            EmbossValue,
            EmbossVectorDialog,
            EmbossVectorObject,
            EmbossVectorRow,
            EmbossVectorType,
        )

    def test_dialog_surface(self) -> None:
        import inspect

        from nxoperator.emboss import (
            EmbossDialog,
            EmbossEndCap,
            EmbossDraft,
            EmbossFreeEdge,
            EmbossSettings,
        )

        source = inspect.getsource(EmbossDialog)
        for name in ("open", "section", "face", "direction", "end_cap", "draft",
                     "free_edge", "settings", "preview", "footer",
                     "dialog_options", "group", "groups_state", "values",
                     "ok", "apply", "cancel", "alerts_text", "status_text"):
            self.assertIn(name, source)
        for cls, names in (
            (EmbossEndCap, ("geometry", "location", "distance", "datum_plane",
                            "faces")),
            (EmbossDraft, ("draft", "direction", "angle", "method", "face",
                           "datum")),
            (EmbossFreeEdge, ("vector", "user_defined")),
            (EmbossSettings, ("convexity", "approximate", "tolerance")),
        ):
            source = inspect.getsource(cls)
            for name in names:
                self.assertIn(name, source)


if __name__ == "__main__":
    unittest.main()
