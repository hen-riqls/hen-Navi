# 📁 _APP_/barra_direita_tools/__init__.py
"""Componentes da barra vertical de ações e ferramentas do navegador."""

from _IA_.assistant_dock import AiAssistantDock
from .browser_downloads import BrowserDownloadsDock
from .anotacoes import NotesDock
from .captura import CaptureManager
from .devtools import DevToolsPanel
from .dialogs import FavoritesDialog, HistoryDialog
from .download_video import VideoDownloadDock
from .explorer_tab import ExplorerTab
from .inspector import PageInspectorDock, inspection_pick_marker
from .manager import RightToolsContext, RightToolsManager
from .sidebar import RightToolsSidebar

__all__ = [
    "BrowserDownloadsDock",
    "AiAssistantDock",
    "CaptureManager",
    "DevToolsPanel",
    "ExplorerTab",
    "FavoritesDialog",
    "HistoryDialog",
    "NotesDock",
    "PageInspectorDock",
    "inspection_pick_marker",
    "RightToolsContext",
    "RightToolsManager",
    "RightToolsSidebar",
    "VideoDownloadDock",
]
