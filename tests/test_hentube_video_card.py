# 📁 tests/test_hentube_video_card.py
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtCore import QPoint
    from PySide6.QtWidgets import QApplication, QToolButton

    from _APP_.hen_tube.video_card import VideoCard
except ImportError:
    QApplication = None
    QToolButton = None
    VideoCard = None


@unittest.skipIf(QApplication is None, "PySide6 não está instalado")
class HenTubeVideoCardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_action_icons_are_compact_and_below_thumbnail(self):
        card = VideoCard(
            {
                "video_id": "video-1",
                "title": "Título do vídeo",
                "channel": "Canal",
                "duration": 90,
                "webpage_url": "https://www.youtube.com/watch?v=video-1",
            }
        )
        card.resize(card.sizeHint())
        card.show()
        self.app.processEvents()

        buttons = (
            card.play_button,
            card.download_button,
            card.favorite_button,
        )
        thumbnail_bottom = card.thumbnail.mapTo(
            card,
            QPoint(0, card.thumbnail.height()),
        ).y()
        for button in buttons:
            self.assertIsInstance(button, QToolButton)
            self.assertLess(button.width(), card.thumbnail.width())
            self.assertGreaterEqual(
                button.mapTo(card, QPoint(0, 0)).y(),
                thumbnail_bottom,
            )
            self.assertEqual(button.text(), "")

        self.assertEqual(card.play_button.toolTip(), "Assistir")
        self.assertEqual(card.download_button.toolTip(), "Baixar")
        self.assertEqual(card.favorite_button.toolTip(), "Favoritar")

        card.set_favorite_state(True)
        self.assertEqual(card.favorite_button.toolTip(), "Remover favorito")
        card.close()

    def test_icon_buttons_keep_the_existing_actions(self):
        video = {
            "video_id": "video-1",
            "webpage_url": "https://www.youtube.com/watch?v=video-1",
        }
        card = VideoCard(video)
        played = []
        downloaded = []
        favorited = []
        card.playRequested.connect(played.append)
        card.downloadRequested.connect(downloaded.append)
        card.favoriteRequested.connect(favorited.append)

        card.play_button.click()
        card.download_button.click()
        card.favorite_button.click()

        self.assertEqual(played, [video])
        self.assertEqual(downloaded, [video["webpage_url"]])
        self.assertEqual(favorited, [video])
        card.close()


if __name__ == "__main__":
    unittest.main()
