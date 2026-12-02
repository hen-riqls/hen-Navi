# 📁 _BROWSER_/window_menus.py
"""Montagem dos menus principais e de configurações do navegador."""

from __future__ import annotations

from _CONFIGURA_ import (
    BUSCADORES_PESQUISA,
    TEMAS,
    TEMA_PERSONALIZADO,
    TEXTO_UI,
    atalho,
)
from _ULTILIDADES_.icones import (
    ico_abrir,
    ico_anonimo,
    ico_atalhos,
    ico_bloqueador,
    ico_config,
    ico_downloads,
    ico_endereco,
    ico_favorito,
    ico_favoritos,
    ico_fechar_aba,
    ico_historico,
    ico_ia,
    ico_info,
    ico_janela,
    ico_limpar,
    ico_localizar,
    ico_nova_aba,
    ico_tema,
    ico_zoom_mais,
    ico_zoom_menos,
    ico_zoom_redefinir,
)
from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import QMenu


class BrowserWindowMenusMixin:
    """Criação dos menus de navegação e de configurações."""

    def _build_menu(self) -> QMenu:
        menu = QMenu(self)
        self.history_action = self._make_action(
            TEXTO_UI["history"],
            ico_historico(),
            self.open_history,
            atalho("historico"),
        )
        self.history_action.setEnabled(not self.private)
        self.favorites_action = self._make_action(
            TEXTO_UI["favorites"],
            ico_favoritos(),
            self.open_favorites,
            atalho("favoritos"),
        )
        self.downloads_action = self._make_action(
            TEXTO_UI["browser_downloads_button"],
            ico_downloads(),
            self.toggle_browser_downloads,
        )
        self.downloads_action.setCheckable(True)
        self.password_manager_action = self._make_action(
            TEXTO_UI["password_manager"],
            ico_info(),
            self.open_password_manager,
        )
        self.password_manager_action.setEnabled(not self.private)
        self.site_security_action = self._make_action(
            TEXTO_UI["site_security_action"],
            ico_info(),
            self.open_site_security,
        )
        self.site_privacy_action = self._make_action(
            TEXTO_UI["site_privacy_action"],
            ico_config(),
            self.open_site_privacy,
        )
        self.new_window_action = self._make_action(
            TEXTO_UI["new_window"],
            ico_janela(),
            self.open_new_window,
            atalho("nova_janela"),
        )
        self.private_window_action = self._make_action(
            TEXTO_UI["private_window"],
            ico_anonimo(),
            self.open_private_window,
            atalho("janela_anonima"),
        )
        self.find_action = self._make_action(
            TEXTO_UI["find"],
            ico_localizar(),
            self.show_find_bar,
            atalho("localizar"),
        )
        self.zoom_in_action = self._make_action(
            TEXTO_UI["zoom_in"],
            ico_zoom_mais(),
            self.zoom_in,
            atalho("zoom_mais"),
        )
        self.zoom_out_action = self._make_action(
            TEXTO_UI["zoom_out"],
            ico_zoom_menos(),
            self.zoom_out,
            atalho("zoom_menos"),
        )
        self.zoom_reset_action = self._make_action(
            TEXTO_UI["zoom_default"],
            ico_zoom_redefinir(),
            self.zoom_reset,
            atalho("zoom_reset"),
        )
        self.clear_history_action = self._make_action(
            TEXTO_UI["clear_history"],
            ico_limpar(),
            self.clear_history,
        )
        self.clear_history_action.setEnabled(not self.private)
        self.about_action = self._make_action(
            TEXTO_UI["about"],
            ico_info(),
            self.show_about,
        )
        self.media_diagnostic_action = self._make_action(
            TEXTO_UI["media_diagnostic"],
            ico_info(),
            self.check_media_codecs,
        )
        self.gpu_diagnostic_action = self._make_action(
            TEXTO_UI["gpu_diagnostic"],
            ico_info(),
            self.open_gpu_diagnostic,
        )

        menu.addAction(self.favorites_action)
        self.open_current_external_action = self._make_action(
            TEXTO_UI["open_current_in_system_browser"],
            ico_abrir(),
            self.open_current_page_in_system_browser,
        )
        self.open_current_external_action.setToolTip(
            TEXTO_UI["open_current_external_tooltip"]
        )
        menu.addAction(self.open_current_external_action)
        self.addAction(self.history_action)
        menu.addSeparator()
        menu.addAction(self.new_window_action)
        menu.addAction(self.private_window_action)
        menu.addSeparator()
        menu.addAction(self.find_action)
        menu.addAction(self.zoom_in_action)
        menu.addAction(self.zoom_out_action)
        menu.addAction(self.zoom_reset_action)
        menu.addSeparator()
        menu.addAction(self.clear_history_action)

        self.security_performance_menu = menu.addMenu(
            ico_info(),
            TEXTO_UI["security_performance_menu"],
        )
        self.security_performance_menu.addAction(self.media_diagnostic_action)
        self.security_performance_menu.addAction(self.gpu_diagnostic_action)
        self.security_performance_menu.addSeparator()
        self.security_performance_menu.addAction(self.site_security_action)
        self.security_performance_menu.addAction(self.password_manager_action)
        self.security_performance_menu.addAction(self.site_privacy_action)
        self.security_performance_menu.addSeparator()
        menu.addAction(self.about_action)

        self.new_tab_action = self._make_action(
            TEXTO_UI["new_tab"],
            ico_nova_aba(),
            self.new_tab,
            atalho("nova_aba"),
        )
        self.close_tab_action = self._make_action(
            TEXTO_UI["close_tab"],
            ico_fechar_aba(),
            self.close_current_tab,
            atalho("fechar_aba"),
        )
        self.address_action = self._make_action(
            TEXTO_UI["focus_address"],
            ico_endereco(),
            self.focus_address,
            atalho("endereco"),
        )
        self.favorite_action = self._make_action(
            TEXTO_UI["favorite_toggle"],
            ico_favorito(),
            self.toggle_favorite,
            atalho("favorito"),
        )
        self.addAction(self.new_tab_action)
        self.addAction(self.close_tab_action)
        self.addAction(self.address_action)
        self.addAction(self.favorite_action)
        return menu

    def _build_settings_menu(self):
        self.main_menu.addSeparator()
        settings_menu = self.main_menu.addMenu(
            ico_config(),
            TEXTO_UI["settings_menu"],
        )
        self.settings_menu = settings_menu
        self.shortcuts_action = self._make_action(
            TEXTO_UI["keyboard_shortcuts"],
            ico_atalhos(),
            self.show_shortcuts,
            atalho("atalhos"),
        )
        settings_menu.addAction(self.shortcuts_action)
        self.ai_settings_action = self._make_action(
            TEXTO_UI["ai_settings"],
            ico_ia(),
            self.open_ai_settings,
        )
        settings_menu.addAction(self.ai_settings_action)
        settings_menu.addSeparator()
        self.theme_menu = settings_menu.addMenu(
            ico_tema(),
            TEXTO_UI["theme_menu"],
        )
        self.theme_actions = {}
        self.theme_group = QActionGroup(self)
        self.theme_group.setExclusive(True)
        for theme_id, theme in TEMAS.items():
            action = QAction(theme["name"], self)
            action.setCheckable(True)
            action.setChecked(theme_id == self.controller.theme_id)
            action.triggered.connect(
                lambda _checked=False, selected=theme_id:
                self.controller.set_theme(selected)
            )
            self.theme_group.addAction(action)
            self.theme_actions[theme_id] = action
            self.theme_menu.addAction(action)
        self.custom_theme_action = QAction(TEXTO_UI["theme_custom"], self)
        self.custom_theme_action.setCheckable(True)
        self.custom_theme_action.setChecked(
            TEMA_PERSONALIZADO == self.controller.theme_id
        )
        self.custom_theme_action.triggered.connect(
            lambda _checked=False: self.controller.set_theme(TEMA_PERSONALIZADO)
        )
        self.theme_group.addAction(self.custom_theme_action)
        self.theme_actions[TEMA_PERSONALIZADO] = self.custom_theme_action
        self.theme_menu.addAction(self.custom_theme_action)
        self.theme_menu.addSeparator()
        self.theme_customize_action = self._make_action(
            TEXTO_UI["theme_customize"],
            ico_tema(),
            self.open_custom_theme_editor,
            atalho("tema_personalizado"),
        )
        self.addAction(self.theme_customize_action)
        self.theme_menu.addAction(self.theme_customize_action)

        settings_menu.addSeparator()
        self.search_engine_menu = settings_menu.addMenu(
            ico_localizar(),
            TEXTO_UI["search_engine_menu"],
        )
        self.search_engine_group = QActionGroup(self)
        self.search_engine_group.setExclusive(True)
        self.search_engine_actions = {}
        for engine_id, (engine_name, _search_url) in BUSCADORES_PESQUISA.items():
            action = QAction(engine_name, self)
            action.setCheckable(True)
            action.setChecked(engine_id == self.controller.search_engine)
            action.triggered.connect(
                lambda _checked=False, selected=engine_id:
                self.controller.set_search_engine(selected)
            )
            self.search_engine_group.addAction(action)
            self.search_engine_menu.addAction(action)
            self.search_engine_actions[engine_id] = action

        self.blocker_settings_action = self._make_action(
            TEXTO_UI["blocker_settings"],
            ico_bloqueador(),
            self.open_blocker_settings,
        )
        self.security_performance_menu.addAction(self.blocker_settings_action)

        self.blocker_toggle_site_action = self._make_action(
            TEXTO_UI["blocker_toggle_site"],
            ico_bloqueador(),
            self.toggle_site_blocker,
            atalho("bloqueador_site"),
        )
        self.security_performance_menu.addAction(self.blocker_toggle_site_action)

        self.open_app_data_action = self._make_action(
            TEXTO_UI["open_app_data"],
            ico_abrir(),
            self.open_app_data,
            atalho("appdata"),
        )
        self.clear_cache_action = self._make_action(
            TEXTO_UI["clear_cache"],
            ico_limpar(),
            self.clear_browser_cache,
        )

        self.addAction(self.open_app_data_action)
