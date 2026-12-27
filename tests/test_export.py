from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class ExportObjectTests(unittest.TestCase):
    def test_open_hook_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_export", None)))

    def test_entries_are_complete(self) -> None:
        from nxoperator.export import EXPORT_DIALOG_TITLES, EXPORT_ENTRIES, EXPORT_PATH_LABELS

        self.assertEqual(len(EXPORT_ENTRIES), 24)
        self.assertEqual(EXPORT_ENTRIES[0][0], "part")
        self.assertEqual(EXPORT_ENTRIES[0][2], "Export Part")
        self.assertEqual(EXPORT_ENTRIES[17][0], "step")
        self.assertEqual(EXPORT_ENTRIES[17][2], "Export STEP File")
        self.assertEqual(EXPORT_ENTRIES[-1][0], "acis")
        self.assertEqual(EXPORT_ENTRIES[-1][2], "Export to ACIS Options")
        self.assertEqual(EXPORT_DIALOG_TITLES["stl"], "STL Export")
        self.assertEqual(EXPORT_DIALOG_TITLES["jt"], "Export JT")
        self.assertEqual(EXPORT_PATH_LABELS["step"], "STEP File")
        self.assertEqual(EXPORT_PATH_LABELS["jt"], "Output File")
        self.assertEqual(len({e[0] for e in EXPORT_ENTRIES}), 24)
        self.assertEqual(len({e[2] for e in EXPORT_ENTRIES}), 24)

    def test_menu_calibration_covers_all_entries(self) -> None:
        from nxoperator.export import EXPORT_MENU_LABELS, ExportMenu

        calibrated = set(ExportMenu.TOP_ITEMS) | set(ExportMenu.BOTTOM_ITEMS)
        self.assertEqual(calibrated, set(EXPORT_MENU_LABELS))
        self.assertEqual(len(ExportMenu.TOP_ITEMS), 15)
        self.assertEqual(len(ExportMenu.BOTTOM_ITEMS), 9)
        self.assertEqual(ExportMenu.FILE_TAB, (30, 47))
        self.assertEqual(ExportMenu.EXPORT_ENTRY, (56, 394))

    def test_classes_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            AcisExportDialog,
            AuthorHtmlDialog,
            CatiaV4ExportDialog,
            CatiaV5ExportDialog,
            CgmExportDialog,
            DxfDwgExportDialog,
            Exchange2dDialog,
            ExportDialog,
            ExportFormat,
            ExportMenu,
            ExportPathRow,
            ExportTabs,
            ExportWizardFooter,
            ExtendedRealityExportDialog,
            HealGeometryDialog,
            IfcExportDialog,
            IgesExportDialog,
            ImageExportDialog,
            JtExportDialog,
            ObjExportDialog,
            ParasolidExportDialog,
            PartExportDialog,
            PdfExportDialog,
            PolygonFileDialog,
            StepExportDialog,
            StlExportDialog,
            TechnicalDataPackageDialog,
            ThreeMfExportDialog,
            UserDefinedFeatureExportDialog,
            VrmlExportDialog,
        )

    def test_dialog_classes_match_keys(self) -> None:
        from nxoperator.export import EXPORT_DIALOG_CLASSES, EXPORT_ENTRIES

        self.assertEqual(set(EXPORT_DIALOG_CLASSES), {e[0] for e in EXPORT_ENTRIES})
        for key, cls in EXPORT_DIALOG_CLASSES.items():
            self.assertEqual(cls.KEY, key)
            self.assertTrue(cls.TITLE)


if __name__ == "__main__":
    unittest.main()
