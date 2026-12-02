# 📁 tests/test_smoke_imports.py
import importlib
import importlib.util
import unittest


PYSIDE6_AVAILABLE = importlib.util.find_spec("PySide6") is not None


@unittest.skipUnless(PYSIDE6_AVAILABLE, "PySide6 não está instalado neste ambiente.")
class QtImportSmokeTests(unittest.TestCase):
    def test_browser_window_and_feature_modules_import(self):
        for module_name in (
            "_CONFIGURA_.temas",
            "_ULTILIDADES_.icones",
            "_ULTILIDADES_.explorer",
            "_CONFIGURA_.theme_engine",
            "_APP_.startpage",
            "_APP_.explorer_tab",
            "_APP_.download_video",
            "_APP_.anotacoes",
            "_APP_.ai_assistant",
            "_APP_.barra_direita_tools",
            "_APP_.barra_direita_tools.download_video",
            "_APP_.barra_direita_tools.devtools",
            "_APP_.barra_direita_tools.performance",
            "_APP_.barra_direita_tools.browser_downloads",
            "_APP_.barra_direita_tools.explorer_tab",
            "_APP_.barra_direita_tools.inspector",
            "_BROWSER_",
            "_BROWSER_.page",
            "_BROWSER_.profile_lifecycle",
            "_BROWSER_.controller",
            "_BROWSER_.window_controls",
            "_BROWSER_.window_frame",
            "_BROWSER_.window_capture",
            "_BROWSER_.window_panels",
            "_BROWSER_.window_tools",
            "_BROWSER_.window_tabs",
            "_BROWSER_.window_navigation",
            "_BROWSER_.window_history",
            "_BROWSER_.controller_downloads",
            "_IA_",
            "_IA_.assistant_dock",
            "_IA_.settings",
            "_IA_.service",
            "_IA_.provider_store",
            "_IA_.worker",
            "_IA_.browser_requests",
            "_IA_.page_forms",
            "_BROWSER_.window_menus",
            "_BROWSER_.window_layout",
            "_BROWSER_.url_schemes",
            "_SERVICOS_.explorer_filesystem",
            "_SERVICOS_.explorer_settings",
            "_THREADS_.explorer_worker",
            "browser",
            "_APP_.main_window",
            "_APP_.atalhos_dialog",
        ):
            with self.subTest(modulo=module_name):
                importlib.import_module(module_name)

    def test_browser_window_has_capture_callbacks(self):
        from browser import BrowserWindow

        for method_name in (
            "show_capture_menu",
            "capture_visible_page",
            "capture_full_page",
            "save_page_as_pdf",
            "open_explorer",
            "_update_page_action_state",
            "_show_capture_saved",
            "_show_pdf_saved",
            "_show_capture_error",
        ):
            with self.subTest(metodo=method_name):
                self.assertTrue(callable(getattr(BrowserWindow, method_name, None)))


if __name__ == "__main__":
    unittest.main()
