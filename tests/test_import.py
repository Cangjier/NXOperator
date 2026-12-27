from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class ImportObjectTests(unittest.TestCase):
    def test_open_hook_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_import", None)))

    def test_entries_are_complete(self) -> None:
        from nxoperator.nx_import import (
            IMPORT_DIALOG_TITLES,
            IMPORT_ENTRIES,
            IMPORT_PATH_LABELS,
            IMPORT_SOLVERS,
        )

        self.assertEqual(len(IMPORT_ENTRIES), 28)
        self.assertEqual(IMPORT_ENTRIES[0][0], "part")
        self.assertEqual(IMPORT_ENTRIES[0][2], "Import Part")
        self.assertEqual(IMPORT_ENTRIES[4][0], "dxfdwg")
        self.assertEqual(IMPORT_ENTRIES[4][2], "Import AutoCAD DXF/DWG File")
        self.assertEqual(IMPORT_ENTRIES[19][0], "step203")
        self.assertEqual(IMPORT_ENTRIES[20][0], "step214")
        self.assertEqual(IMPORT_ENTRIES[21][0], "step242")
        self.assertEqual(IMPORT_ENTRIES[22][2], "Import Steinbichler File")
        self.assertEqual(IMPORT_ENTRIES[-1][0], "simulation")
        self.assertEqual(IMPORT_ENTRIES[-1][2], "Import")
        self.assertEqual(IMPORT_DIALOG_TITLES["stl"], "STL Import")
        self.assertEqual(IMPORT_DIALOG_TITLES["cgm"], "Import CGM File")
        self.assertEqual(IMPORT_DIALOG_TITLES["acis"], "Import from ACIS Options")
        self.assertEqual(IMPORT_PATH_LABELS["step214"], "STEP214 File")
        self.assertEqual(IMPORT_PATH_LABELS["rhino"], "Input Rhino File")
        self.assertEqual(IMPORT_PATH_LABELS["dxfdwg"], "DXF/DWG File")
        self.assertEqual(len({e[0] for e in IMPORT_ENTRIES}), 28)
        self.assertEqual(len({e[2] for e in IMPORT_ENTRIES}), 28)
        self.assertEqual(len(IMPORT_SOLVERS), 11)
        self.assertIn("ANSYS", IMPORT_SOLVERS)

    def test_menu_calibration_covers_all_entries(self) -> None:
        from nxoperator.nx_import import IMPORT_MENU_LABELS, ImportMenu

        calibrated = set(ImportMenu.TOP_ITEMS) | set(ImportMenu.BOTTOM_ITEMS)
        self.assertEqual(calibrated, set(IMPORT_MENU_LABELS))
        self.assertEqual(len(ImportMenu.TOP_ITEMS), 15)
        self.assertEqual(len(ImportMenu.BOTTOM_ITEMS), 15)
        self.assertEqual(ImportMenu.FILE_TAB, (30, 47))
        self.assertEqual(ImportMenu.IMPORT_ENTRY, (52, 363))

    def test_classes_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            AcisImportDialog,
            AutoCadBlockImportDialog,
            CatiaV4ImportDialog,
            CatiaV5ImportDialog,
            CgmImportDialog,
            CreoImportDialog,
            DxfDwgImportDialog,
            G3dImportDialog,
            GeospatialImportDialog,
            IdeasSymbolImportDialog,
            IfcImportDialog,
            IgesImportDialog,
            ImportDialog,
            ImportFileNameRow,
            ImportFormat,
            ImportMenu,
            ImportPathRow,
            ImportRadioGroup,
            ImportTabs,
            ImportWizardFooter,
            InventorImportDialog,
            NativeFileImportDialog,
            ObjImportDialog,
            ParasolidImportDialog,
            PartImportDialog,
            PointsImportDialog,
            RevitImportDialog,
            RhinoImportDialog,
            SimulationImportDialog,
            SteinbichlerImportDialog,
            Step203ImportDialog,
            Step214ImportDialog,
            Step242ImportDialog,
            StlImportDialog,
            ThreeDxmlImportDialog,
            ThreeMfImportDialog,
            VrmlImportDialog,
        )

    def test_dialog_classes_match_keys(self) -> None:
        from nxoperator.nx_import import IMPORT_DIALOG_CLASSES, IMPORT_ENTRIES

        self.assertEqual(set(IMPORT_DIALOG_CLASSES), {e[0] for e in IMPORT_ENTRIES})
        for key, cls in IMPORT_DIALOG_CLASSES.items():
            self.assertEqual(cls.KEY, key)
            self.assertTrue(cls.TITLE)


if __name__ == "__main__":
    unittest.main()
