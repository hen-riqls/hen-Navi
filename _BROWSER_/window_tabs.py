# 📁 _BROWSER_/window_tabs.py
"""Criação, seleção, sessão e encerramento das abas do navegador."""

from __future__ import annotations

from _APP_.barra_direita_tools.explorer_tab import ExplorerTab
from _APP_.file_preview import FilePreviewTab
from _APP_.search_suggestions import HomeSearchBridge
from _APPDATA_ import appdata
from _CONFIGURA_ import TEXTO_UI, ZOOM_INICIAL
from _BROWSER_.page import BrowserPage
from _BROWSER_.window_controls import TabCloseButton
from _ULTILIDADES_.utils import is_http_url
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QColor
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineCore import QWebEnginePage
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QDialog, QVBoxLayout


class BrowserWindowTabsMixin:
    """Orquestra as abas Web e locais sem misturar detalhes de navegação."""

    def _create_tab(
        self,
        *,
        url: str | None = None,
        home: bool = False,
        blank: bool = False,
        select: bool = True,
        restored: bool = False,
        popup: bool = False,
    ) -> BrowserPage:
        view = QWebEngineView(self.tabs)
        view.setProperty("downloadPopup", bool(popup))
        home_path = self._start_page_path
        page = BrowserPage(
            self.profile,
            view,
            self,
            home_path,
            start_page=home,
            restored=restored,
        )
        bridge = HomeSearchBridge(page)
        channel = QWebChannel(page)
        channel.registerObject("homeSearch", bridge)
        page.set_search_suggestions_channel(channel)
        source = f"home:{id(page)}"
        self._home_suggestion_bridges[source] = (page, bridge)
        bridge.requestReceived.connect(
            lambda query, request_source=source, home_page=page:
            self._request_home_search_suggestions(
                request_source,
                home_page,
                query,
            )
        )
        bridge.searchRequested.connect(
            lambda query, home_page=page:
            self._queue_home_search(query, home_page),
            Qt.ConnectionType.QueuedConnection,
        )
        page.destroyed.connect(
            lambda *_args, request_source=source:
            self._forget_home_suggestion_bridge(request_source)
        )
        view.setPage(page)
        if popup or blank:
            page.setBackgroundColor(QColor(self._theme["background"]))
        view.setZoomFactor(ZOOM_INICIAL)
        view.urlChanged.connect(self._on_view_url_changed)
        view.titleChanged.connect(self._on_view_title_changed)
        view.iconChanged.connect(self._on_view_icon_changed)
        view.loadStarted.connect(self._on_load_started)
        view.loadProgress.connect(self._on_load_progress)
        view.loadFinished.connect(self._on_load_finished)

        if self.profile_lease:
            self.profile_lease.register_view(view)

        label = (
            TEXTO_UI["home_title"]
            if home and not blank
            else TEXTO_UI["new_tab"]
        )
        index = self.tabs.addTab(view, label)
        bar = self.tabs.tabBar()
        close_button = TabCloseButton(
            bar,
            font_size_px=self._theme["font_size_px"],
        )
        close_button.setToolTip(TEXTO_UI["close_tab"])
        close_button.setAccessibleName(TEXTO_UI["close_tab"])
        close_button.clicked.connect(
            lambda _checked=False, tab=view: self.close_tab(
                self.tabs.indexOf(tab)
            )
        )
        bar.setTabButton(
            index,
            bar.ButtonPosition.RightSide,
            close_button,
        )
        close_button.show()
        self.tabs.setTabToolTip(index, label)

        if select:
            self.tabs.setCurrentIndex(index)
        if url:
            view.setUrl(QUrl(url))
        elif home:
            view.setUrl(QUrl.fromLocalFile(home_path))
        elif blank:
            view.setUrl(QUrl("about:blank"))
        elif not popup:
            view.setUrl(QUrl.fromLocalFile(home_path))
            page.is_start_page_active = True
        self._update_location_and_favorite()
        return page

    def _current_view(self) -> QWebEngineView | None:
        widget = self.tabs.currentWidget()
        return widget if isinstance(widget, QWebEngineView) else None

    def _page_index(self, page: BrowserPage) -> int:
        for index in range(self.tabs.count()):
            view = self.tabs.widget(index)
            if isinstance(view, QWebEngineView) and view.page() is page:
                return index
        return -1

    def new_tab(self, *_):
        self._create_tab(home=True, select=True)
        if not self._initializing and not self.private:
            self.controller.notify_session_change()

    def open_url_new_tab(self, url: str):
        if not is_http_url(url):
            return
        self._create_tab(url=url, home=False, select=True)
        if not self._initializing and not self.private:
            self.controller.notify_session_change()

    def _create_popup_page(self, window_type):
        window_types = QWebEnginePage.WebWindowType
        if window_type in (
            window_types.WebBrowserWindow,
            window_types.WebDialog,
        ):
            popup_window = QDialog(self, Qt.WindowType.Window)
            popup_window.setAttribute(
                Qt.WidgetAttribute.WA_DeleteOnClose,
                True,
            )
            popup_window.resize(720, 640)
            popup_window.setWindowTitle(self.windowTitle())

            layout = QVBoxLayout(popup_window)
            layout.setContentsMargins(0, 0, 0, 0)
            view = QWebEngineView(popup_window)
            page = BrowserPage(
                self.profile,
                view,
                self,
                self._start_page_path,
            )
            view.setPage(page)
            page.setBackgroundColor(QColor(self._theme["background"]))
            view.setZoomFactor(ZOOM_INICIAL)
            layout.addWidget(view)

            page.titleChanged.connect(popup_window.setWindowTitle)
            page.iconChanged.connect(popup_window.setWindowIcon)
            page.windowCloseRequested.connect(popup_window.close)
            popup_window.finished.connect(
                lambda _result, closed_window=popup_window:
                self._forget_popup_window(closed_window)
            )
            self._popup_windows.append(popup_window)
            popup_window.show()
            popup_window.raise_()
            popup_window.activateWindow()
            view.setFocus()
            return page

        select = window_type != window_types.WebBrowserBackgroundTab
        current_view = self._current_view()
        return_page = current_view.page() if current_view else None
        page = self._create_tab(
            home=False,
            select=select,
            popup=True,
        )
        page.download_return_page = return_page
        if not self.private:
            self.controller.notify_session_change()
        return page

    def _forget_popup_window(self, popup_window: QDialog) -> None:
        if popup_window in self._popup_windows:
            self._popup_windows.remove(popup_window)

    def close_current_tab(self, *_):
        self.close_tab(self.tabs.currentIndex())

    def close_tab(self, index: int):
        if index < 0 or index >= self.tabs.count():
            return
        widget = self.tabs.widget(index)
        if self.tabs.is_pinned(widget):
            return
        if isinstance(widget, (ExplorerTab, FilePreviewTab)):
            widget.shutdown()
            if self.tabs.count() == 1:
                self.close()
                return
            self.tabs.removeTab(index)
            widget.deleteLater()
            if not self.private:
                self.controller.notify_session_change()
            return

        view = widget
        if not isinstance(view, QWebEngineView):
            return
        if self.tabs.count() == 1:
            self.close()
            return
        page = view.page()
        if isinstance(page, BrowserPage):
            self.controller.cancel_restore_page(page)
        self._release_ai_context(view)
        self.tabs.removeTab(index)
        self._dispose_view(view)
        if not self.private:
            self.controller.notify_session_change()

    def _dispose_view(self, view: QWebEngineView):
        page = view.page()
        if page:
            page.setAudioMuted(True)
            page.triggerAction(QWebEnginePage.WebAction.Stop)
        view.stop()
        view.deleteLater()

    def session_urls(self) -> list[str]:
        result: list[str] = []
        for index in range(self.tabs.count()):
            view = self.tabs.widget(index)
            if not isinstance(view, QWebEngineView):
                continue
            url = view.url().toString()
            if is_http_url(url):
                result.append(url)
        return result

    def refresh_start_pages(self):
        for index in range(self.tabs.count()):
            view = self.tabs.widget(index)
            if not isinstance(view, QWebEngineView):
                continue
            page = view.page()
            if isinstance(page, BrowserPage) and page.is_start_page_active:
                view.setUrl(QUrl.fromLocalFile(self._start_page_path))

    def _on_current_changed(self, _index: int):
        self._update_location_and_favorite()
        self._update_navigation_actions()
        self._update_page_action_state()
        self._sync_inspector_page()
        self._sync_devtools_page()
        self._set_ai_context(self._current_view())

    def _update_page_action_state(self):
        view = self._current_view()
        has_page = view is not None
        tabs = getattr(self, "tabs", None)
        current_widget = (
            tabs.currentWidget()
            if tabs is not None
            else None
        )
        is_hentube = (
            current_widget is not None
            and current_widget is getattr(self, "_hentube_widget", None)
        )
        url = view.url().toString() if view else ""
        is_http = has_page and is_http_url(url)

        if not has_page:
            if getattr(self, "_active_side_panel", None) in {
                "video",
                "notes",
                "inspector",
                "devtools",
                "ai",
            }:
                self._close_side_panel()
            find_bar = getattr(self, "find_bar", None)
            if find_bar is not None and find_bar.isVisible():
                self.hide_find_bar()

        action_states = {
            "reload_action": has_page or is_hentube,
            "favorite_action": is_http,
            "open_current_external_action": is_http,
            "password_manager_action": is_http and not self.private,
            "site_security_action": is_http,
            "site_privacy_action": is_http,
            "find_action": has_page,
            "zoom_in_action": has_page,
            "zoom_out_action": has_page,
            "zoom_reset_action": has_page,
            "media_diagnostic_action": has_page,
            "gpu_diagnostic_action": has_page,
            "notes_action": is_http and not self.private,
            "video_download_action": (
                is_http
                or bool(
                    getattr(
                        current_widget,
                        "supports_video_download",
                        False,
                    )
                )
            ),
            "inspect_action": has_page,
            "devtools_action": has_page,
            "ai_action": has_page,
            "visible_capture_action": has_page,
            "full_page_capture_action": has_page,
            "pdf_capture_action": has_page,
            "capture_shortcut_action": has_page,
        }
        for name, enabled in action_states.items():
            action = getattr(self, name, None)
            if action is not None:
                action.setEnabled(bool(enabled))

        button_states = {
            "capture_button": has_page,
            "video_download_button": (
                is_http
                or bool(
                    getattr(
                        current_widget,
                        "supports_video_download",
                        False,
                    )
                )
            ),
            "notes_button": is_http and not self.private,
            "ai_button": has_page,
            "translate_button": has_page,
        }
        for name, enabled in button_states.items():
            button = getattr(self, name, None)
            if button is not None:
                button.setEnabled(bool(enabled))

    def toggle_hentube_from_button(self, enabled: bool) -> None:
        self.controller.set_hentube_enabled(enabled)
        if enabled and self._hentube_widget is not None:
            self.tabs.setCurrentWidget(self._hentube_widget)

    def _on_hentube_enabled_changed(self, enabled: bool) -> None:
        self._apply_hentube_enabled(bool(enabled))

    def _apply_hentube_enabled(self, enabled: bool) -> None:
        if enabled:
            if self._hentube_widget is not None:
                return
            from _APP_.hen_tube import HenTubeWidget

            self._hentube_widget = HenTubeWidget(
                private=self.private,
                storage_path=appdata.pasta_config + "/hen_tube.sqlite",
                parent=self.tabs,
            )
            self._hentube_widget.downloadRequested.connect(
                self.open_hentube_download
            )
            index = self.tabs.add_pinned_tab(
                self._hentube_widget,
                TEXTO_UI["hentube_tab"],
            )
            self.tabs.setTabToolTip(index, TEXTO_UI["hentube_tab_tooltip"])
            self._update_page_action_state()
            return

        widget = self._hentube_widget
        if widget is None:
            return
        self._hentube_widget = None
        index = self.tabs.indexOf(widget)
        widget.shutdown()
        self.tabs.unpin_tab(widget)
        if index >= 0:
            self.tabs.removeTab(index)
        widget.deleteLater()
        self._update_page_action_state()
