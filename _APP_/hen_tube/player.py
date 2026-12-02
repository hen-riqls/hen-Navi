# 📁 _APP_/hen_tube/player.py
"""Player Qt Multimedia para streams combinados ou faixas sincronizadas."""

from __future__ import annotations

from PySide6.QtCore import QSize, QTimer, Qt, QUrl, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from _ULTILIDADES_.icones import (
    ico_assistir,
    ico_avancar_10s,
    ico_expandir,
    ico_janela_maximizar,
    ico_janela_restaurar,
    ico_pausar,
    ico_reduzir,
    ico_voltar_10s,
)

try:
    from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
    from PySide6.QtMultimediaWidgets import QVideoWidget
except ImportError:
    QAudioOutput = None
    QMediaPlayer = None
    QVideoWidget = None


class _FullscreenVideoDialog(QDialog):
    exitRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("henTubeFullscreenDialog")
        self.setWindowFlags(
            Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint
        )
        self.setStyleSheet("background-color: black;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.video_widget = QVideoWidget(self)
        self.video_widget.setObjectName("henTubeFullscreenVideoSurface")
        self.video_widget.setMinimumSize(0, 0)
        self.video_widget.setAspectRatioMode(
            Qt.AspectRatioMode.KeepAspectRatio
        )
        layout.addWidget(self.video_widget, 1)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.exitRequested.emit()
            event.accept()
            return
        super().keyPressEvent(event)


class HenTubePlayer(QWidget):
    positionChanged = Signal(int)
    statusChanged = Signal(str)
    sponsorSkipped = Signal()
    theaterModeChanged = Signal(bool)

    def __init__(self, texts: dict, parent=None):
        super().__init__(parent)
        self.texts = texts
        self._segments: list[dict] = []
        self._pending_position = 0
        self._slider_dragging = False
        self._current_stream = ""
        self._poster_pixmap = QPixmap()
        self._audio = None
        self._audio_player = None
        self._split_stream_active = False
        self._duration_hint_ms = 0
        self._fullscreen_dialog = None
        self.player = None
        self.video_widget = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        if QMediaPlayer is None or QAudioOutput is None or QVideoWidget is None:
            self.unavailable_label = QLabel(
                "O player de vídeo não está disponível neste ambiente.",
                self,
            )
            self.unavailable_label.setMinimumHeight(220)
            self.unavailable_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(self.unavailable_label)
            return

        self.surface_stack = QStackedWidget(self)
        self.video_widget = QVideoWidget(self.surface_stack)
        self.video_widget.setObjectName("henTubeVideoSurface")
        self.video_widget.setMinimumHeight(230)
        self.video_widget.setAspectRatioMode(
            Qt.AspectRatioMode.KeepAspectRatio
        )
        self.poster_label = QLabel(
            self.texts["hentube_resume_preview"],
            self.surface_stack,
        )
        self.poster_label.setObjectName("henTubePoster")
        self.poster_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.poster_label.setMinimumHeight(230)
        self.poster_label.setWordWrap(True)
        self.surface_stack.addWidget(self.video_widget)
        self.surface_stack.addWidget(self.poster_label)
        self.surface_stack.setCurrentWidget(self.poster_label)
        layout.addWidget(self.surface_stack, 1)

        controls = QHBoxLayout()
        self.play_button = QPushButton("Reproduzir", self)
        self.play_button.setObjectName("henTubePlayButton")
        self.play_button.setIcon(ico_assistir())
        self.play_button.setIconSize(QSize(16, 16))
        self.play_button.setToolTip("Reproduzir")
        self.play_button.setAccessibleName("Reproduzir")
        self.play_button.clicked.connect(self.toggle_playback)
        controls.addWidget(self.play_button)

        self.seek_backward_button = QPushButton("10s", self)
        self.seek_backward_button.setObjectName("henTubeSeekBackwardButton")
        self.seek_backward_button.setIcon(ico_voltar_10s())
        self.seek_backward_button.setIconSize(QSize(15, 15))
        self.seek_backward_button.setToolTip("Voltar 10 segundos")
        self.seek_backward_button.setAccessibleName("Voltar 10 segundos")
        self.seek_backward_button.clicked.connect(
            lambda: self.seek_relative(-10_000)
        )
        controls.addWidget(self.seek_backward_button)

        self.time_label = QLabel("00:00 / 00:00", self)
        controls.addWidget(self.time_label)
        self.position_slider = QSlider(self)
        self.position_slider.setOrientation(Qt.Orientation.Horizontal)
        self.position_slider.setRange(0, 0)
        self.position_slider.sliderPressed.connect(
            lambda: setattr(self, "_slider_dragging", True)
        )
        self.position_slider.sliderReleased.connect(self._seek_from_slider)
        controls.addWidget(self.position_slider, 1)

        self.seek_forward_button = QPushButton("10s", self)
        self.seek_forward_button.setObjectName("henTubeSeekForwardButton")
        self.seek_forward_button.setIcon(ico_avancar_10s())
        self.seek_forward_button.setIconSize(QSize(15, 15))
        self.seek_forward_button.setToolTip("Avançar 10 segundos")
        self.seek_forward_button.setAccessibleName("Avançar 10 segundos")
        self.seek_forward_button.clicked.connect(
            lambda: self.seek_relative(10_000)
        )
        controls.addWidget(self.seek_forward_button)

        self.volume_slider = QSlider(self)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(80)
        self.volume_slider.setFixedWidth(78)
        controls.addWidget(QLabel("Volume", self))
        controls.addWidget(self.volume_slider)

        self.speed_combo = QComboBox(self)
        for rate in (0.5, 0.75, 1.0, 1.25, 1.5, 2.0):
            self.speed_combo.addItem(f"{rate:g}×", rate)
        self.speed_combo.setCurrentIndex(2)
        controls.addWidget(self.speed_combo)
        self.theater_button = QPushButton("Modo cinema", self)
        self.theater_button.setObjectName("henTubeTheaterButton")
        self.theater_button.setCheckable(True)
        self.theater_button.setIcon(ico_expandir())
        self.theater_button.setIconSize(QSize(16, 16))
        self.theater_button.setToolTip(
            "Aumenta a área do vídeo; arraste o divisor para ajustar."
        )
        self.theater_button.setAccessibleName("Aumentar área do vídeo")
        self.theater_button.toggled.connect(self._toggle_theater_mode)
        controls.addWidget(self.theater_button)
        self.fullscreen_button = QPushButton("Tela cheia", self)
        self.fullscreen_button.setObjectName("henTubeFullscreenButton")
        self.fullscreen_button.setIcon(ico_janela_maximizar())
        self.fullscreen_button.setIconSize(QSize(16, 16))
        self.fullscreen_button.setAccessibleName("Tela cheia")
        self.fullscreen_button.setToolTip(
            "Abrir em tela cheia; pressione Esc para sair."
        )
        self.fullscreen_button.clicked.connect(self.toggle_fullscreen)
        controls.addWidget(self.fullscreen_button)
        layout.addLayout(controls)

        self.status_label = QLabel("", self)
        self.status_label.setObjectName("henTubePlayerStatus")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self._audio = QAudioOutput(self)
        self._audio.setVolume(0.8)
        self.player = QMediaPlayer(self)
        self.player.setAudioOutput(self._audio)
        self.player.setVideoOutput(self.video_widget)
        self.player.positionChanged.connect(self._on_position_changed)
        self.player.durationChanged.connect(self._on_duration_changed)
        self.player.playbackStateChanged.connect(self._on_playback_state)
        self.player.mediaStatusChanged.connect(self._on_media_status)
        self.player.errorOccurred.connect(self._on_error)
        self.position_slider.valueChanged.connect(self._update_time_label)
        self.volume_slider.valueChanged.connect(
            lambda value: self._audio.setVolume(value / 100)
        )
        self.speed_combo.currentIndexChanged.connect(
            self._set_playback_rate
        )
        self._split_sync_timer = QTimer(self)
        self._split_sync_timer.setInterval(500)
        self._split_sync_timer.timeout.connect(self._sync_split_audio)
        self._toast_timer = QTimer(self)
        self._toast_timer.setSingleShot(True)
        self._toast_timer.timeout.connect(self.status_label.clear)

    @property
    def available(self) -> bool:
        return self.player is not None

    def set_stream(
        self,
        stream: str | dict,
        *,
        position_ms: int = 0,
        sponsor_segments: list[dict] | None = None,
    ) -> bool:
        if self.player is None:
            self.statusChanged.emit("O player não está pronto para reproduzir.")
            return False
        stream_info = (
            {"stream_url": stream}
            if isinstance(stream, str)
            else dict(stream or {})
        )
        stream_url = str(stream_info.get("stream_url") or "")
        video_url = str(stream_info.get("video_url") or "")
        audio_url = str(stream_info.get("audio_url") or "")
        split_stream = not stream_url and bool(video_url and audio_url)
        if not stream_url and not split_stream:
            self.statusChanged.emit("O endereço do vídeo não está disponível.")
            return False

        self._current_stream = stream_url or video_url
        self._segments = list(sponsor_segments or [])
        self._pending_position = max(0, int(position_ms))
        try:
            self._duration_hint_ms = max(
                0,
                int(float(stream_info.get("duration") or 0) * 1000),
            )
        except (TypeError, ValueError):
            self._duration_hint_ms = 0
        if self._duration_hint_ms:
            self.position_slider.setRange(0, self._duration_hint_ms)
        self.surface_stack.setCurrentWidget(self.video_widget)
        self.player.stop()
        self._stop_split_audio()
        self.player.setSource(QUrl())
        if split_stream:
            self._split_stream_active = True
            self.player.setAudioOutput(None)
            self.player.setSource(QUrl(video_url))
            self._audio_player = QMediaPlayer(self)
            self._audio_player.setAudioOutput(self._audio)
            self._audio_player.errorOccurred.connect(
                self._on_split_audio_error
            )
            self._audio_player.setPlaybackRate(self.player.playbackRate())
            self._audio_player.setSource(QUrl(audio_url))
            self._split_sync_timer.start()
            self.player.play()
            self._audio_player.play()
        else:
            self.player.setAudioOutput(self._audio)
            self.player.setSource(QUrl(stream_url))
            self._split_sync_timer.stop()
            self.player.play()
        return True

    def show_poster(self, image_data: bytes | None = None) -> None:
        if self.player is None:
            return
        if image_data:
            pixmap = QPixmap()
            if pixmap.loadFromData(image_data):
                self._poster_pixmap = pixmap
                self.poster_label.setText("")
                self._render_poster()
        self.surface_stack.setCurrentWidget(self.poster_label)

    def set_poster_text(self, text: str) -> None:
        if self.player is None:
            return
        self._poster_pixmap = QPixmap()
        self.poster_label.setPixmap(QPixmap())
        self.poster_label.setText(str(text or ""))
        self.surface_stack.setCurrentWidget(self.poster_label)

    def _render_poster(self) -> None:
        if self._poster_pixmap.isNull() or self.poster_label.size().isEmpty():
            return
        self.poster_label.setPixmap(
            self._poster_pixmap.scaled(
                self.poster_label.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._render_poster()

    def set_sponsor_enabled(self, enabled: bool) -> None:
        if not enabled:
            self._segments = []

    def toggle_playback(self) -> None:
        if self.player is None:
            return
        from PySide6.QtMultimedia import QMediaPlayer as PlayerType

        if self.player.playbackState() == PlayerType.PlaybackState.PlayingState:
            self.player.pause()
            if self._audio_player is not None:
                self._audio_player.pause()
        else:
            self.player.play()
            if self._audio_player is not None:
                self._audio_player.play()

    def pause(self) -> None:
        if self.player is not None:
            self.player.pause()
        if self._audio_player is not None:
            self._audio_player.pause()

    def position(self) -> int:
        return int(self.player.position()) if self.player is not None else 0

    def current_stream(self) -> str:
        return self._current_stream

    def _seek_from_slider(self) -> None:
        self._slider_dragging = False
        self._set_position(self.position_slider.value())

    def _set_position(self, position: int) -> None:
        value = max(0, int(position))
        if self.player is not None:
            self.player.setPosition(value)
        if self._audio_player is not None:
            self._audio_player.setPosition(value)

    def seek_relative(self, offset_ms: int) -> None:
        if self.player is None:
            return
        position = max(0, self.position() + int(offset_ms))
        duration = self._duration_ms()
        if duration > 0:
            position = min(position, duration)
        self._set_position(position)

    def _set_playback_rate(self, index: int) -> None:
        rate = float(self.speed_combo.itemData(index) or 1.0)
        if self.player is not None:
            self.player.setPlaybackRate(rate)
        if self._audio_player is not None:
            self._audio_player.setPlaybackRate(rate)

    def _sync_split_audio(self) -> None:
        if (
            not self._split_stream_active
            or self.player is None
            or self._audio_player is None
        ):
            return
        from PySide6.QtMultimedia import QMediaPlayer as PlayerType

        video_state = self.player.playbackState()
        audio_state = self._audio_player.playbackState()
        if video_state == PlayerType.PlaybackState.PlayingState:
            if audio_state != PlayerType.PlaybackState.PlayingState:
                self._audio_player.play()
            elif self._audio_player.isSeekable():
                drift = self._audio_player.position() - self.player.position()
                if abs(drift) > 700:
                    self._audio_player.setPosition(self.player.position())
        elif video_state == PlayerType.PlaybackState.PausedState:
            if audio_state == PlayerType.PlaybackState.PlayingState:
                self._audio_player.pause()
        elif audio_state != PlayerType.PlaybackState.StoppedState:
            self._audio_player.stop()

    def _stop_split_audio(self) -> None:
        if hasattr(self, "_split_sync_timer"):
            self._split_sync_timer.stop()
        audio_player = self._audio_player
        self._audio_player = None
        self._split_stream_active = False
        if audio_player is not None:
            audio_player.stop()
            audio_player.setSource(QUrl())
            audio_player.deleteLater()

    def _on_position_changed(self, position: int) -> None:
        if not self._slider_dragging:
            self.position_slider.setValue(position)
        if self._pending_position:
            pending = self._pending_position
            self._pending_position = 0
            QTimer.singleShot(
                250,
                lambda value=pending: self._set_position(value),
            )
        self._skip_sponsor_if_needed(position)
        duration = self._duration_ms()
        self._update_time_label(position)
        self.positionChanged.emit(position)
        if duration:
            self.time_label.setText(
                f"{self._format_time(position)} / {self._format_time(duration)}"
            )

    def _skip_sponsor_if_needed(self, position: int) -> None:
        for segment in self._segments:
            start_ms = int(float(segment.get("start") or 0) * 1000)
            end_ms = int(float(segment.get("end") or 0) * 1000)
            if start_ms <= position < end_ms and end_ms > start_ms:
                self._segments.remove(segment)
                self._set_position(end_ms)
                self.status_label.setText("Patrocínio pulado")
                self._toast_timer.start(2600)
                self.sponsorSkipped.emit()
                return

    def _on_duration_changed(self, duration: int) -> None:
        self.position_slider.setRange(0, max(0, duration, self._duration_hint_ms))
        self._update_time_label(self.player.position() if self.player else 0)

    def _duration_ms(self) -> int:
        player_duration = self.player.duration() if self.player is not None else 0
        return max(0, int(player_duration), self._duration_hint_ms)

    def _update_time_label(self, position: int) -> None:
        duration = self._duration_ms()
        self.time_label.setText(
            f"{self._format_time(position)} / {self._format_time(duration)}"
        )

    def _on_media_status(self, status) -> None:
        if self.player is None or not self._pending_position:
            return
        from PySide6.QtMultimedia import QMediaPlayer as PlayerType

        if status in {
            PlayerType.MediaStatus.LoadedMedia,
            PlayerType.MediaStatus.BufferedMedia,
        }:
            self._set_position(self._pending_position)
            self._pending_position = 0

    def _on_playback_state(self, state) -> None:
        if self.player is None:
            return
        from PySide6.QtMultimedia import QMediaPlayer as PlayerType

        is_playing = state == PlayerType.PlaybackState.PlayingState
        label = "Pausar" if is_playing else "Reproduzir"
        self.play_button.setText(label)
        self.play_button.setIcon(ico_pausar() if is_playing else ico_assistir())
        self.play_button.setToolTip(label)
        self.play_button.setAccessibleName(label)
        if self._audio_player is not None:
            if state == PlayerType.PlaybackState.PlayingState:
                self._audio_player.play()
            elif state == PlayerType.PlaybackState.PausedState:
                self._audio_player.pause()
            else:
                self._audio_player.stop()

    def _on_error(self, _error, message: str) -> None:
        if message:
            self._stop_split_audio()
            self.status_label.setText(f"Falha na reprodução: {message}")
            self.statusChanged.emit(self.status_label.text())

    def _on_split_audio_error(self, _error, message: str) -> None:
        if message:
            if self.player is not None:
                self.player.stop()
            self._stop_split_audio()
            self.status_label.setText(
                f"Falha no áudio do vídeo: {message}"
            )
            self.statusChanged.emit(self.status_label.text())

    def show_message(self, message: str, timeout_ms: int = 3000) -> None:
        if not hasattr(self, "status_label"):
            if hasattr(self, "unavailable_label") and message:
                self.unavailable_label.setText(str(message))
            return
        self.status_label.setText(str(message or ""))
        if message:
            self._toast_timer.start(max(500, int(timeout_ms)))

    def _toggle_theater_mode(self, enabled: bool) -> None:
        self.theater_button.setText(
            "Modo normal" if enabled else "Modo cinema"
        )
        self.theater_button.setIcon(
            ico_reduzir() if enabled else ico_expandir()
        )
        self.theater_button.setAccessibleName(
            "Sair do modo cinema" if enabled else "Aumentar área do vídeo"
        )
        self.theaterModeChanged.emit(bool(enabled))

    def toggle_fullscreen(self) -> None:
        if self.player is None or self.video_widget is None:
            return
        if self._fullscreen_dialog is not None:
            self._fullscreen_dialog.close()
            return
        dialog = _FullscreenVideoDialog(self.window())
        self._fullscreen_dialog = dialog
        dialog.exitRequested.connect(dialog.close)
        dialog.finished.connect(
            lambda _result, current=dialog:
            self._restore_embedded_video(current)
        )
        self.player.setVideoOutput(dialog.video_widget)
        self.fullscreen_button.setText("Sair da tela cheia")
        self.fullscreen_button.setIcon(ico_janela_restaurar())
        self.fullscreen_button.setAccessibleName("Sair da tela cheia")
        self.fullscreen_button.setToolTip("Sair da tela cheia")
        dialog.showFullScreen()

    def _restore_embedded_video(self, dialog: _FullscreenVideoDialog) -> None:
        if self._fullscreen_dialog is not dialog:
            return
        self._fullscreen_dialog = None
        if self.player is not None and self.video_widget is not None:
            self.player.setVideoOutput(self.video_widget)
        if hasattr(self, "fullscreen_button"):
            self.fullscreen_button.setText("Tela cheia")
            self.fullscreen_button.setIcon(ico_janela_maximizar())
            self.fullscreen_button.setAccessibleName("Tela cheia")
            self.fullscreen_button.setToolTip(
                "Abrir em tela cheia; pressione Esc para sair."
            )
        dialog.deleteLater()

    @staticmethod
    def _format_time(milliseconds: int) -> str:
        seconds = max(0, int(milliseconds) // 1000)
        hours, remainder = divmod(seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        if hours:
            return f"{hours}:{minutes:02}:{seconds:02}"
        return f"{minutes:02}:{seconds:02}"

    def shutdown(self) -> None:
        self._toast_timer.stop() if hasattr(self, "_toast_timer") else None
        if self._fullscreen_dialog is not None:
            dialog = self._fullscreen_dialog
            self._fullscreen_dialog = None
            dialog.close()
            dialog.deleteLater()
        self._stop_split_audio()
        if self.player is not None:
            self.player.stop()
            self.player.setSource(QUrl())
            self.player = None
        self._audio = None
