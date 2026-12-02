import ast
import unittest
from pathlib import Path

from _SERVICOS_.external_protocols import is_external_protocol_scheme


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class ExternalProtocolTests(unittest.TestCase):
    def test_external_schemes_can_be_delegated_to_the_system(self):
        for scheme in ("magnet", "mailto", "tel", "spotify", "web+music"):
            with self.subTest(scheme=scheme):
                self.assertTrue(is_external_protocol_scheme(scheme))

    def test_web_and_internal_schemes_are_not_external(self):
        for scheme in (
            "http",
            "https",
            "about",
            "blob",
            "chrome",
            "data",
            "devtools",
            "file",
            "hennave",
            "javascript",
            "qrc",
            "resource",
            "vbscript",
            "view-source",
        ):
            with self.subTest(scheme=scheme):
                self.assertFalse(is_external_protocol_scheme(scheme))

    def test_invalid_schemes_are_rejected(self):
        for scheme in ("", "1magnet", "web music", "magnet:", "a" * 33):
            with self.subTest(scheme=scheme):
                self.assertFalse(is_external_protocol_scheme(scheme))

    def test_browser_page_confirms_before_delegating_only_clicked_links(self):
        page_path = PROJECT_ROOT / "_BROWSER_" / "page.py"
        source = page_path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        page_class = next(
            node
            for node in tree.body
            if isinstance(node, ast.ClassDef) and node.name == "BrowserPage"
        )
        methods = {
            node.name: node
            for node in page_class.body
            if isinstance(node, ast.FunctionDef)
        }
        navigation_source = ast.get_source_segment(
            source,
            methods["acceptNavigationRequest"],
        )
        handler_source = ast.get_source_segment(
            source,
            methods["_open_external_protocol"],
        )

        self.assertIn("NavigationType.NavigationTypeLinkClicked", navigation_source)
        self.assertIn("self._open_external_protocol(url)", navigation_source)
        self.assertIn("popup_pergunta(", handler_source)
        self.assertLess(
            handler_source.index("popup_pergunta("),
            handler_source.index("QDesktopServices.openUrl(url)"),
        )
        self.assertIn("QMessageBox.StandardButton.No", handler_source)


if __name__ == "__main__":
    unittest.main()
