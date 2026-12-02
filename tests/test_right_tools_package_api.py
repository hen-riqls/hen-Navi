# 📁 tests/test_right_tools_package_api.py
import ast
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class RightToolsPackageApiTests(unittest.TestCase):
    def test_browser_consumes_explorer_from_the_tools_package(self):
        browser = (PROJECT_ROOT / "browser.py").read_text(encoding="utf-8")
        tree = ast.parse(browser)
        imports = {
            (node.module, alias.name)
            for node in tree.body
            if isinstance(node, ast.ImportFrom)
            for alias in node.names
        }
        self.assertIn(
            ("_APP_.barra_direita_tools", "ExplorerTab"),
            imports,
        )
        self.assertNotIn(("_APP_.explorer_tab", "ExplorerTab"), imports)

    def test_browser_page_consumes_inspector_marker_from_the_tools_package(self):
        page = (
            PROJECT_ROOT / "_BROWSER_" / "page.py"
        ).read_text(encoding="utf-8")
        tree = ast.parse(page)
        imports = {
            (node.module, alias.name)
            for node in tree.body
            if isinstance(node, ast.ImportFrom)
            for alias in node.names
        }
        self.assertIn(
            (
                "_APP_.barra_direita_tools.inspector",
                "inspection_pick_marker",
            ),
            imports,
        )

    def test_manager_uses_the_package_inspector_api(self):
        manager = (
            PROJECT_ROOT / "_APP_" / "barra_direita_tools" / "manager.py"
        ).read_text(encoding="utf-8")
        tree = ast.parse(manager)
        imports = {
            (node.module, alias.name)
            for node in tree.body
            if isinstance(node, ast.ImportFrom)
            for alias in node.names
        }
        self.assertIn(
            ("inspector", "PageInspectorDock"),
            imports,
        )

    def test_explorer_and_inspector_are_canonical_in_the_tools_package(self):
        expected = {
            "explorer_tab.py": "ExplorerTab",
            "inspector.py": "PageInspectorDock",
        }
        for filename, class_name in expected.items():
            package_source = (
                PROJECT_ROOT / "_APP_" / "barra_direita_tools" / filename
            ).read_text(encoding="utf-8")
            package_tree = ast.parse(package_source)
            with self.subTest(component=class_name):
                self.assertTrue(
                    any(
                        isinstance(node, ast.ClassDef)
                        and node.name == class_name
                        for node in package_tree.body
                    )
                )

            legacy_source = (
                PROJECT_ROOT
                / "_APP_"
                / filename
            ).read_text(encoding="utf-8")
            legacy_tree = ast.parse(legacy_source)
            legacy_imports = {
                (node.module, alias.name)
                for node in legacy_tree.body
                if isinstance(node, ast.ImportFrom)
                for alias in node.names
            }
            with self.subTest(legacy_path=filename):
                self.assertIn(
                    (
                        f"_APP_.barra_direita_tools.{filename[:-3]}",
                        class_name,
                    ),
                    legacy_imports,
                )

    def test_moved_download_and_dialog_modules_have_no_duplicate_files(self):
        for filename in ("browser_downloads.py", "dialogs.py"):
            with self.subTest(module=filename):
                self.assertTrue(
                    (
                        PROJECT_ROOT
                        / "_APP_"
                        / "barra_direita_tools"
                        / filename
                    ).is_file()
                )
                self.assertFalse(
                    (PROJECT_ROOT / "_APP_" / filename).exists()
                )

    def test_tool_package_does_not_import_the_window_or_browser_module(self):
        package = PROJECT_ROOT / "_APP_" / "barra_direita_tools"
        for path in package.glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    with self.subTest(file=path.name, module=module):
                        self.assertNotIn(module, {"browser", "_BROWSER_"})
                        self.assertFalse(module.startswith("_BROWSER_."))
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        with self.subTest(file=path.name, module=alias.name):
                            self.assertNotEqual(alias.name, "browser")
                            self.assertFalse(alias.name.startswith("_BROWSER_."))


if __name__ == "__main__":
    unittest.main()
