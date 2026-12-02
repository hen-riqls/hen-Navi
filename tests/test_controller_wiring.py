# 📁 tests/test_controller_wiring.py
import ast
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class BrowserControllerWiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.browser_source = (PROJECT_ROOT / "browser.py").read_text(
            encoding="utf-8"
        )
        cls.controller_source = (
            PROJECT_ROOT / "_BROWSER_" / "controller.py"
        ).read_text(encoding="utf-8")
        cls.browser_tree = ast.parse(cls.browser_source)
        cls.controller_tree = ast.parse(cls.controller_source)
        cls.controller_class = next(
            node
            for node in cls.controller_tree.body
            if isinstance(node, ast.ClassDef)
            and node.name == "BrowserController"
        )
        cls.controller_classes = {
            node.name: node
            for node in cls.controller_tree.body
            if isinstance(node, ast.ClassDef)
        }

    def test_controller_delegates_window_and_start_page_responsibilities(self):
        base_names = {
            base.id
            for base in self.controller_class.bases
            if isinstance(base, ast.Name)
        }
        self.assertIn("BrowserControllerWindowsMixin", base_names)
        self.assertIn("BrowserControllerHomePagesMixin", base_names)
        self.assertIn(
            "BrowserControllerWindowsMixin",
            self.controller_classes,
        )
        self.assertIn(
            "BrowserControllerHomePagesMixin",
            self.controller_classes,
        )
        browser_imports_controller = any(
            isinstance(node, ast.ImportFrom)
            and node.module == "_BROWSER_.controller"
            and any(alias.name == "BrowserController" for alias in node.names)
            for node in self.browser_tree.body
        )
        self.assertTrue(browser_imports_controller)

    def test_session_and_start_page_methods_have_single_owners(self):
        expected_owners = {
            "start": "BrowserControllerWindowsMixin",
            "create_window": "BrowserControllerWindowsMixin",
            "notify_session_change": "BrowserControllerWindowsMixin",
            "unregister_window": "BrowserControllerWindowsMixin",
            "start_page_path": "BrowserControllerHomePagesMixin",
            "_write_start_pages": "BrowserControllerHomePagesMixin",
            "refresh_home_pages": "BrowserControllerHomePagesMixin",
        }
        controller_methods = {
            node.name
            for node in self.controller_class.body
            if isinstance(node, ast.FunctionDef)
        }
        for method_name, class_name in expected_owners.items():
            with self.subTest(method=method_name):
                owner = self.controller_classes[class_name]
                owner_methods = {
                    node.name
                    for node in owner.body
                    if isinstance(node, ast.FunctionDef)
                }
                self.assertIn(method_name, owner_methods)
                self.assertNotIn(method_name, controller_methods)

    def test_start_page_refresh_keeps_private_profile_updates_separate(self):
        home_pages = self.controller_classes[
            "BrowserControllerHomePagesMixin"
        ]
        refresh = next(
            node
            for node in home_pages.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "refresh_home_pages"
        )
        source = ast.get_source_segment(self.controller_source, refresh)
        self.assertIn("window.private and window.profile_lease", source)
        self.assertIn("write_private_start_page(", source)
        self.assertIn("window.refresh_start_pages()", source)


if __name__ == "__main__":
    unittest.main()
