# 📁 tests/test_explorer_wiring.py
import ast
import copy
import re
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from _CONFIGURA_ import (
    EXPLORER_DEFAULT_IGNORED_NAMES,
    EXPLORER_MAX_CHARS,
    EXPLORER_MAX_DEPTH,
    EXPLORER_MAX_ITEMS,
    EXPLORER_MAX_LINES,
    EXPLORER_MAX_SECONDS,
    TEXTO_UI,
)
from _SERVICOS_.explorer_filesystem import (
    ExplorerError,
    ExplorerLimits,
    canonical_root,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class _FakeSignal:
    def __init__(self):
        self.callback = None

    def connect(self, callback):
        self.callback = callback


class _FakeExplorerTab:
    def __init__(self, *_args, **kwargs):
        self.shutdown_called = False
        self.deleted = False
        self.inspection_mode = kwargs.get("inspection_mode", False)
        self.fixed_root = kwargs.get("fixed_root")

    def shutdown(self):
        self.shutdown_called = True

    def deleteLater(self):
        self.deleted = True


class _FakeExplorerSelection:
    def __init__(self, included=(), excluded=(), *, include_all=False):
        self.included = list(included)
        self.excluded = list(excluded)
        self.include_all = include_all

    def is_empty(self):
        return not self.included

    def to_dict(self):
        return {
            "included": sorted(self.included),
            "excluded": sorted(self.excluded),
        }


class _FakeCloseButton:
    def __init__(self, _parent, **_kwargs):
        self.clicked = _FakeSignal()

    def setToolTip(self, _value):
        pass

    def setAccessibleName(self, _value):
        pass

    def show(self):
        pass


class _FakeTabBar:
    class ButtonPosition:
        RightSide = object()

    def setTabButton(self, *_args):
        pass


class _FakeTabs:
    def __init__(self, widgets=()):
        self.widgets = list(widgets)
        self.selected = -1
        self.bar = _FakeTabBar()
        self.icons = {}
        self.tooltips = {}

    def count(self):
        return len(self.widgets)

    def widget(self, index):
        return self.widgets[index]

    def removeTab(self, index):
        self.widgets.pop(index)

    def addTab(self, widget, _label):
        self.widgets.append(widget)
        return len(self.widgets) - 1

    def setCurrentIndex(self, index):
        self.selected = index

    def setTabIcon(self, index, icon):
        self.icons[index] = icon

    def setTabToolTip(self, index, tooltip):
        self.tooltips[index] = tooltip

    def indexOf(self, widget):
        try:
            return self.widgets.index(widget)
        except ValueError:
            return -1

    def tabBar(self):
        return self.bar


class _FakeAction:
    def __init__(self):
        self.enabled = True

    def setEnabled(self, enabled):
        self.enabled = enabled


class _FakeButton(_FakeAction):
    pass


class _FakeAddressBar:
    def __init__(self):
        self.text = "https://old.example"

    def clear(self):
        self.text = ""


class _FakeCompleterPopup:
    def __init__(self):
        self.hidden = False

    def hide(self):
        self.hidden = True


class _FakeCompleter:
    def __init__(self):
        self.popup_widget = _FakeCompleterPopup()

    def popup(self):
        return self.popup_widget


class _FakeStringListModel:
    def __init__(self):
        self.values = ["old suggestion"]

    def setStringList(self, values):
        self.values = list(values)


class _FakeSearchService:
    def __init__(self):
        self.cancelled = []
        self.requests = []

    def cancel(self, source):
        self.cancelled.append(source)

    def request(self, *args):
        self.requests.append(args)


class _FakeTabCollection:
    def __init__(self, widgets):
        self.widgets = list(widgets)

    def count(self):
        return len(self.widgets)

    def widget(self, index):
        return self.widgets[index]


class _FakeWebView:
    def __init__(self, url):
        self._url = url

    def url(self):
        return SimpleNamespace(toString=lambda: self._url)


class ExplorerBrowserWiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.browser_source = (PROJECT_ROOT / "browser.py").read_text(
            encoding="utf-8"
        )
        cls.browser_tree = ast.parse(cls.browser_source)
        cls.window = next(
            node
            for node in cls.browser_tree.body
            if isinstance(node, ast.ClassDef) and node.name == "BrowserWindow"
        )
        cls.methods = {
            node.name: node
            for node in cls.window.body
            if isinstance(node, ast.FunctionDef)
        }
        cls.window_tools_source = (
            PROJECT_ROOT / "_BROWSER_" / "window_tools.py"
        ).read_text(encoding="utf-8")
        cls.window_tools_tree = ast.parse(cls.window_tools_source)
        cls.window_tools = next(
            node
            for node in cls.window_tools_tree.body
            if isinstance(node, ast.ClassDef)
            and node.name == "BrowserWindowToolsMixin"
        )
        cls.methods.update(
            {
                node.name: node
                for node in cls.window_tools.body
                if isinstance(node, ast.FunctionDef)
            }
        )
        cls.window_tabs_source = (
            PROJECT_ROOT / "_BROWSER_" / "window_tabs.py"
        ).read_text(encoding="utf-8")
        cls.window_tabs_tree = ast.parse(cls.window_tabs_source)
        cls.window_tabs = next(
            node
            for node in cls.window_tabs_tree.body
            if isinstance(node, ast.ClassDef)
            and node.name == "BrowserWindowTabsMixin"
        )
        cls.methods.update(
            {
                node.name: node
                for node in cls.window_tabs.body
                if isinstance(node, ast.FunctionDef)
            }
        )
        cls.window_navigation_source = (
            PROJECT_ROOT / "_BROWSER_" / "window_navigation.py"
        ).read_text(encoding="utf-8")
        cls.window_navigation_tree = ast.parse(cls.window_navigation_source)
        cls.window_navigation = next(
            node
            for node in cls.window_navigation_tree.body
            if isinstance(node, ast.ClassDef)
            and node.name == "BrowserWindowNavigationMixin"
        )
        cls.methods.update(
            {
                node.name: node
                for node in cls.window_navigation.body
                if isinstance(node, ast.FunctionDef)
            }
        )
        cls.window_menus_source = (
            PROJECT_ROOT / "_BROWSER_" / "window_menus.py"
        ).read_text(encoding="utf-8")
        cls.window_menus_tree = ast.parse(cls.window_menus_source)
        cls.window_menus = next(
            node
            for node in cls.window_menus_tree.body
            if isinstance(node, ast.ClassDef)
            and node.name == "BrowserWindowMenusMixin"
        )
        cls.methods.update(
            {
                node.name: node
                for node in cls.window_menus.body
                if isinstance(node, ast.FunctionDef)
            }
        )
        cls.explorer_source = (
            PROJECT_ROOT
            / "_APP_"
            / "barra_direita_tools"
            / "explorer_tab.py"
        ).read_text(encoding="utf-8")
        cls.explorer_tree = ast.parse(cls.explorer_source)
        cls.explorer_class = next(
            node
            for node in cls.explorer_tree.body
            if isinstance(node, ast.ClassDef) and node.name == "ExplorerTab"
        )
        cls.explorer_methods = {
            node.name: node
            for node in cls.explorer_class.body
            if isinstance(node, ast.FunctionDef)
        }
        cls.filesystem_source = (
            PROJECT_ROOT / "_SERVICOS_" / "explorer_filesystem.py"
        ).read_text(encoding="utf-8")

    @classmethod
    def load_method(cls, name, extra_globals=None):
        namespace = {"__name__": "test_browser_method"}
        if extra_globals:
            namespace.update(extra_globals)
        module = ast.Module(
            body=[copy.deepcopy(cls.methods[name])],
            type_ignores=[],
        )
        exec(compile(ast.fix_missing_locations(module), "<browser>", "exec"), namespace)
        return namespace[name]

    @classmethod
    def load_explorer_method(cls, name, extra_globals=None):
        namespace = {"__name__": "test_explorer_method"}
        if extra_globals:
            namespace.update(extra_globals)
        module = ast.Module(
            body=[copy.deepcopy(cls.explorer_methods[name])],
            type_ignores=[],
        )
        exec(
            compile(ast.fix_missing_locations(module), "<explorer>", "exec"),
            namespace,
        )
        return namespace[name]

    def test_all_explorer_ui_texts_are_configured(self):
        used = set(
            re.findall(
                r'\["(explorer_[a-z0-9_]+)"\]',
                self.explorer_source + self.filesystem_source,
            )
        )
        configured = {
            key for key in used if key in TEXTO_UI
        }
        self.assertEqual(used, configured)

    def test_explorer_is_on_right_sidebar_not_in_tools_menu(self):
        method = ast.get_source_segment(
            self.window_menus_source,
            self.methods["_build_menu"],
        )
        self.assertNotIn("tools_menu.addAction(self.explorer_action)", method)

        create_action = ast.get_source_segment(
            self.window_tools_source,
            self.methods["_create_explorer_action"],
        )
        finish_layout = ast.get_source_segment(
            self.browser_source,
            self.methods["_finish_window_layout"],
        )
        self.assertIn('TEXTO_UI["explorer_action"]', create_action)
        self.assertIn("self.open_explorer", create_action)
        self.assertIn('atalho("explorador")', create_action)
        self.assertIn("self.addAction(self.explorer_action)", create_action)
        self.assertIn(
            'self.sidebar_toolbar.add_action_button(\n'
            '            self.explorer_action,\n'
            '            "explorerButton",\n'
            '            at_top=True,',
            create_action,
        )
        self.assertNotIn("explorer_action", finish_layout)

    def test_open_root_button_uses_the_typed_path(self):
        method = self.load_explorer_method("_apply_typed_root")
        opened = []
        owner = SimpleNamespace(
            path_input=SimpleNamespace(text=lambda: "  /workspace/project  "),
            set_root=opened.append,
            texts=TEXTO_UI,
            _set_status=lambda _message: self.fail(
                "valid typed path should not show an error"
            ),
        )

        method(owner)

        self.assertEqual(opened, ["/workspace/project"])

    def test_double_click_emits_only_regular_file_paths(self):
        method = self.load_explorer_method(
            "_on_tree_item_double_clicked",
            {
                "QTreeWidgetItem": object,
                "Qt": SimpleNamespace(
                    ItemDataRole=SimpleNamespace(UserRole=32),
                ),
            },
        )
        opened = []
        item = SimpleNamespace(
            data=lambda _column, role: {
                32: "docs/readme.md",
                33: "file",
            }[role],
        )
        owner = SimpleNamespace(
            root_path="/workspace/project",
            file_open_requested=SimpleNamespace(
                emit=lambda *args: opened.append(args)
            ),
        )

        method(owner, item, 0)

        self.assertEqual(
            opened,
            [("/workspace/project", "docs/readme.md")],
        )
        item.data = lambda _column, role: {
            32: "docs",
            33: "directory",
        }[role]
        method(owner, item, 0)
        self.assertEqual(len(opened), 1)

    def test_single_click_opens_a_compact_file_preview(self):
        previews = []
        added = []

        class FakePreview:
            def __init__(self, *args, **kwargs):
                previews.append((args, kwargs))

        method = self.load_explorer_method(
            "_on_tree_current_item_changed",
            {
                "Qt": SimpleNamespace(
                    ItemDataRole=SimpleNamespace(UserRole=32),
                ),
                "FilePreviewTab": FakePreview,
                "QTreeWidgetItem": object,
            },
        )
        item = SimpleNamespace(
            data=lambda _column, role: {
                32: "docs/readme.md",
                33: "file",
            }[role],
        )
        owner = SimpleNamespace(
            root_path="/workspace/project",
            texts=TEXTO_UI,
            _clear_item_preview=lambda: None,
            item_preview_content=object(),
            item_preview_layout=SimpleNamespace(
                addWidget=lambda *args: added.append(args),
            ),
        )

        method(owner, item, None)

        self.assertEqual(
            previews[0][0][:3],
            ("/workspace/project", "docs/readme.md", TEXTO_UI),
        )
        self.assertTrue(previews[0][1]["compact"])
        self.assertEqual(len(added), 1)

    def test_explorer_has_three_panes_and_no_generate_button(self):
        build_ui = ast.get_source_segment(
            self.explorer_source,
            self.explorer_methods["_build_ui"],
        )
        self.assertNotIn("self.generate_button", build_ui)
        self.assertEqual(build_ui.count("self.splitter.addWidget("), 3)
        self.assertIn(
            "self.file_tree.currentItemChanged.connect(",
            build_ui,
        )
        self.assertIn(
            "self.splitter.addWidget(self.item_preview_panel)",
            build_ui,
        )

    def test_selecting_a_root_generates_the_structure_immediately(self):
        method = self.load_explorer_method(
            "set_root",
            {
                "canonical_root": canonical_root,
                "ExplorerError": ExplorerError,
                "ExplorerSelection": _FakeExplorerSelection,
            },
        )
        with tempfile.TemporaryDirectory() as root:
            generated = []
            owner = SimpleNamespace(
                _closed=False,
                fixed_root=None,
                texts=TEXTO_UI,
                _cancel_tasks=lambda _operation: None,
                _tree_refresh_timer=SimpleNamespace(stop=lambda: None),
                _tree_document_started=False,
                _invalidate_tree=lambda: None,
                _root_generation=0,
                root_path=None,
                path_input=SimpleNamespace(setText=lambda _path: None),
                _clear_item_preview=lambda: None,
                _clear_file_tree=lambda: None,
                _create_root_item=lambda: None,
                inspection_mode=False,
                _generate_tree=lambda: generated.append(True),
            )

            method(owner, root)

            self.assertEqual(generated, [True])
            self.assertEqual(owner.root_path, str(canonical_root(root)))
            self.assertTrue(owner.selection.include_all)

    def test_inspection_root_does_not_generate_a_full_tree(self):
        method = self.load_explorer_method(
            "set_root",
            {
                "canonical_root": canonical_root,
                "ExplorerError": ExplorerError,
                "ExplorerSelection": _FakeExplorerSelection,
            },
        )
        with tempfile.TemporaryDirectory() as root:
            generated = []
            owner = SimpleNamespace(
                _closed=False,
                fixed_root=root,
                texts=TEXTO_UI,
                _cancel_tasks=lambda _operation: None,
                _tree_refresh_timer=SimpleNamespace(stop=lambda: None),
                _tree_document_started=False,
                _invalidate_tree=lambda: None,
                _root_generation=0,
                root_path=None,
                path_input=SimpleNamespace(setText=lambda _path: None),
                _clear_item_preview=lambda: None,
                _clear_file_tree=lambda: None,
                _create_root_item=lambda: None,
                inspection_mode=True,
                _generate_tree=lambda: generated.append(True),
            )

            method(owner, root)

            self.assertFalse(owner.selection.include_all)
            self.assertEqual(generated, [])

    def test_inspection_mode_rejects_a_different_root(self):
        method = self.load_explorer_method(
            "set_root",
            {
                "canonical_root": canonical_root,
                "ExplorerError": ExplorerError,
            },
        )
        with tempfile.TemporaryDirectory() as data_root:
            with tempfile.TemporaryDirectory() as other_root:
                statuses = []
                owner = SimpleNamespace(
                    _closed=False,
                    fixed_root=data_root,
                    root_path=None,
                    texts=TEXTO_UI,
                    _set_status=statuses.append,
                )

                method(owner, other_root)

                self.assertEqual(
                    statuses,
                    [TEXTO_UI["explorer_root_fixed"]],
                )
                self.assertIsNone(owner.root_path)

    def test_generate_with_no_checks_still_generates_the_root(self):
        method = self.load_explorer_method("_generate_tree")
        started = []
        statuses = []
        owner = SimpleNamespace(
            root_path="/workspace/project",
            selection=_FakeExplorerSelection(),
            texts=TEXTO_UI,
            _invalidate_tree=lambda **_kwargs: None,
            _next_id=lambda: 7,
            _latest_tree_id=None,
            _tasks={},
            _start_task=lambda *args: started.append(args),
            ignored_names=(),
            limits=ExplorerLimits(10, 1, 4, 20),
            show_ignored_checkbox=SimpleNamespace(isChecked=lambda: False),
            _set_status=statuses.append,
        )

        method(owner)

        self.assertEqual(len(started), 1)
        self.assertEqual(started[0][1], "tree")
        self.assertEqual(
            started[0][2][1],
            {"included": [], "excluded": []},
        )
        self.assertEqual(statuses, [TEXTO_UI["explorer_generating_tree"]])
        self.assertTrue(owner._tree_document_started)

    def test_selection_refreshes_tree_after_first_generation(self):
        method = self.load_explorer_method(
            "_on_tree_item_changed",
            {
                "Qt": SimpleNamespace(
                    CheckState=SimpleNamespace(Unchecked=0),
                    ItemDataRole=SimpleNamespace(UserRole=32),
                ),
                "QTreeWidgetItem": object,
            },
        )
        invalidated = []
        checked_paths = []
        timer_starts = []

        class Selection:
            def set_checked(self, path, checked):
                checked_paths.append((path, checked))

        class Timer:
            def start(self):
                timer_starts.append(True)

        item = SimpleNamespace(
            data=lambda _column, role: {
                32: "src/main.py",
                33: "file",
            }[role],
            checkState=lambda _column: 2,
        )
        owner = SimpleNamespace(
            selection=Selection(),
            _tree_document_started=True,
            _tree_refresh_timer=Timer(),
            _invalidate_tree=lambda **kwargs: invalidated.append(kwargs),
            _update_tree_check_states=lambda: None,
        )

        method(owner, item, 0)

        self.assertEqual(checked_paths, [("src/main.py", True)])
        self.assertEqual(invalidated, [{"clear_preview": False}])
        self.assertEqual(timer_starts, [True])

    def test_generate_uses_only_the_current_checked_selection(self):
        method = self.load_explorer_method(
            "_generate_tree",
            {"ExplorerSelection": _FakeExplorerSelection},
        )
        started = []
        owner = SimpleNamespace(
            root_path="/workspace/project",
            selection=_FakeExplorerSelection(["src", "README.md"]),
            _invalidate_tree=lambda **_kwargs: None,
            _next_id=lambda: 7,
            _latest_tree_id=None,
            _tasks={},
            _start_task=lambda *args: started.append(args),
            ignored_names=(),
            limits=ExplorerLimits(10, 1, 4, 20),
            show_ignored_checkbox=SimpleNamespace(isChecked=lambda: False),
            texts=TEXTO_UI,
            _set_status=lambda _message: None,
        )

        method(owner)

        self.assertEqual(len(started), 1)
        self.assertEqual(started[0][1], "tree")
        self.assertEqual(
            started[0][2][1]["included"],
            ["README.md", "src"],
        )

    def test_file_tree_supports_multiple_lazy_expansions(self):
        self.assertIn(
            "self.file_tree.itemExpanded.connect(self._on_tree_item_expanded)",
            self.explorer_source,
        )
        load_directory = ast.get_source_segment(
            self.explorer_source,
            self.explorer_methods["_load_directory"],
        )
        self.assertIn("self._scan_contexts[request_id]", load_directory)
        self.assertNotIn("self._cancel_tasks", load_directory)
        self.assertIn("parent_item.addChild", self.explorer_source)
        self.assertIn(
            "QSplitter(Qt.Orientation.Horizontal)",
            self.explorer_source,
        )

    def test_open_explorer_reuses_existing_tab(self):
        method = self.load_method(
            "open_explorer",
            {
                "ExplorerTab": _FakeExplorerTab,
                "TEXTO_UI": TEXTO_UI,
                "ico_ferramentas": lambda: "tools-icon",
            },
        )
        existing = _FakeExplorerTab()
        owner = SimpleNamespace(
            tabs=_FakeTabs([existing]),
            _new_explorer_tab=lambda: _FakeExplorerTab(),
            _add_local_tab=lambda *_args: self.fail(
                "existing Explorer tab should be reused"
            ),
        )

        method(owner)
        method(owner)

        self.assertEqual(owner.tabs.count(), 1)
        self.assertEqual(owner.tabs.selected, 0)

        new_tabs = _FakeTabs()
        created = _FakeExplorerTab()
        new_owner = SimpleNamespace(
            tabs=new_tabs,
            _new_explorer_tab=lambda: created,
            _add_local_tab=lambda widget, title, *_args: (
                new_tabs.addTab(widget, title),
                new_tabs.setCurrentIndex(new_tabs.count() - 1),
            ),
        )
        method(new_owner)
        created = new_owner.tabs.widget(0)
        method(new_owner)
        self.assertIsInstance(created, _FakeExplorerTab)
        self.assertEqual(new_owner.tabs.count(), 1)
        self.assertEqual(new_owner.tabs.selected, 0)

    def test_open_app_data_uses_fixed_inspection_root(self):
        method = self.load_method(
            "open_app_data",
            {
                "ExplorerTab": _FakeExplorerTab,
                "os": __import__("os"),
                "appdata": SimpleNamespace(pasta_raiz="/tmp/hen-data"),
                "TEXTO_UI": TEXTO_UI,
                "STATUS_CURTO_MS": 2500,
                "ico_abrir": lambda: "open-icon",
            },
        )
        created = []
        added = []
        messages = []
        owner = SimpleNamespace(
            private=False,
            tabs=_FakeTabs(),
            _new_explorer_tab=lambda **kwargs: created.append(
                _FakeExplorerTab(**kwargs)
            ) or created[-1],
            _add_local_tab=lambda *args: added.append(args),
            statusBar=lambda: SimpleNamespace(
                showMessage=lambda *args: messages.append(args)
            ),
        )

        method(owner)

        self.assertEqual(len(created), 1)
        self.assertTrue(created[0].inspection_mode)
        self.assertEqual(created[0].fixed_root, "/tmp/hen-data")
        self.assertEqual(added[0][0], created[0])
        self.assertEqual(added[0][1], TEXTO_UI["open_app_data"])

    def test_private_window_does_not_open_persistent_app_data(self):
        method = self.load_method(
            "open_app_data",
            {
                "TEXTO_UI": TEXTO_UI,
                "STATUS_CURTO_MS": 2500,
            },
        )
        messages = []
        owner = SimpleNamespace(
            private=True,
            statusBar=lambda: SimpleNamespace(
                showMessage=lambda *args: messages.append(args)
            ),
            _new_explorer_tab=lambda **_kwargs: self.fail(
                "private mode must not open persistent data"
            ),
        )

        method(owner)

        self.assertEqual(
            messages[0][0],
            TEXTO_UI["app_data_private_unavailable"],
        )

    def test_file_preview_is_added_as_a_local_tab(self):
        class FakePreview:
            def __init__(self, root, relative, _texts, _parent):
                self.root = root
                self.relative = relative

        method = self.load_method(
            "_open_file_preview",
            {
                "FilePreviewTab": FakePreview,
                "TEXTO_UI": TEXTO_UI,
                "Path": Path,
                "ico_abrir": lambda: "file-icon",
            },
        )
        added = []
        owner = SimpleNamespace(
            tabs="tab-widget",
            _add_local_tab=lambda *args: added.append(args),
        )

        method(owner, "/workspace/project", "docs/readme.md")

        self.assertEqual(added[0][0].root, "/workspace/project")
        self.assertEqual(added[0][0].relative, "docs/readme.md")
        self.assertEqual(added[0][1:3], ("readme.md", "docs/readme.md"))

    def test_close_tab_shuts_down_and_removes_non_web_explorer(self):
        method = self.load_method(
            "close_tab",
            {
                "ExplorerTab": _FakeExplorerTab,
                "FilePreviewTab": _FakeExplorerTab,
                "QWebEngineView": _FakeWebView,
            },
        )
        explorer = _FakeExplorerTab()
        tabs = _FakeTabs([explorer, object()])
        notifications = []
        owner = SimpleNamespace(
            tabs=tabs,
            private=False,
            controller=SimpleNamespace(
                notify_session_change=lambda: notifications.append(True)
            ),
            close=lambda: self.fail("não deve fechar a janela"),
        )

        method(owner, 0)

        self.assertTrue(explorer.shutdown_called)
        self.assertTrue(explorer.deleted)
        self.assertEqual(len(tabs.widgets), 1)
        self.assertIsNot(tabs.widgets[0], explorer)
        self.assertEqual(notifications, [True])

    def test_session_snapshot_ignores_non_web_widgets(self):
        method = self.load_method(
            "session_urls",
            {
                "QWebEngineView": _FakeWebView,
                "is_http_url": lambda value: value.startswith(("http://", "https://")),
            },
        )
        tabs = _FakeTabCollection(
            [
                _FakeWebView("https://example.test"),
                _FakeExplorerTab(),
                _FakeWebView("file:///local-start-page.html"),
            ]
        )
        owner = SimpleNamespace(tabs=tabs)

        self.assertEqual(method(owner), ["https://example.test"])

    def test_non_web_tab_clears_address_and_local_suggestions(self):
        method = self.load_method(
            "_update_location_and_favorite",
            {
                "TEXTO_UI": TEXTO_UI,
                "ico_favorito_vazio": lambda: "empty-favorite",
            },
        )
        favorite = _FakeButton()
        favorite.icon = None
        favorite.tooltip = None
        favorite.setIcon = lambda icon: setattr(favorite, "icon", icon)
        favorite.setToolTip = lambda text: setattr(favorite, "tooltip", text)
        owner = SimpleNamespace(
            _current_view=lambda: None,
            address_bar=_FakeAddressBar(),
            search_suggestion_service=_FakeSearchService(),
            _address_suggestion_query="old query",
            _address_suggestion_targets={"old": "https://old.example"},
            _address_suggestion_queries={"old": "old query"},
            _address_suggestion_model=_FakeStringListModel(),
            address_completer=_FakeCompleter(),
            favorite_button=favorite,
            _update_blocker_button=lambda site: setattr(
                owner, "blocker_site", site
            ),
            notes_dock=None,
            video_download_dock=None,
        )

        method(owner)

        self.assertEqual(owner.address_bar.text, "")
        self.assertEqual(owner._address_suggestion_query, "")
        self.assertEqual(owner._address_suggestion_targets, {})
        self.assertEqual(owner._address_suggestion_model.values, [])
        self.assertTrue(owner.address_completer.popup_widget.hidden)
        self.assertFalse(favorite.enabled)
        self.assertEqual(favorite.icon, "empty-favorite")
        self.assertEqual(owner.blocker_site, "")
        self.assertEqual(owner.search_suggestion_service.cancelled, ["address"])

    def test_non_web_tab_disables_page_actions_and_buttons(self):
        method = self.load_method(
            "_update_page_action_state",
            {"is_http_url": lambda value: value.startswith(("http://", "https://"))},
        )
        action_names = (
            "reload_action",
            "favorite_action",
            "password_manager_action",
            "site_security_action",
            "site_privacy_action",
            "find_action",
            "zoom_in_action",
            "zoom_out_action",
            "zoom_reset_action",
            "media_diagnostic_action",
            "gpu_diagnostic_action",
            "notes_action",
            "video_download_action",
            "inspect_action",
            "devtools_action",
            "ai_action",
            "visible_capture_action",
            "full_page_capture_action",
            "pdf_capture_action",
            "capture_shortcut_action",
        )
        button_names = (
            "capture_button",
            "video_download_button",
            "notes_button",
            "ai_button",
            "translate_button",
        )
        owner = SimpleNamespace(
            _current_view=lambda: None,
            private=False,
            _active_side_panel=None,
            find_bar=SimpleNamespace(isVisible=lambda: False),
        )
        for name in action_names:
            setattr(owner, name, _FakeAction())
        for name in button_names:
            setattr(owner, name, _FakeButton())

        method(owner)

        self.assertTrue(
            all(not getattr(owner, name).enabled for name in action_names)
        )
        self.assertTrue(
            all(not getattr(owner, name).enabled for name in button_names)
        )

    def test_hentube_tab_enables_reload_action(self):
        method = self.load_method(
            "_update_page_action_state",
            {"is_http_url": lambda value: value.startswith(("http://", "https://"))},
        )
        hentube = SimpleNamespace(supports_video_download=True)
        owner = SimpleNamespace(
            _current_view=lambda: None,
            private=False,
            _active_side_panel=None,
            find_bar=SimpleNamespace(isVisible=lambda: False),
            tabs=SimpleNamespace(currentWidget=lambda: hentube),
            _hentube_widget=hentube,
            reload_action=_FakeAction(),
            video_download_action=_FakeAction(),
            video_download_button=_FakeButton(),
        )

        method(owner)

        self.assertTrue(owner.reload_action.enabled)

    def test_reload_action_refreshes_the_hentube_widget(self):
        method = self.load_method("reload_current")
        refreshed = []
        hentube = SimpleNamespace(refresh=lambda: refreshed.append(True))
        owner = SimpleNamespace(
            _current_view=lambda: None,
            tabs=SimpleNamespace(currentWidget=lambda: hentube),
            _hentube_widget=hentube,
        )

        method(owner)

        self.assertEqual(refreshed, [True])

    def test_web_tab_keeps_page_actions_available(self):
        method = self.load_method(
            "_update_page_action_state",
            {"is_http_url": lambda value: value.startswith(("http://", "https://"))},
        )
        action_names = (
            "reload_action",
            "favorite_action",
            "password_manager_action",
            "site_security_action",
            "site_privacy_action",
            "find_action",
            "zoom_in_action",
            "zoom_out_action",
            "zoom_reset_action",
            "media_diagnostic_action",
            "gpu_diagnostic_action",
            "notes_action",
            "video_download_action",
            "inspect_action",
            "devtools_action",
            "ai_action",
            "visible_capture_action",
            "full_page_capture_action",
            "pdf_capture_action",
            "capture_shortcut_action",
        )
        button_names = (
            "capture_button",
            "video_download_button",
            "notes_button",
            "ai_button",
            "translate_button",
        )
        view = _FakeWebView("https://example.test")
        owner = SimpleNamespace(
            _current_view=lambda: view,
            private=False,
            _active_side_panel=None,
            find_bar=SimpleNamespace(isVisible=lambda: False),
        )
        for name in action_names:
            setattr(owner, name, _FakeAction())
        for name in button_names:
            setattr(owner, name, _FakeButton())

        method(owner)

        self.assertTrue(
            all(getattr(owner, name).enabled for name in action_names)
        )
        self.assertTrue(
            all(getattr(owner, name).enabled for name in button_names)
        )

    def test_typing_in_address_bar_on_explorer_does_not_request_suggestions(self):
        method = self.load_method("_on_address_text_edited")
        service = _FakeSearchService()
        model = _FakeStringListModel()
        completer = _FakeCompleter()
        owner = SimpleNamespace(
            _current_view=lambda: None,
            search_suggestion_service=service,
            _address_suggestion_query="old",
            _address_suggestion_targets={"old": "old"},
            _address_suggestion_queries={"old": "old"},
            _address_suggestion_model=model,
            address_completer=completer,
        )

        method(owner, "/home/user/project")

        self.assertEqual(service.requests, [])
        self.assertEqual(service.cancelled, ["address"])
        self.assertEqual(owner._address_suggestion_targets, {})
        self.assertEqual(model.values, [])


if __name__ == "__main__":
    unittest.main()
