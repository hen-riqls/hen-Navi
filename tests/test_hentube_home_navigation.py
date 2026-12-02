import ast
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class HenTubeHomeNavigationSourceTests(unittest.TestCase):
    def test_home_button_resets_search_and_reloads_home_when_needed(self):
        source = (
            PROJECT_ROOT / "_APP_" / "hen_tube" / "widget.py"
        ).read_text(encoding="utf-8")
        tree = ast.parse(source)
        widget_class = next(
            node
            for node in tree.body
            if isinstance(node, ast.ClassDef)
            and node.name == "HenTubeWidget"
        )
        methods = {
            node.name: node
            for node in widget_class.body
            if isinstance(node, ast.FunctionDef)
        }
        navigation = ast.get_source_segment(
            source,
            methods["_navigate_side_page"],
        )
        go_home = ast.get_source_segment(source, methods["_go_home"])

        self.assertIn("if index == 0:", navigation)
        self.assertIn("self._go_home()", navigation)
        self.assertIn("self.search_field.clear()", go_home)
        self.assertIn("self.filter_combo.setCurrentIndex(0)", go_home)
        self.assertIn("self._load_recommendations()", go_home)
        self.assertIn("or (not self._page_loading and not self._cards)", go_home)


if __name__ == "__main__":
    unittest.main()
