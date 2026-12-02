# 📁 _BROWSER_/controller_downloads.py
"""Coordenação dos downloads associados aos perfis do navegador."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

from _CONFIGURA_ import STATUS_DOWNLOAD_INICIO_MS, STATUS_DOWNLOAD_MS, TEXTO_UI
from _ULTILIDADES_.explorer import Explorer
from _ULTILIDADES_.popups import popup_erro
from PySide6.QtCore import QStandardPaths
from PySide6.QtWebEngineCore import QWebEngineDownloadRequest, QWebEngineProfile
from PySide6.QtWebEngineWidgets import QWebEngineView


class BrowserControllerDownloadsMixin:
    """Resolução de janelas, persistência e atualização dos downloads."""

    def _window_for_profile(self, profile: QWebEngineProfile):
        active = self.application.activeWindow()
        windows = self.normal_windows + self.private_windows
        if active in windows and active.profile is profile:
            return active
        return next((window for window in windows if window.profile is profile), None)

    def _window_for_download(self, profile, source_page):
        if source_page is not None:
            for window in self.normal_windows + self.private_windows:
                if window.profile is not profile:
                    continue
                for index in range(window.tabs.count()):
                    view = window.tabs.widget(index)
                    if (
                        isinstance(view, QWebEngineView)
                        and view.page() == source_page
                    ):
                        return window
        return self._window_for_profile(profile)

    def _on_download_requested(self, download: QWebEngineDownloadRequest):
        profile = self.sender()
        if not isinstance(profile, QWebEngineProfile):
            download.cancel()
            return
        source_page = download.page()
        window = self._window_for_download(profile, source_page)
        if window is None:
            download.cancel()
            return

        downloads_dir = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DownloadLocation
        )
        if not downloads_dir:
            downloads_dir = str(Path.home())
        Path(downloads_dir).mkdir(parents=True, exist_ok=True)
        suggested = (
            os.path.basename(download.suggestedFileName())
            or TEXTO_UI["download_default_name"]
        )
        target = Explorer.get_save_file_name(
            window,
            caption=TEXTO_UI["download_dialog"],
            directory=downloads_dir,
            name_filters=(TEXTO_UI["download_filter"],),
            initial_name=suggested,
            remember_location=not window.private,
        )
        if not target:
            download.cancel()
            self._close_popup_download_tab(window, source_page)
            return

        target_path = Path(target)
        download.setDownloadDirectory(str(target_path.parent))
        download.setDownloadFileName(target_path.name)
        entry_id = None
        if window.private:
            if window.downloads_dock is not None:
                window.downloads_dock.add_private_download(
                    id(download),
                    str(target_path),
                    target_path.name,
                )
        else:
            try:
                entry_id = self.storage.record_browser_download(
                    str(target_path),
                    target_path.name,
                )
            except sqlite3.Error as error:
                popup_erro(
                    TEXTO_UI["browser_download_history_error_title"],
                    TEXTO_UI["browser_download_history_error"].format(error=error),
                    window,
                )
                download.cancel()
                self._close_popup_download_tab(window, source_page)
                return
        self.active_downloads[id(download)] = download
        self._download_profiles[id(download)] = profile
        self._download_windows[id(download)] = window
        self._download_entry_ids[id(download)] = entry_id
        download.stateChanged.connect(self._on_download_state_changed)
        download.receivedBytesChanged.connect(self._on_download_progress)
        download.totalBytesChanged.connect(self._on_download_progress)
        download.accept()
        self._close_popup_download_tab(window, source_page)
        self._refresh_download_panels()
        window.statusBar().showMessage(
            TEXTO_UI["download_started"].format(name=target_path.name),
            STATUS_DOWNLOAD_INICIO_MS,
        )

    def _close_popup_download_tab(self, window, source_page):
        if window is None or source_page is None:
            return
        return_page = getattr(source_page, "download_return_page", None)
        for index in range(window.tabs.count()):
            view = window.tabs.widget(index)
            if not isinstance(view, QWebEngineView) or view.page() != source_page:
                continue
            if view.property("downloadPopup"):
                window.close_tab(index)
                if return_page is not None:
                    for return_index in range(window.tabs.count()):
                        return_view = window.tabs.widget(return_index)
                        if (
                            isinstance(return_view, QWebEngineView)
                            and return_view.page() == return_page
                        ):
                            window.tabs.setCurrentIndex(return_index)
                            break
            return

    def _on_download_progress(self, *_):
        download = self.sender()
        if download is None:
            return
        download_key = id(download)
        if download_key not in self.active_downloads:
            return
        window = self._download_windows.get(download_key)
        if window is None:
            return
        self._refresh_download_indicator(window)
        if window.downloads_dock is None:
            return
        entry_id = self._download_entry_ids.get(download_key)
        progress_key = download_key if window.private else entry_id
        if progress_key is None:
            return
        window.downloads_dock.update_download_progress(
            progress_key,
            download.receivedBytes(),
            download.totalBytes(),
        )

    def _on_download_state_changed(self, *_):
        download = self.sender()
        if download is None or id(download) not in self.active_downloads:
            return
        state = download.state()
        completed = QWebEngineDownloadRequest.DownloadState.DownloadCompleted
        cancelled = QWebEngineDownloadRequest.DownloadState.DownloadCancelled
        interrupted = QWebEngineDownloadRequest.DownloadState.DownloadInterrupted
        if state not in {completed, cancelled, interrupted}:
            return

        download_key = id(download)
        window = self._download_windows.pop(download_key, None)
        profile = self._download_profiles.pop(download_key, None)
        self.active_downloads.pop(download_key, None)
        entry_id = self._download_entry_ids.pop(download_key, None)
        status = (
            "completed"
            if state == completed
            else "cancelled"
            if state == cancelled
            else "interrupted"
        )
        if entry_id is not None:
            self.storage.update_browser_download(entry_id, status)
        if window is None and profile is not None:
            window = self._window_for_profile(profile)
        if window is not None and window.downloads_dock is not None:
            if window.private:
                window.downloads_dock.update_private_download(download_key, status)
            else:
                window.downloads_dock.refresh()
        if window:
            if state == completed:
                message = TEXTO_UI["download_completed"].format(
                    name=download.downloadFileName()
                )
            elif state == interrupted:
                message = TEXTO_UI["download_failed"]
            else:
                message = TEXTO_UI["download_cancelled"]
            window.statusBar().showMessage(message, STATUS_DOWNLOAD_MS)
        self._refresh_download_panels()

    def _refresh_download_panels(self):
        for window in self.normal_windows + self.private_windows:
            self._refresh_download_indicator(window)
            if window.downloads_dock is not None and not window.private:
                window.downloads_dock.refresh()

    def _refresh_download_indicator(self, window):
        button = getattr(window, "downloads_button", None)
        if button is None:
            return
        downloads = [
            download
            for download_key, download in self.active_downloads.items()
            if self._download_windows.get(download_key) is window
        ]
        received_bytes = 0
        total_bytes = 0
        unknown_total_count = 0
        for download in downloads:
            try:
                received = max(0, int(download.receivedBytes()))
                total = max(0, int(download.totalBytes()))
            except RuntimeError:
                unknown_total_count += 1
                continue
            if total <= 0:
                unknown_total_count += 1
                continue
            received_bytes += received
            total_bytes += total
        button.set_download_progress(
            len(downloads),
            received_bytes,
            total_bytes,
            unknown_total_count,
        )
