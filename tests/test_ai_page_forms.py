# 📁 tests/test_ai_page_forms.py
import unittest
import json

from _IA_.page_forms import (
    CLEAR_SEND_ACTION_MARKERS_SCRIPT,
    PAGE_CONTEXT_SCRIPT,
    PREPARE_FILL_FIELDS_SCRIPT,
    PREPARE_SEND_ACTIONS_SCRIPT,
    build_click_send_script,
    build_fill_script,
    format_page_context,
)


class AIPageFormsTests(unittest.TestCase):
    def test_page_context_includes_field_labels_but_never_field_values(self):
        snapshot = {
            "text": "Página de cadastro",
            "fields": [
                {
                    "ref": "private-ref",
                    "label": "Comentário",
                    "type": "textarea",
                    "value": "não deve ser enviado",
                }
            ],
        }

        context = format_page_context(snapshot)

        self.assertIn("Comentário", context)
        self.assertIn("textarea", context)
        self.assertIn("Página de cadastro", context)
        self.assertNotIn("private-ref", context)
        self.assertNotIn("não deve ser enviado", context)

    def test_field_collection_does_not_read_values_or_passwords(self):
        self.assertIn("aria-labelledby", PAGE_CONTEXT_SCRIPT)
        self.assertIn("element.isContentEditable", PAGE_CONTEXT_SCRIPT)
        self.assertIn('pageCopy.querySelectorAll("input, textarea, [contenteditable=\'true\']")', PAGE_CONTEXT_SCRIPT)
        self.assertNotIn("element.value", PAGE_CONTEXT_SCRIPT)
        self.assertNotIn('"password"', PAGE_CONTEXT_SCRIPT)

    def test_fill_script_escapes_values_and_never_submits_or_clicks(self):
        value = 'texto"; document.body.dataset.injected = "yes"; <script>alert(1)</script>'
        script = build_fill_script(
            "field-ref",
            value,
        )

        self.assertIn(f"const value = {json.dumps(value, ensure_ascii=True)};", script)
        self.assertIn("element.textContent = value", script)
        self.assertIn("dispatchEvent(new InputEvent", script)
        self.assertIn("clearMarkers()", script)
        self.assertNotIn(".click()", script)
        self.assertNotIn("form.submit()", script)

    def test_prepare_script_only_lists_text_controls(self):
        self.assertIn("data-hen-nave-ai-fill-ref", PREPARE_FILL_FIELDS_SCRIPT)
        self.assertIn("HTMLTextAreaElement", PREPARE_FILL_FIELDS_SCRIPT)
        self.assertNotIn("element.value", PREPARE_FILL_FIELDS_SCRIPT)
        self.assertNotIn("form.submit()", PREPARE_FILL_FIELDS_SCRIPT)

    def test_comment_actions_are_limited_to_comment_fields_and_known_labels(self):
        self.assertIn("not_comment_field", PREPARE_SEND_ACTIONS_SCRIPT)
        self.assertIn("comment|reply|comentar|comentário|responder|resposta", PREPARE_SEND_ACTIONS_SCRIPT)
        self.assertIn("data-hen-nave-ai-send-for", PREPARE_SEND_ACTIONS_SCRIPT)
        self.assertIn("adicionar comentário", PREPARE_SEND_ACTIONS_SCRIPT)
        self.assertNotIn('"like"', PREPARE_SEND_ACTIONS_SCRIPT)
        self.assertNotIn("scrollIntoView", PREPARE_SEND_ACTIONS_SCRIPT)
        self.assertNotIn("window.scrollTo", PREPARE_SEND_ACTIONS_SCRIPT)
        self.assertIn("data-hen-nave-ai-send-ref", CLEAR_SEND_ACTION_MARKERS_SCRIPT)

    def test_final_click_rechecks_exact_text_field_and_allowed_button(self):
        expected_text = 'Comentário "confirmado"; não enviar outro texto'
        script = build_click_send_script(
            "button-ref",
            "field-ref",
            expected_text,
        )

        self.assertIn(f"const expectedText = {json.dumps(expected_text, ensure_ascii=True)};", script)
        self.assertIn('button.getAttribute(sendFor) !== fieldRef', script)
        self.assertIn(r".split(/\s+/)", script)
        self.assertIn('String(fieldText || "") !== expectedText', script)
        self.assertIn("button.click()", script)
        self.assertIn("publicar comentário", script)
        self.assertNotIn('"like"', script)
        self.assertNotIn("scrollIntoView", script)


if __name__ == "__main__":
    unittest.main()
