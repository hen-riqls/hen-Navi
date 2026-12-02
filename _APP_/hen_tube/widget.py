# 📁 _APP_/hen_tube/widget.py
"""Interface completa do hen-Tube, sem páginas QtWebEngine."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPoint, QRect, QSize, Qt, QThreadPool, QTimer, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QSplitter,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from _APPDATA_ import appdata
from _CONFIGURA_ import TEXTO_UI
from _HENTUBE_ import HenTubeService, HenTubeStorage
from _THREADS_.hen_tube import HenTubeTask
from _ULTILIDADES_.icones import (
    ico_config,
    ico_favoritos,
    ico_historico,
    ico_home,
    ico_inscricoes,
    ico_video_download,
)

from .player import HenTubePlayer
from .video_card import VideoCard


class HenTubeWidget(QWidget):
    """Widget local de vídeos; nunca navega para páginas do YouTube."""

    supports_video_download = True
    downloadRequested = Signal(str)

    def __init__(
        self,
        *,
        private: bool = False,
        storage_path: str | Path | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.setObjectName("henTubeWidget")
        self.private = bool(private)
        path = storage_path or Path(appdata.pasta_config) / "hen_tube.sqlite"
        self.storage = HenTubeStorage(path, persistent=not self.private)
        self.service = HenTubeService(self.storage)
        self._tasks: dict[int, HenTubeTask] = {}
        self._contexts: dict[int, dict] = {}
        self._request_id = 0
        self._search_generation = 0
        self._active_search_id = 0
        self._active_stream_id = 0
        self._thumbnail_pending: set[str] = set()
        self._loaded_thumbnail_urls: set[str] = set()
        self._cards: list[tuple[VideoCard, QScrollArea]] = []
        self._short_cards: list[VideoCard] = []
        self._video_cards: list[VideoCard] = []
        self._page = 1
        self._has_more = False
        self._page_loading = False
        self._feed_mode = "recommendations"
        self._active_query = ""
        self._recommendation_seen_ids: set[str] = set()
        self._active_channel_url: str | None = None
        self._current_video: dict | None = None
        self._current_stream: dict | None = None
        self._resume_position = 0
        self._closing = False
        self._sponsor_enabled = bool(
            self.storage.get_setting("sponsorblock", False)
        )
        self._default_quality = self._normalize_quality(
            self.storage.get_setting("default_quality", 720)
        )

        self._build_interface()
        self._refresh_history()
        self._refresh_subscriptions()
        self._refresh_favorites()
        self._load_last_watched()
        self._load_recommendations()

        self._progress_timer = QTimer(self)
        self._progress_timer.setInterval(5000)
        self._progress_timer.timeout.connect(self._save_progress)
        self.player.positionChanged.connect(self._on_player_position)

    @staticmethod
    def _normalize_quality(value) -> int:
        try:
            value = int(value)
        except (TypeError, ValueError):
            value = 720
        return value if value in HenTubeService.QUALITY_CHOICES else 720

    def _build_interface(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        self.sidebar = QFrame(self)
        self.sidebar.setObjectName("henTubeSidebar")
        self.sidebar.setFixedWidth(52)
        side_layout = QVBoxLayout(self.sidebar)
        side_layout.setContentsMargins(4, 8, 4, 8)
        side_layout.setSpacing(5)
        brand = QToolButton(self.sidebar)
        brand.setObjectName("henTubeBrand")
        brand.setIcon(ico_video_download())
        brand.setIconSize(QSize(19, 19))
        brand.setToolTip("hen-Tube")
        brand.setAccessibleName("hen-Tube")
        brand.setAutoRaise(True)
        brand.setFixedSize(40, 40)
        side_layout.addWidget(brand, 0, Qt.AlignmentFlag.AlignHCenter)

        self._side_pages = QStackedWidget(self.sidebar)
        self._side_pages.addWidget(self._create_side_home())
        self.history_list = QListWidget(self.sidebar)
        self.history_list.itemDoubleClicked.connect(self._play_history_item)
        self._side_pages.addWidget(self._create_list_page(
            TEXTO_UI["hentube_history"],
            self.history_list,
            self._create_clear_history_button(),
        ))
        self.subscription_list = QListWidget(self.sidebar)
        self.subscription_list.itemDoubleClicked.connect(
            self._open_subscription
        )
        self._side_pages.addWidget(self._create_list_page(
            TEXTO_UI["hentube_subscriptions"],
            self.subscription_list,
        ))
        self.favorite_list = QListWidget(self.sidebar)
        self.favorite_list.itemDoubleClicked.connect(self._play_favorite_item)
        self._side_pages.addWidget(self._create_list_page(
            TEXTO_UI["hentube_favorites"],
            self.favorite_list,
        ))
        self._side_pages.addWidget(self._create_settings_page())
        self._navigation_dialog = QDialog(self)
        self._navigation_dialog.setObjectName("henTubeNavigationDialog")
        self._navigation_dialog.setModal(False)
        self._navigation_dialog.setWindowTitle("hen-Tube")
        self._navigation_dialog.setMinimumSize(280, 420)
        navigation_layout = QVBoxLayout(self._navigation_dialog)
        navigation_layout.setContentsMargins(8, 8, 8, 8)
        navigation_layout.addWidget(self._side_pages, 1)

        self.sidebar_buttons: list[QToolButton] = []
        for label, page_index, icon in (
            (TEXTO_UI["hentube_home"], 0, ico_home()),
            (TEXTO_UI["hentube_history"], 1, ico_historico()),
            (TEXTO_UI["hentube_subscriptions"], 2, ico_inscricoes()),
            (TEXTO_UI["hentube_favorites"], 3, ico_favoritos()),
            (TEXTO_UI["hentube_settings"], 4, ico_config()),
        ):
            button = QToolButton(self.sidebar)
            button.setObjectName("henTubeSidebarButton")
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
            button.setAutoRaise(True)
            button.setFixedSize(40, 40)
            button.setIconSize(QSize(18, 18))
            button.setIcon(icon)
            button.setToolTip(label)
            button.setAccessibleName(label)
            button.clicked.connect(
                lambda _checked=False, index=page_index, title=label:
                self._navigate_side_page(index, title)
            )
            self.sidebar_buttons.append(button)
            side_layout.addWidget(button, 0, Qt.AlignmentFlag.AlignHCenter)
        side_layout.addStretch(1)
        root.addWidget(self.sidebar)

        main = QWidget(self)
        main_layout = QVBoxLayout(main)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(6)

        header = QHBoxLayout()
        self.sidebar_toggle = QPushButton("☰", main)
        self.sidebar_toggle.setToolTip(TEXTO_UI["hentube_toggle_sidebar"])
        self.sidebar_toggle.clicked.connect(self._toggle_sidebar)
        header.addWidget(self.sidebar_toggle)
        self.search_field = QLineEdit(main)
        self.search_field.setObjectName("henTubeSearch")
        self.search_field.setPlaceholderText(TEXTO_UI["hentube_search_placeholder"])
        self.search_field.returnPressed.connect(self.search)
        header.addWidget(self.search_field, 1)
        self.search_button = QPushButton(TEXTO_UI["hentube_search"], main)
        self.search_button.setObjectName("henTubeSearchButton")
        self.search_button.clicked.connect(self.search)
        header.addWidget(self.search_button)
        self.filter_combo = QComboBox(main)
        self.filter_combo.addItem(TEXTO_UI["hentube_filter_all"], "all")
        self.filter_combo.addItem(TEXTO_UI["hentube_filter_shorts"], "short")
        self.filter_combo.addItem(TEXTO_UI["hentube_filter_videos"], "video")
        self.filter_combo.currentIndexChanged.connect(self._apply_filter)
        header.addWidget(self.filter_combo)
        main_layout.addLayout(header)

        self.player = HenTubePlayer(TEXTO_UI, main)
        self.player.theaterModeChanged.connect(self._set_theater_mode)

        details_panel = QWidget(main)
        details_layout = QVBoxLayout(details_panel)
        details_layout.setContentsMargins(0, 0, 0, 0)
        details_layout.setSpacing(6)

        self.video_title = QLabel(
            TEXTO_UI["hentube_last_watched"],
            details_panel,
        )
        self.video_title.setObjectName("henTubeVideoTitle")
        self.video_title.setWordWrap(True)
        details_layout.addWidget(self.video_title)
        self.video_description = QLabel("", details_panel)
        self.video_description.setObjectName("henTubeDescription")
        self.video_description.setWordWrap(True)
        self.video_description.setTextFormat(Qt.TextFormat.PlainText)
        self.video_description.setMaximumHeight(52)
        details_layout.addWidget(self.video_description)
        info_row = QHBoxLayout()
        self.video_channel = QLabel("", details_panel)
        self.video_channel.setObjectName("henTubeVideoChannel")
        info_row.addWidget(self.video_channel, 1)
        self.resume_button = QPushButton(
            TEXTO_UI["hentube_continue"],
            details_panel,
        )
        self.resume_button.clicked.connect(self._continue_last_video)
        self.resume_button.hide()
        info_row.addWidget(self.resume_button)
        self.favorite_current_button = QPushButton(
            TEXTO_UI["hentube_favorite"],
            details_panel,
        )
        self.favorite_current_button.clicked.connect(
            self._toggle_current_favorite
        )
        self.favorite_current_button.setEnabled(False)
        info_row.addWidget(self.favorite_current_button)
        self.subscribe_button = QPushButton(
            TEXTO_UI["hentube_subscribe"],
            details_panel,
        )
        self.subscribe_button.clicked.connect(
            self._toggle_current_subscription
        )
        self.subscribe_button.setEnabled(False)
        info_row.addWidget(self.subscribe_button)
        details_layout.addLayout(info_row)

        control_row = QHBoxLayout()
        self.sponsorblock_player_checkbox = QCheckBox(
            TEXTO_UI["hentube_sponsorblock"],
            details_panel,
        )
        self.sponsorblock_player_checkbox.setChecked(self._sponsor_enabled)
        self.sponsorblock_player_checkbox.toggled.connect(
            self._set_sponsorblock_enabled
        )
        control_row.addWidget(self.sponsorblock_player_checkbox)
        control_row.addStretch(1)
        control_row.addWidget(
            QLabel(TEXTO_UI["hentube_quality"], details_panel)
        )
        self.quality_combo = self._quality_combo(details_panel)
        self.quality_combo.currentIndexChanged.connect(self._on_quality_changed)
        control_row.addWidget(self.quality_combo)
        details_layout.addLayout(control_row)

        self.status_label = QLabel("", details_panel)
        self.status_label.setObjectName("henTubeStatus")
        self.status_label.setWordWrap(True)
        details_layout.addWidget(self.status_label)

        self.load_more_button = QPushButton(
            TEXTO_UI["hentube_load_more"],
            details_panel,
        )
        self.load_more_button.setObjectName("henTubeLoadMoreButton")
        self.load_more_button.clicked.connect(self._load_next_page)
        self.load_more_button.hide()
        details_layout.addWidget(self.load_more_button)

        self._content_splitter = QSplitter(Qt.Orientation.Vertical, main)
        self._content_splitter.setObjectName("henTubeContentSplitter")
        self._content_splitter.setChildrenCollapsible(False)
        self._content_splitter.setHandleWidth(7)
        self._content_splitter.addWidget(self.player)
        self._content_splitter.addWidget(details_panel)
        self._content_splitter.setStretchFactor(0, 3)
        self._content_splitter.setStretchFactor(1, 2)
        self._content_splitter.setSizes([620, 360])

        columns = QSplitter(Qt.Orientation.Horizontal, main)
        columns.setObjectName("henTubeResultsSplitter")
        columns.setChildrenCollapsible(False)
        columns.setHandleWidth(6)
        shorts_column, self.shorts_scroll, self.shorts_layout = (
            self._create_video_column(TEXTO_UI["hentube_shorts"])
        )
        videos_column, self.videos_scroll, self.videos_layout = (
            self._create_video_column(TEXTO_UI["hentube_videos"])
        )
        shorts_column.setObjectName("henTubeShortsColumn")
        shorts_column.setMinimumWidth(175)
        videos_column.setObjectName("henTubeVideosColumn")
        videos_column.setMinimumWidth(220)
        self._content_splitter.setMinimumWidth(300)
        columns.addWidget(shorts_column)
        columns.addWidget(self._content_splitter)
        columns.addWidget(videos_column)
        columns.setStretchFactor(0, 1)
        columns.setStretchFactor(1, 3)
        columns.setStretchFactor(2, 2)
        columns.setSizes([250, 760, 430])
        self.results_splitter = columns
        main_layout.addWidget(columns, 1)
        root.addWidget(main, 1)

        self.shorts_scroll.verticalScrollBar().valueChanged.connect(
            self._on_scroll
        )
        self.videos_scroll.verticalScrollBar().valueChanged.connect(
            self._on_scroll
        )

    def _set_theater_mode(self, enabled: bool) -> None:
        height = max(1, self._content_splitter.height())
        player_ratio = 0.78 if enabled else 0.60
        player_height = int(height * player_ratio)
        self._content_splitter.setSizes(
            [player_height, max(1, height - player_height)]
        )

    def _quality_combo(self, parent) -> QComboBox:
        combo = QComboBox(parent)
        for quality in HenTubeService.QUALITY_CHOICES:
            combo.addItem(f"{quality}p", quality)
        index = combo.findData(self._default_quality)
        combo.setCurrentIndex(max(0, index))
        return combo

    def _create_side_home(self) -> QWidget:
        page = QWidget(self.sidebar)
        layout = QVBoxLayout(page)
        text = QLabel(TEXTO_UI["hentube_side_home"], page)
        text.setWordWrap(True)
        layout.addWidget(text)
        layout.addStretch(1)
        return page

    def _create_list_page(
        self,
        title: str,
        content: QWidget,
        extra: QWidget | None = None,
    ) -> QWidget:
        page = QWidget(self.sidebar)
        layout = QVBoxLayout(page)
        heading = QLabel(title, page)
        heading.setObjectName("henTubeSidebarHeading")
        layout.addWidget(heading)
        layout.addWidget(content, 1)
        if extra is not None:
            layout.addWidget(extra)
        return page

    def _create_clear_history_button(self) -> QPushButton:
        self.clear_history_button = QPushButton(
            TEXTO_UI["hentube_clear_history"],
            self.sidebar,
        )
        self.clear_history_button.setObjectName("henTubeClearHistoryButton")
        self.clear_history_button.clicked.connect(self._clear_history)
        return self.clear_history_button

    def _create_settings_page(self) -> QWidget:
        page = QWidget(self.sidebar)
        layout = QVBoxLayout(page)
        heading = QLabel(TEXTO_UI["hentube_settings"], page)
        heading.setObjectName("henTubeSidebarHeading")
        layout.addWidget(heading)
        self.sponsorblock_settings_checkbox = QCheckBox(
            TEXTO_UI["hentube_sponsorblock"],
            page,
        )
        self.sponsorblock_settings_checkbox.setChecked(self._sponsor_enabled)
        self.sponsorblock_settings_checkbox.toggled.connect(
            self._set_sponsorblock_enabled
        )
        layout.addWidget(self.sponsorblock_settings_checkbox)
        layout.addWidget(QLabel(TEXTO_UI["hentube_default_quality"], page))
        self.default_quality_combo = self._quality_combo(page)
        self.default_quality_combo.currentIndexChanged.connect(
            self._set_default_quality
        )
        layout.addWidget(self.default_quality_combo)
        privacy_note = QLabel(TEXTO_UI["hentube_no_login_note"], page)
        privacy_note.setWordWrap(True)
        layout.addWidget(privacy_note)
        self.update_button = QPushButton(
            TEXTO_UI["hentube_update_button"],
            page,
        )
        self.update_button.setObjectName("henTubeUpdateButton")
        self.update_button.clicked.connect(self._copy_update_command)
        layout.addWidget(self.update_button)
        layout.addStretch(1)
        return page

    def _copy_update_command(self) -> None:
        QApplication.clipboard().setText(
            TEXTO_UI["hentube_update_command"]
        )
        self._set_status(TEXTO_UI["hentube_update_copied"])

    def _create_video_column(self, title: str):
        container = QWidget(self)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(2, 2, 2, 2)
        heading = QLabel(title, container)
        heading.setObjectName("henTubeColumnHeading")
        layout.addWidget(heading)
        scroll = QScrollArea(container)
        scroll.setWidgetResizable(True)
        scroll.setObjectName("henTubeResultsScroll")
        content = QWidget(scroll)
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(3, 3, 3, 3)
        content_layout.setSpacing(5)
        content_layout.addStretch(1)
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)
        return container, scroll, content_layout

    def _toggle_sidebar(self) -> None:
        self.sidebar.setVisible(not self.sidebar.isVisible())

    def _navigate_side_page(self, index: int, title: str) -> None:
        already_open = (
            self._navigation_dialog.isVisible()
            and self._side_pages.currentIndex() == index
        )
        self._side_pages.setCurrentIndex(index)
        if index == 0:
            self._navigation_dialog.hide()
            self._go_home()
            return
        if already_open:
            self._navigation_dialog.hide()
            return
        self._navigation_dialog.setWindowTitle(title)
        self._navigation_dialog.show()
        self._navigation_dialog.raise_()
        self._navigation_dialog.activateWindow()

    def _go_home(self) -> None:
        self.search_field.clear()
        if self.filter_combo.currentData() != "all":
            self.filter_combo.setCurrentIndex(0)

        should_load_home = (
            self._feed_mode != "recommendations"
            or self._page != 1
            or self._active_channel_url is not None
            or (not self._page_loading and not self._cards)
        )
        if should_load_home:
            self._load_recommendations()

    def search(self, *_):
        query = self.search_field.text().strip()
        if not query:
            self.status_label.setText(TEXTO_UI["hentube_search_empty"])
            return
        self._active_channel_url = None
        self._search_generation += 1
        self._page = 1
        self._has_more = False
        self._page_loading = True
        self._feed_mode = "search"
        self._active_query = query
        self._clear_results()
        self.status_label.setText(TEXTO_UI["hentube_searching"])
        self._start_search(query, page=1)

    def _load_recommendations(self) -> None:
        self._feed_mode = "recommendations"
        self._active_query = ""
        self._active_channel_url = None
        self._page = 1
        self._has_more = False
        self._page_loading = True
        self._recommendation_seen_ids.clear()
        self._clear_results()
        self.status_label.setText(
            TEXTO_UI["hentube_recommendations_loading"]
        )
        self._start_recommendations(page=1)

    def refresh(self) -> None:
        """Reload the first page of the active feed or search."""
        if self._feed_mode == "recommendations":
            self._load_recommendations()
            return
        self._search_generation += 1
        self._page = 1
        self._has_more = False
        self._page_loading = True
        self._clear_results()
        self.status_label.setText(TEXTO_UI["hentube_searching"])
        self._start_search(
            self._active_query,
            page=1,
            channel_url=self._active_channel_url,
        )

    def _start_search(
        self,
        query: str,
        *,
        page: int,
        channel_url: str | None = None,
    ) -> None:
        self._feed_mode = "search"
        self._active_query = query
        self._page_loading = True
        request_id = self._start_task(
            "search",
            {
                "query": query,
                "page": page,
                "channel_url": channel_url,
            },
        )
        self._active_search_id = request_id

    def _start_recommendations(self, *, page: int) -> None:
        self._page_loading = True
        self._start_task(
            "recommendations",
            {
                "page": page,
                "page_size": HenTubeService.PAGE_SIZE,
            },
        )

    def _load_next_page(self) -> None:
        if self._page_loading or not self._has_more:
            return
        self._page_loading = True
        next_page = self._page + 1
        self.load_more_button.setEnabled(False)
        if self._feed_mode == "recommendations":
            self._start_recommendations(page=next_page)
        else:
            self._start_search(
                self._active_query,
                page=next_page,
                channel_url=self._active_channel_url,
            )

    def _on_scroll(self, value: int) -> None:
        self._load_visible_thumbnails()
        bar = self.sender()
        if bar is not None and bar.maximum() > 0:
            if value >= int(bar.maximum() * 0.86):
                self._load_next_page()

    def _clear_results(self) -> None:
        self._short_cards.clear()
        self._video_cards.clear()
        self._cards.clear()
        self._has_more = False
        self.load_more_button.hide()
        self.load_more_button.setEnabled(True)
        self._clear_layout(self.shorts_layout)
        self._clear_layout(self.videos_layout)

    @staticmethod
    def _clear_layout(layout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        layout.addStretch(1)

    def _append_card(self, video: dict) -> None:
        card = VideoCard(video)
        card.playRequested.connect(self._play_video)
        card.downloadRequested.connect(self.downloadRequested.emit)
        card.favoriteRequested.connect(self._toggle_favorite)
        card.set_favorite_state(
            self.storage.is_favorite(str(video.get("video_id") or ""))
        )
        if video.get("is_short"):
            self.shorts_layout.insertWidget(
                max(0, self.shorts_layout.count() - 1),
                card,
            )
            self._short_cards.append(card)
            scroll = self.shorts_scroll
        else:
            self.videos_layout.insertWidget(
                max(0, self.videos_layout.count() - 1),
                card,
            )
            self._video_cards.append(card)
            scroll = self.videos_scroll
        self._cards.append((card, scroll))
        thumbnail_url = str(video.get("thumbnail_url") or "")
        if thumbnail_url:
            cached = self.storage.get_thumbnail(thumbnail_url)
            if cached is not None:
                card.set_thumbnail(cached)
            else:
                self._load_visible_thumbnails()

    def _load_visible_thumbnails(self) -> None:
        if self._closing:
            return
        for card, scroll in self._cards:
            url = str(card.video.get("thumbnail_url") or "")
            if (
                not url
                or url in self._loaded_thumbnail_urls
                or url in self._thumbnail_pending
            ):
                continue
            top_left = card.mapTo(scroll.viewport(), QPoint(0, 0))
            rect = QRect(top_left, card.size())
            if not rect.intersects(scroll.viewport().rect()):
                continue
            self._thumbnail_pending.add(url)
            self._start_task(
                "thumbnail",
                {"url": url},
                context={"url": url},
            )

    def _apply_filter(self, *_):
        filter_value = str(self.filter_combo.currentData() or "all")
        for card in self._short_cards:
            card.setVisible(filter_value in {"all", "short"})
        for card in self._video_cards:
            card.setVisible(filter_value in {"all", "video"})

    def _start_task(
        self,
        operation: str,
        arguments: dict,
        *,
        context: dict | None = None,
    ) -> int:
        self._request_id += 1
        request_id = self._request_id
        task = HenTubeTask(
            self.service,
            operation,
            request_id,
            arguments,
        )
        task.signals.result.connect(self._on_task_result)
        task.signals.failed.connect(self._on_task_failed)
        task.signals.finished.connect(self._on_task_finished)
        self._tasks[request_id] = task
        self._contexts[request_id] = {
            "operation": operation,
            **(context or {}),
        }
        if operation == "stream":
            self._active_stream_id = request_id
        if operation == "search":
            self._active_search_id = request_id
        if operation == "recommendations":
            self._active_search_id = request_id
        QThreadPool.globalInstance().start(task)
        return request_id

    def _on_task_result(self, operation: str, request_id: int, result) -> None:
        if self._closing:
            return
        context = self._contexts.get(request_id, {})
        if operation == "search":
            if request_id != self._active_search_id:
                return
            self._page_loading = False
            videos = result.get("videos") or []
            for video in videos:
                self._append_card(video)
            self._page = int(result.get("page") or self._page)
            self._has_more = bool(result.get("has_more"))
            self.load_more_button.setVisible(self._has_more)
            self.load_more_button.setEnabled(True)
            if not videos and self._page == 1:
                self.status_label.setText(TEXTO_UI["hentube_no_results"])
            else:
                self.status_label.setText(
                    TEXTO_UI["hentube_result_count"].format(count=len(videos))
                )
            self._apply_filter()
            self._load_visible_thumbnails()
            return
        if operation == "recommendations":
            if request_id != self._active_search_id:
                return
            self._page_loading = False
            videos = result.get("videos") or []
            for video in videos:
                video_id = str(video.get("video_id") or "")
                if (
                    video_id
                    and video_id in self._recommendation_seen_ids
                ):
                    continue
                if video_id:
                    self._recommendation_seen_ids.add(video_id)
                self._append_card(video)
            self._page = int(result.get("page") or self._page)
            self._has_more = bool(result.get("has_more"))
            self.load_more_button.setVisible(self._has_more)
            self.load_more_button.setEnabled(True)
            if videos or self._page == 1:
                self.status_label.setText(
                    (
                        TEXTO_UI["hentube_discovery"]
                        if result.get("source") == "discovery"
                        else TEXTO_UI["hentube_recommendations"]
                    )
                    if videos else TEXTO_UI["hentube_no_results"]
                )
            self._apply_filter()
            self._load_visible_thumbnails()
            return
        if operation == "thumbnail":
            url = str(context.get("url") or "")
            self._thumbnail_pending.discard(url)
            self._loaded_thumbnail_urls.add(url)
            for card, _scroll in self._cards:
                if card.video.get("thumbnail_url") == url:
                    card.set_thumbnail(result)
            if context.get("resume") and self._current_video is None:
                self.player.show_poster(result)
            return
        if operation == "stream":
            if request_id != self._active_stream_id:
                return
            self._current_stream = dict(result)
            if self._current_video is not None:
                self._current_video["description"] = str(
                    result.get("description") or ""
                )
                self.video_description.setText(
                    self._current_video["description"]
                )
            if self.player.set_stream(
                result,
                position_ms=self._resume_position,
                sponsor_segments=(
                    result.get("sponsor_segments") or []
                    if self._sponsor_enabled
                    else []
                ),
            ):
                self._progress_timer.start()
                self._resume_position = 0
                self._set_status(
                    str(result.get("message") or TEXTO_UI["hentube_playing"])
                )
                self._save_progress()

    def _on_task_failed(self, operation: str, request_id: int, error: str) -> None:
        if self._closing:
            return
        context = self._contexts.get(request_id, {})
        if operation == "thumbnail":
            self._thumbnail_pending.discard(str(context.get("url") or ""))
            return
        if operation == "search":
            if request_id != self._active_search_id:
                return
            self._page_loading = False
            self.load_more_button.setEnabled(True)
        elif operation == "recommendations":
            if request_id != self._active_search_id:
                return
            self._page_loading = False
            self.load_more_button.setEnabled(True)
        elif operation == "stream" and request_id != self._active_stream_id:
            return
        self._set_status(error or TEXTO_UI["hentube_generic_error"])
        self.player.show_message(error or TEXTO_UI["hentube_generic_error"])

    def _on_task_finished(self, request_id: int) -> None:
        self._tasks.pop(request_id, None)
        self._contexts.pop(request_id, None)
        if self._closing and not self._tasks:
            self.storage.close()

    def _play_video(self, video: dict) -> None:
        self._begin_play(video, resume_position=0)

    def _begin_play(self, video: dict, *, resume_position: int) -> None:
        clean_video = dict(video)
        self._current_video = clean_video
        self._current_stream = None
        self._resume_position = max(0, int(resume_position))
        self.video_title.setText(str(clean_video.get("title") or "Vídeo"))
        self.video_channel.setText(str(clean_video.get("channel") or ""))
        self.video_description.setText(
            str(clean_video.get("description") or "")
        )
        self.favorite_current_button.setEnabled(True)
        self.resume_button.hide()
        self.favorite_current_button.setText(
            TEXTO_UI["hentube_remove_favorite"]
            if self.storage.is_favorite(str(clean_video.get("video_id") or ""))
            else TEXTO_UI["hentube_favorite"]
        )
        self.subscribe_button.setEnabled(
            bool(clean_video.get("channel_id") and clean_video.get("channel_url"))
        )
        self._update_subscribe_button()
        self._set_status(TEXTO_UI["hentube_preparing_stream"])
        self._start_task(
            "stream",
            {
                "video_url": str(clean_video.get("webpage_url") or ""),
                "quality": int(self.quality_combo.currentData() or 720),
                "sponsorblock": self._sponsor_enabled,
            },
        )
        self.storage.save_progress(
            clean_video,
            self._resume_position / 1000,
        )
        self._refresh_history()

    def _on_quality_changed(self, *_):
        quality = int(self.quality_combo.currentData() or 720)
        if self.default_quality_combo.findData(quality) >= 0:
            self.default_quality_combo.setCurrentIndex(
                self.default_quality_combo.findData(quality)
            )
        if self._current_video is None or self._current_stream is None:
            return
        position = self.player.position()
        self.player.pause()
        self._resume_position = position
        self._set_status(TEXTO_UI["hentube_changing_quality"])
        self._start_task(
            "stream",
            {
                "video_url": str(self._current_video.get("webpage_url") or ""),
                "quality": quality,
                "sponsorblock": self._sponsor_enabled,
            },
        )

    def _set_default_quality(self, *_):
        quality = int(self.default_quality_combo.currentData() or 720)
        self._default_quality = self._normalize_quality(quality)
        self.storage.set_setting("default_quality", self._default_quality)
        index = self.quality_combo.findData(self._default_quality)
        if index >= 0 and self.quality_combo.currentIndex() != index:
            self.quality_combo.setCurrentIndex(index)

    def _set_sponsorblock_enabled(self, enabled: bool) -> None:
        self._sponsor_enabled = bool(enabled)
        self.storage.set_setting("sponsorblock", self._sponsor_enabled)
        for checkbox in (
            getattr(self, "sponsorblock_settings_checkbox", None),
            getattr(self, "sponsorblock_player_checkbox", None),
        ):
            if checkbox is not None and checkbox.isChecked() != self._sponsor_enabled:
                checkbox.setChecked(self._sponsor_enabled)
        self.player.set_sponsor_enabled(self._sponsor_enabled)
        if (
            self._sponsor_enabled
            and self._current_video is not None
            and self._current_stream is not None
        ):
            self._on_quality_changed()

    def _save_progress(self) -> None:
        if self._current_video is None:
            return
        if not self.player.available:
            return
        self.storage.save_progress(
            self._current_video,
            self.player.position() / 1000,
        )

    def _on_player_position(self, _position: int) -> None:
        if self._current_video is not None and not self._progress_timer.isActive():
            self._progress_timer.start()

    def _load_last_watched(self) -> None:
        last = self.storage.get_last_watched()
        if not last:
            return
        video = self._history_to_video(last)
        self.video_title.setText(str(video.get("title") or "Último vídeo"))
        self.video_channel.setText(str(video.get("channel") or ""))
        self.resume_button.show()
        self._last_watched_video = video
        self._last_watched_position = int(
            float(last.get("position") or 0) * 1000
        )
        thumbnail_url = str(video.get("thumbnail_url") or "")
        if thumbnail_url:
            cached = self.storage.get_thumbnail(thumbnail_url)
            if cached is not None:
                self.player.show_poster(cached)
            else:
                self.player.set_poster_text(
                    TEXTO_UI["hentube_resume_preview"]
                )
                self._thumbnail_pending.add(thumbnail_url)
                self._start_task(
                    "thumbnail",
                    {"url": thumbnail_url},
                    context={"url": thumbnail_url, "resume": True},
                )
        else:
            self.player.set_poster_text(TEXTO_UI["hentube_resume_preview"])

    def _continue_last_video(self) -> None:
        video = getattr(self, "_last_watched_video", None)
        if video:
            self._begin_play(
                video,
                resume_position=getattr(self, "_last_watched_position", 0),
            )
            self.resume_button.hide()

    @staticmethod
    def _history_to_video(item: dict) -> dict:
        return {
            "video_id": item.get("video_id"),
            "title": item.get("title") or "Vídeo",
            "channel": item.get("channel") or "",
            "channel_id": item.get("channel_id") or "",
            "webpage_url": item.get("webpage_url") or "",
            "duration": item.get("duration") or 0,
            "thumbnail_url": item.get("thumbnail_url") or "",
            "is_short": False,
        }

    def _refresh_history(self) -> None:
        if not hasattr(self, "history_list"):
            return
        self.history_list.clear()
        for entry in self.storage.get_history(100):
            item = QListWidgetItem(
                f"{entry.get('title') or 'Vídeo'}\n{entry.get('channel') or ''}"
            )
            item.setData(Qt.ItemDataRole.UserRole, entry)
            self.history_list.addItem(item)

    def _play_history_item(self, item: QListWidgetItem) -> None:
        video = self._history_to_video(
            item.data(Qt.ItemDataRole.UserRole) or {}
        )
        entry = item.data(Qt.ItemDataRole.UserRole) or {}
        self._begin_play(
            video,
            resume_position=int(float(entry.get("position") or 0) * 1000),
        )
        self._navigation_dialog.hide()

    def _clear_history(self) -> None:
        self.storage.clear_history()
        self._refresh_history()
        self._set_status(TEXTO_UI["hentube_history_cleared"])

    def _refresh_subscriptions(self) -> None:
        if not hasattr(self, "subscription_list"):
            return
        self.subscription_list.clear()
        for channel in self.storage.get_subscriptions():
            item = QListWidgetItem(
                str(channel.get("channel") or channel.get("channel_url"))
            )
            item.setData(Qt.ItemDataRole.UserRole, channel)
            self.subscription_list.addItem(item)

    def _open_subscription(self, item: QListWidgetItem) -> None:
        channel = item.data(Qt.ItemDataRole.UserRole) or {}
        url = str(channel.get("channel_url") or "")
        if not url:
            return
        self._active_channel_url = url
        self._search_generation += 1
        self._page = 1
        self._has_more = False
        self._clear_results()
        self._set_status(TEXTO_UI["hentube_searching"])
        self._start_search("", page=1, channel_url=url)
        self._navigation_dialog.hide()

    def _refresh_favorites(self) -> None:
        if not hasattr(self, "favorite_list"):
            return
        self.favorite_list.clear()
        for favorite in self.storage.get_favorites():
            item = QListWidgetItem(
                f"{favorite.get('title') or 'Vídeo'}\n"
                f"{favorite.get('channel') or ''}"
            )
            item.setData(Qt.ItemDataRole.UserRole, favorite)
            self.favorite_list.addItem(item)

    def _play_favorite_item(self, item: QListWidgetItem) -> None:
        self._play_video(self._history_to_video(
            item.data(Qt.ItemDataRole.UserRole) or {}
        ))
        self._navigation_dialog.hide()

    def _toggle_favorite(self, video: dict) -> None:
        is_favorite = self.storage.toggle_favorite(video)
        if self._current_video and self._current_video.get("video_id") == video.get(
            "video_id"
        ):
            self.favorite_current_button.setText(
                TEXTO_UI["hentube_remove_favorite"]
                if is_favorite
                else TEXTO_UI["hentube_favorite"]
            )
        for card in self._short_cards + self._video_cards:
            if card.video.get("video_id") == video.get("video_id"):
                card.set_favorite_state(is_favorite)
        self._refresh_favorites()

    def _toggle_current_favorite(self) -> None:
        if self._current_video is not None:
            self._toggle_favorite(self._current_video)

    def _toggle_current_subscription(self) -> None:
        if self._current_video is None:
            return
        subscribed = self.storage.toggle_subscription(
            str(self._current_video.get("channel_id") or ""),
            str(self._current_video.get("channel") or ""),
            str(self._current_video.get("channel_url") or ""),
        )
        self._refresh_subscriptions()
        self.subscribe_button.setText(
            TEXTO_UI["hentube_unsubscribe"]
            if subscribed
            else TEXTO_UI["hentube_subscribe"]
        )

    def _update_subscribe_button(self) -> None:
        if not self._current_video:
            return
        channel_id = str(self._current_video.get("channel_id") or "")
        subscribed = any(
            item.get("channel_id") == channel_id
            for item in self.storage.get_subscriptions()
        )
        self.subscribe_button.setText(
            TEXTO_UI["hentube_unsubscribe"]
            if subscribed
            else TEXTO_UI["hentube_subscribe"]
        )

    def _set_status(self, text: str) -> None:
        self.status_label.setText(str(text or ""))
        if text:
            QTimer.singleShot(
                4500,
                lambda: self.status_label.clear()
                if self.status_label.text() == text
                else None,
            )

    def shutdown(self) -> None:
        if self._closing:
            return
        self._closing = True
        self._progress_timer.stop() if hasattr(self, "_progress_timer") else None
        self._save_progress()
        for task in list(self._tasks.values()):
            task.cancel()
        self.player.shutdown()
        if not self._tasks:
            self.storage.close()
