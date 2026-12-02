# 📁 tests/test_graphics_diagnostics.py
import unittest

from _SERVICOS_.graphics_diagnostics import (
    GRAPHICS_CAPABILITY_SCRIPT,
    capture_qt_graphics_message,
    graphics_diagnostic_snapshot,
    graphics_logging_rules,
    reset_graphics_diagnostics,
)


class GraphicsDiagnosticsTests(unittest.TestCase):
    def setUp(self):
        reset_graphics_diagnostics()

    def tearDown(self):
        reset_graphics_diagnostics()

    def test_logging_rules_preserve_existing_rules_and_enable_qt_context(self):
        rules = graphics_logging_rules("my.category.info=true;another=false")

        self.assertIn("my.category.info=true", rules)
        self.assertIn("another=false", rules)
        self.assertIn("qt.webenginecontext.debug=true", rules)
        self.assertIn("qt.webenginecontext.info=true", rules)
        self.assertNotIn("qt.webengine.compositor", rules)

    def test_logging_rules_respect_an_explicit_context_disable(self):
        rules = graphics_logging_rules(
            "qt.webenginecontext=false;my.category.info=true"
        )

        self.assertIn("qt.webenginecontext=false", rules)
        self.assertNotIn("qt.webenginecontext.debug=true", rules)
        self.assertNotIn("qt.webenginecontext.info=true", rules)

    def test_capture_keeps_only_allowlisted_context_lines_in_memory(self):
        captured = capture_qt_graphics_message(
            "qt.webenginecontext",
            (
                "Chromium GL Backend: angle\n"
                "QSG RHI Backend Supported: yes\n"
                "QSG RHI Device: Example GPU / driver 1.2\n"
                "User page URL: https://private.example/path\n"
            ),
        )

        self.assertEqual(captured, 3)
        snapshot = graphics_diagnostic_snapshot()
        self.assertEqual(snapshot["qt"]["chromium_gl_backend"], "angle")
        self.assertEqual(snapshot["qt"]["qt_rhi_supported"], "yes")
        self.assertEqual(
            snapshot["qt"]["qt_rhi_device"],
            "Example GPU / driver 1.2",
        )
        self.assertNotIn("private.example", str(snapshot))

    def test_capture_ignores_other_categories_and_non_graphics_messages(self):
        self.assertEqual(
            capture_qt_graphics_message(
                "qt.webengine.compositor",
                "GL Renderer: Example GPU",
            ),
            0,
        )
        self.assertEqual(
            capture_qt_graphics_message(
                "qt.webenginecontext",
                "WebEngine initialized",
            ),
            0,
        )
        self.assertEqual(
            graphics_diagnostic_snapshot()["state"],
            "inconclusive",
        )

    def test_page_probe_does_not_read_the_address_or_send_requests(self):
        lowered_script = GRAPHICS_CAPABILITY_SCRIPT.lower()

        self.assertNotIn("location.href", lowered_script)
        self.assertNotIn("document.url", lowered_script)
        self.assertNotIn("fetch(", lowered_script)
        self.assertNotIn("xmlhttprequest", lowered_script)

    def test_renderer_and_web_api_report_are_labeled_without_claiming_compositing(self):
        capture_qt_graphics_message(
            "qt.webenginecontext",
            "QSG RHI Backend Supported: yes\nQSG RHI Device: Example GPU",
        )
        snapshot = graphics_diagnostic_snapshot(
            {
                "webglAvailable": True,
                "webglVersion": "WebGL 2",
                "vendor": "Example vendor",
                "renderer": "ANGLE (Example vendor, Example GPU)",
                "rendererUnmasked": True,
                "webgpuAvailable": False,
            }
        )

        self.assertEqual(snapshot["state"], "renderer_reported")
        self.assertEqual(snapshot["page"]["webgl_available"], True)
        self.assertEqual(snapshot["page"]["webgpu_available"], False)
        self.assertEqual(
            snapshot["page"]["renderer"],
            "ANGLE (Example vendor, Example GPU)",
        )

    def test_software_renderer_is_distinguished_from_a_generic_renderer(self):
        software = graphics_diagnostic_snapshot(
            {
                "webglAvailable": True,
                "renderer": "ANGLE (Google, SwiftShader Device)",
            }
        )
        generic = graphics_diagnostic_snapshot(
            {"webglAvailable": True, "renderer": "WebKit WebGL"}
        )

        self.assertEqual(software["state"], "software_renderer")
        self.assertEqual(generic["state"], "webgl_available")

    def test_qt_backend_unsupported_is_not_reported_as_gpu_unavailable(self):
        capture_qt_graphics_message(
            "qt.webenginecontext",
            "QSG RHI Backend Supported: no",
        )

        self.assertEqual(
            graphics_diagnostic_snapshot()["state"],
            "qt_backend_unsupported",
        )

    def test_unknown_qt_backend_and_malformed_page_data_remain_inconclusive(self):
        snapshot = graphics_diagnostic_snapshot(
            {"renderer": {"unexpected": "object"}, "webglAvailable": "yes"}
        )

        self.assertEqual(snapshot["state"], "inconclusive")
        self.assertIsNone(snapshot["page"]["webgl_available"])
        self.assertEqual(snapshot["page"]["renderer"], "")


if __name__ == "__main__":
    unittest.main()
