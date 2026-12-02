# 📁 tests/test_explorer_filesystem.py
import os
from pathlib import Path
import stat
import tempfile
import threading
import unittest
from types import SimpleNamespace
from unittest import mock

from _SERVICOS_.explorer_filesystem import (
    ExplorerCancelled,
    ExplorerError,
    ExplorerLimits,
    ExplorerLinkError,
    ExplorerOutsideRootError,
    ExplorerSelection,
    _is_reparse_point,
    generate_tree,
    resolve_file_inside_root,
    resolve_inside_root,
    scan_directory,
)
from _SERVICOS_.explorer_settings import (
    ExplorerSettingsError,
    ExplorerSettingsStore,
)


class ExplorerFilesystemTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.base = Path(self.temporary.name)
        self.root = self.base / "workspace"
        self.root.mkdir()

    def tearDown(self):
        self.temporary.cleanup()

    @staticmethod
    def limits(**overrides):
        values = {
            "max_items": 200,
            "max_seconds": 5.0,
            "max_depth": 8,
            "max_lines": 80,
            "max_chars": 8000,
        }
        values.update(overrides)
        return ExplorerLimits(**values)

    def test_directory_listing_counts_direct_children_and_hides_ignored_names(self):
        project = self.root / "project"
        project.mkdir()
        (project / "src").mkdir()
        (project / "readme.txt").write_text("not copied", encoding="utf-8")
        (project / "src" / "main.py").write_text(
            "private file contents", encoding="utf-8"
        )
        (project / ".git").mkdir()

        result = scan_directory(
            self.root,
            self.root,
            {".git"},
            self.limits(),
        )

        self.assertEqual([entry.name for entry in result.entries], ["project"])
        project_entry = result.entries[0]
        self.assertEqual(project_entry.folder_count, 1)
        self.assertEqual(project_entry.file_count, 1)

        shown = scan_directory(
            self.root,
            project,
            {".git"},
            self.limits(),
            show_ignored=True,
        )
        self.assertIn(".git", {entry.name for entry in shown.entries})

    def test_unreadable_child_directory_is_marked_blocked_and_scan_continues(self):
        blocked = self.root / "blocked"
        readable = self.root / "readable"
        blocked.mkdir()
        readable.mkdir()
        (readable / "file.txt").touch()
        original_scandir = os.scandir

        def scandir_with_blocked_child(path):
            if Path(path) == blocked:
                raise PermissionError("permission denied")
            return original_scandir(path)

        with mock.patch(
            "_SERVICOS_.explorer_filesystem.os.scandir",
            side_effect=scandir_with_blocked_child,
        ):
            result = scan_directory(
                self.root,
                self.root,
                set(),
                self.limits(),
            )

        entries = {entry.name: entry for entry in result.entries}
        self.assertEqual(entries["blocked"].kind, "blocked")
        self.assertIsNone(entries["blocked"].folder_count)
        self.assertEqual(entries["readable"].kind, "directory")
        self.assertEqual(entries["readable"].file_count, 1)
        self.assertTrue(result.incomplete)
        self.assertEqual(result.limit_reason, "permission")

    def test_path_parent_escape_is_rejected(self):
        outside = self.base / "outside"
        outside.mkdir()
        with self.assertRaises(ExplorerOutsideRootError):
            resolve_inside_root(self.root, self.root / ".." / "outside")

    def test_file_preview_resolves_regular_files_only_inside_root(self):
        document = self.root / "readme.md"
        document.write_text("safe preview", encoding="utf-8")

        self.assertEqual(
            resolve_file_inside_root(self.root, "readme.md"),
            document.resolve(),
        )
        with self.assertRaises(ExplorerOutsideRootError):
            resolve_file_inside_root(
                self.root,
                self.root / ".." / "outside.txt",
            )

    def test_file_preview_rejects_symbolic_links(self):
        outside = self.base / "outside.txt"
        outside.write_text("private", encoding="utf-8")
        link = self.root / "linked.txt"
        try:
            os.symlink(outside, link)
        except (OSError, NotImplementedError):
            self.skipTest("O sistema não permite criar links simbólicos neste ambiente")

        with self.assertRaises(ExplorerLinkError):
            resolve_file_inside_root(self.root, "linked.txt")

    def test_symbolic_links_are_listed_but_never_followed(self):
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "secret.txt").write_text("secret", encoding="utf-8")
        link = self.root / "external-link"
        try:
            os.symlink(outside, link, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("O sistema não permite criar links simbólicos neste ambiente")

        result = scan_directory(self.root, self.root, set(), self.limits())
        self.assertEqual(result.entries[0].kind, "link")
        with self.assertRaises(ExplorerLinkError):
            resolve_inside_root(self.root, link)

    def test_windows_reparse_attribute_is_treated_as_a_link(self):
        reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
        info = SimpleNamespace(
            st_mode=stat.S_IFDIR | 0o755,
            st_file_attributes=reparse_flag,
        )

        self.assertTrue(_is_reparse_point(self.root, info))

    def test_each_directory_read_revalidates_its_real_path(self):
        child = self.root / "child"
        child.mkdir()
        (child / "file.txt").touch()
        original = resolve_inside_root

        with mock.patch(
            "_SERVICOS_.explorer_filesystem.resolve_inside_root",
            wraps=original,
        ) as validate:
            scan_directory(self.root, self.root, set(), self.limits())

        # Initial requested path, enumeration, then child-count enumeration.
        self.assertGreaterEqual(validate.call_count, 3)

    def test_selection_supports_recursive_and_partial_states(self):
        selection = ExplorerSelection()
        selection.set_checked("project", True)
        selection.set_checked("project/secrets", False)

        self.assertEqual(selection.state("project", True), "partial")
        self.assertEqual(selection.state("project/public", True), "checked")
        self.assertEqual(selection.state("project/secrets", True), "unchecked")
        self.assertTrue(selection.is_selected("project/public/readme.txt"))
        self.assertFalse(selection.is_selected("project/secrets/key.txt"))

        selection.set_checked("project/secrets/key.txt", True)
        self.assertTrue(selection.is_selected("project/secrets/key.txt"))
        self.assertEqual(selection.state("project", True), "partial")

    def test_empty_selection_generates_the_root_name_only(self):
        result = generate_tree(
            self.root,
            ExplorerSelection(),
            set(),
            self.limits(),
        )

        self.assertEqual(result.text, self.root.name)
        self.assertFalse(result.incomplete)

    def test_include_all_generates_the_project_and_unchecks_exclusions(self):
        project = self.root / "project"
        source = project / "src"
        source.mkdir(parents=True)
        (source / "main.py").write_text("code", encoding="utf-8")
        (project / "private.txt").write_text("private", encoding="utf-8")
        (project / "README.md").write_text("readme", encoding="utf-8")

        selection = ExplorerSelection(include_all=True)
        self.assertEqual(selection.state("project", True), "checked")
        self.assertTrue(selection.state("project/src/main.py", False) == "checked")
        selection.set_checked("project/private.txt", False)

        result = generate_tree(
            self.root,
            selection,
            set(),
            self.limits(),
        )

        self.assertIn("project", result.text)
        self.assertIn("src", result.text)
        self.assertIn("main.py", result.text)
        self.assertIn("README.md", result.text)
        self.assertNotIn("private.txt", result.text)

    def test_default_project_selection_serializes_for_the_worker(self):
        selection = ExplorerSelection(include_all=True)
        self.assertEqual(
            selection.to_dict(),
            {
                "included": [],
                "excluded": [],
                "include_all": True,
            },
        )

    def test_tree_contains_selected_names_and_counts_but_not_file_contents(self):
        project = self.root / "project"
        source = project / "src"
        source.mkdir(parents=True)
        (source / "main.py").write_text(
            "NEVER COPY THIS CONTENT", encoding="utf-8"
        )
        (project / "secret.txt").write_text("secret", encoding="utf-8")
        (project / ".env").write_text("TOKEN=secret", encoding="utf-8")

        selection = ExplorerSelection()
        selection.set_checked("project", True)
        selection.set_checked("project/secret.txt", False)
        result = generate_tree(
            self.root,
            selection,
            {".env"},
            self.limits(),
        )

        self.assertIn("workspace", result.text)
        self.assertIn("project", result.text)
        self.assertIn("src", result.text)
        self.assertIn("main.py", result.text)
        self.assertIn("pastas", result.text)
        self.assertNotIn("secret.txt", result.text)
        self.assertNotIn(".env", result.text)
        self.assertNotIn("NEVER COPY THIS CONTENT", result.text)
        self.assertNotIn("TOKEN=secret", result.text)

    def test_unchecking_a_root_branch_removes_it_from_the_document(self):
        source = self.root / "src"
        docs = self.root / "docs"
        source.mkdir()
        docs.mkdir()
        (source / "main.py").touch()
        (docs / "readme.md").touch()

        selection = ExplorerSelection()
        selection.set_checked("src", True)
        selection.set_checked("docs", True)
        selection.set_checked("src", False)
        result = generate_tree(
            self.root,
            selection,
            set(),
            self.limits(),
        )

        self.assertIn("docs", result.text)
        self.assertIn("readme.md", result.text)
        self.assertNotIn("src", result.text)
        self.assertNotIn("main.py", result.text)

    def test_tree_uses_last_branch_connector_after_selection_filtering(self):
        selected = self.root / "selected"
        selected.mkdir()
        (selected / "a.txt").touch()
        (selected / "b.txt").touch()
        selection = ExplorerSelection()
        selection.set_checked("selected/a.txt", True)

        result = generate_tree(
            self.root,
            selection,
            set(),
            self.limits(),
        )

        self.assertIn("    └── a.txt", result.text)
        self.assertNotIn("    ├── a.txt", result.text)
        self.assertNotIn("b.txt", result.text)

    def test_tree_reports_depth_and_line_omissions(self):
        selected = self.root / "selected"
        nested = selected / "one" / "two"
        nested.mkdir(parents=True)
        (nested / "file.txt").write_text("ignored content", encoding="utf-8")
        selection = ExplorerSelection()
        selection.set_checked("selected", True)

        result = generate_tree(
            self.root,
            selection,
            set(),
            self.limits(max_depth=1, max_lines=4),
        )

        self.assertTrue(result.incomplete)
        self.assertGreater(result.omitted_count, 0)
        self.assertIn("itens omitidos", result.text)
        self.assertLessEqual(len(result.text.splitlines()), 4)

    def test_tree_reports_lower_bound_when_item_limit_stops_a_selected_folder(self):
        selected = self.root / "selected"
        selected.mkdir()
        for name in ("a.txt", "b.txt", "c.txt"):
            (selected / name).touch()
        selection = ExplorerSelection()
        selection.set_checked("selected", True)

        result = generate_tree(
            self.root,
            selection,
            set(),
            self.limits(max_items=2),
        )

        self.assertTrue(result.incomplete)
        self.assertFalse(result.omitted_count_exact)
        self.assertGreaterEqual(result.omitted_count, 1)
        self.assertIn("pelo menos 1 item omitido", result.text.splitlines()[-1])

    def test_tree_reports_time_limit_omission(self):
        selected = self.root / "selected"
        selected.mkdir()
        selection = ExplorerSelection()
        selection.set_checked("selected", True)

        with mock.patch(
            "_SERVICOS_.explorer_filesystem.time.monotonic",
            side_effect=[100.0, 101.0],
        ):
            result = generate_tree(
                self.root,
                selection,
                set(),
                self.limits(max_seconds=0.5),
            )

        self.assertTrue(result.incomplete)
        self.assertEqual(result.limit_reason, "time")
        self.assertIn("pelo menos 1 item omitido", result.text.splitlines()[-1])

    def test_item_limit_marks_partial_directory_scan(self):
        (self.root / "a.txt").touch()
        (self.root / "b.txt").touch()
        result = scan_directory(
            self.root,
            self.root,
            set(),
            self.limits(max_items=1),
        )
        self.assertTrue(result.incomplete)
        self.assertEqual(result.limit_reason, "items")
        self.assertEqual(len(result.entries), 1)

    def test_time_limit_marks_directory_scan_partial(self):
        (self.root / "a.txt").touch()
        with mock.patch(
            "_SERVICOS_.explorer_filesystem.time.monotonic",
            side_effect=[100.0, 101.0],
        ):
            result = scan_directory(
                self.root,
                self.root,
                set(),
                self.limits(max_seconds=0.5),
            )

        self.assertTrue(result.incomplete)
        self.assertEqual(result.limit_reason, "time")
        self.assertEqual(result.entries, ())

    def test_cancel_event_stops_scan(self):
        (self.root / "a.txt").touch()
        cancelled = threading.Event()
        cancelled.set()
        with self.assertRaises(ExplorerCancelled):
            scan_directory(
                self.root,
                self.root,
                set(),
                self.limits(),
                cancel_event=cancelled,
            )

    def test_ignore_settings_load_defaults_save_and_validate_names(self):
        config_dir = self.base / "config"
        store = ExplorerSettingsStore(config_dir, [".git", "node_modules"])
        self.assertEqual(store.load_ignored_names(), (".git", "node_modules"))
        saved = store.save_ignored_names([".git", ".cache", ".git"])
        self.assertEqual(saved, (".git", ".cache"))
        self.assertEqual(store.load_ignored_names(), saved)

        with self.assertRaises(ExplorerSettingsError):
            store.save_ignored_names(["../outside"])
        with self.assertRaises(ExplorerSettingsError):
            store.save_ignored_names(["node*"])


if __name__ == "__main__":
    unittest.main()
