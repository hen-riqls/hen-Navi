# 📁 _BROWSER_/window_history.py
"""Histórico e favoritos ligados à janela do navegador."""

from __future__ import annotations

from _APP_.barra_direita_tools.dialogs import (
    FavoriteEditorDialog,
    FavoritesDialog,
    HistoryDialog,
)
from _CONFIGURA_ import STATUS_CURTO_MS, TEXTO_UI
from _ULTILIDADES_.popups import popup_pergunta
from _ULTILIDADES_.utils import is_http_url
from PySide6.QtWidgets import QDialog, QMessageBox


class BrowserWindowHistoryMixin:
    """Ações de histórico e favoritos, respeitando o modo anônimo."""

    def toggle_favorite(self, *_):
        view = self._current_view()
        if not view:
            return
        url = view.url().toString()
        if not is_http_url(url):
            return
        favorite = self.controller.storage.get_favorite(url)
        initial_title = (
            favorite["title"]
            if favorite
            else view.title() or self._host_label(view.url())
        )
        dialog = FavoriteEditorDialog(
            url,
            initial_title,
            editing=favorite is not None,
            parent=self,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        new_url, new_title = dialog.values()
        saved = (
            self.controller.storage.update_favorite(
                url,
                new_url,
                new_title,
            )
            if favorite
            else self.controller.storage.add_favorite(new_url, new_title)
        )
        if not saved:
            return
        self.statusBar().showMessage(
            TEXTO_UI["favorite_updated" if favorite else "favorite_added"],
            STATUS_CURTO_MS,
        )
        self._refresh_favorite_surfaces()

    def _refresh_favorite_surfaces(self):
        self.controller.refresh_home_pages()
        if hasattr(self, "favorites_status_bar"):
            self.favorites_status_bar.refresh()
        self._update_location_and_favorite()

    def open_history(self, *_):
        if self.private:
            return
        dialog = HistoryDialog(self.controller.storage, self)
        dialog.openRequested.connect(self.open_url_new_tab)
        dialog.changed.connect(self.controller.refresh_home_pages)
        self._show_dialog(dialog)

    def open_favorites(self, *_):
        dialog = FavoritesDialog(self.controller.storage, self)
        dialog.openRequested.connect(self.open_url_new_tab)
        dialog.changed.connect(self._refresh_favorite_surfaces)
        self._show_dialog(dialog)

    def clear_history(self, *_):
        if self.private:
            return
        answer = popup_pergunta(
            TEXTO_UI["confirm_clear_title"],
            TEXTO_UI["confirm_clear_message"],
            self,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.controller.storage.clear_history()
            self.controller.refresh_home_pages()
            self.statusBar().showMessage(
                TEXTO_UI["history_cleared"],
                STATUS_CURTO_MS,
            )
