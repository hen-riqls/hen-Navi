# 📁 _APP_/barra_direita_tools/download_indicator.py
"""Botão da barra lateral com indicador visual de downloads ativos."""

from __future__ import annotations

from math import sin

from _CONFIGURA_ import TEXTO_UI
from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPalette, QPen
from PySide6.QtWidgets import QToolButton


class DownloadProgressToolButton(QToolButton):
    """Desenha o progresso agregado ao redor do ícone de downloads."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.active_download_count = 0
        self.received_bytes = 0
        self.total_bytes = 0
        self.unknown_total_count = 0
        self.progress_percent: int | None = None
        self.is_indeterminate = False
        self._animation_angle = 0
        self._idle_icon_size: QSize | None = None
        self._animation_timer = QTimer(self)
        self._animation_timer.setInterval(70)
        self._animation_timer.timeout.connect(self._advance_animation)

    def set_download_progress(
        self,
        active_count: int,
        received_bytes: int,
        total_bytes: int,
        unknown_total_count: int = 0,
    ) -> None:
        if self._idle_icon_size is None:
            self._idle_icon_size = self.iconSize()

        self.active_download_count = max(0, int(active_count))
        self.received_bytes = max(0, int(received_bytes))
        self.total_bytes = max(0, int(total_bytes))
        self.unknown_total_count = max(
            0,
            min(int(unknown_total_count), self.active_download_count),
        )
        self.progress_percent = (
            min(100, int(self.received_bytes * 100 / self.total_bytes))
            if self.total_bytes > 0
            else None
        )
        self.is_indeterminate = bool(
            self.active_download_count
            and (
                self.unknown_total_count > 0
                or self.total_bytes <= 0
            )
        )

        if self.active_download_count:
            self.setIconSize(QSize(13, 13))
            if not self._animation_timer.isActive():
                self._animation_timer.start()
            self._update_active_description()
        else:
            self._animation_timer.stop()
            if self._idle_icon_size is not None:
                self.setIconSize(self._idle_icon_size)
            action = self.defaultAction()
            self.setToolTip(
                (action.toolTip() or action.text())
                if action is not None
                else TEXTO_UI["browser_downloads_button"]
            )
            self.setAccessibleName(
                action.text()
                if action is not None
                else TEXTO_UI["browser_downloads_button"]
            )
        self.update()

    def _update_active_description(self) -> None:
        count = self.active_download_count
        downloads_label = (
            f"{count} download ativo"
            if count == 1
            else f"{count} downloads ativos"
        )
        if self.unknown_total_count and self.progress_percent is not None:
            description = TEXTO_UI[
                "browser_download_indicator_partial"
            ].format(
                downloads_label=downloads_label,
                percent=self.progress_percent,
                unknown_count=self.unknown_total_count,
            )
        elif self.progress_percent is not None and not self.unknown_total_count:
            description = TEXTO_UI[
                "browser_download_indicator_progress"
            ].format(
                downloads_label=downloads_label,
                percent=self.progress_percent,
            )
        else:
            description = TEXTO_UI[
                "browser_download_indicator_indeterminate"
            ].format(
                downloads_label=downloads_label,
                unknown_count=self.unknown_total_count,
            )

        title = TEXTO_UI["browser_downloads_button"]
        self.setToolTip(f"{title} · {description}")
        self.setAccessibleName(f"{title} · {description}")

    def _advance_animation(self) -> None:
        self._animation_angle = (self._animation_angle + 16) % 360
        self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if not self.active_download_count:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        ring = self.rect().adjusted(2, 2, -2, -2)
        theme = getattr(self.window(), "_theme", {})
        theme_accent = theme.get("accent") if isinstance(theme, dict) else None
        accent = (
            QColor(theme_accent)
            if theme_accent
            else self.palette().color(QPalette.ColorRole.Highlight)
        )
        if not accent.isValid():
            accent = QColor("#c02c83")

        pulse = 0.72 + (0.28 * (0.5 + 0.5 * sin(self._animation_angle / 22)))
        background = QColor(accent)
        background.setAlpha(55)
        painter.setPen(
            QPen(
                background,
                2.0,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
            )
        )
        painter.drawArc(ring, 0, 360 * 16)

        foreground = QColor(accent)
        foreground.setAlpha(int(255 * pulse))
        painter.setPen(
            QPen(
                foreground,
                2.4,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
            )
        )
        if self.is_indeterminate:
            painter.drawArc(
                ring,
                -self._animation_angle * 16,
                -100 * 16,
            )
        else:
            percent = self.progress_percent or 0
            painter.drawArc(
                ring,
                90 * 16,
                -int(360 * percent / 100) * 16,
            )
            painter.drawArc(
                ring,
                -self._animation_angle * 16,
                -20 * 16,
            )
        painter.end()
