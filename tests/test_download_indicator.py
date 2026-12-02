# 📁 tests/test_download_indicator.py
import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtGui import QAction
    from PySide6.QtWidgets import QApplication

    from _APP_.barra_direita_tools.sidebar import RightToolsSidebar
    from _BROWSER_.controller_downloads import BrowserControllerDownloadsMixin
    from _ULTILIDADES_.icones import ico_downloads
except ImportError:
    QAction = None
    QApplication = None
    RightToolsSidebar = None
    BrowserControllerDownloadsMixin = None
    ico_downloads = None


@unittest.skipIf(
    QApplication is None or BrowserControllerDownloadsMixin is None,
    "PySide6/QtWebEngine não está instalado",
)
class DownloadIndicatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.sidebar = RightToolsSidebar(translate_callback=lambda: None)
        action = QAction(ico_downloads(), "Downloads", self.sidebar)
        action.setToolTip("Downloads")
        self.button = self.sidebar.add_action_button(
            action,
            "browserDownloadsButton",
            progress_indicator=True,
        )
        self.sidebar.show()
        self.app.processEvents()

    def tearDown(self):
        self.button.set_download_progress(0, 0, 0)
        self.sidebar.close()
        self.app.processEvents()

    def test_known_progress_updates_ring_and_percentage_tooltip(self):
        self.button.set_download_progress(1, 37, 100)

        self.assertEqual(self.button.progress_percent, 37)
        self.assertFalse(self.button.is_indeterminate)
        self.assertIn("1 download ativo", self.button.toolTip())
        self.assertIn("37%", self.button.toolTip())
        self.assertTrue(self.button._animation_timer.isActive())
        self.assertFalse(self.button.grab().isNull())

    def test_unknown_size_uses_an_indeterminate_animated_ring(self):
        self.button.set_download_progress(2, 0, 0, unknown_total_count=2)

        self.assertTrue(self.button.is_indeterminate)
        self.assertIsNone(self.button.progress_percent)
        self.assertIn("2 downloads ativos", self.button.toolTip())
        self.assertIn("progresso em andamento", self.button.toolTip())
        self.assertTrue(self.button._animation_timer.isActive())

    def test_mixed_known_and_unknown_sizes_explain_partial_percentage(self):
        self.button.set_download_progress(
            2,
            150,
            300,
            unknown_total_count=1,
        )

        self.assertTrue(self.button.is_indeterminate)
        self.assertEqual(self.button.progress_percent, 50)
        self.assertIn("50% conhecido", self.button.toolTip())
        self.assertIn("1 sem tamanho", self.button.toolTip())

    def test_finishing_all_downloads_stops_animation_and_restores_button(self):
        original_icon_size = self.button.iconSize()
        self.button.set_download_progress(1, 20, 100)
        self.button.set_download_progress(0, 0, 0)

        self.assertFalse(self.button._animation_timer.isActive())
        self.assertEqual(self.button.iconSize(), original_icon_size)
        self.assertEqual(self.button.toolTip(), "Downloads")
        self.assertEqual(self.button.accessibleName(), "Downloads")

    def test_controller_aggregates_only_this_windows_downloads(self):
        class FakeDownload:
            def __init__(self, received, total):
                self.received = received
                self.total = total

            def receivedBytes(self):
                return self.received

            def totalBytes(self):
                return self.total

        button = SimpleNamespace(set_download_progress=Mock())
        window = SimpleNamespace(downloads_button=button)
        other_window = object()
        controller = SimpleNamespace(
            active_downloads={
                1: FakeDownload(40, 100),
                2: FakeDownload(20, 0),
                3: FakeDownload(10, 50),
            },
            _download_windows={
                1: window,
                2: window,
                3: other_window,
            },
        )
        BrowserControllerDownloadsMixin._refresh_download_indicator(
            controller,
            window,
        )

        button.set_download_progress.assert_called_once_with(2, 40, 100, 1)


if __name__ == "__main__":
    unittest.main()
