# 📁 tests/test_hentube_player.py
import os
import unittest
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtMultimedia import QMediaPlayer
    from PySide6.QtWidgets import QApplication

    from _APP_.hen_tube.player import HenTubePlayer
    from _CONFIGURA_ import TEXTO_UI
except ImportError:
    QApplication = None
    QMediaPlayer = None
    HenTubePlayer = None
    TEXTO_UI = None


@unittest.skipIf(QApplication is None, "PySide6 não está instalado")
class HenTubePlayerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.player = HenTubePlayer(TEXTO_UI)

    def tearDown(self):
        self.player.shutdown()
        self.player.close()
        self.app.processEvents()

    def test_fullscreen_button_opens_and_esc_exits_video_dialog(self):
        if not self.player.available:
            self.skipTest("Qt Multimedia não está disponível")

        self.assertFalse(self.player.fullscreen_button.icon().isNull())
        self.player.fullscreen_button.click()
        self.app.processEvents()
        dialog = self.player._fullscreen_dialog
        self.assertIsNotNone(dialog)
        self.assertEqual(
            self.player.fullscreen_button.text(),
            "Sair da tela cheia",
        )
        self.assertEqual(
            self.player.fullscreen_button.accessibleName(),
            "Sair da tela cheia",
        )
        self.assertIs(dialog.video_widget.parent(), dialog)

        dialog.exitRequested.emit()
        self.app.processEvents()
        self.assertIsNone(self.player._fullscreen_dialog)
        self.assertEqual(self.player.fullscreen_button.text(), "Tela cheia")

    def test_theater_button_reports_and_labels_expanded_mode(self):
        if not self.player.available:
            self.skipTest("Qt Multimedia não está disponível")
        modes = []
        self.player.theaterModeChanged.connect(modes.append)

        self.player.theater_button.click()

        self.assertEqual(modes, [True])
        self.assertEqual(self.player.theater_button.text(), "Modo normal")
        self.assertEqual(
            self.player.theater_button.accessibleName(),
            "Sair do modo cinema",
        )
        self.assertFalse(self.player.theater_button.icon().isNull())

    def test_transport_buttons_show_icons_and_accessible_labels(self):
        if not self.player.available:
            self.skipTest("Qt Multimedia não está disponível")

        self.assertFalse(self.player.play_button.icon().isNull())
        self.assertFalse(self.player.seek_backward_button.icon().isNull())
        self.assertFalse(self.player.seek_forward_button.icon().isNull())
        self.assertEqual(
            self.player.seek_backward_button.toolTip(),
            "Voltar 10 segundos",
        )
        self.assertEqual(
            self.player.seek_forward_button.toolTip(),
            "Avançar 10 segundos",
        )

    def test_seek_buttons_move_both_streams_and_clamp_to_video_duration(self):
        if not self.player.available:
            self.skipTest("Qt Multimedia não está disponível")

        video_player = Mock()
        video_player.position.return_value = 5_000
        video_player.duration.return_value = 60_000
        audio_player = Mock()
        self.player.player = video_player
        self.player._audio_player = audio_player

        self.player.seek_backward_button.click()
        video_player.setPosition.assert_called_once_with(0)
        audio_player.setPosition.assert_called_once_with(0)

        video_player.setPosition.reset_mock()
        audio_player.setPosition.reset_mock()
        video_player.position.return_value = 55_000
        self.player.seek_forward_button.click()

        video_player.setPosition.assert_called_once_with(60_000)
        audio_player.setPosition.assert_called_once_with(60_000)

    def test_play_pause_state_updates_icon_label_and_playback_controls(self):
        if not self.player.available:
            self.skipTest("Qt Multimedia não está disponível")

        media_player = Mock()
        media_player.playbackState.return_value = (
            QMediaPlayer.PlaybackState.StoppedState
        )
        self.player.player = media_player
        self.player.play_button.click()
        media_player.play.assert_called_once_with()

        media_player.playbackState.return_value = (
            QMediaPlayer.PlaybackState.PlayingState
        )
        self.player.play_button.click()
        media_player.pause.assert_called_once_with()

        self.player._on_playback_state(
            QMediaPlayer.PlaybackState.PlayingState
        )
        self.assertEqual(self.player.play_button.text(), "Pausar")
        self.assertEqual(self.player.play_button.accessibleName(), "Pausar")
        self.assertFalse(self.player.play_button.icon().isNull())

        self.player._on_playback_state(
            QMediaPlayer.PlaybackState.PausedState
        )
        self.assertEqual(self.player.play_button.text(), "Reproduzir")
        self.assertEqual(
            self.player.play_button.accessibleName(),
            "Reproduzir",
        )
        self.assertFalse(self.player.play_button.icon().isNull())

    def test_volume_and_speed_controls_update_player(self):
        if not self.player.available:
            self.skipTest("Qt Multimedia não está disponível")

        self.player.volume_slider.setValue(35)
        self.assertAlmostEqual(self.player._audio.volume(), 0.35, places=2)

        speed_index = self.player.speed_combo.findData(1.5)
        self.player.speed_combo.setCurrentIndex(speed_index)
        self.assertAlmostEqual(self.player.player.playbackRate(), 1.5, places=2)


if __name__ == "__main__":
    unittest.main()
