"""Offline tests for the NX 2606 Part Navigator detail objects (nx-must #1033).

Covers History Modeling Mode (mode switch + warning dialog) and Model Views
(expand, node menu, Filter submenu, Add View, view menus/actions, dialogs).
"""

from __future__ import annotations

import unittest

from nxoperator.part_navigator import (
    EXPLICIT_SORT_ORDER_TITLE,
    MODELING_MODE_DIALOG_TITLE,
    MODELING_MODE_MENU,
    MODEL_VIEW_NONWORK_STANDARD_MENU,
    MODEL_VIEW_NONWORK_USER_MENU,
    MODEL_VIEW_PROPERTIES_TITLE,
    MODEL_VIEW_STANDARD_NAMES,
    MODEL_VIEW_WORK_MENU,
    MODEL_VIEWS_FILTER_MENU,
    MODEL_VIEWS_MENU,
    VISUALIZATION_PREFERENCES_TITLE,
    ExplicitSortOrderDialog,
    ModelViewPropertiesDialog,
    ModelViewRow,
    ModelViews,
    ModelingModeDialog,
    PartNavigator,
    ViewSetDialog,
    VisualizationPreferencesDialog,
)


class _Rect:
    x, y, width, height = -8, -8, 1848, 994


class _Window:
    title = "Designcenter Modeling"
    rect = _Rect()

    def focus(self, settle=0.25):
        return True


class _DialogWindow:
    def __init__(self, title):
        self.title = title
        self.rect = _Rect()

    def focus(self, settle=0.25):
        return True


class _Line:
    def __init__(self, text, x=0, y=0, width=100, height=18):
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    @property
    def center(self):
        return self.x + self.width // 2, self.y + self.height // 2


def _menu(text, y, x=160):
    return _Line(text, x, y, max(50, len(text) * 7), 18)


MODE_MENU = [
    _menu("History Modeling Mode", 251),
    _menu("History-Free Modeling Mode", 275),
]
NODE_MENU = [
    _menu("Filter", 277),
    _menu("Add View", 310),
    _menu("Add View Set...", 334),
    _menu("Visualization Preferences...", 366),
    _menu("Explicit Sort Order...", 400),
]
FILTER_SUB = [
    _Line("Remove Item", 375, 284, 90, 16),
    _Line("Remove All But Item", 395, 308, 130, 16),
    _Line("Remove Non-Displayed", 403, 341, 140, 16),
    _Line("Remove Displayed", 389, 365, 125, 16),
    _Line("Remove Canned", 384, 389, 95, 16),
]
VIEW_MENU = [
    _menu("Save", 330),
    _menu("Reset Orientation", 354),
    _menu("Make Work View", 378),
    _menu("Copy", 402),
    _menu("Paste", 426),
    _menu("Delete", 450),
    _menu("Rename", 474),
    _menu("Properties", 498),
]
PANEL_LINES = [
    _Line("Name", 1257, 43, 40, 16),
    _Line("SET_1", 1419, 43, 40, 16),
    _Line("Base View", 1270, 72, 70, 16),
    _Line("Top", 1482, 73, 30, 16),
    _Line("Add Views", 1278, 98, 70, 16),
    _Line("Front", 1300, 130, 40, 16),
    _Line("OK", 1356, 400, 24, 16),
    _Line("Apply", 1434, 400, 36, 16),
    _Line("Cancel", 1507, 400, 40, 16),
]
MODE_DIALOG_LINES = [
    _Line("Modeling Mode", 740, 435, 100, 16),
    _Line("Changing to the history-free mode will remove parameters", 760, 460, 300, 16),
    _Line("from features in the model. Do you want to continue?", 760, 476, 300, 16),
    _Line("Yes", 758, 539, 30, 16),
    _Line("No", 1073, 538, 24, 16),
]
VIEW_PROPS_LINES = [
    _Line("Modeling View Properties", 1270, 10, 170, 18),
    _Line("Attributes", 1279, 46, 70, 16),
    _Line("General", 1345, 48, 50, 16),
    _Line("Interaction Method", 1309, 108, 110, 16),
    _Line("Traditional", 1799, 108, 60, 16),
    _Line("Model View Proxy", 1335, 241, 100, 16),
    _Line("Add New Attribute", 1308, 790, 110, 16),
    _Line("OK", 1735, 887, 24, 16),
    _Line("Apply", 1808, 889, 36, 16),
    _Line("Cancel", 1782, 900, 40, 16),
]
SORT_LINES = [
    _Line("Explicit Sort Order", 1252, 5, 150, 16),
    _Line("Model Views", 1290, 34, 80, 16),
    _Line("Current", 1279, 74, 50, 16),
    _Line("Saved", 1331, 75, 40, 16),
    _Line("Name", 1269, 307, 40, 16),
    _Line("NewOrder#1", 1334, 307, 70, 16),
    _Line("Close", 1502, 380, 36, 16),
]
VIS_LINES = [
    _Line("Visualization Preferences", 1290, 10, 160, 16),
    _Line("Display", 1303, 92, 50, 16),
    _Line("View Scope", 1473, 105, 70, 16),
    _Line("Work View", 1708, 105, 60, 16),
    _Line("Hidden Edges", 1482, 238, 80, 16),
    _Line("Invisible", 1700, 238, 50, 16),
    _Line("OK", 1636, 572, 24, 16),
    _Line("Apply", 1709, 573, 36, 16),
    _Line("Cancel", 1782, 572, 40, 16),
]


class _FakeOp:
    def __init__(self):
        self.target = _Window()
        self.clicks = []
        self.right_clicks = []
        self.doubles = []
        self.chords = []
        self.typed = []
        self.waits = 0
        self.mode = "History"
        self.menu = None
        self.menu_target = None
        self.submenu = False
        self.panel = False
        self.dialog = None
        self.views = [(name, name == "Isometric") for name in MODEL_VIEW_STANDARD_NAMES]
        self.copied = None
        self.renaming = None
        self.actions = []

    # ------------------------------------------------------------ observation
    def _tree(self):
        top = "History-Free Modeling Mode" if self.mode == "History-Free" else "History Modeling Mode"
        lines = [
            _Line("Part Navigator", 48, 190, 110, 20),
            _Line("Name", 56, 214, 40, 16),
            _Line(top, 96, 240, 150, 18),
            _Line("Model Views", 96, 262, 80, 18),
        ]
        y = 282
        for name, work in self.views:
            text = '"%s"%s' % (name, " (Work)" if work else "")
            lines.append(_Line(text, 100, y, 120, 18))
            y += 20
        lines += [
            _Line("Cameras", 96, y, 60, 18),
            _Line("Model History", 96, y + 20, 90, 18),
            _Line("Cylinder (1)", 120, y + 40, 80, 18),
        ]
        return lines

    def ocr(self, window=None, full_screen=False, region=None, **kwargs):
        if window is not None:
            title = getattr(window, "title", "")
            if title == MODELING_MODE_DIALOG_TITLE:
                return list(MODE_DIALOG_LINES)
            if title == MODEL_VIEW_PROPERTIES_TITLE:
                return list(VIEW_PROPS_LINES)
            if title == EXPLICIT_SORT_ORDER_TITLE:
                return list(SORT_LINES)
            if title == VISUALIZATION_PREFERENCES_TITLE:
                return list(VIS_LINES)
            return []
        lines = self._tree()
        if self.menu == "mode":
            lines += MODE_MENU
        elif self.menu == "modelviews":
            lines += NODE_MENU
        elif self.menu == "view":
            lines += VIEW_MENU
        if self.submenu:
            lines += FILTER_SUB
        if self.panel:
            lines += PANEL_LINES
        return lines

    def find_window(self, title, timeout=0.0, exact=False):
        if self.dialog == title:
            return _DialogWindow(title)
        raise LookupError(title)

    # --------------------------------------------------------------- actions
    def _hit(self, x, y):
        for line in self.ocr(full_screen=True):
            if line.x <= x <= line.x + line.width and line.y <= y <= line.y + line.height:
                return line
        return None

    def _view_name_at(self, y):
        for index, (name, work) in enumerate(self.views):
            if abs((282 + index * 20 + 9) - y) <= 12:
                return name
        return None

    def click(self, x, y, **kwargs):
        button = kwargs.get("button", "left")
        self.clicks.append((x, y, button))
        if button == "right":
            return
        def hit(lines):
            for line in lines:
                if line.x <= x <= line.x + line.width and line.y <= y <= line.y + line.height:
                    return line
            return None
        if self.dialog is not None:
            dialog_lines = {
                MODELING_MODE_DIALOG_TITLE: MODE_DIALOG_LINES,
                MODEL_VIEW_PROPERTIES_TITLE: VIEW_PROPS_LINES,
                EXPLICIT_SORT_ORDER_TITLE: SORT_LINES,
                VISUALIZATION_PREFERENCES_TITLE: VIS_LINES,
            }.get(self.dialog, [])
            line = hit(dialog_lines)
            if line is not None:
                if self.dialog == MODELING_MODE_DIALOG_TITLE and line.text in ("Yes", "No"):
                    if line.text == "Yes":
                        self.mode = self.pending_mode
                    self.actions.append("mode:" + line.text)
                    self.dialog = None
                elif line.text in ("OK", "Apply", "Cancel", "Close"):
                    self.actions.append(self.dialog + ":" + line.text)
                    self.dialog = None
            return
        if self.panel:
            line = hit(PANEL_LINES)
            if line is not None:
                label = line.text
                if label == "Cancel":
                    self.panel = False
                elif label in ("OK", "Apply"):
                    self.actions.append("viewset:" + label)
                    self.panel = False
            return
        candidates = []
        if self.menu == "mode":
            candidates += MODE_MENU
        elif self.menu == "modelviews":
            candidates += NODE_MENU
        elif self.menu == "view":
            candidates += VIEW_MENU
        if self.submenu:
            candidates += FILTER_SUB
        hit = hit(candidates)
        if hit is None:
            return
        label = hit.text
        self.clicks.append(("menu:" + label, 0, "left"))
        if label == "Filter":
            self.submenu = True
            return
        if label in ("History Modeling Mode", "History-Free Modeling Mode"):
            self.dialog = MODELING_MODE_DIALOG_TITLE
            self.pending_mode = "History-Free" if label.startswith("History-Free") else "History"
            self.menu = None
            return
        if label == "Add View":
            base = next((n for n, w in self.views if w), "Isometric")
            n = 1
            while "%s#%d" % (base, n) in [name for name, _ in self.views]:
                n += 1
            self.views = [(name, False) for name, _ in self.views]
            self.views.append(("%s#%d" % (base, n), True))
            self.actions.append("add-view")
            self.menu = None
            return
        if label == "Add View Set...":
            self.panel = True
            self.menu = None
            return
        if label == "Visualization Preferences...":
            self.dialog = VISUALIZATION_PREFERENCES_TITLE
            self.menu = None
            return
        if label == "Explicit Sort Order...":
            self.dialog = EXPLICIT_SORT_ORDER_TITLE
            self.menu = None
            return
        if label == "Remove Canned":
            self.views = [(name, work) for name, work in self.views if name not in MODEL_VIEW_STANDARD_NAMES]
            self.submenu = False
            return
        if label == "Make Work View":
            target = self.menu_target
            self.views = [(name, name == target) for name, _ in self.views]
            self.actions.append("make-work:" + str(target))
            self.menu = None
            return
        if label == "Delete":
            target = self.menu_target
            self.views = [(name, work) for name, work in self.views if name != target]
            self.actions.append("delete:" + str(target))
            self.menu = None
            return
        if label == "Rename":
            self.renaming = self.menu_target
            self.menu = None
            return
        if label in ("Save", "Reset Orientation", "Copy", "Paste", "Properties"):
            self.actions.append(label + ":" + str(self.menu_target))
            if label == "Copy":
                self.copied = self.menu_target
            if label == "Properties":
                self.dialog = MODEL_VIEW_PROPERTIES_TITLE
            self.menu = None
            return

    def right_click(self, x, y, **kwargs):
        self.right_clicks.append((x, y))
        self.submenu = False
        self.menu_target = None
        if y < 258:
            self.menu = "mode"
        elif y < 282:
            self.menu = "modelviews"
        else:
            self.menu = "view"
            self.menu_target = self._view_name_at(y)

    def double_click(self, x, y):
        self.doubles.append((x, y))
        name = self._view_name_at(y)
        if name is not None:
            self.views = [(n, n == name) for n, _ in self.views]

    def chord(self, keys, **kwargs):
        self.chords.append(keys)
        if keys in ("esc", "escape"):
            if self.dialog is not None:
                self.dialog = None
            elif self.submenu:
                self.submenu = False
            else:
                self.menu = None
        if self.renaming and keys == "enter":
            old = self.renaming
            new = self.typed[-1] if self.typed else old
            self.views = [(new if name == old else name, work) for name, work in self.views]
            self.actions.append("rename:%s->%s" % (old, new))
            self.renaming = None

    def type_text(self, text, **kwargs):
        self.typed.append(text)

    def wait(self, seconds):
        self.waits += 1

    def focus(self):
        return self.target


class PartNavigatorDetailTests(unittest.TestCase):
    def test_catalogs(self):
        self.assertEqual(MODELING_MODE_MENU,
                         ("History Modeling Mode", "History-Free Modeling Mode"))
        self.assertEqual(MODEL_VIEW_STANDARD_NAMES,
                         ("Back", "Bottom", "Front", "Isometric",
                          "Left", "Right", "Top", "Trimetric"))
        self.assertIn("Add View", MODEL_VIEWS_MENU)
        self.assertIn("Add View Set...", MODEL_VIEWS_MENU)
        self.assertIn("Filter", MODEL_VIEWS_MENU)
        self.assertEqual(MODEL_VIEWS_FILTER_MENU[-1], "Remove Canned")
        self.assertEqual(MODEL_VIEW_WORK_MENU[0], "Save")
        self.assertIn("Reset Orientation", MODEL_VIEW_WORK_MENU)
        self.assertIn("Make Work View", MODEL_VIEW_NONWORK_STANDARD_MENU)
        self.assertIn("Delete", MODEL_VIEW_NONWORK_USER_MENU)
        self.assertIn("Rename", MODEL_VIEW_NONWORK_USER_MENU)

    def test_modeling_mode_node(self):
        op = _FakeOp()
        nav = PartNavigator(op)
        self.assertEqual(nav.modeling_mode(), "History")
        self.assertFalse(nav.is_history_free())
        self.assertEqual(nav.modeling_mode_menu(),
                         ["History Modeling Mode", "History-Free Modeling Mode"])

    def test_switch_to_history_free_and_back(self):
        op = _FakeOp()
        nav = PartNavigator(op)
        text = nav.set_modeling_mode("History-Free")
        self.assertIn("remove parameters", text)
        self.assertEqual(op.mode, "History-Free")
        self.assertEqual(nav.modeling_mode(), "History-Free")
        self.assertTrue(nav.is_history_free())
        text = nav.set_modeling_mode("History", confirm=True)
        self.assertIn("Modeling Mode", text)
        self.assertEqual(op.mode, "History")
        # already in the requested mode -> no dialog
        self.assertEqual(nav.set_modeling_mode("History"), "")
        # declining answers No and leaves the mode alone
        text = nav.set_modeling_mode("History-Free", confirm=False)
        self.assertIn("remove parameters", text)
        self.assertEqual(op.mode, "History")
        self.assertIn("mode:No", op.actions)

    def test_model_views_rows(self):
        op = _FakeOp()
        mv = PartNavigator(op).model_views()
        self.assertIsInstance(mv, ModelViews)
        rows = mv.rows()
        names = [row.name for row in rows]
        self.assertEqual(names, list(MODEL_VIEW_STANDARD_NAMES))
        self.assertTrue(all(row.kind == "view" for row in rows))
        self.assertEqual(mv.work_view().name, "Isometric")
        self.assertTrue(mv.view("Front").is_standard)
        self.assertEqual(mv.names()[0], "Back")

    def test_node_menu_and_filter_menu(self):
        op = _FakeOp()
        mv = PartNavigator(op).model_views()
        items = mv.menu()
        for label in ("Filter", "Add View", "Add View Set...",
                      "Visualization Preferences...", "Explicit Sort Order..."):
            self.assertIn(label, items)
        items = mv.filter_menu()
        for label in MODEL_VIEWS_FILTER_MENU:
            self.assertIn(label, items)

    def test_add_view_and_filter(self):
        op = _FakeOp()
        mv = PartNavigator(op).model_views()
        row = mv.add_view()
        self.assertIsInstance(row, ModelViewRow)
        self.assertEqual(row.name, "Isometric#1")
        self.assertTrue(row.is_work)
        self.assertTrue(row.is_user)
        # work view is no longer Isometric
        self.assertEqual(mv.work_view().name, "Isometric#1")
        mv.apply_filter("Remove Canned")
        self.assertFalse([row for row in mv.rows()
                          if row.name in MODEL_VIEW_STANDARD_NAMES])
        self.assertIn("Isometric#1", mv.names())

    def test_view_menu_and_actions(self):
        op = _FakeOp()
        mv = PartNavigator(op).model_views()
        items = mv.view_menu("Back")
        for label in ("Make Work View", "Copy", "Paste", "Delete", "Rename", "Properties"):
            self.assertIn(label, items)
        mv.double_click("Front")
        self.assertEqual(mv.work_view().name, "Front")
        mv .save("Front")
        mv.reset_orientation("Front")
        mv.copy("Front")
        self.assertEqual(op.copied, "Front")
        mv.make_work_view("Isometric")
        self.assertEqual(mv.work_view().name, "Isometric")
        mv.delete("Front")
        self.assertNotIn("Front", mv.names())
        mv.rename("Isometric", "Detail View")
        self.assertEqual(mv.work_view().name, "Detail View")
        self.assertIn("Save:Front", op.actions)
        self.assertIn("Reset Orientation:Front", op.actions)
        self.assertIn("delete:Front", op.actions)
        self.assertIn("rename:Isometric->Detail View", op.actions)
        self.assertIn("ctrl+a", op.chords)

    def test_dialogs(self):
        op = _FakeOp()
        nav = PartNavigator(op)
        mv = nav.model_views()
        panel = mv.add_view_set()
        self.assertIsInstance(panel, ViewSetDialog)
        self.assertEqual(panel.name(), "SET_1")
        self.assertEqual(panel.base_view(), "Top")
        panel.set_name("View Set A")
        panel.ok()
        self.assertIn("viewset:OK", op.actions)

        sort = mv.explicit_sort_order()
        self.assertIsInstance(sort, ExplicitSortOrderDialog)
        self.assertEqual(sort.tabs(), ["Current", "Saved"])
        self.assertEqual(sort.name(), "NewOrder#1")
        sort.close()

        vis = mv.visualization_preferences()
        self.assertIsInstance(vis, VisualizationPreferencesDialog)
        self.assertEqual(vis.value("View Scope"), "Work View")
        self.assertEqual(vis.value("Hidden Edges"), "Invisible")
        vis.cancel()

        props = mv.properties("Back")
        self.assertIsInstance(props, ModelViewPropertiesDialog)
        self.assertEqual(props.tabs(), ["Attributes", "General"])
        props.cancel()
        self.assertEqual(op.dialog, None)

    def test_modeling_mode_dialog_object(self):
        op = _FakeOp()
        nav = PartNavigator(op)
        mv = nav.model_views()
        # 1) switch to History-Free (dialog Yes) and inspect the dialog text
        text = nav.set_modeling_mode("History-Free")
        self.assertIn("history-free", text.lower())
        # 2) open the menu and build the dialog object directly
        line = nav._mode_row_line()
        op.right_click(*line.center)
        op.menu = "mode"
        op.click(*MODE_MENU[0].center)
        dialog = ModelingModeDialog(nav)
        self.assertIn("Yes", dialog.lines())
        self.assertIsInstance(dialog.no(), bool)
        self.assertEqual(op.mode, "History-Free")  # No keeps History-Free


if __name__ == "__main__":
    unittest.main()
