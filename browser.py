# browser.py
"""Perfil, páginas WebEngine, abas, sessão e downloads do hen-Nave."""

from __future__ import annotations

import os
from pathlib import Path
from time import perf_counter

from _CONFIGURA_ import (
    ARQUIVO_BANCO,
    ARQUIVO_INICIO,
    ARQUIVO_INICIO_ANONIMO,
    ARQUIVO_LISTA_BLOQUEIO,
    BUSCADOR_PADRAO,
    BUSCADORES_PESQUISA,
    CHAVE_BUSCADOR_PADRAO,
    IMAGEM_ICO,
    STATUS_CARREGAMENTO_MS,
    STATUS_CURTO_MS,
    EXPLORER_DEFAULT_IGNORED_NAMES,
    EXPLORER_MAX_CHARS,
    EXPLORER_MAX_DEPTH,
    EXPLORER_MAX_ITEMS,
    EXPLORER_MAX_LINES,
    EXPLORER_MAX_SECONDS,
    FONTE_PIXEL_ARQUIVO,
    CHAVE_BLOQUEADOR_ATIVO,
    CHAVE_ECONOMIA_DADOS,
    CHAVE_URL_LISTA_BLOQUEIO,
    LARGURA_ENDERECO_MINIMA,
    LIMITE_RECENTES_INICIO,
    NOME_PERFIL_WEB,
    TEMAS,
    TEXTO_UI,
    TAMANHO_BOTAO_CONTROLE_JANELA,
    TAMANHO_ICONE_CONTROLE_JANELA,
    TEMA_PADRAO,
    URL_LISTA_BLOQUEIO_PADRAO,
    VERSAO_APP,
    ZOOM_INCREMENTO,
    ZOOM_INICIAL,
    ZOOM_MAXIMO,
    ZOOM_MINIMO,
    atalho,
)
from _LOGS_ import log
from _APPDATA_ import appdata
from _SERVICOS_.performance_diagnostics import record_page_load
from _SERVICOS_.graphics_diagnostics import (
    GRAPHICS_CAPABILITY_SCRIPT,
    graphics_diagnostic_snapshot,
)
from _THREADS_ import thread_manager
from _IA_.browser_requests import BrowserWindowAIRequestsMixin
from _BROWSER_.page import BrowserPage
from _BROWSER_.profile_lifecycle import AnonymousProfileLease
from _BROWSER_.url_schemes import register_custom_url_scheme as _register_custom_url_scheme
from _BROWSER_.window_controls import (
    BrandMenuButton,
    TabCloseButton,
    _set_button_icon_or_fallback,
)
from _BROWSER_.window_panels import BrowserWindowPanelsMixin
from _BROWSER_.window_frame import BrowserWindowFrameMixin
from _BROWSER_.window_capture import BrowserWindowCaptureMixin
from _BROWSER_.window_tools import BrowserWindowToolsMixin
from _BROWSER_.window_tabs import BrowserWindowTabsMixin
from _BROWSER_.window_navigation import BrowserWindowNavigationMixin
from _BROWSER_.window_history import BrowserWindowHistoryMixin
from _BROWSER_.controller import BrowserController
from _BROWSER_.window_menus import BrowserWindowMenusMixin
from _BROWSER_.window_layout import BrowserWindowLayoutMixin
from _CONFIGURA_.temas import (
    CHAVES_CORES_PERSONALIZADAS,
    CHAVE_TEMA_PERSONALIZADO,
    TEMA_PERSONALIZADO,
)
from PySide6.QtCore import (
    QBuffer,
    QEvent,
    QIODevice,
    QObject,
    QStringListModel,
    QSize,
    Qt,
    QUrl,
    Signal,
)
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QFont,
    QFontDatabase,
    QIcon,
    QKeySequence,
)
from PySide6.QtWidgets import (
    QApplication,
    QCompleter,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QSizePolicy,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtWebEngineCore import (
    QWebEngineDownloadRequest,
    QWebEnginePage,
    QWebEngineProfile,
    QWebEngineSettings,
)
from PySide6.QtWebEngineWidgets import QWebEngineView

from _APP_.Navegador import BrowserTabs
from _APP_.atalhos_dialog import ShortcutsDialog
from _APP_.bloqueador_dialog import BlockerSettingsDialog
from _APP_.barra_direita_tools import (
    ExplorerTab,
    NotesDock,
    RightToolsContext,
    RightToolsManager,
    RightToolsSidebar,
)
from _APP_.favorites_bar import FavoritesStatusBar
from _APP_.search_suggestions import HomeSearchBridge, SearchSuggestionService
from _APP_.file_preview import FilePreviewTab
from _APP_.media_support import MEDIA_CAPABILITY_SCRIPT, summarize_media_capabilities
from _APP_.performance_status import (
    PerformanceMonitor,
    PerformanceStatusReadout,
)
from _APP_.password_manager import (
    PASSWORD_SAVE_CANCEL_FALLBACK_SCRIPT,
    PASSWORD_SAVE_RESUME_SCRIPT,
    PasswordManagerDialog,
    SaveLoginDialog,
    _READ_LOGIN_SCRIPT,
)
from _APP_.security_tools import SiteSecurityDialog
from _APP_.site_privacy import SitePrivacyDialog
from _APP_.theme_editor import CustomThemeDialog
from _ULTILIDADES_.icones import (
    ico_abrir,
    ico_anotacoes,
    ico_anonimo,
    ico_atalhos,
    ico_atualizar,
    ico_avancar,
    ico_bloqueador,
    ico_captura,
    ico_config,
    ico_downloads,
    ico_endereco,
    ico_economia_dados,
    ico_favorito,
    ico_favorito_vazio,
    ico_favoritos,
    ico_fechar_aba,
    ico_fechar,
    ico_ferramentas,
    ico_historico,
    ico_ia,
    ico_imagem,
    ico_info,
    ico_janela,
    ico_janela_fechar,
    ico_janela_maximizar,
    ico_janela_minimizar,
    ico_limpar,
    ico_localizar,
    ico_inspecionar,
    ico_nova_aba,
    ico_pdf,
    ico_tema,
    ico_video_download,
    ico_voltar,
    ico_zoom_mais,
    ico_zoom_menos,
    ico_zoom_redefinir,
)
from _ULTILIDADES_.popups import (
    popup_aviso,
    popup_info,
)
from _SERVICOS_.web_credential_store import (
    WebCredentialStore,
    WebCredentialStoreError,
    origin_for_url,
)
from _SERVICOS_.adblock_rules import (
    BUILTIN_BLOCKLIST,
    BlocklistFile,
    BlocklistMatcher,
    parse_blocklist,
)
from _SERVICOS_.adblocker import AdBlockInterceptor, BlocklistDownloadThread
from _APP_.private_startpage import (
    cleanup_private_start_pages,
    create_private_start_page,
    write_private_start_page,
)
from _APP_.startpage import generate_start_page
from _APPDATA_.storage import BrowserStorage
from _ULTILIDADES_.site_utils import extract_site_host, is_valid_https_url
from _ULTILIDADES_.utils import is_http_url
from _CONFIGURA_.theme_engine import (
    normalizar_tema_personalizado,
    obter_tema,
    stylesheet_for_theme,
)


MAX_TAB_TITLE_CHARS = 40


def register_custom_url_scheme():
    """Registra o esquema interno antes da criação de QApplication."""
    _register_custom_url_scheme()


class BrowserWindow(
    BrowserWindowPanelsMixin,
    BrowserWindowFrameMixin,
    BrowserWindowCaptureMixin,
    BrowserWindowToolsMixin,
    BrowserWindowTabsMixin,
    BrowserWindowNavigationMixin,
    BrowserWindowAIRequestsMixin,
    BrowserWindowHistoryMixin,
    BrowserWindowMenusMixin,
    BrowserWindowLayoutMixin,
    QMainWindow,
):
    """Janela de navegação comum ou anônima."""

    def __init__(
        self,
        controller: BrowserController,
        *,
        private: bool = False,
        restore_urls: list[str] | None = None,
        profile_lease: AnonymousProfileLease | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.CustomizeWindowHint
        )
        menu_bar = self.menuBar()
        menu_bar.setFixedHeight(0)
        menu_bar.hide()
        self.controller = controller
        self.private = private
        self._theme = obter_tema(
            self.controller.theme_id,
            custom_theme=self.controller.custom_theme,
        )
        self._initialize_ai(appdata.pasta_config)
        self.web_credential_store = WebCredentialStore(appdata.pasta_config)
        self.profile_lease = profile_lease
        self.profile = profile_lease.profile if profile_lease else controller.profile
        self._start_page_path = (
            profile_lease.start_page_path
            if profile_lease
            else controller.start_page_path()
        )
        self.blocker_interceptor = (
            profile_lease.interceptor
            if profile_lease
            else controller.normal_interceptor
        )
        self._blocked_counts_cache = self.blocker_interceptor.counts_snapshot()
        self.notes_dock: NotesDock | None = None
        self.video_download_dock: QWidget | None = None
        self.downloads_dock: QWidget | None = None
        self.performance_panel: QWidget | None = None
        self._hentube_widget: QWidget | None = None
        self._closing = False
        self._initializing = True
        self._windows_frame_style_applied = False
        self._fullscreen_active = False
        self._window_state_before_fullscreen = Qt.WindowState.WindowNoState
        self._dialogs: list[QWidget] = []
        self._popup_windows: list[QDialog] = []
        self.search_suggestion_service = SearchSuggestionService(self)
        self.search_suggestion_service.resultsReady.connect(
            self._on_search_suggestions_ready
        )
        self._home_suggestion_bridges: dict[
            str, tuple[BrowserPage, HomeSearchBridge]
        ] = {}
        self._address_suggestion_targets: dict[str, str] = {}
        self._address_suggestion_queries: dict[str, str] = {}
        self._address_suggestion_query = ""
        self.setProperty("privateMode", "true" if private else "false")
        self.setStyleSheet(
            stylesheet_for_theme(
                self.controller.theme_id,
                private=self.private,
                custom_theme=self.controller.custom_theme,
            )
        )
        self._build_interface()
        self.controller.henTubeEnabledChanged.connect(
            self._on_hentube_enabled_changed
        )
        if self.controller.hentube_enabled:
            self._apply_hentube_enabled(True)
        if restore_urls:
            for url in restore_urls:
                self._create_tab(
                    url=url,
                    home=False,
                    select=False,
                    restored=True,
                )
        else:
            self._create_tab(home=True, select=True)
        self.tabs.setCurrentIndex(0)
        self._initializing = False
        self._sync_devtools_page()
        self._update_location_and_favorite()

    def statusBar(self):
        status_bar = getattr(self, "_status_bar", None)
        return status_bar if status_bar is not None else super().statusBar()

    def _make_action(self, label, icon, callback, shortcut=None):
        action = QAction(icon, label, self)
        action.setToolTip(label)
        action.triggered.connect(callback)
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))
            action.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
        return action

    def _create_top_page_buttons(self):
        """Coloca os três controles da página ao lado do campo de endereço."""
        self.blocker_button = self._add_top_page_button(
            "blockerButton",
            ico_bloqueador(),
            TEXTO_UI["blocker_tooltip_no_site"],
            self.toggle_site_blocker,
            icon_size=12,
            text="0",
            button_style=Qt.ToolButtonStyle.ToolButtonTextBesideIcon,
            fixed_width=False,
        )
        self.data_saver_button = self._add_top_page_button(
            "dataSaverButton",
            ico_economia_dados(),
            TEXTO_UI["data_saver_name"],
            self._set_data_saver_from_button,
            accessible_name=TEXTO_UI["data_saver_name"],
            checkable=True,
        )
        self.favorite_button = self._add_top_page_button(
            "favoriteButton",
            ico_favorito_vazio(),
            TEXTO_UI["favorite_add"],
            self.toggle_favorite,
            accessible_name=TEXTO_UI["favorite_toggle"],
        )
        self.hentube_toggle_button = self._add_top_page_button(
            "henTubeToggleButton",
            QIcon(),
            TEXTO_UI["hentube_toggle"],
            self.toggle_hentube_from_button,
            accessible_name=TEXTO_UI["hentube_toggle"],
            checkable=True,
            text=TEXTO_UI["hentube_toggle_short"],
            button_style=Qt.ToolButtonStyle.ToolButtonTextOnly,
            fixed_width=False,
        )
        self.hentube_toggle_button.setChecked(
            self.controller.hentube_enabled
        )
        self.controller.henTubeEnabledChanged.connect(
            self.hentube_toggle_button.setChecked
        )

    def _add_top_page_button(
        self,
        object_name: str,
        icon,
        tooltip: str,
        callback,
        *,
        icon_size: int = 14,
        accessible_name: str | None = None,
        checkable: bool = False,
        text: str | None = None,
        button_style: Qt.ToolButtonStyle | None = None,
        fixed_width: bool = True,
    ) -> QToolButton:
        button = QToolButton(self.toolbar)
        button.setObjectName(object_name)
        button.setIcon(icon)
        button.setIconSize(QSize(icon_size, icon_size))
        button.setToolTip(tooltip)
        if accessible_name:
            button.setAccessibleName(accessible_name)
        if button_style is not None:
            button.setToolButtonStyle(button_style)
        if checkable:
            button.setCheckable(True)
        if text is not None:
            button.setText(text)
        if fixed_width:
            button.setFixedSize(QSize(26, 26))
        else:
            button.setFixedHeight(26)
        button.clicked.connect(callback)
        self.toolbar.addWidget(button)
        return button

    def _create_top_window_controls(self):
        """Anexa os controles da janela após os controles de página."""
        self.toolbar.addSeparator()
        self.minimize_window_button = self._add_top_window_control_button(
            self.minimize_window_action,
            "minimizeWindowButton",
        )
        self.maximize_window_button = self._add_top_window_control_button(
            self.maximize_window_action,
            "maximizeWindowButton",
        )
        self.close_window_button = self._add_top_window_control_button(
            self.close_window_action,
            "closeWindowButton",
        )

    def _add_top_window_control_button(
        self,
        action: QAction,
        object_name: str,
    ) -> QToolButton:
        button = QToolButton(self.toolbar)
        button.setObjectName(object_name)
        button.setDefaultAction(action)
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        button.setIconSize(
            QSize(TAMANHO_ICONE_CONTROLE_JANELA, TAMANHO_ICONE_CONTROLE_JANELA)
        )
        button.setFixedSize(
            QSize(
                TAMANHO_BOTAO_CONTROLE_JANELA,
                TAMANHO_BOTAO_CONTROLE_JANELA,
            )
        )
        button.setAccessibleName(action.text())
        button.setToolTip(action.toolTip())
        button.setAutoRaise(True)
        self.toolbar.addWidget(button)
        return button

    def _finish_window_layout(self):
        self.bottom_maintenance_buttons = self.sidebar_toolbar.finish_layout(
            (
                (self.clear_cache_action, "clearCacheButton"),
                (self.open_app_data_action, "openAppDataButton"),
            )
        )
        self._update_window_controls()

    def _update_side_panel_tabs_inset(self):
        inset = getattr(self, "_side_panel_tabs_inset", None)
        tabs = getattr(self, "tabs", None)
        if inset is None or tabs is None:
            return

        tab_bar = tabs.tabBar()
        tab_bar.ensurePolished()
        height = 0 if self._fullscreen_active else tab_bar.sizeHint().height()
        inset.setFixedHeight(max(0, height))

    def open_site_security(self, *_):
        view = self._current_view()
        if view is None or not is_http_url(view.url().toString()):
            self.statusBar().showMessage(
                TEXTO_UI["site_security_invalid_url"],
                STATUS_CURTO_MS,
            )
            return
        SiteSecurityDialog(view.url().toString(), self).exec()

    def open_site_privacy(self, *_):
        view = self._current_view()
        if view is None or not is_http_url(view.url().toString()):
            self.statusBar().showMessage(
                TEXTO_UI["site_security_invalid_url"],
                STATUS_CURTO_MS,
            )
            return
        SitePrivacyDialog(
            view.page(),
            self.profile,
            view.url().toString(),
            self,
        ).exec()

    def open_password_manager(self, *_):
        if self.private:
            return
        view = self._current_view()
        if view is None:
            return
        dialog = PasswordManagerDialog(
            self.web_credential_store,
            view.page(),
            self,
        )
        dialog.exec()
        self._refresh_ai_provider()

    def _offer_password_save_after_submit(self, page: BrowserPage):
        if self.private:
            page.runJavaScript(PASSWORD_SAVE_RESUME_SCRIPT)
            return
        try:
            origin = origin_for_url(page.url().toString())
        except WebCredentialStoreError:
            page.runJavaScript(PASSWORD_SAVE_RESUME_SCRIPT)
            return

        page.runJavaScript(PASSWORD_SAVE_CANCEL_FALLBACK_SCRIPT)
        page.runJavaScript(
            _READ_LOGIN_SCRIPT,
            lambda values, submit_page=page, submit_origin=origin:
            self._show_password_save_prompt(
                submit_page,
                submit_origin,
                values,
            ),
        )

    def _show_password_save_prompt(
        self,
        page: BrowserPage,
        origin: str,
        values,
    ):
        username = ""
        password = ""
        dialog = None
        try:
            if self.private or origin_for_url(page.url().toString()) != origin:
                return
            values = values if isinstance(values, dict) else {}
            username = str(values.get("username") or "")
            password = str(values.get("password") or "")
            if not password:
                return

            dialog = SaveLoginDialog(
                origin,
                username,
                password,
                self,
            )
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return
            username, password = dialog.credentials()
            self.web_credential_store.save_login(
                origin,
                username,
                password,
            )
            self.statusBar().showMessage(
                TEXTO_UI["password_saved"],
                STATUS_CURTO_MS,
            )
        except WebCredentialStoreError as error:
            popup_aviso(TEXTO_UI["password_save_title"], str(error), self)
        finally:
            if dialog is not None:
                dialog.clear_sensitive_fields()
            if isinstance(values, dict):
                values.clear()
            username = ""
            password = ""
            try:
                page.runJavaScript(PASSWORD_SAVE_RESUME_SCRIPT)
            except RuntimeError:
                pass

    def _build_new_tab_button(self):
        button = QToolButton(self)
        button.setObjectName("newTabButton")
        _set_button_icon_or_fallback(button, ico_nova_aba(), "+")
        font_size = self._theme["font_size_px"]
        size = max(24, font_size + 10)
        icon_size = min(22, max(14, font_size + 1))
        button.setIconSize(QSize(icon_size, icon_size))
        button.setFixedSize(QSize(size, size))
        button.setAutoRepeat(False)
        button.setToolTip(TEXTO_UI["new_tab_tooltip"])
        button.setAccessibleName(TEXTO_UI["new_tab_tooltip"])
        button.clicked.connect(self.new_tab)
        return button

    def apply_theme(self):
        self._theme = obter_tema(
            self.controller.theme_id,
            custom_theme=self.controller.custom_theme,
        )
        footer_height = max(
            self._theme["footer_height_px"],
            self._theme["font_size_px"] + 12,
        )
        self.setStyleSheet(
            stylesheet_for_theme(
                self.controller.theme_id,
                private=self.private,
                custom_theme=self.controller.custom_theme,
            )
        )
        self._update_side_panel_tabs_inset()
        if hasattr(self, "sidebar_toolbar"):
            self.sidebar_toolbar.apply_metrics(
                self._theme["sidebar_icon_size_px"]
            )
        if hasattr(self, "_status_bar"):
            self._status_bar.setFixedHeight(footer_height)
        if hasattr(self, "favorites_status_bar"):
            self.favorites_status_bar.apply_metrics(
                self._theme["font_size_px"],
                footer_height,
            )
        icon_factories = (
            ("back_action", ico_voltar),
            ("forward_action", ico_avancar),
            ("reload_action", ico_atualizar),
            ("history_action", ico_historico),
            ("favorites_action", ico_favoritos),
            ("password_manager_action", ico_info),
            ("new_window_action", ico_janela),
            ("private_window_action", ico_anonimo),
            ("find_action", ico_localizar),
            ("zoom_in_action", ico_zoom_mais),
            ("zoom_out_action", ico_zoom_menos),
            ("zoom_reset_action", ico_zoom_redefinir),
            ("clear_history_action", ico_limpar),
            ("about_action", ico_info),
            ("new_tab_action", ico_nova_aba),
            ("close_tab_action", ico_fechar_aba),
            ("address_action", ico_endereco),
            ("favorite_action", ico_favorito),
            ("shortcuts_action", ico_atalhos),
            ("notes_action", ico_anotacoes),
            ("ai_action", ico_ia),
            ("ai_settings_action", ico_ia),
            ("video_download_action", ico_video_download),
            ("downloads_action", ico_downloads),
            ("inspect_action", ico_inspecionar),
            ("devtools_action", ico_ferramentas),
            ("blocker_settings_action", ico_bloqueador),
            ("blocker_toggle_site_action", ico_bloqueador),
            ("visible_capture_action", ico_captura),
            ("full_page_capture_action", ico_imagem),
            ("pdf_capture_action", ico_pdf),
            ("open_app_data_action", ico_abrir),
            ("clear_cache_action", ico_limpar),
            ("close_window_action", ico_janela_fechar),
            ("minimize_window_action", ico_janela_minimizar),
        )
        for attribute, factory in icon_factories:
            action = getattr(self, attribute, None)
            if action:
                action.setIcon(factory())
        if hasattr(self, "close_side_panel_button"):
            self.close_side_panel_button.setIcon(ico_fechar())
        if hasattr(self, "settings_menu"):
            self.settings_menu.menuAction().setIcon(ico_config())
            self.theme_menu.menuAction().setIcon(ico_tema())
            self.theme_customize_action.setIcon(ico_tema())
            self.search_engine_menu.menuAction().setIcon(ico_localizar())
            self.capture_menu.menuAction().setIcon(ico_captura())
        self.brand_button.setIcon(QIcon(IMAGEM_ICO))
        self.blocker_button.setIcon(ico_bloqueador())
        self._update_data_saver_button()
        self.capture_button.setIcon(ico_captura())
        self.notes_button.setIcon(ico_anotacoes())
        self.ai_button.setIcon(ico_ia())
        self._update_window_controls()
        if hasattr(self, "favorites_status_bar"):
            self.favorites_status_bar.refresh()
        new_tab_button = self.tabs.new_tab_button()
        if isinstance(new_tab_button, QToolButton):
            font_size = self._theme["font_size_px"]
            size = max(24, font_size + 10)
            icon_size = min(22, max(14, font_size + 1))
            new_tab_button.setIconSize(QSize(icon_size, icon_size))
            new_tab_button.setFixedSize(QSize(size, size))
            _set_button_icon_or_fallback(
                new_tab_button,
                ico_nova_aba(),
                "+",
            )
        tab_bar = self.tabs.tabBar()
        tab_bar.updateGeometry()
        for index in range(self.tabs.count()):
            close_button = tab_bar.tabButton(
                index,
                tab_bar.ButtonPosition.RightSide,
            )
            if isinstance(close_button, TabCloseButton):
                close_button.apply_metrics(self._theme["font_size_px"])
                close_button.refresh_icon()
        self._update_location_and_favorite()
        self.update_theme_actions()

    def update_theme_actions(self):
        for theme_id, action in getattr(self, "theme_actions", {}).items():
            action.setChecked(theme_id == self.controller.theme_id)

    def open_custom_theme_editor(self):
        current_theme = obter_tema(
            self.controller.theme_id,
            custom_theme=self.controller.custom_theme,
        )
        dialog = CustomThemeDialog(current_theme, self)
        dialog.saveRequested.connect(self.controller.set_custom_theme)
        dialog.exec()

    def update_search_engine_actions(self):
        selected = self.controller.search_engine
        for engine_id, action in getattr(
            self,
            "search_engine_actions",
            {},
        ).items():
            action.setChecked(engine_id == selected)

    def _build_find_bar(self):
        self.find_bar = QWidget(self)
        self.find_bar.setObjectName("findBar")
        layout = QHBoxLayout(self.find_bar)
        layout.setContentsMargins(8, 4, 8, 4)
        self.find_input = QLineEdit(self.find_bar)
        self.find_input.setPlaceholderText(TEXTO_UI["find_placeholder"])
        self.find_input.returnPressed.connect(self.find_next)
        layout.addWidget(self.find_input, 1)
        previous_button = QPushButton(TEXTO_UI["previous"], self.find_bar)
        next_button = QPushButton(TEXTO_UI["next"], self.find_bar)
        close_button = QPushButton(TEXTO_UI["close"], self.find_bar)
        previous_button.clicked.connect(self.find_previous)
        next_button.clicked.connect(self.find_next)
        close_button.clicked.connect(self.hide_find_bar)
        layout.addWidget(previous_button)
        layout.addWidget(next_button)
        layout.addWidget(close_button)
        return self.find_bar

    def _sync_inspector_page(self):
        inspector = getattr(self, "inspector_dock", None)
        if inspector is None:
            return
        view = self._current_view()
        inspector.set_page(view.page() if view else None)

    def _sync_devtools_page(self):
        devtools = getattr(self, "devtools_panel", None)
        if devtools is None:
            return
        if (
            self._active_side_panel != "devtools"
            or not self._side_panel_container.isVisible()
        ):
            # The hidden frontend must not query protocol data for stale frames.
            devtools.set_page(None)
            return
        view = self._current_view()
        devtools.set_page(view.page() if view else None)

    def _on_view_url_changed(self, *_):
        self._update_location_and_favorite()
        self._update_navigation_actions()

    def _on_view_title_changed(self, title: str):
        view = self.sender()
        if not isinstance(view, QWebEngineView):
            return
        index = self.tabs.indexOf(view)
        if index < 0:
            return
        full_title = (title or "").strip() or self._host_label(view.url())
        label = self._limited_tab_title(full_title)
        self.tabs.setTabText(index, label)
        url = view.url().toString()
        self.tabs.setTabToolTip(index, f"{full_title}\n{url}")

    def _on_view_icon_changed(self, icon: QIcon):
        view = self.sender()
        if isinstance(view, QWebEngineView):
            index = self.tabs.indexOf(view)
            if index >= 0:
                self.tabs.setTabIcon(index, icon)
            url = view.url().toString()
            if self.private or icon.isNull() or not is_http_url(url):
                return
            pixmap = icon.pixmap(QSize(64, 64))
            if pixmap.isNull():
                return
            buffer = QBuffer()
            if not buffer.open(QIODevice.OpenModeFlag.WriteOnly):
                return
            try:
                if not pixmap.save(buffer, "PNG"):
                    return
                encoded = buffer.data().toBase64().data().decode("ascii")
            finally:
                buffer.close()
            if not encoded:
                return
            data_uri = f"data:image/png;base64,{encoded}"
            if self.controller.storage.save_favicon(url, data_uri):
                self.controller.refresh_home_pages()
                self.favorites_status_bar.refresh()

    def _on_load_progress(self, progress: int):
        view = self.sender()
        if view is self._current_view() and progress < 100:
            self.statusBar().showMessage(
                f"{TEXTO_UI['loading_prefix']} {progress}%",
                STATUS_CARREGAMENTO_MS,
            )

    def _on_load_started(self):
        view = self.sender()
        if isinstance(view, QWebEngineView):
            view.setProperty(
                "_henNavePerformanceLoadStartedAt",
                perf_counter(),
            )

    def _on_load_finished(self, success: bool):
        view = self.sender()
        if not isinstance(view, QWebEngineView):
            return
        page = view.page()
        external_protocol_navigation = (
            isinstance(page, BrowserPage)
            and page.consume_external_protocol_navigation()
        )
        started_at = view.property("_henNavePerformanceLoadStartedAt")
        if isinstance(started_at, (int, float)) and started_at >= 0:
            view.setProperty("_henNavePerformanceLoadStartedAt", -1.0)
            if not external_protocol_navigation:
                record_page_load(
                    log,
                    started_at,
                    view.url().scheme(),
                    success,
                )
        url = view.url().toString()
        home_path = os.path.realpath(self._start_page_path)
        is_home = (
            view.url().scheme() == "file"
            and os.path.realpath(view.url().toLocalFile()) == home_path
        )
        if isinstance(page, BrowserPage):
            page.is_start_page_active = is_home
            self.controller.complete_restore_page(page)

        if success and not self.private and is_http_url(url):
            self.controller.storage.record_visit(url, view.title())
            self.controller.refresh_home_pages()
        if view is self._current_view():
            message = (
                TEXTO_UI["load_success"]
                if success
                else TEXTO_UI["load_failure"]
            )
            self.statusBar().showMessage(message, STATUS_CARREGAMENTO_MS)
            if self.inspector_dock and self.inspector_dock.isVisible():
                self.inspector_dock.set_page(page)
                self.inspector_dock.refresh_dom()
        if not self.private:
            self.controller.notify_session_change()
        self._update_location_and_favorite()
        self._update_tab_title(view)

    def _update_tab_title(self, view: QWebEngineView):
        index = self.tabs.indexOf(view)
        if index < 0:
            return
        full_title = (view.title() or self._host_label(view.url())).strip()
        if not full_title:
            full_title = TEXTO_UI["new_tab"]
        label = self._limited_tab_title(full_title)
        self.tabs.setTabText(index, label)
        self.tabs.setTabToolTip(index, f"{full_title}\n{view.url().toString()}")

    @staticmethod
    def _limited_tab_title(title: str) -> str:
        if len(title) <= MAX_TAB_TITLE_CHARS:
            return title
        return f"{title[: MAX_TAB_TITLE_CHARS - 1].rstrip()}…"

    @staticmethod
    def _host_label(url: QUrl) -> str:
        host = url.host()
        return host or TEXTO_UI["new_tab"]

    def _update_location_and_favorite(self):
        view = self._current_view()
        if not view:
            self.address_bar.clear()
            self.search_suggestion_service.cancel("address")
            self._address_suggestion_query = ""
            self._address_suggestion_targets.clear()
            self._address_suggestion_queries.clear()
            self._address_suggestion_model.setStringList([])
            self.address_completer.popup().hide()
            self.favorite_button.setEnabled(False)
            self.favorite_button.setIcon(ico_favorito_vazio())
            self.favorite_button.setToolTip(TEXTO_UI["favorite_add"])
            self._update_blocker_button("")
            if self.notes_dock:
                self.notes_dock.set_site("")
            if self.video_download_dock:
                self.video_download_dock.set_source_url("")
            return
        url = view.url().toString()
        is_web = is_http_url(url)
        self.address_bar.setText(url if is_web else "")
        self.favorite_button.setEnabled(is_web)
        favorite = is_web and self.controller.storage.is_favorite(url)
        self.favorite_button.setIcon(
            ico_favorito() if favorite else ico_favorito_vazio()
        )
        self.favorite_button.setToolTip(
            TEXTO_UI["favorite_edit"]
            if favorite
            else TEXTO_UI["favorite_add"]
        )
        site = extract_site_host(url) if is_web else ""
        self._update_blocker_button(site)
        if self.notes_dock:
            self.notes_dock.set_site(site)
        if self.video_download_dock:
            self.video_download_dock.set_source_url(url)

    def open_hentube_download(self, url: str) -> None:
        """Open the existing download panel for a hen-Tube result."""
        if not self.video_download_dock:
            return
        address = str(url or "").strip()
        if not address:
            return
        self.video_download_dock.set_source_url(address)
        if (
            self._active_side_panel != "video"
            or not self._side_panel_container.isVisible()
        ):
            self._toggle_side_panel("video")
        self.video_download_dock.analyze_link()

    def _update_blocker_button(self, site: str | None = None, *_):
        if not hasattr(self, "blocker_button"):
            return
        if site is None:
            view = self._current_view()
            site = extract_site_host(view.url().toString()) if view else ""
        self._current_blocker_host = site
        count = self._blocked_counts_cache.get(site, 0) if site else 0
        self.blocker_button.setText(str(count))

        globally_enabled = self.blocker_interceptor.is_enabled()
        site_enabled = bool(site and self.blocker_interceptor.site_is_enabled(site))
        self.blocker_button.setEnabled(bool(site and globally_enabled))
        if not globally_enabled:
            tooltip = TEXTO_UI["blocker_tooltip_globally_disabled"]
        elif not site:
            tooltip = TEXTO_UI["blocker_tooltip_no_site"]
        elif site_enabled:
            tooltip = TEXTO_UI["blocker_tooltip_enabled"].format(
                site=site,
                count=count,
            )
        else:
            tooltip = TEXTO_UI["blocker_tooltip_disabled"].format(site=site)
        self.blocker_button.setToolTip(tooltip)

        if hasattr(self, "blocker_toggle_site_action"):
            self.blocker_toggle_site_action.setText(
                (
                    TEXTO_UI["blocker_toggle_site"]
                    if site_enabled
                    else TEXTO_UI["blocker_toggle_site_on"]
                )
                if site
                else TEXTO_UI["blocker_toggle_no_site"]
            )
            self.blocker_toggle_site_action.setToolTip(tooltip)
            self.blocker_toggle_site_action.setEnabled(
                bool(site and globally_enabled)
            )

    def _set_data_saver_from_button(self, enabled: bool):
        if self.private:
            self.blocker_interceptor.set_data_saver_enabled(enabled)
            return
        self.controller.save_data_saver_enabled(enabled)

    def _update_data_saver_button(self, *_):
        button = getattr(self, "data_saver_button", None)
        if button is None:
            return
        enabled = self.blocker_interceptor.is_data_saver_enabled()
        button.blockSignals(True)
        button.setChecked(enabled)
        button.blockSignals(False)
        button.setIcon(ico_economia_dados())
        button.setToolTip(
            TEXTO_UI[
                "data_saver_tooltip_on"
                if enabled
                else "data_saver_tooltip_off"
            ]
        )

    def _on_note_indicator_changed(self, host: str, has_note: bool):
        if (
            self.notes_dock
            and host == self.notes_dock.current_host
            and self.notes_action.isEnabled()
        ):
            self.notes_action.setText(
                TEXTO_UI["notes_title_with_note"]
                if has_note
                else TEXTO_UI["notes_title"]
            )

    def _on_blocked_count_changed(self, site: str, count: int):
        self._blocked_counts_cache[site] = count
        if site == getattr(self, "_current_blocker_host", ""):
            self._update_blocker_button(site)

    def _on_site_blocker_changed(self, *_):
        self._update_blocker_button()

    def _on_blocker_global_changed(self, *_):
        self._update_blocker_button()

    def toggle_site_blocker(self, *_):
        site = getattr(self, "_current_blocker_host", "")
        if not site:
            return
        if not self.blocker_interceptor.is_enabled():
            self.statusBar().showMessage(
                TEXTO_UI["blocker_global_disabled"],
                STATUS_CURTO_MS,
            )
            return
        enabled = not self.blocker_interceptor.site_is_enabled(site)
        changed = self.controller.save_site_blocker_enabled(
            site,
            enabled,
            private=self.private,
            interceptor=self.blocker_interceptor,
        )
        if not changed:
            return
        self.statusBar().showMessage(
            (
                TEXTO_UI["blocker_site_enabled"]
                if enabled
                else TEXTO_UI["blocker_site_disabled"]
            ).format(site=site),
            STATUS_CURTO_MS,
        )
        self._update_blocker_button(site)

    def open_blocker_settings(self, *_):
        dialog = BlockerSettingsDialog(self.controller, self)
        self._show_dialog(dialog)

    def open_note_host(self, host: str):
        if self.private or not host:
            return
        self._create_tab(
            url=f"https://{host}",
            home=False,
            select=True,
        )

    def _show_dialog(self, dialog: QWidget):
        self._dialogs.append(dialog)
        dialog.destroyed.connect(self._remove_dialog_reference)
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()

    def show_shortcuts(self, *_):
        self._show_dialog(ShortcutsDialog(self))

    def _remove_dialog_reference(self, *_):
        dialog = self.sender()
        if dialog in self._dialogs:
            self._dialogs.remove(dialog)

    def open_new_window(self, *_):
        self.controller.create_window(private=False)

    def open_private_window(self, *_):
        self.controller.create_window(private=True)

    def show_about(self, *_):
        popup_info(
            TEXTO_UI["about_title"],
            TEXTO_UI["about_message"].format(version=VERSAO_APP),
            self,
        )

    def check_media_codecs(self, *_):
        view = self._current_view()
        if view is None:
            popup_info(
                TEXTO_UI["media_diagnostic_title"],
                TEXTO_UI["media_diagnostic_no_page"],
                self,
            )
            return
        view.page().runJavaScript(
            MEDIA_CAPABILITY_SCRIPT,
            self._show_media_codec_report,
        )

    def open_gpu_diagnostic(self, *_):
        view = self._current_view()
        if view is None:
            self._show_gpu_diagnostic_report(None)
            return
        view.page().runJavaScript(
            GRAPHICS_CAPABILITY_SCRIPT,
            self._show_gpu_diagnostic_report,
        )

    def _show_gpu_diagnostic_report(self, page_capabilities):
        snapshot = graphics_diagnostic_snapshot(page_capabilities)
        state_key = {
            "renderer_reported": "performance_gpu_state_renderer_reported",
            "software_renderer": "performance_gpu_state_software_renderer",
            "webgl_available": "performance_gpu_state_webgl_available",
            "qt_backend_unsupported": (
                "performance_gpu_state_qt_backend_unsupported"
            ),
            "qt_device_reported": "performance_gpu_state_qt_device_reported",
            "inconclusive": "performance_gpu_state_inconclusive",
        }.get(snapshot["state"], "performance_gpu_state_inconclusive")
        page = snapshot["page"]
        webgl = (
            TEXTO_UI["gpu_report_value_available"]
            if page["webgl_available"] is True
            else TEXTO_UI["gpu_report_value_unavailable"]
            if page["webgl_available"] is False
            else TEXTO_UI["gpu_report_value_inconclusive"]
        )
        if page["webgl_version"] and page["webgl_available"] is True:
            webgl = f"{webgl} ({page['webgl_version']})"
        webgpu = (
            TEXTO_UI["gpu_report_value_available"]
            if page["webgpu_available"] is True
            else TEXTO_UI["gpu_report_value_unavailable"]
            if page["webgpu_available"] is False
            else TEXTO_UI["gpu_report_value_inconclusive"]
        )
        lines = [
            TEXTO_UI["gpu_report_state"].format(
                state=TEXTO_UI[state_key]
            ),
            TEXTO_UI["gpu_report_webgl"].format(value=webgl),
            TEXTO_UI["gpu_report_webgpu"].format(value=webgpu),
        ]
        if page["vendor"]:
            lines.append(
                TEXTO_UI["gpu_report_vendor"].format(value=page["vendor"])
            )
        if page["renderer"]:
            lines.append(
                TEXTO_UI["gpu_report_renderer"].format(
                    value=page["renderer"]
                )
            )
        if snapshot["details"]:
            lines.append(TEXTO_UI["gpu_report_qt_title"])
            lines.extend(f"• {line}" for line in snapshot["details"])
        else:
            lines.append(TEXTO_UI["gpu_report_qt_empty"])
        lines.append(TEXTO_UI["gpu_report_limits"])
        popup_info(
            TEXTO_UI["gpu_diagnostic"],
            "\n".join(lines),
            self,
        )

    def _show_media_codec_report(self, capabilities):
        values = summarize_media_capabilities(capabilities)
        popup_info(
            TEXTO_UI["media_diagnostic_title"],
            TEXTO_UI["media_diagnostic_result"].format(**values),
            self,
        )

    def show_find_bar(self, *_):
        if self._current_view() is None:
            return
        self.find_bar.show()
        self.find_input.setFocus(Qt.FocusReason.ShortcutFocusReason)
        self.find_input.selectAll()

    def hide_find_bar(self, *_):
        self.find_bar.hide()
        view = self._current_view()
        if view:
            view.page().findText("")
        view.setFocus(Qt.FocusReason.OtherFocusReason) if view else None

    def find_next(self, *_):
        view = self._current_view()
        if view:
            view.page().findText(self.find_input.text())

    def find_previous(self, *_):
        view = self._current_view()
        if view:
            view.page().findText(
                self.find_input.text(),
                QWebEnginePage.FindFlag.FindBackward,
            )

    def zoom_in(self, *_):
        self._change_zoom(ZOOM_INCREMENTO)

    def zoom_out(self, *_):
        self._change_zoom(1 / ZOOM_INCREMENTO)

    def zoom_reset(self, *_):
        view = self._current_view()
        if view:
            view.setZoomFactor(ZOOM_INICIAL)

    def _change_zoom(self, factor: float):
        view = self._current_view()
        if view:
            view.setZoomFactor(
                min(ZOOM_MAXIMO, max(ZOOM_MINIMO, view.zoomFactor() * factor))
            )

    def _on_fullscreen_requested(self, request):
        if request.toggleOn():
            request.accept()
            self._fullscreen_active = True
            self._window_state_before_fullscreen = self.windowState()
            self.toolbar.hide()
            self.tabs.tabBar().hide()
            self._update_side_panel_tabs_inset()
            self._footer_bar.hide()
            self.showFullScreen()
            return
        request.accept()
        self._fullscreen_active = False
        if self._window_state_before_fullscreen & Qt.WindowState.WindowMaximized:
            self.showMaximized()
        else:
            self.showNormal()
        self.toolbar.show()
        self.tabs.tabBar().show()
        self._update_side_panel_tabs_inset()
        self._footer_bar.show()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            self._update_window_controls()

    def closeEvent(self, event):
        if self._closing:
            event.accept()
            return
        self._closing = True
        if self.performance_panel is not None:
            self.performance_panel.stop_monitoring()
        self._shutdown_ai_workers()
        if self.notes_dock:
            self.notes_dock.save_current_note()
        self.controller.unregister_window(self)
        for index in range(self.tabs.count() - 1, -1, -1):
            widget = self.tabs.widget(index)
            if widget is self._hentube_widget:
                widget.shutdown()
                continue
            if isinstance(widget, (ExplorerTab, FilePreviewTab)):
                widget.shutdown()
                continue
            view = widget
            if isinstance(view, QWebEngineView):
                page = view.page()
                if isinstance(page, BrowserPage):
                    self.controller.cancel_restore_page(page)
                self._dispose_view(view)
        super().closeEvent(event)
