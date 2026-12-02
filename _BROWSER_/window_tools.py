# 📁 _BROWSER_/window_tools.py
"""Ações de ferramentas locais integradas à janela do navegador."""

from __future__ import annotations

import os
from pathlib import Path

from _APPDATA_ import appdata
from _CONFIGURA_ import (
    EXPLORER_DEFAULT_IGNORED_NAMES,
    EXPLORER_MAX_CHARS,
    EXPLORER_MAX_DEPTH,
    EXPLORER_MAX_ITEMS,
    EXPLORER_MAX_LINES,
    EXPLORER_MAX_SECONDS,
    STATUS_CURTO_MS,
    TEXTO_UI,
    atalho,
)
from _APP_.barra_direita_tools.explorer_tab import ExplorerTab
from _APP_.file_preview import FilePreviewTab
from _SERVICOS_.explorer_filesystem import ExplorerLimits
from _SERVICOS_.explorer_settings import ExplorerSettingsStore
from _ULTILIDADES_.icones import ico_abrir, ico_ferramentas
from _ULTILIDADES_.popups import popup_aviso
from _LOGS_ import log
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QWidget

from .window_controls import TabCloseButton


class BrowserWindowToolsMixin:
    """Ações do Explorador, prévias locais e manutenção do perfil."""

    def _create_explorer_action(self):
        """Registra o atalho do Explorador e sua ação na barra direita."""
        self.explorer_action = self._make_action(
            TEXTO_UI["explorer_action"],
            ico_abrir(),
            self.open_explorer,
            atalho("explorador"),
        )
        self.addAction(self.explorer_action)
        self.sidebar_toolbar.add_action_button(
            self.explorer_action,
            "explorerButton",
            at_top=True,
        )

    def open_app_data(self, *_):
        if self.private:
            self.statusBar().showMessage(
                TEXTO_UI["app_data_private_unavailable"],
                STATUS_CURTO_MS,
            )
            return

        for index in range(self.tabs.count()):
            widget = self.tabs.widget(index)
            if (
                isinstance(widget, ExplorerTab)
                and widget.inspection_mode
                and widget.fixed_root is not None
                and os.path.normcase(os.path.realpath(widget.fixed_root))
                == os.path.normcase(os.path.realpath(appdata.pasta_raiz))
            ):
                self.tabs.setCurrentIndex(index)
                return

        explorer = self._new_explorer_tab(
            inspection_mode=True,
            fixed_root=appdata.pasta_raiz,
        )
        self._add_local_tab(
            explorer,
            TEXTO_UI["open_app_data"],
            appdata.pasta_raiz,
            ico_abrir(),
        )
        self.statusBar().showMessage(
            TEXTO_UI["app_data_opened"],
            STATUS_CURTO_MS,
        )

    def clear_browser_cache(self, *_):
        profiles = {id(self.controller.profile): self.controller.profile}
        for window in self.controller.normal_windows + self.controller.private_windows:
            try:
                profile = window.profile
                profiles[id(profile)] = profile
            except RuntimeError:
                continue

        try:
            for profile in profiles.values():
                profile.clearHttpCache()
        except RuntimeError as error:
            log.erro("BrowserWindow", "clear_browser_cache", str(error))
            self.statusBar().showMessage(
                TEXTO_UI["cache_clear_error"],
                STATUS_CURTO_MS,
            )
            return
        self.statusBar().showMessage(
            TEXTO_UI["cache_cleared"],
            STATUS_CURTO_MS,
        )

    def open_explorer(self, *_):
        """Seleciona a aba Explorador existente ou cria uma única instância."""
        for index in range(self.tabs.count()):
            widget = self.tabs.widget(index)
            if isinstance(widget, ExplorerTab) and not widget.inspection_mode:
                self.tabs.setCurrentIndex(index)
                return

        explorer = self._new_explorer_tab()
        self._add_local_tab(
            explorer,
            TEXTO_UI["explorer_action"],
            TEXTO_UI["explorer_action"],
            ico_ferramentas(),
        )

    def _new_explorer_tab(
        self,
        *,
        inspection_mode: bool = False,
        fixed_root: str | None = None,
    ) -> ExplorerTab:
        limits = ExplorerLimits(
            max_items=EXPLORER_MAX_ITEMS,
            max_seconds=EXPLORER_MAX_SECONDS,
            max_depth=EXPLORER_MAX_DEPTH,
            max_lines=EXPLORER_MAX_LINES,
            max_chars=EXPLORER_MAX_CHARS,
        )
        settings_store = ExplorerSettingsStore(
            appdata.pasta_config,
            EXPLORER_DEFAULT_IGNORED_NAMES,
        )
        explorer = ExplorerTab(
            settings_store,
            EXPLORER_DEFAULT_IGNORED_NAMES,
            limits,
            TEXTO_UI,
            self.tabs,
            inspection_mode=inspection_mode,
            fixed_root=fixed_root,
        )
        explorer.file_open_requested.connect(self._open_file_preview)
        return explorer

    def _add_local_tab(
        self,
        widget: QWidget,
        title: str,
        tooltip: str,
        icon: QIcon,
    ):
        index = self.tabs.addTab(widget, self._limited_tab_title(title))
        self.tabs.setTabIcon(index, icon)
        self.tabs.setTabToolTip(index, tooltip)
        bar = self.tabs.tabBar()
        close_button = TabCloseButton(
            bar,
            font_size_px=self._theme["font_size_px"],
        )
        close_button.setToolTip(TEXTO_UI["close_tab"])
        close_button.setAccessibleName(TEXTO_UI["close_tab"])
        close_button.clicked.connect(
            lambda _checked=False, tab=widget: self.close_tab(
                self.tabs.indexOf(tab)
            )
        )
        bar.setTabButton(
            index,
            bar.ButtonPosition.RightSide,
            close_button,
        )
        close_button.show()
        self.tabs.setCurrentIndex(index)

    def _open_file_preview(self, root_path: str, relative_path: str):
        preview = FilePreviewTab(
            root_path,
            relative_path,
            TEXTO_UI,
            self.tabs,
        )
        self._add_local_tab(
            preview,
            Path(relative_path).name,
            relative_path,
            ico_abrir(),
        )

