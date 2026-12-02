# 📁 tests/test_tab_bar_visibility_qt.py
import unittest

try:
    from PySide6.QtWidgets import QApplication, QToolButton, QVBoxLayout, QWidget
    from _APP_.Navegador.abas import BrowserTabs
except (ImportError, OSError):
    QApplication = None


@unittest.skipIf(QApplication is None, "PySide6 indisponível neste ambiente")
class BrowserTabBarVisibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _make_tab_strip(self, labels):
        host = QWidget()
        layout = QVBoxLayout(host)
        tabs = BrowserTabs(host)
        layout.addWidget(tabs)
        for label in labels:
            tabs.addTab(QWidget(), label)

        button = QToolButton(tabs)
        button.setFixedSize(24, 24)
        button.setText("+")
        tabs.set_new_tab_button(button)
        host.resize(360, 240)
        host.show()
        self.app.processEvents()
        self.app.processEvents()
        return host, tabs, button

    def test_plus_is_visible_after_a_single_tab(self):
        host, tabs, button = self._make_tab_strip(["Início"])
        bar = tabs.tabBar()
        tab_rect = bar.tabRect(0)
        self.assertTrue(button.isVisible())
        self.assertGreater(button.geometry().left(), tab_rect.right())
        self.assertLessEqual(button.geometry().right(), bar.width())

        host.close()

    def test_plus_tracks_the_last_tab_when_tabs_are_added(self):
        host, tabs, button = self._make_tab_strip(
            ["Início", "Página 2", "Página 3"]
        )
        bar = tabs.tabBar()
        last_tab = max(
            (bar.tabRect(index) for index in range(tabs.count())),
            key=lambda rect: rect.right(),
        )

        self.assertTrue(button.isVisible())
        self.assertGreater(button.geometry().left(), last_tab.right())
        self.assertLessEqual(button.geometry().right(), bar.width())

        host.close()


if __name__ == "__main__":
    unittest.main()
