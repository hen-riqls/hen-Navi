# 📁 _BROWSER_/window_navigation.py
"""Endereço, buscas e navegação da janela do navegador."""

from __future__ import annotations

import os
import sys

from _BROWSER_.page import BrowserPage
from _CONFIGURA_ import TEXTO_UI
from _SERVICOS_.search_suggestions import collect_site_suggestions
from _ULTILIDADES_.popups import popup_aviso, popup_pergunta
from _ULTILIDADES_.utils import is_http_url, resolve_address, search_url
from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QMessageBox


class BrowserWindowNavigationMixin:
    """Busca, sugestões do endereço e comandos de navegação."""

    def _queue_home_search(
        self,
        query: str,
        source_page: BrowserPage | None = None,
    ):
        query = str(query or "")
        QTimer.singleShot(
            0,
            lambda query=query, page=source_page:
            self._search_from_home(query, page),
        )

    def _search_from_home(
        self,
        query: str,
        source_page: BrowserPage | None = None,
    ):
        query = (query or "").strip()
        if not query:
            return
        target = resolve_address(
            query,
            self.controller.search_engine,
        )
        if not is_http_url(target):
            return
        if target == search_url(query, self.controller.search_engine):
            self._record_search_query(query)
        if source_page is None:
            view = self._current_view()
        else:
            index = self._page_index(source_page)
            view = self.tabs.widget(index) if index >= 0 else None
        if not isinstance(view, QWebEngineView):
            self.open_url_new_tab(target)
            return
        view.setUrl(QUrl(target))
        if not self.private:
            self.controller.notify_session_change()

    def _record_search_query(self, query: str):
        if self.private:
            return
        self.controller.storage.record_search_query(query)

    def _on_address_text_edited(self, text: str):
        if self._current_view() is None:
            self.search_suggestion_service.cancel("address")
            self._address_suggestion_query = ""
            self._address_suggestion_targets.clear()
            self._address_suggestion_queries.clear()
            self._address_suggestion_model.setStringList([])
            self.address_completer.popup().hide()
            return
        query = (text or "").strip()
        self._address_suggestion_query = query
        self._update_address_suggestions(query)
        self.search_suggestion_service.request(
            "address",
            query,
            self.controller.search_engine,
        )

    def _update_address_suggestions(
        self,
        query: str,
        search_suggestions: list[str] | None = None,
    ):
        local_sites = collect_site_suggestions(
            query,
            self.controller.storage.get_favorites(),
            [] if self.private else self.controller.storage.recent_unique(30),
        )
        targets: dict[str, str] = {}
        search_queries: dict[str, str] = {}
        for entry in local_sites:
            label = f'{entry["title"]} — {entry["host"]}'
            targets.setdefault(label, entry["url"])

        previous_queries = (
            []
            if self.private
            else self.controller.storage.recent_search_queries(query, 30)
        )
        for previous_query in previous_queries:
            label = (
                f'{previous_query} — {TEXTO_UI["search_suggestion_label"]}'
            )
            targets.setdefault(
                label,
                search_url(previous_query, self.controller.search_engine),
            )
            search_queries.setdefault(label, previous_query)

        for suggestion in search_suggestions or []:
            label = (
                f'{suggestion} — {TEXTO_UI["search_suggestion_label"]}'
            )
            targets.setdefault(
                label,
                search_url(suggestion, self.controller.search_engine),
            )
            search_queries.setdefault(label, suggestion)

        self._address_suggestion_targets = targets
        self._address_suggestion_queries = search_queries
        self._address_suggestion_model.setStringList(list(targets))
        if query and targets:
            self.address_completer.setCompletionPrefix("")
            self.address_completer.complete()
        else:
            self.address_completer.popup().hide()

    def _on_address_suggestion_activated(self, label: str):
        target = self._address_suggestion_targets.get(str(label))
        if not target:
            return
        query = self._address_suggestion_queries.get(str(label))
        if query:
            self._record_search_query(query)
        self.search_suggestion_service.cancel("address")
        self.address_bar.setText(target)
        self.navigate_address()

    def _request_home_search_suggestions(
        self,
        source: str,
        page: BrowserPage,
        query: str,
    ):
        page_url = page.url()
        if (
            page_url.scheme().lower() != "file"
            or os.path.realpath(page_url.toLocalFile()) != page.home_file_path
        ):
            return
        self.search_suggestion_service.request(
            source,
            query,
            self.controller.search_engine,
        )

    def _on_search_suggestions_ready(
        self,
        source: str,
        query: str,
        suggestions: list[str],
    ):
        if source == "address":
            if query != self._address_suggestion_query:
                return
            self._update_address_suggestions(query, suggestions)
            return

        bridge_entry = self._home_suggestion_bridges.get(source)
        if bridge_entry is None:
            return
        page, bridge = bridge_entry
        page_url = page.url()
        if (
            page_url.scheme().lower() != "file"
            or os.path.realpath(page_url.toLocalFile()) != page.home_file_path
        ):
            return
        bridge.suggestionsReady.emit(query, suggestions)

    def _forget_home_suggestion_bridge(self, source: str):
        self._home_suggestion_bridges.pop(source, None)
        self.search_suggestion_service.cancel(source)

    def navigate_address(self, *_):
        query = self.address_bar.text().strip()
        target = resolve_address(
            query,
            self.controller.search_engine,
        )
        if not target:
            return
        if target == search_url(query, self.controller.search_engine):
            self._record_search_query(query)
        view = self._current_view()
        if view:
            view.setUrl(QUrl(target))
            if not self.private:
                self.controller.notify_session_change()
        else:
            self.open_url_new_tab(target)

    def go_back(self, *_):
        view = self._current_view()
        if view:
            view.back()

    def go_forward(self, *_):
        view = self._current_view()
        if view:
            view.forward()

    def reload_current(self, *_):
        view = self._current_view()
        if view:
            view.reload()
            return
        widget = self.tabs.currentWidget()
        if widget is not None and widget is getattr(self, "_hentube_widget", None):
            widget.refresh()

    def open_current_page_in_system_browser(self, *_):
        view = self._current_view()
        if view is None:
            return

        url = view.url()
        if not is_http_url(url.toString()):
            return

        if self.private:
            answer = popup_pergunta(
                TEXTO_UI["external_browser_private_title"],
                TEXTO_UI["external_browser_private_message"],
                self,
                botao_padrao=QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return

        external_url = url
        if sys.platform == "win32":
            external_url = QUrl(f"microsoft-edge:{url.toString()}")

        if not QDesktopServices.openUrl(external_url):
            popup_aviso(
                TEXTO_UI["external_browser_open_error_title"],
                TEXTO_UI["external_browser_open_error_message"],
                self,
            )

    def go_home(self, *_):
        self.controller.refresh_home_pages()
        view = self._current_view()
        if view is None:
            self._create_tab(home=True, select=True)
            return
        page = view.page()
        if isinstance(page, BrowserPage):
            page.is_start_page_active = True
        current_url = view.url()
        if (
            current_url.scheme().lower() == "file"
            and os.path.realpath(current_url.toLocalFile())
            == os.path.realpath(self._start_page_path)
        ):
            return
        view.setUrl(QUrl.fromLocalFile(self._start_page_path))

    def focus_address(self, *_):
        self.address_bar.setFocus(Qt.FocusReason.ShortcutFocusReason)
        self.address_bar.selectAll()

    def _update_navigation_actions(self):
        view = self._current_view()
        self.back_action.setEnabled(bool(view and view.history().canGoBack()))
        self.forward_action.setEnabled(bool(view and view.history().canGoForward()))
