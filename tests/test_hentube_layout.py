# 📁 tests/test_hentube_layout.py
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtWidgets import QApplication

    from _APP_.hen_tube.widget import HenTubeWidget
    from _CONFIGURA_ import TEXTO_UI
except ImportError:
    QApplication = None
    HenTubeWidget = None
    TEXTO_UI = None


@unittest.skipIf(QApplication is None, "PySide6 não está instalado")
class HenTubeLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database = Path(self.temp_dir.name) / "hen-tube.sqlite"
        with patch.object(HenTubeWidget, "_start_task", return_value=1):
            self.widget = HenTubeWidget(storage_path=database)
        self.widget.show()
        self.app.processEvents()

    def tearDown(self):
        self.widget.shutdown()
        self.widget.close()
        self.app.processEvents()
        self.temp_dir.cleanup()

    def test_navigation_uses_compact_icon_buttons_with_tooltips(self):
        labels = (
            TEXTO_UI["hentube_home"],
            TEXTO_UI["hentube_history"],
            TEXTO_UI["hentube_subscriptions"],
            TEXTO_UI["hentube_favorites"],
            TEXTO_UI["hentube_settings"],
        )

        self.assertEqual(self.widget.sidebar.width(), 52)
        self.assertEqual(len(self.widget.sidebar_buttons), len(labels))
        for button, label in zip(self.widget.sidebar_buttons, labels):
            self.assertEqual(button.text(), "")
            self.assertEqual(button.toolTip(), label)
            self.assertEqual(button.accessibleName(), label)

    def test_results_are_ordered_around_the_center_player(self):
        splitter = self.widget.results_splitter

        self.assertEqual(splitter.count(), 3)
        self.assertEqual(
            splitter.widget(0).objectName(),
            "henTubeShortsColumn",
        )
        self.assertIs(splitter.widget(1), self.widget._content_splitter)
        self.assertEqual(
            splitter.widget(2).objectName(),
            "henTubeVideosColumn",
        )

    def test_recommendation_scroll_requests_the_next_feed_page(self):
        self.widget._feed_mode = "recommendations"
        for scroll in (self.widget.shorts_scroll, self.widget.videos_scroll):
            self.widget._page = 1
            self.widget._has_more = True
            self.widget._page_loading = False
            bar = scroll.verticalScrollBar()
            bar.setRange(0, 100)

            with patch.object(
                self.widget,
                "_start_recommendations",
            ) as start:
                bar.setValue(86)
                self.app.processEvents()

            start.assert_called_once_with(page=2)

    def test_search_button_starts_background_search(self):
        self.widget.search_field.setText("Brazil news")

        with patch.object(self.widget, "_start_task", return_value=42) as start:
            self.widget.search_button.click()

        start.assert_called_once_with(
            "search",
            {
                "query": "Brazil news",
                "page": 1,
                "channel_url": None,
            },
        )
        self.assertEqual(self.widget._active_search_id, 42)

    def test_load_more_button_requests_next_recommendation_page(self):
        self.widget._feed_mode = "recommendations"
        self.widget._page = 1
        self.widget._has_more = True
        self.widget._page_loading = False
        self.widget.load_more_button.show()

        with patch.object(
            self.widget,
            "_start_recommendations",
        ) as start:
            self.widget.load_more_button.click()

        start.assert_called_once_with(page=2)
        self.assertFalse(self.widget.load_more_button.isEnabled())

    def test_refresh_restarts_recommendations_at_page_one(self):
        self.widget._feed_mode = "recommendations"
        self.widget._page = 4
        self.widget._has_more = True
        self.widget._recommendation_seen_ids.add("old-video")

        with patch.object(
            self.widget,
            "_start_recommendations",
        ) as start:
            self.widget.refresh()

        start.assert_called_once_with(page=1)
        self.assertEqual(self.widget._page, 1)
        self.assertFalse(self.widget._has_more)
        self.assertEqual(self.widget._recommendation_seen_ids, set())

    def test_refresh_repeats_the_active_search_from_page_one(self):
        self.widget._feed_mode = "search"
        self.widget._active_query = "Brazil news"
        self.widget._active_channel_url = None
        self.widget._page = 3
        self.widget._has_more = True

        with patch.object(self.widget, "_start_search") as start:
            self.widget.refresh()

        start.assert_called_once_with(
            "Brazil news",
            page=1,
            channel_url=None,
        )
        self.assertEqual(self.widget._page, 1)
        self.assertFalse(self.widget._has_more)

    def test_navigation_pages_open_in_a_separate_panel(self):
        history_button = self.widget.sidebar_buttons[1]
        history_button.click()
        self.app.processEvents()

        self.assertTrue(self.widget._navigation_dialog.isVisible())
        self.assertEqual(self.widget._side_pages.currentIndex(), 1)

        history_button.click()
        self.app.processEvents()
        self.assertFalse(self.widget._navigation_dialog.isVisible())

    def test_sidebar_buttons_open_each_panel_and_home_closes_it(self):
        for index in range(1, len(self.widget.sidebar_buttons)):
            self.widget.sidebar_buttons[index].click()
            self.app.processEvents()
            self.assertTrue(self.widget._navigation_dialog.isVisible())
            self.assertEqual(self.widget._side_pages.currentIndex(), index)

        self.widget.sidebar_buttons[0].click()
        self.app.processEvents()
        self.assertFalse(self.widget._navigation_dialog.isVisible())
        self.assertEqual(self.widget._side_pages.currentIndex(), 0)

    def test_quality_and_sponsorblock_settings_persist(self):
        quality_index = self.widget.default_quality_combo.findData(480)
        self.widget.default_quality_combo.setCurrentIndex(quality_index)
        self.assertEqual(
            self.widget.storage.get_setting("default_quality"),
            480,
        )
        self.assertEqual(self.widget.quality_combo.currentData(), 480)

        self.widget.sponsorblock_settings_checkbox.setChecked(True)
        self.assertTrue(self.widget._sponsor_enabled)
        self.assertTrue(self.widget.storage.get_setting("sponsorblock"))
        self.assertTrue(self.widget.sponsorblock_player_checkbox.isChecked())

    def test_settings_buttons_execute_their_actions(self):
        self.widget.update_button.click()
        self.assertEqual(
            self.app.clipboard().text(),
            TEXTO_UI["hentube_update_command"],
        )
        self.assertEqual(
            self.widget.status_label.text(),
            TEXTO_UI["hentube_update_copied"],
        )

        with patch.object(self.widget, "_clear_history") as clear_history:
            self.widget.clear_history_button.click()
        clear_history.assert_called_once_with()

    def test_result_filter_applies_to_both_card_columns(self):
        short_card = Mock()
        regular_card = Mock()
        self.widget._short_cards = [short_card]
        self.widget._video_cards = [regular_card]

        self.widget.filter_combo.setCurrentIndex(1)

        short_card.setVisible.assert_called_with(True)
        regular_card.setVisible.assert_called_with(False)

    def test_home_button_returns_from_search_to_recommendations(self):
        self.widget._feed_mode = "search"
        self.widget._active_query = "Brazil news"
        self.widget._page = 3
        self.widget.search_field.setText("Brazil news")
        self.widget.filter_combo.setCurrentIndex(2)

        with patch.object(self.widget, "_load_recommendations") as load_home:
            self.widget.sidebar_buttons[0].click()
            self.app.processEvents()

        load_home.assert_called_once_with()
        self.assertEqual(self.widget.search_field.text(), "")
        self.assertEqual(self.widget.filter_combo.currentData(), "all")
        self.assertEqual(self.widget._side_pages.currentIndex(), 0)
        self.assertFalse(self.widget._navigation_dialog.isVisible())

    def test_home_button_does_not_duplicate_active_home_request(self):
        self.widget._feed_mode = "recommendations"
        self.widget._page = 1
        self.widget._page_loading = True

        with patch.object(self.widget, "_load_recommendations") as load_home:
            self.widget.sidebar_buttons[0].click()
            self.app.processEvents()

        load_home.assert_not_called()

    def test_video_actions_are_connected_to_current_video_actions(self):
        video = {
            "video_id": "video-1",
            "title": "Teste",
            "channel_id": "channel-1",
            "channel_url": "https://www.youtube.com/@channel",
            "webpage_url": "https://www.youtube.com/watch?v=video-1",
        }
        self.widget._current_video = video
        self.widget.favorite_current_button.setEnabled(True)
        self.widget.subscribe_button.setEnabled(True)

        with patch.object(self.widget, "_toggle_current_favorite") as favorite:
            self.widget.favorite_current_button.click()
        favorite.assert_called_once_with()

        with patch.object(self.widget, "_toggle_current_subscription") as subscribe:
            self.widget.subscribe_button.click()
        subscribe.assert_called_once_with()

    def test_continue_button_uses_saved_video_and_position(self):
        video = {
            "video_id": "video-1",
            "webpage_url": "https://www.youtube.com/watch?v=video-1",
        }
        self.widget._last_watched_video = video
        self.widget._last_watched_position = 12_345
        self.widget.resume_button.show()

        with patch.object(self.widget, "_begin_play") as begin_play:
            self.widget.resume_button.click()

        begin_play.assert_called_once_with(
            video,
            resume_position=12_345,
        )


if __name__ == "__main__":
    unittest.main()
