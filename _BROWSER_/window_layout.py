# 📁 _BROWSER_/window_layout.py
"""Montagem estrutural da interface da janela do navegador."""

from __future__ import annotations

from _APP_.Navegador import BrowserTabs
from _APP_.barra_direita_tools import (
    RightToolsContext,
    RightToolsManager,
    RightToolsSidebar,
)
from _APP_.favorites_bar import FavoritesStatusBar
from _APP_.performance_status import PerformanceStatusReadout
from _BROWSER_.window_controls import BrandMenuButton
from _CONFIGURA_ import (
    IMAGEM_ICO,
    LARGURA_ENDERECO_MINIMA,
    TAMANHO_BOTAO_CONTROLE_JANELA,
    TEXTO_UI,
    atalho,
)
from _ULTILIDADES_.icones import (
    ico_atualizar,
    ico_avancar,
    ico_fechar,
    ico_janela_fechar,
    ico_janela_maximizar,
    ico_janela_minimizar,
    ico_voltar,
)
from PySide6.QtCore import QSize, QStringListModel, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QCompleter,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSizePolicy,
    QStackedWidget,
    QStatusBar,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)


class BrowserWindowLayoutMixin:
    """Constrói a estrutura visual e conecta os componentes da janela."""

    def _build_interface(self):
        theme = self._theme
        footer_height = max(
            theme["footer_height_px"],
            theme["font_size_px"] + 12,
        )
        self._window_content = QWidget(self)
        self._window_content.setObjectName("windowContent")
        self._window_content_layout = QVBoxLayout(self._window_content)
        self._window_content_layout.setContentsMargins(0, 0, 0, 0)
        self._window_content_layout.setSpacing(0)

        self._body_row = QWidget(self._window_content)
        self._body_row.setObjectName("browserBodyRow")
        self._body_row_layout = QHBoxLayout(self._body_row)
        self._body_row_layout.setContentsMargins(0, 0, 0, 0)
        self._body_row_layout.setSpacing(0)

        self._left_panel = QWidget(self._body_row)
        self._left_panel.setObjectName("browserContentPanel")
        self._left_layout = QVBoxLayout(self._left_panel)
        self._left_layout.setContentsMargins(0, 0, 0, 0)
        self._left_layout.setSpacing(0)
        self._body_row_layout.addWidget(self._left_panel, 1)

        self._side_panel_container = QWidget(self._body_row)
        self._side_panel_container.setObjectName("sidePanelContainer")
        self._side_panel_layout = QVBoxLayout(self._side_panel_container)
        self._side_panel_layout.setContentsMargins(0, 0, 0, 0)
        self._side_panel_layout.setSpacing(0)

        self._side_panel_tabs_inset = QWidget(self._side_panel_container)
        self._side_panel_tabs_inset.setObjectName("sidePanelTabsInset")
        self._side_panel_tabs_inset.setFixedHeight(0)
        self._side_panel_layout.addWidget(self._side_panel_tabs_inset)

        self._side_panel_header = QWidget(self._side_panel_container)
        self._side_panel_header.setObjectName("sidePanelHeader")
        side_panel_header_layout = QHBoxLayout(self._side_panel_header)
        side_panel_header_layout.setContentsMargins(10, 4, 6, 4)
        self._side_panel_title = QLabel("", self._side_panel_header)
        self._side_panel_title.setObjectName("sidePanelTitle")
        side_panel_header_layout.addWidget(self._side_panel_title, 1)
        self.close_side_panel_button = QToolButton(self._side_panel_header)
        self.close_side_panel_button.setObjectName("closeSidePanelButton")
        self.close_side_panel_button.setIcon(ico_fechar())
        self.close_side_panel_button.setToolTip(TEXTO_UI["close_side_panel"])
        self.close_side_panel_button.setAccessibleName(
            TEXTO_UI["close_side_panel"]
        )
        self.close_side_panel_button.setAutoRaise(True)
        self.close_side_panel_button.clicked.connect(self._close_side_panel)
        side_panel_header_layout.addWidget(self.close_side_panel_button)
        self._side_panel_layout.addWidget(self._side_panel_header)

        self._side_panel_stack = QStackedWidget(self._side_panel_container)
        self._side_panel_stack.setObjectName("rightSidePanelStack")
        self._side_panel_layout.addWidget(self._side_panel_stack, 1)
        self._side_panel_container.hide()
        self._body_row_layout.addWidget(self._side_panel_container)

        self.sidebar_toolbar = RightToolsSidebar(
            self._body_row,
            translate_callback=self.translate_current_page,
            icon_size=theme["sidebar_icon_size_px"],
        )
        self.capture_button = self.sidebar_toolbar.capture_button
        self.video_download_button = self.sidebar_toolbar.video_download_button
        self.notes_button = self.sidebar_toolbar.notes_button
        self.ai_button = self.sidebar_toolbar.ai_button
        self.translate_button = self.sidebar_toolbar.translate_button
        self._body_row_layout.addWidget(self.sidebar_toolbar)

        self._window_content_layout.addWidget(self._body_row, 1)
        self._active_side_panel: str | None = None

        self.close_window_action = self._make_action(
            TEXTO_UI["window_close"],
            ico_janela_fechar(),
            lambda _checked=False: self.close(),
        )
        self.maximize_window_action = self._make_action(
            TEXTO_UI["window_maximize"],
            ico_janela_maximizar(),
            self._toggle_maximize_restore,
        )
        self.minimize_window_action = self._make_action(
            TEXTO_UI["window_minimize"],
            ico_janela_minimizar(),
            lambda _checked=False: self.showMinimized(),
        )
        self.toolbar = QToolBar(
            TEXTO_UI["navigation_toolbar"],
            self._window_content,
        )
        self.toolbar.setObjectName("navigationToolbar")
        self.toolbar.setMovable(False)
        self.toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self._window_content_layout.insertWidget(0, self.toolbar)

        self.brand_button = BrandMenuButton(self)
        self.brand_button.setObjectName("brandMenuButton")
        self.brand_button.setIcon(QIcon(IMAGEM_ICO))
        self.brand_button.setIconSize(QSize(16, 16))
        self.brand_button.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonTextBesideIcon
        )
        self.brand_button.setToolTip(TEXTO_UI["window_brand_tooltip"])
        self.brand_button.setAccessibleName(TEXTO_UI["window_brand_tooltip"])
        self.brand_button.setMinimumHeight(TAMANHO_BOTAO_CONTROLE_JANELA)
        self.toolbar.addWidget(self.brand_button)

        self.back_action = self._make_action(TEXTO_UI["back"], ico_voltar(), self.go_back)
        self.forward_action = self._make_action(TEXTO_UI["forward"], ico_avancar(), self.go_forward)
        self.reload_action = self._make_action(
            TEXTO_UI["reload"],
            ico_atualizar(),
            self.reload_current,
            atalho("recarregar"),
        )
        self.home_shortcut_action = self._make_action(
            TEXTO_UI["home"],
            QIcon(),
            self.go_home,
            atalho("inicio"),
        )
        self.addAction(self.home_shortcut_action)
        for action in (
            self.back_action,
            self.forward_action,
            self.reload_action,
        ):
            self.toolbar.addAction(action)

        self.address_bar = QLineEdit(self)
        self.address_bar.setObjectName("addressBar")
        self.address_bar.setPlaceholderText(TEXTO_UI["address_placeholder"])
        self.address_bar.setToolTip(TEXTO_UI["suggestions_privacy_hint"])
        self.address_bar.setMinimumWidth(LARGURA_ENDERECO_MINIMA)
        self.address_bar.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )
        self.address_bar.setClearButtonEnabled(True)
        self.address_bar.returnPressed.connect(self.navigate_address)
        self._address_suggestion_model = QStringListModel(self)
        self.address_completer = QCompleter(self.address_bar)
        self.address_completer.setModel(self._address_suggestion_model)
        self.address_completer.setCaseSensitivity(
            Qt.CaseSensitivity.CaseInsensitive
        )
        self.address_completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self.address_completer.setCompletionMode(
            QCompleter.CompletionMode.PopupCompletion
        )
        self.address_completer.setMaxVisibleItems(10)
        self.address_bar.setCompleter(self.address_completer)
        self.address_bar.textEdited.connect(self._on_address_text_edited)
        self.address_completer.activated[str].connect(
            self._on_address_suggestion_activated
        )
        self.toolbar.addWidget(self.address_bar)
        self._create_top_page_buttons()

        self.blocker_interceptor.blockedCountChanged.connect(
            self._on_blocked_count_changed,
            Qt.ConnectionType.QueuedConnection,
        )
        self.blocker_interceptor.siteEnabledChanged.connect(
            self._on_site_blocker_changed,
            Qt.ConnectionType.QueuedConnection,
        )
        self.blocker_interceptor.enabledChanged.connect(
            self._on_blocker_global_changed,
            Qt.ConnectionType.QueuedConnection,
        )
        self.blocker_interceptor.dataSaverChanged.connect(
            self._update_data_saver_button,
            Qt.ConnectionType.QueuedConnection,
        )
        self.controller.blockerSettingsChanged.connect(self._update_blocker_button)
        self._update_data_saver_button()

        if self.private:
            self.private_indicator = QToolButton(self)
            self.private_indicator.setObjectName("privateIndicator")
            self.private_indicator.setText(TEXTO_UI["private_short"])
            self.private_indicator.setEnabled(False)
            self.toolbar.addWidget(self.private_indicator)

        self._create_top_window_controls()
        self.main_menu = self._build_menu()
        self._create_explorer_action()
        self.brand_button.setMenu(self.main_menu)

        self.tabs = BrowserTabs(self)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self._on_current_changed)
        self.tabs.set_new_tab_button(self._build_new_tab_button())

        self._left_layout.addWidget(self.tabs, 1)
        self._update_side_panel_tabs_inset()
        self._left_layout.addWidget(self._build_find_bar())
        self._status_bar = QStatusBar(self._left_panel)
        self._status_bar.setSizeGripEnabled(False)
        self._status_bar.setFixedSize(220, footer_height)
        self.performance_readout = PerformanceStatusReadout(
            self.controller.performance_monitor,
            self._status_bar,
        )
        self._status_bar.addWidget(self.performance_readout)
        self.favorites_status_bar = FavoritesStatusBar(
            self.controller.storage,
            self._left_panel,
            font_size_px=theme["font_size_px"],
            bar_height_px=footer_height,
        )
        self.favorites_status_bar.openRequested.connect(self.open_url_new_tab)
        self.favorites_status_bar.openAllRequested.connect(self.open_favorites)
        self.favorites_status_bar.changed.connect(
            self._refresh_favorite_surfaces
        )
        self._footer_bar = QWidget(self._left_panel)
        self._footer_bar.setObjectName("favoritesAndStatusFooter")
        self._footer_layout = QHBoxLayout(self._footer_bar)
        self._footer_layout.setContentsMargins(0, 0, 0, 0)
        self._footer_layout.setSpacing(0)
        self._footer_layout.addWidget(self.favorites_status_bar, 1)
        self._footer_layout.addWidget(self._status_bar, 0)
        self._left_layout.addWidget(self._footer_bar)
        self.favorites_status_bar.setVisible(True)
        self.setCentralWidget(self._window_content)
        self.find_bar.hide()
        self.tools_manager = RightToolsManager(
            RightToolsContext(
                parent=self,
                controller=self.controller,
                profile=self.profile,
                private=self.private,
                panel_stack=self._side_panel_stack,
                sidebar=self.sidebar_toolbar,
                notes_button=self.notes_button,
                video_download_button=self.video_download_button,
                ai_button=self.ai_button,
                history_action=self.history_action,
                downloads_action=self.downloads_action,
                security_performance_menu=self.security_performance_menu,
                callbacks={
                    "open_note_host": self.open_note_host,
                    "note_indicator_changed": self._on_note_indicator_changed,
                    "video_visibility_changed": (
                        self._on_video_download_visibility_changed
                    ),
                    "inspector_visibility_changed": (
                        self._on_inspector_visibility_changed
                    ),
                    "toggle_side_panel": self._toggle_side_panel,
                    "current_view": self._current_view,
                    "handle_ai_request": self._handle_ai_request,
                    "fill_ai_response": self._fill_ai_response,
                    "send_ai_comment": self._send_ai_comment,
                    "cancel_ai_request": self._cancel_ai_request,
                    "open_ai_settings": self.open_ai_settings,
                    "refresh_ai_provider": self._refresh_ai_provider,
                    "open_gpu_diagnostic": self.open_gpu_diagnostic,
                    "capture_image_saved": self._show_capture_saved,
                    "capture_pdf_saved": self._show_pdf_saved,
                    "capture_failed": self._show_capture_error,
                },
            )
        )
        self.tools_manager.initialize()
        self._build_capture_menu()
        self._build_settings_menu()
        self._finish_window_layout()
