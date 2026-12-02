# 📁 _BROWSER_/controller.py
"""Controlador de perfis, configurações, páginas iniciais e janelas."""

from __future__ import annotations

import os
from pathlib import Path

from _APP_.bloqueador_dialog import BlockerSettingsDialog
from _APP_.performance_status import PerformanceMonitor
from _APP_.private_startpage import (
    cleanup_private_start_pages,
    create_private_start_page,
    write_private_start_page,
)
from _APPDATA_.storage import BrowserStorage
from _BROWSER_.controller_downloads import BrowserControllerDownloadsMixin
from _CONFIGURA_ import (
    ARQUIVO_BANCO,
    ARQUIVO_INICIO_ANONIMO,
    ARQUIVO_LISTA_BLOQUEIO,
    BUSCADOR_PADRAO,
    BUSCADORES_PESQUISA,
    CHAVE_BLOQUEADOR_ATIVO,
    CHAVE_BUSCADOR_PADRAO,
    CHAVE_ECONOMIA_DADOS,
    CHAVE_TEMA_PERSONALIZADO,
    CHAVE_URL_LISTA_BLOQUEIO,
    FONTE_PIXEL_ARQUIVO,
    ARQUIVO_INICIO,
    LIMITE_RECENTES_INICIO,
    NOME_PERFIL_WEB,
    TEMAS,
    TEMA_PADRAO,
    TEMA_PERSONALIZADO,
    TEXTO_UI,
    URL_LISTA_BLOQUEIO_PADRAO,
)
from _CONFIGURA_.temas import CHAVES_CORES_PERSONALIZADAS
from _CONFIGURA_.theme_engine import (
    normalizar_tema_personalizado,
    obter_tema,
    stylesheet_for_theme,
)
from _SERVICOS_.adblocker import AdBlockInterceptor, BlocklistDownloadThread
from _SERVICOS_.adblock_rules import (
    BUILTIN_BLOCKLIST,
    BlocklistFile,
    BlocklistMatcher,
    parse_blocklist,
)
from _THREADS_ import thread_manager
from _ULTILIDADES_.site_utils import is_valid_https_url
from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication
from PySide6.QtWebEngineCore import (
    QWebEngineDownloadRequest,
    QWebEngineProfile,
    QWebEngineSettings,
)

from _APP_.startpage import generate_start_page
from _APPDATA_ import appdata
from _BROWSER_.page import BrowserPage
from _BROWSER_.profile_lifecycle import AnonymousProfileLease
from _LOGS_ import log
from _ULTILIDADES_.utils import is_http_url


class BrowserControllerHomePagesMixin:
    """Cria e atualiza as páginas iniciais normal e anônima."""

    def start_page_path(self) -> str:
        return os.path.join(appdata.pasta_cache, ARQUIVO_INICIO)

    def _start_page_items_with_favicons(
        self,
        items: list[dict],
    ) -> list[dict]:
        return [
            {
                **item,
                "favicon": self.storage.get_favicon(str(item.get("url", ""))),
            }
            for item in items
        ]

    def _private_start_page_html(self) -> str:
        return generate_start_page(
            self._start_page_items_with_favicons(self.storage.get_favorites()),
            [],
            private=True,
            theme_id=self.theme_id,
            custom_theme=self.custom_theme,
        )

    def _write_start_pages(self):
        favorites = self._start_page_items_with_favicons(
            self.storage.get_favorites()
        )
        recent = self._start_page_items_with_favicons(
            self.storage.recent_unique(LIMITE_RECENTES_INICIO)
        )
        search_queries = self.storage.recent_search_queries("", 40)
        page_html = generate_start_page(
            favorites,
            recent,
            search_queries,
            private=False,
            theme_id=self.theme_id,
            custom_theme=self.custom_theme,
        )
        path = Path(self.start_page_path())
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            path.write_text(page_html, encoding="utf-8")
        except OSError as error:
            log.erro("BrowserController", "_write_start_pages", str(error))

    def refresh_home_pages(self, *_):
        self._write_start_pages()
        for window in self.normal_windows + self.private_windows:
            if window.private and window.profile_lease:
                try:
                    write_private_start_page(
                        window.profile_lease.start_page_path,
                        self._private_start_page_html(),
                    )
                except OSError as error:
                    log.erro(
                        "BrowserController",
                        "refresh_private_start_page",
                        str(error),
                    )
            window.refresh_start_pages()


class BrowserControllerWindowsMixin:
    """Inicializa janelas e mantém a sessão normal do navegador."""

    def start(self) -> "BrowserWindow":
        urls = [
            url for url in self.storage.load_session()
            if is_http_url(url)
        ]
        self.restoring = bool(urls)
        self._restore_pending = len(urls)
        window = self.create_window(private=False, restore_urls=urls, show=False)
        window.tabs.setCurrentIndex(0)
        window.show()
        self.performance_monitor.start()
        return window

    def create_window(
        self,
        *,
        private: bool = False,
        restore_urls: list[str] | None = None,
        show: bool = True,
    ) -> "BrowserWindow":
        from _APP_.main_window import MainWindow

        private_path = (
            create_private_start_page(self._private_start_page_html())
            if private
            else ""
        )
        lease = (
            AnonymousProfileLease(
                self,
                private_path,
                self.blocklist_matcher,
                self.blocker_enabled,
                configure_profile=self.configure_profile,
                data_saver_enabled=self.data_saver_enabled,
            )
            if private
            else None
        )
        if lease is not None:
            lease.profile.downloadRequested.connect(self._on_download_requested)
        try:
            window = MainWindow(
                controller=self,
                private=private,
                restore_urls=restore_urls or [],
                profile_lease=lease,
            )
        except Exception:
            if lease:
                lease.request_close()
            raise
        if private:
            self.private_windows.append(window)
        else:
            self.normal_windows.append(window)
        if show:
            window.show()
            window.raise_()
            window.activateWindow()
        if not private:
            self.notify_session_change()
        return window

    def _urls_for_windows(self, windows: list["BrowserWindow"]) -> list[str]:
        urls: list[str] = []
        for window in windows:
            urls.extend(window.session_urls())
        return urls

    def notify_session_change(self):
        if self.restoring or not self.normal_windows or self._shutting_down:
            return
        self.storage.save_session(self._urls_for_windows(self.normal_windows))

    def complete_restore_page(self, page: BrowserPage):
        if not page.restore_pending:
            return
        page.restore_pending = False
        if not self.restoring:
            return
        self._restore_pending = max(0, self._restore_pending - 1)
        if self._restore_pending == 0:
            self.restoring = False
            self.notify_session_change()

    def cancel_restore_page(self, page: BrowserPage):
        self.complete_restore_page(page)

    def unregister_window(self, window: "BrowserWindow"):
        if window.private:
            if window in self.private_windows:
                self.private_windows.remove(window)
            if window.profile_lease:
                window.profile_lease.request_close()
            return

        if window not in self.normal_windows:
            return
        if self.restoring:
            self.restoring = False
            self._restore_pending = 0
            self.normal_windows.remove(window)
            return

        if len(self.normal_windows) == 1:
            self.storage.save_session(self._urls_for_windows([window]))
            self.normal_windows.remove(window)
            return

        self.normal_windows.remove(window)
        self.notify_session_change()

    def _shutdown(self):
        self._shutting_down = True
        self.storage.close()


class BrowserController(
    BrowserControllerWindowsMixin,
    BrowserControllerHomePagesMixin,
    BrowserControllerDownloadsMixin,
    QObject,
):
    """Controlador de perfis, configurações e janelas do navegador."""

    blockerSettingsChanged = Signal()
    henTubeEnabledChanged = Signal(bool)

    def __init__(self, application: QApplication):
        super().__init__(application)
        self.application = application
        cleanup_private_start_pages(
            os.path.join(appdata.pasta_cache, ARQUIVO_INICIO_ANONIMO)
        )
        self.storage = BrowserStorage(
            os.path.join(appdata.pasta_config, ARQUIVO_BANCO)
        )
        self._app_settings = appdata.ler_config()
        if not isinstance(self._app_settings, dict):
            self._app_settings = {}
        self.hentube_enabled = bool(
            self._app_settings.get("hen_tube_enabled", True)
        )
        saved_theme = self._app_settings.get("tema", TEMA_PADRAO)
        self.custom_theme = normalizar_tema_personalizado(
            self._app_settings.get(CHAVE_TEMA_PERSONALIZADO)
        )
        self.theme_id = (
            saved_theme
            if isinstance(saved_theme, str)
            and (saved_theme in TEMAS or saved_theme == TEMA_PERSONALIZADO)
            else TEMA_PADRAO
        )
        saved_search_engine = self._app_settings.get(
            CHAVE_BUSCADOR_PADRAO,
            BUSCADOR_PADRAO,
        )
        self.search_engine = (
            saved_search_engine
            if isinstance(saved_search_engine, str)
            and saved_search_engine in BUSCADORES_PESQUISA
            else BUSCADOR_PADRAO
        )
        self._pixel_font_id = -1
        self._pixel_font_family = ""
        self._apply_application_theme()
        self.blocker_enabled = bool(
            self._app_settings.get(CHAVE_BLOQUEADOR_ATIVO, True)
        )
        self.data_saver_enabled = bool(
            self._app_settings.get(CHAVE_ECONOMIA_DADOS, False)
        )
        configured_url = str(
            self._app_settings.get(
                CHAVE_URL_LISTA_BLOQUEIO,
                URL_LISTA_BLOQUEIO_PADRAO,
            )
        ).strip()
        self.blocklist_url = (
            configured_url if is_valid_https_url(configured_url) else ""
        )
        self.blocklist_file = BlocklistFile(
            os.path.join(appdata.pasta_config, ARQUIVO_LISTA_BLOQUEIO)
        )
        try:
            domains = self.blocklist_file.ensure()
            if not domains:
                raise ValueError("A lista local não contém domínios válidos.")
        except (OSError, UnicodeError, ValueError) as error:
            log.erro("BrowserController", "blocklist", str(error))
            domains = parse_blocklist(BUILTIN_BLOCKLIST)
            try:
                self.blocklist_file.replace(BUILTIN_BLOCKLIST)
            except OSError as write_error:
                log.erro("BrowserController", "blocklist", str(write_error))
        self.blocklist_matcher = BlocklistMatcher(domains)
        self.normal_windows: list[BrowserWindow] = []
        self.private_windows: list[BrowserWindow] = []
        self.restoring = False
        self._restore_pending = 0
        self._shutting_down = False
        self.active_downloads: dict[int, QWebEngineDownloadRequest] = {}
        self._download_profiles: dict[int, QWebEngineProfile] = {}
        self._download_windows: dict[int, BrowserWindow] = {}
        self._download_entry_ids: dict[int, int | None] = {}
        self._blocklist_threads: list[BlocklistDownloadThread] = []

        self.profile = QWebEngineProfile(NOME_PERFIL_WEB, self)
        self.profile.setPersistentStoragePath(appdata.pasta_raiz)
        self.profile.setCachePath(appdata.pasta_cache)
        self.profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.DiskHttpCache)
        self.profile.setPersistentCookiesPolicy(
            QWebEngineProfile.PersistentCookiesPolicy.AllowPersistentCookies
        )
        self.configure_profile(self.profile)
        self.normal_interceptor = AdBlockInterceptor(
            self.blocklist_matcher,
            enabled=self.blocker_enabled,
            data_saver_enabled=self.data_saver_enabled,
            exceptions=self.storage.get_site_blocking_exceptions(),
            parent=self,
        )
        self.profile.setUrlRequestInterceptor(self.normal_interceptor)
        self.profile.downloadRequested.connect(self._on_download_requested)
        self.application.aboutToQuit.connect(self._shutdown)
        self.application.aboutToQuit.connect(thread_manager.encerrar_todas)
        self._write_start_pages()
        self.performance_monitor = PerformanceMonitor(self)
        self.application.aboutToQuit.connect(self.performance_monitor.stop)

    @staticmethod
    def configure_profile(profile: QWebEngineProfile):
        settings = profile.settings()
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.FullScreenSupportEnabled,
            True,
        )
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.JavascriptEnabled,
            True,
        )
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.JavascriptCanOpenWindows,
            True,
        )
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.LocalStorageEnabled,
            True,
        )
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls,
            False,
        )
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls,
            False,
        )

    def _apply_application_theme(self):
        theme = obter_tema(self.theme_id, custom_theme=self.custom_theme)
        self.application.setProperty("henNaveTheme", self.theme_id)
        for color_key in CHAVES_CORES_PERSONALIZADAS:
            self.application.setProperty(
                f"henNaveTheme_{color_key}",
                theme[color_key],
            )
        self.application.setStyleSheet(
            stylesheet_for_theme(
                self.theme_id,
                custom_theme=self.custom_theme,
            )
        )

        font_family = theme["font_ui"]
        if self._pixel_font_id < 0 and os.path.isfile(FONTE_PIXEL_ARQUIVO):
            self._pixel_font_id = QFontDatabase.addApplicationFont(
                FONTE_PIXEL_ARQUIVO
            )
            if self._pixel_font_id >= 0:
                families = QFontDatabase.applicationFontFamilies(
                    self._pixel_font_id
                )
                self._pixel_font_family = families[0] if families else ""
        if self.theme_id == "retro_16bit":
            font_family = self._pixel_font_family or theme["font_fallback"]
        font = QFont(font_family)
        font.setPixelSize(theme["font_size_px"])
        self.application.setFont(font)

    def set_theme(self, theme_id: str):
        if (
            not isinstance(theme_id, str)
            or (theme_id not in TEMAS and theme_id != TEMA_PERSONALIZADO)
        ):
            raise ValueError(f"Tema desconhecido: {theme_id}")
        if (
            theme_id == self.theme_id
            and self._app_settings.get("tema") == theme_id
        ):
            for window in self.normal_windows + self.private_windows:
                window.update_theme_actions()
            return

        settings = appdata.ler_config()
        if not isinstance(settings, dict):
            settings = {}
        settings["tema"] = theme_id
        if (
            theme_id == TEMA_PERSONALIZADO
            and CHAVE_TEMA_PERSONALIZADO not in settings
        ):
            settings[CHAVE_TEMA_PERSONALIZADO] = self.custom_theme
        appdata.salvar_config(settings)
        self._app_settings = settings
        self.theme_id = theme_id
        self._apply_application_theme()
        for window in self.normal_windows + self.private_windows:
            window.apply_theme()
        self.refresh_home_pages()

    def set_custom_theme(self, custom_theme: object):
        """Salva a paleta e a tipografia e ativa o tema personalizado."""
        normalized = normalizar_tema_personalizado(custom_theme)
        settings = appdata.ler_config()
        if not isinstance(settings, dict):
            settings = {}
        settings[CHAVE_TEMA_PERSONALIZADO] = normalized
        settings["tema"] = TEMA_PERSONALIZADO
        appdata.salvar_config(settings)

        self._app_settings = settings
        self.custom_theme = normalized
        self.theme_id = TEMA_PERSONALIZADO
        self._apply_application_theme()
        for window in self.normal_windows + self.private_windows:
            window.apply_theme()
        self.refresh_home_pages()

    def set_search_engine(self, search_engine: str):
        if (
            not isinstance(search_engine, str)
            or search_engine not in BUSCADORES_PESQUISA
        ):
            raise ValueError(
                TEXTO_UI["search_engine_invalid"].format(
                    engine=search_engine
                )
            )
        if (
            search_engine == self.search_engine
            and self._app_settings.get(CHAVE_BUSCADOR_PADRAO) == search_engine
        ):
            for window in self.normal_windows + self.private_windows:
                window.update_search_engine_actions()
            return

        settings = appdata.ler_config()
        if not isinstance(settings, dict):
            settings = {}
        settings[CHAVE_BUSCADOR_PADRAO] = search_engine
        appdata.salvar_config(settings)
        self._app_settings = settings
        self.search_engine = search_engine
        for window in self.normal_windows + self.private_windows:
            window.update_search_engine_actions()

    @property
    def blocklist_count(self) -> int:
        return len(self.blocklist_matcher.snapshot())

    def save_blocker_settings(self, enabled: bool, url: str) -> None:
        clean_url = (url or "").strip()
        if clean_url and not is_valid_https_url(clean_url):
            raise ValueError("A URL da lista precisa usar HTTPS.")
        settings = appdata.ler_config()
        if not isinstance(settings, dict):
            settings = {}
        settings[CHAVE_BLOQUEADOR_ATIVO] = bool(enabled)
        settings[CHAVE_URL_LISTA_BLOQUEIO] = clean_url
        appdata.salvar_config(settings)
        self._app_settings = settings
        self.blocker_enabled = bool(enabled)
        self.blocklist_url = clean_url
        self.normal_interceptor.set_enabled(self.blocker_enabled)
        for window in self.private_windows:
            if window.profile_lease:
                window.profile_lease.interceptor.set_enabled(
                    self.blocker_enabled
                )
        self.blockerSettingsChanged.emit()

    def save_data_saver_enabled(self, enabled: bool) -> None:
        value = bool(enabled)
        settings = appdata.ler_config()
        if not isinstance(settings, dict):
            settings = {}
        settings[CHAVE_ECONOMIA_DADOS] = value
        appdata.salvar_config(settings)
        self._app_settings = settings
        self.data_saver_enabled = value
        self.normal_interceptor.set_data_saver_enabled(value)

    def set_hentube_enabled(self, enabled: bool) -> None:
        """Persist the optional hen-Tube switch and notify all open windows."""
        value = bool(enabled)
        if value != self.hentube_enabled:
            settings = appdata.ler_config()
            if not isinstance(settings, dict):
                settings = {}
            settings["hen_tube_enabled"] = value
            appdata.salvar_config(settings)
            self._app_settings = settings
            self.hentube_enabled = value
        self.henTubeEnabledChanged.emit(value)

    def save_site_blocker_enabled(
        self,
        host: str,
        enabled: bool,
        *,
        private: bool = False,
        interceptor: AdBlockInterceptor | None = None,
    ) -> bool:
        if private:
            return bool(interceptor and interceptor.set_site_enabled(host, enabled))
        if not self.storage.set_site_blocking_enabled(host, enabled):
            return False
        return self.normal_interceptor.set_site_enabled(host, enabled)

    def install_blocklist_text(self, content: str) -> int:
        domains = self.blocklist_file.replace(content)
        self.blocklist_matcher.replace(domains)
        self.blockerSettingsChanged.emit()
        return len(domains)

    def start_blocklist_update(
        self,
        url: str,
        dialog: BlockerSettingsDialog,
    ) -> None:
        if not is_valid_https_url(url):
            raise ValueError("A URL da lista precisa usar HTTPS.")
        thread = BlocklistDownloadThread(url, parent=self)
        thread.downloaded.connect(
            dialog.receive_downloaded_list,
            Qt.ConnectionType.QueuedConnection,
        )
        thread.failed.connect(
            dialog.receive_download_error,
            Qt.ConnectionType.QueuedConnection,
        )
        thread.finished.connect(self._on_blocklist_thread_finished)
        self._blocklist_threads.append(thread)
        thread.start()

    def _on_blocklist_thread_finished(self, *_):
        thread = self.sender()
        if thread in self._blocklist_threads:
            self._blocklist_threads.remove(thread)
