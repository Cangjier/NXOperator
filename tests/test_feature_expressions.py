from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class FeatureExpressionsObjectTests(unittest.TestCase):
    def test_open_hook_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_feature_expressions", None)))

    def test_view_constant_and_show_list(self) -> None:
        from nxoperator.expressions import (
            EXPRESSIONS_FEATURE_VIEW,
            EXPRESSIONS_SHOW_TYPES,
        )

        self.assertEqual(EXPRESSIONS_FEATURE_VIEW, "Feature Expressions")
        self.assertIn(EXPRESSIONS_FEATURE_VIEW, EXPRESSIONS_SHOW_TYPES)
        self.assertEqual(EXPRESSIONS_SHOW_TYPES[0], "All Expressions")

    def test_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            ExpressionsDialog,
            FeatureExpressions,
        )
        from nxoperator.expressions import FeatureExpressions as Direct

        self.assertIs(FeatureExpressions, Direct)

    def test_feature_view_methods_exist(self) -> None:
        from nxoperator.expressions import FeatureExpressions

        for name in (
            "active", "activate", "show_all", "show_value", "displaying",
            "count", "names", "edit_formula", "edit_name", "select_row",
            "new_expression", "apply", "ok", "cancel",
            "part_navigator_visible", "open_part_navigator", "features",
            "select_feature", "close_part_navigator", "select_in_graphics",
            "clear_selection", "selected", "status_prompt",
        ):
            self.assertTrue(callable(getattr(FeatureExpressions, name, None)), name)

    def test_dialog_wires_the_feature_view(self) -> None:
        import inspect

        from nxoperator.expressions import ExpressionsDialog

        source = inspect.getsource(ExpressionsDialog)
        self.assertIn("FeatureExpressions(self)", source)
        self.assertIn("FeatureExpressions(dialog)", source)


if __name__ == "__main__":
    unittest.main()
