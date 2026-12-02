# 📁 tests/test_explorer_file_list_style.py
import unittest
import ast
from pathlib import Path

from _CONFIGURA_.theme_engine import stylesheet_for_theme


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class ExplorerFileListStyleTests(unittest.TestCase):
    def test_file_rows_use_one_background_and_more_vertical_space(self):
        explorer_source = (
            PROJECT_ROOT / "_ULTILIDADES_" / "explorer.py"
        ).read_text(encoding="utf-8")
        stylesheet = stylesheet_for_theme("minimal")
        file_view = stylesheet.split(
            "QTreeView#explorerFileView {",
            1,
        )[1].split("}", 1)[0]
        file_item = stylesheet.split(
            "QTreeView#explorerFileView::item {",
            1,
        )[1].split("}", 1)[0]

        self.assertIn(
            "self._file_view.setAlternatingRowColors(False)",
            explorer_source,
        )
        self.assertIn("background: #1e1e1e;", file_view)
        self.assertIn("alternate-background-color: #1e1e1e;", file_view)
        self.assertIn("padding: 6px 8px;", file_item)

    def test_places_show_only_group_separators(self):
        explorer_source = (
            PROJECT_ROOT / "_ULTILIDADES_" / "explorer.py"
        ).read_text(encoding="utf-8")
        stylesheet = stylesheet_for_theme("minimal")
        places_item = stylesheet.split(
            "QListWidget#explorerPlaces::item {",
            1,
        )[1].split("}", 1)[0]

        tree = ast.parse(explorer_source)
        method = next(
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.FunctionDef)
            and node.name == "_popular_locais"
        )
        groups = next(
            node
            for node in method.body
            if isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Name) and target.id == "grupos"
                for target in node.targets
            )
        )

        self.assertEqual(len(groups.value.elts), 4)
        self.assertEqual(
            sum(
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "_adicionar_separador_locais"
                for node in ast.walk(method)
            ),
            1,
        )
        self.assertIn("border-bottom: none;", places_item)


if __name__ == "__main__":
    unittest.main()
