# 📁 _APP_/hen_tube/video_card.py
"""Card compacto de vídeo usado nas duas colunas de resultados."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from _ULTILIDADES_.icones import (
    ico_assistir,
    ico_baixar,
    ico_favoritar,
    ico_favorito,
)


class VideoCard(QWidget):
    playRequested = Signal(object)
    downloadRequested = Signal(str)
    favoriteRequested = Signal(object)

    def __init__(self, video: dict, parent=None):
        super().__init__(parent)
        self.video = dict(video)
        self.setObjectName("henTubeVideoCard")
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )
        layout = QHBoxLayout(self)
        layout.setContentsMargins(7, 6, 7, 6)
        layout.setSpacing(9)

        media_column = QVBoxLayout()
        media_column.setContentsMargins(0, 0, 0, 0)
        media_column.setSpacing(4)

        self.thumbnail = QLabel(self)
        self.thumbnail.setObjectName("henTubeThumbnail")
        self.thumbnail.setFixedSize(158, 89)
        self.thumbnail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumbnail.setText("Miniatura")
        self.thumbnail.setStyleSheet(
            "background: rgba(255,255,255,0.07); border-radius: 5px;"
        )
        media_column.addWidget(self.thumbnail)

        actions = QHBoxLayout()
        actions.setContentsMargins(0, 0, 0, 0)
        actions.setSpacing(4)
        self.play_button = self._action_button(
            ico_assistir(),
            "Assistir",
        )
        self.play_button.clicked.connect(
            lambda: self.playRequested.emit(self.video)
        )
        actions.addWidget(self.play_button)

        self.download_button = self._action_button(
            ico_baixar(),
            "Baixar",
        )
        self.download_button.clicked.connect(
            lambda: self.downloadRequested.emit(
                str(self.video.get("webpage_url") or "")
            )
        )
        actions.addWidget(self.download_button)

        self.favorite_button = self._action_button(
            ico_favoritar(),
            "Favoritar",
        )
        self.favorite_button.clicked.connect(
            lambda: self.favoriteRequested.emit(self.video)
        )
        actions.addWidget(self.favorite_button)
        actions.addStretch(1)
        media_column.addLayout(actions)
        layout.addLayout(media_column)

        details = QVBoxLayout()
        details.setContentsMargins(0, 0, 0, 0)
        details.setSpacing(3)
        self.title_label = QLabel(
            str(video.get("title") or "Vídeo sem título"),
            self,
        )
        self.title_label.setObjectName("henTubeCardTitle")
        self.title_label.setWordWrap(True)
        self.title_label.setMaximumHeight(42)
        details.addWidget(self.title_label)

        duration = self._format_time(video.get("duration"))
        self.channel_label = QLabel(
            f"{video.get('channel') or 'Canal não informado'} · {duration}",
            self,
        )
        self.channel_label.setObjectName("henTubeCardChannel")
        self.channel_label.setWordWrap(True)
        details.addWidget(self.channel_label, 1)
        layout.addLayout(details, 1)
        self.set_favorite_state(False)

    def _action_button(self, icon, label: str) -> QToolButton:
        button = QToolButton(self)
        button.setObjectName("henTubeCardAction")
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        button.setAutoRaise(True)
        button.setFixedSize(28, 26)
        button.setIconSize(QSize(15, 15))
        button.setIcon(icon)
        button.setToolTip(label)
        button.setAccessibleName(label)
        return button

    def set_favorite_state(self, is_favorite: bool) -> None:
        label = "Remover favorito" if is_favorite else "Favoritar"
        self.favorite_button.setIcon(
            ico_favorito() if is_favorite else ico_favoritar()
        )
        self.favorite_button.setToolTip(label)
        self.favorite_button.setAccessibleName(label)

    @staticmethod
    def _format_time(value) -> str:
        try:
            seconds = max(0, int(float(value or 0)))
        except (TypeError, ValueError):
            return "duração desconhecida"
        minutes, seconds = divmod(seconds, 60)
        hours, minutes = divmod(minutes, 60)
        if hours:
            return f"{hours}:{minutes:02}:{seconds:02}"
        return f"{minutes}:{seconds:02}"

    def set_thumbnail(self, data: bytes) -> bool:
        image = QPixmap()
        if not image.loadFromData(data):
            return False
        self.thumbnail.setPixmap(
            image.scaled(
                self.thumbnail.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )
        self.thumbnail.setText("")
        return True
