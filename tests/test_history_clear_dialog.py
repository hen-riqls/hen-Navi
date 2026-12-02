# 📁 tests/test_history_clear_dialog.py
import ast
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class HistoryClearDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (
            PROJECT_ROOT
            / "_APP_"
            / "barra_direita_tools"
            / "dialogs.py"
        ).read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)
        cls.history_dialog = next(
            node
            for node in cls.tree.body
            if isinstance(node, ast.ClassDef) and node.name == "HistoryDialog"
        )
        cls.methods = {
            node.name: node
            for node in cls.history_dialog.body
            if isinstance(node, ast.FunctionDef)
        }

    def test_message_box_is_imported_for_the_confirmation_result(self):
        widgets_import = next(
            node
            for node in self.tree.body
            if isinstance(node, ast.ImportFrom)
            and node.module == "PySide6.QtWidgets"
        )
        imported_names = {alias.name for alias in widgets_import.names}
        self.assertIn("QMessageBox", imported_names)

    def test_clear_history_runs_only_after_yes_confirmation(self):
        clear_method = self.methods["_clear_all"]
        clear_source = ast.get_source_segment(self.source, clear_method)
        confirmation = next(
            node
            for node in clear_method.body
            if isinstance(node, ast.If)
        )
        self.assertEqual(
            ast.unparse(confirmation.test),
            "answer == QMessageBox.StandardButton.Yes",
        )
        calls_in_yes_branch = [
            ast.unparse(node)
            for node in ast.walk(confirmation)
            if isinstance(node, ast.Call)
        ]
        self.assertIn("self.storage.clear_history()", calls_in_yes_branch)
        self.assertIn("self._refresh()", calls_in_yes_branch)
        self.assertIn("self.changed.emit()", calls_in_yes_branch)
        self.assertIn("popup_pergunta(", clear_source)


if __name__ == "__main__":
    unittest.main()
