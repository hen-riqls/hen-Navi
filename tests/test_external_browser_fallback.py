# 📁 tests/test_external_browser_fallback.py
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class ExternalBrowserFallbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.menu_source = (
            PROJECT_ROOT / "_BROWSER_" / "window_menus.py"
        ).read_text(encoding="utf-8")
        cls.navigation_source = (
            PROJECT_ROOT / "_BROWSER_" / "window_navigation.py"
        ).read_text(encoding="utf-8")
        cls.tabs_source = (
            PROJECT_ROOT / "_BROWSER_" / "window_tabs.py"
        ).read_text(encoding="utf-8")
        cls.config_source = (
            PROJECT_ROOT / "_CONFIGURA_" / "__init__.py"
        ).read_text(encoding="utf-8")

    def test_external_open_action_is_in_main_menu_and_tracks_web_pages(self):
        self.assertIn(
            "self.open_current_page_in_system_browser",
            self.menu_source,
        )
        self.assertIn(
            "menu.addAction(self.open_current_external_action)",
            self.menu_source,
        )
        self.assertIn(
            '"open_current_external_action": is_http,',
            self.tabs_source,
        )
        self.assertIn(
            '"open_current_in_system_browser":',
            self.config_source,
        )

    def test_external_open_uses_current_http_url_without_cookie_sharing(self):
        method = self.navigation_source.split(
            "def open_current_page_in_system_browser", maxsplit=1
        )[1].split("\n    def ", maxsplit=1)[0]
        self.assertIn("view = self._current_view()", method)
        self.assertIn("is_http_url(url.toString())", method)
        self.assertLess(
            method.index("is_http_url(url.toString())"),
            method.index("QDesktopServices.openUrl(external_url)"),
        )
        self.assertIn('if sys.platform == "win32":', method)
        self.assertIn(
            'QUrl(f"microsoft-edge:{url.toString()}")',
            method,
        )
        self.assertIn("QDesktopServices.openUrl(external_url)", method)
        self.assertIn("open_current_external_tooltip", self.menu_source)

    def test_private_window_requires_confirmation_before_external_open(self):
        method = self.navigation_source.split(
            "def open_current_page_in_system_browser", maxsplit=1
        )[1].split("\n    def ", maxsplit=1)[0]
        self.assertIn("if self.private:", method)
        self.assertIn("popup_pergunta(", method)
        self.assertIn("QMessageBox.StandardButton.No", method)
        self.assertIn(
            "if answer != QMessageBox.StandardButton.Yes:",
            method,
        )
        self.assertLess(
            method.index("popup_pergunta("),
            method.index("QDesktopServices.openUrl(external_url)"),
        )
        self.assertIn("external_browser_private_message", self.config_source)

    def test_open_failure_shows_a_user_facing_notice(self):
        self.assertIn(
            "if not QDesktopServices.openUrl(external_url):",
            self.navigation_source,
        )
        self.assertIn("popup_aviso(", self.navigation_source)
        self.assertIn("external_browser_open_error_message", self.config_source)


if __name__ == "__main__":
    unittest.main()
