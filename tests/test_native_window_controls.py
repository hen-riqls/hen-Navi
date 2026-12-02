# 📁 tests/test_native_window_controls.py
import ast
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class NativeWindowControlsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.browser_source = (PROJECT_ROOT / "browser.py").read_text(
            encoding="utf-8"
        )
        cls.layout_source = (
            PROJECT_ROOT / "_BROWSER_" / "window_layout.py"
        ).read_text(encoding="utf-8")
        cls.browser_tree = ast.parse(cls.browser_source)
        cls.window = next(
            node
            for node in cls.browser_tree.body
            if isinstance(node, ast.ClassDef) and node.name == "BrowserWindow"
        )
        cls.window_methods = {
            node.name: node
            for node in cls.window.body
            if isinstance(node, ast.FunctionDef)
        }
        cls.tabs_source = (
            PROJECT_ROOT / "_APP_" / "Navegador" / "abas.py"
        ).read_text(encoding="utf-8")
        cls.icons_source = (
            PROJECT_ROOT / "_ULTILIDADES_" / "icones.py"
        ).read_text(encoding="utf-8")
        cls.controls_source = (
            PROJECT_ROOT / "_BROWSER_" / "window_controls.py"
        ).read_text(encoding="utf-8")
        cls.controls_tree = ast.parse(cls.controls_source)
        cls.frame_source = (
            PROJECT_ROOT / "_BROWSER_" / "window_frame.py"
        ).read_text(encoding="utf-8")
        cls.frame_tree = ast.parse(cls.frame_source)
        cls.frame_methods = {
            node.name: node
            for node in next(
                node
                for node in cls.frame_tree.body
                if isinstance(node, ast.ClassDef)
                and node.name == "BrowserWindowFrameMixin"
            ).body
            if isinstance(node, ast.FunctionDef)
        }

    def test_new_tab_button_is_attached_to_the_tab_bar_not_the_far_corner(self):
        self.assertIn(
            "self.tabs.set_new_tab_button(self._build_new_tab_button())",
            self.layout_source,
        )
        self.assertNotIn("self.tabs.setCornerWidget(", self.browser_source)
        self.assertIn("self._browser_tab_bar.set_new_tab_button(button)", self.tabs_source)
        self.assertIn("self.tabRect(index)", self.tabs_source)
        self.assertIn("key=lambda rect: rect.right()", self.tabs_source)
        self.assertIn("self._browser_tab_bar.setExpanding(False)", self.tabs_source)
        self.assertIn("def sizeHint(self):", self.tabs_source)
        self.assertIn("def showEvent(self, event):", self.tabs_source)
        self.assertIn("self._schedule_new_tab_button_position()", self.tabs_source)

    def test_native_windows_snap_and_resize_hit_testing_is_platform_limited(self):
        native_event = ast.get_source_segment(
            self.frame_source,
            self.frame_methods["nativeEvent"],
        )
        self.assertIn('sys.platform == "win32"', native_event)
        self.assertIn("self._WM_NCHITTEST", native_event)
        self.assertIn("self._windows_hit_test()", native_event)
        hit_test = ast.get_source_segment(
            self.frame_source,
            self.frame_methods["_windows_hit_test"],
        )
        self.assertIn("self._HTMAXBUTTON", hit_test)
        self.assertIn("self._HTBOTTOMRIGHT", hit_test)
        self.assertIn("self._HTTOPLEFT", hit_test)
        self.assertIn("self._WM_NCLBUTTONUP", native_event)
        self.assertIn("button.click()", native_event)

    def test_empty_tab_strip_moves_and_double_clicks_the_window(self):
        self.assertIn("def _is_empty_drag_area(self, position):", self.tabs_source)
        self.assertIn("self.tabAt(position) < 0", self.tabs_source)
        self.assertIn("handle.startSystemMove()", self.tabs_source)
        self.assertIn("_toggle_maximize_restore", self.tabs_source)

    def test_window_controls_are_added_after_page_controls(self):
        self.assertIn(
            "self.toolbar.addSeparator()",
            self.browser_source,
        )
        self.assertIn(
            'self.maximize_window_button = self._add_top_window_control_button(',
            self.browser_source,
        )
        self.assertNotIn("snap_layouts_button", self.browser_source)
        self.assertIn("self._create_top_page_buttons()", self.layout_source)
        self.assertNotIn(
            "window_controls_toolbar",
            self.browser_source + self.layout_source,
        )
        self.assertIn("def _toggle_maximize_restore", self.frame_source)

    def test_sidebar_bottom_has_maintenance_actions_instead_of_resize_grip(self):
        sidebar_source = (
            PROJECT_ROOT
            / "_APP_"
            / "barra_direita_tools"
            / "sidebar.py"
        ).read_text(encoding="utf-8")
        self.assertNotIn("QSizeGrip", sidebar_source)
        self.assertNotIn("windowResizeGrip", sidebar_source)

        finish_layout = sidebar_source.split(
            "    def finish_layout(", 1
        )[1].split("\n    def ", 1)[0]
        layout_order = (
            'spacer.setObjectName("sidebarBottomSpacer")',
            "self.addWidget(spacer)",
            "self.addSeparator()",
            "for action, object_name in bottom_actions",
        )
        layout_positions = [
            finish_layout.index(marker) for marker in layout_order
        ]
        self.assertEqual(layout_positions, sorted(layout_positions))

        finish_window = self.browser_source.split(
            "    def _finish_window_layout(", 1
        )[1].split("\n    def ", 1)[0]
        self.assertLess(
            finish_window.index('(self.clear_cache_action, "clearCacheButton")'),
            finish_window.index('(self.open_app_data_action, "openAppDataButton")'),
        )
        self.assertNotIn("window_resize_grip", finish_window)

    def test_tab_controls_have_visible_fallback_glyphs_without_icon_pack(self):
        helper = next(
            node
            for node in self.controls_tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "_set_button_icon_or_fallback"
        )
        helper_source = ast.get_source_segment(self.controls_source, helper)
        close_button = next(
            node
            for node in self.controls_tree.body
            if isinstance(node, ast.ClassDef) and node.name == "TabCloseButton"
        )
        refresh_icon = next(
            node
            for node in close_button.body
            if isinstance(node, ast.FunctionDef) and node.name == "refresh_icon"
        )
        refresh_source = ast.get_source_segment(self.controls_source, refresh_icon)
        new_tab_button = ast.get_source_segment(
            self.browser_source,
            self.window_methods["_build_new_tab_button"],
        )

        self.assertIn("icon.isNull()", helper_source)
        self.assertIn("ToolButtonTextOnly", helper_source)
        self.assertIn('_set_button_icon_or_fallback(self, icon, "×")', refresh_source)
        self.assertIn('_set_button_icon_or_fallback(button, ico_nova_aba(), "+")', new_tab_button)
        self.assertIn("button.setAutoRepeat(False)", new_tab_button)
        self.assertIn('icone("fa5s.plus", COR_TEXTO)', self.icons_source)

    def test_frameless_window_keeps_system_move_and_adds_native_resize_styles(self):
        brand_button = next(
            node
            for node in self.controls_tree.body
            if isinstance(node, ast.ClassDef) and node.name == "BrandMenuButton"
        )
        brand_methods = {
            node.name: node
            for node in brand_button.body
            if isinstance(node, ast.FunctionDef)
        }
        move_method = ast.get_source_segment(
            self.controls_source,
            brand_methods["mouseMoveEvent"],
        )
        self.assertIn("handle.startSystemMove()", move_method)
        style_method = ast.get_source_segment(
            self.frame_source,
            self.frame_methods["_enable_windows_native_frame"],
        )
        self.assertIn("0x00040000", style_method)
        self.assertIn("0x00010000", style_method)
        self.assertIn("Qt.WindowType.FramelessWindowHint", self.browser_source)


if __name__ == "__main__":
    unittest.main()
