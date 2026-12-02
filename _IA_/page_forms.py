# 📁 _IA_/page_forms.py
"""Leitura segura de campos visíveis e preenchimento iniciado pelo usuário."""

from __future__ import annotations

import json
from typing import Any


PAGE_CONTEXT_SCRIPT = r"""
(() => {
  const isVisible = (element) => {
    const style = window.getComputedStyle(element);
    return element.getClientRects().length > 0
      && style.display !== "none"
      && style.visibility !== "hidden"
      && style.opacity !== "0"
      && element.getAttribute("aria-hidden") !== "true";
  };
  const isEditableText = (element) => {
    if (!isVisible(element) || element.disabled || element.readOnly) return false;
    if (element instanceof HTMLTextAreaElement) return true;
    if (element instanceof HTMLInputElement) {
      return ["text", "search", "email", "url", "tel", "number"].includes(
          (element.type || "text").toLowerCase()
        );
    }
    return element.isContentEditable;
  };
  const labelFor = (element, index) => {
    const labelledBy = (element.getAttribute("aria-labelledby") || "")
      .split(/\s+/)
      .map((id) => document.getElementById(id)?.innerText || "")
      .filter(Boolean)
      .join(" ");
    const label = [
      labelledBy,
      element.labels ? Array.from(element.labels).map((item) => item.innerText).join(" ") : "",
      element.getAttribute("aria-label"),
      element.getAttribute("placeholder"),
      element.getAttribute("data-placeholder"),
      element.getAttribute("title"),
      element.getAttribute("name"),
      element.closest("label")?.innerText || "",
    ].map((value) => String(value || "").replace(/\s+/g, " ").trim())
      .find(Boolean);
    return (label || `Campo sem rótulo ${index + 1}`).slice(0, 160);
  };
  const fields = Array.from(document.querySelectorAll(
    "input, textarea, [contenteditable='true']"
  )).filter(isEditableText).slice(0, 40).map((element, index) => ({
    label: labelFor(element, index),
    type: element instanceof HTMLTextAreaElement
      ? "textarea"
      : element instanceof HTMLInputElement
        ? (element.type || "text").toLowerCase()
        : "texto editável",
  }));
  const postSelector = "article, [role='article'], [data-pagelet^='FeedUnit'], [data-testid*='post' i]";
  const seenPostText = new Set();
  const posts = Array.from(document.querySelectorAll(postSelector))
    .filter(isVisible)
    .map((element) => {
      const copy = element.cloneNode(true);
      copy.querySelectorAll(
        "button, [role='button'], input, textarea, [contenteditable='true'], script, style"
      ).forEach((item) => item.remove());
      const text = String(copy.innerText || "").replace(/\s+/g, " ").trim();
      const key = text.slice(0, 180).toLowerCase();
      if (text.length < 40 || seenPostText.has(key)) return null;
      seenPostText.add(key);
      const author = element.querySelector(
        "header a, header [role='link'], [role='heading'], h1, h2, h3"
      );
      const postFields = Array.from(element.querySelectorAll(
        "input, textarea, [contenteditable='true']"
      )).filter(isEditableText).map((field, index) => ({
        label: labelFor(field, index),
        type: field instanceof HTMLTextAreaElement
          ? "textarea"
          : field instanceof HTMLInputElement
            ? (field.type || "text").toLowerCase()
            : "texto editável",
      }));
      return {
        text: text.slice(0, 1600),
        author: String(author?.innerText || "").replace(/\s+/g, " ").trim().slice(0, 100),
        fields: postFields,
      };
    }).filter(Boolean).slice(0, 20);
  const pageCopy = document.body ? document.body.cloneNode(true) : null;
  if (pageCopy) {
    pageCopy.querySelectorAll("input, textarea, [contenteditable='true']")
      .forEach((element) => element.remove());
  }
  return {
    text: pageCopy ? pageCopy.innerText : "",
    fields,
    posts,
  };
})()
"""


POST_CANDIDATES_SCRIPT = r"""
(() => {
  const postMarker = "data-hen-nave-ai-post-ref";
  const selector = "article, [role='article'], [data-pagelet^='FeedUnit'], [data-testid*='post' i]";
  const isVisible = (element) => {
    const style = window.getComputedStyle(element);
    return element.getClientRects().length > 0
      && style.display !== "none"
      && style.visibility !== "hidden"
      && style.opacity !== "0"
      && element.getAttribute("aria-hidden") !== "true";
  };
  const labelFor = (element, index) => {
    const referenced = (element.getAttribute("aria-labelledby") || "")
      .split(/\s+/)
      .map((id) => document.getElementById(id)?.innerText || "")
      .join(" ");
    const labels = element.labels
      ? Array.from(element.labels).map((item) => item.innerText).join(" ")
      : "";
    return [
      referenced,
      labels,
      element.getAttribute("aria-label"),
      element.getAttribute("placeholder"),
      element.getAttribute("data-placeholder"),
      element.getAttribute("title"),
      element.getAttribute("name"),
      element.closest("label")?.innerText || "",
    ].map((value) => String(value || "").replace(/\s+/g, " ").trim())
      .find(Boolean) || `Campo sem rótulo ${index + 1}`;
  };
  const isTextField = (element) => {
    if (!isVisible(element) || element.disabled || element.readOnly) return false;
    if (element instanceof HTMLTextAreaElement) return true;
    if (element instanceof HTMLInputElement) {
      return ["text", "search"].includes((element.type || "text").toLowerCase());
    }
    return element.isContentEditable;
  };
  const actionLabel = (element) => String(
    element.getAttribute("aria-label")
      || element.getAttribute("title")
      || element.innerText
      || element.value
      || ""
  ).replace(/\s+/g, " ").trim().toLowerCase();
  const seen = new Set();
  const posts = [];
  for (const element of Array.from(document.querySelectorAll(selector))) {
    if (!isVisible(element)) continue;
    const copy = element.cloneNode(true);
    copy.querySelectorAll(
      "button, [role='button'], input, textarea, [contenteditable='true'], script, style"
    ).forEach((item) => item.remove());
    const text = String(copy.innerText || "").replace(/\s+/g, " ").trim();
    const key = text.slice(0, 180).toLowerCase();
    if (text.length < 40 || seen.has(key)) continue;
    seen.add(key);
    let ref = element.getAttribute(postMarker);
    if (!ref) {
      ref = `${Date.now().toString(36)}-${posts.length}-${Math.random().toString(36).slice(2, 8)}`;
      element.setAttribute(postMarker, ref);
    }
    const author = element.querySelector(
      "header a, header [role='link'], [role='heading'], h1, h2, h3"
    );
    const fields = Array.from(element.querySelectorAll(
      "input, textarea, [contenteditable='true']"
    )).filter(isTextField).map((field, index) => ({
      label: labelFor(field, index).slice(0, 160),
      type: field instanceof HTMLTextAreaElement
        ? "textarea"
        : field instanceof HTMLInputElement
          ? (field.type || "text").toLowerCase()
          : "texto editável",
      isCommentField: /(comment|reply|comentar|comentário|responder|resposta)/i
        .test(labelFor(field, index)),
    }));
    const actions = Array.from(element.querySelectorAll(
      "button, [role='button'], input[type='submit']"
    )).filter(isVisible).map(actionLabel).filter(Boolean);
    posts.push({
      ref,
      text: text.slice(0, 1600),
      author: String(author?.innerText || "").replace(/\s+/g, " ").trim().slice(0, 100),
      fields,
      actions: Array.from(new Set(actions)).slice(0, 20),
    });
    if (posts.length >= 20) break;
  }
  const scrollingElement = document.scrollingElement || document.documentElement;
  return {
    ok: true,
    posts,
    scrollTop: scrollingElement.scrollTop,
    scrollHeight: scrollingElement.scrollHeight,
    clientHeight: scrollingElement.clientHeight,
    atBottom: scrollingElement.scrollTop + scrollingElement.clientHeight
      >= scrollingElement.scrollHeight - 8,
  };
})()
"""


SCROLL_PAGE_STEP_SCRIPT = r"""
(() => {
  const scrollingElement = document.scrollingElement || document.documentElement;
  const before = scrollingElement.scrollTop;
  const step = Math.max(320, Math.floor(window.innerHeight * 0.8));
  scrollingElement.scrollTop = Math.min(
    scrollingElement.scrollHeight,
    before + step
  );
  window.dispatchEvent(new Event("scroll"));
  return {
    before,
    after: scrollingElement.scrollTop,
    atBottom: scrollingElement.scrollTop + scrollingElement.clientHeight
      >= scrollingElement.scrollHeight - 8,
  };
})()
"""


SELECT_POST_SCRIPT = r"""
(() => {
  const marker = "data-hen-nave-ai-post-ref";
  const ref = __POST_REF_JSON__;
  const root = document.documentElement;
  const post = Array.from(document.querySelectorAll(`[${marker}]`))
    .find((element) => element.getAttribute(marker) === ref);
  root.removeAttribute("data-hen-nave-ai-selected-post-ref");
  if (!post) return { ok: false, reason: "stale_post" };
  root.setAttribute("data-hen-nave-ai-selected-post-ref", ref);
  return { ok: true, ref };
})()
"""


CLEAR_POST_SELECTION_SCRIPT = r"""
document.documentElement.removeAttribute("data-hen-nave-ai-selected-post-ref");
document.querySelectorAll("[data-hen-nave-ai-post-ref]").forEach(
  (element) => element.removeAttribute("data-hen-nave-ai-post-ref")
);
document.querySelectorAll("[data-hen-nave-ai-like-ref]").forEach((element) => {
  element.removeAttribute("data-hen-nave-ai-like-ref");
  element.removeAttribute("data-hen-nave-ai-like-for");
});
"""


def build_select_post_script(post_ref: str) -> str:
    return SELECT_POST_SCRIPT.replace(
        "__POST_REF_JSON__",
        json.dumps(str(post_ref), ensure_ascii=True),
    )


PREPARE_FILL_FIELDS_SCRIPT = r"""
(() => {
  const marker = "data-hen-nave-ai-fill-ref";
  document.querySelectorAll(`[${marker}]`).forEach(
    (element) => element.removeAttribute(marker)
  );
  const isVisible = (element) => {
    const style = window.getComputedStyle(element);
    return element.getClientRects().length > 0
      && style.display !== "none"
      && style.visibility !== "hidden"
      && style.opacity !== "0"
      && element.getAttribute("aria-hidden") !== "true";
  };
  const isEditableText = (element) => {
    if (!isVisible(element) || element.disabled || element.readOnly) return false;
    if (element instanceof HTMLTextAreaElement) return true;
    if (element instanceof HTMLInputElement) {
      return ["text", "search", "email", "url", "tel", "number"].includes(
          (element.type || "text").toLowerCase()
        );
    }
    return element.isContentEditable;
  };
  const labelFor = (element, index) => {
    const labelledBy = (element.getAttribute("aria-labelledby") || "")
      .split(/\s+/)
      .map((id) => document.getElementById(id)?.innerText || "")
      .filter(Boolean)
      .join(" ");
    const label = [
      labelledBy,
      element.labels ? Array.from(element.labels).map((item) => item.innerText).join(" ") : "",
      element.getAttribute("aria-label"),
      element.getAttribute("placeholder"),
      element.getAttribute("data-placeholder"),
      element.getAttribute("title"),
      element.getAttribute("name"),
      element.closest("label")?.innerText || "",
    ].map((value) => String(value || "").replace(/\s+/g, " ").trim())
      .find(Boolean);
    return (label || `Campo sem rótulo ${index + 1}`).slice(0, 160);
  };
  return Array.from(document.querySelectorAll(
    "input, textarea, [contenteditable='true']"
  )).filter(isEditableText).slice(0, 40).map((element, index) => {
    const ref = `${Date.now().toString(36)}-${index}-${Math.random().toString(36).slice(2, 8)}`;
    element.setAttribute(marker, ref);
    return {
      ref,
      label: labelFor(element, index),
      type: element instanceof HTMLTextAreaElement
        ? "textarea"
        : element instanceof HTMLInputElement
          ? (element.type || "text").toLowerCase()
          : "texto editável",
    };
  });
})()
"""


CLEAR_FILL_MARKERS_SCRIPT = r"""
document.querySelectorAll(
  "[data-hen-nave-ai-fill-ref], [data-hen-nave-ai-send-ref]"
).forEach((element) => {
  element.removeAttribute("data-hen-nave-ai-fill-ref");
  element.removeAttribute("data-hen-nave-ai-send-ref");
  element.removeAttribute("data-hen-nave-ai-send-for");
});
"""


CLEAR_SEND_ACTION_MARKERS_SCRIPT = r"""
document.querySelectorAll("[data-hen-nave-ai-send-ref]").forEach(
  (element) => {
    element.removeAttribute("data-hen-nave-ai-send-ref");
    element.removeAttribute("data-hen-nave-ai-send-for");
  }
);
"""


def build_fill_script(field_ref: str, value: str) -> str:
    """Cria um script que preenche apenas um campo textual previamente listado."""
    ref_json = json.dumps(str(field_ref), ensure_ascii=True)
    value_json = json.dumps(str(value), ensure_ascii=True)
    return f"""
(() => {{
  const marker = "data-hen-nave-ai-fill-ref";
  const ref = {ref_json};
  const value = {value_json};
  const clearMarkers = () => document.querySelectorAll(`[${{marker}}]`).forEach(
    (item) => {{
      if (item !== element) item.removeAttribute(marker);
    }}
  );
  const element = Array.from(document.querySelectorAll(`[${{marker}}]`))
    .find((item) => item.getAttribute(marker) === ref);
  if (!element) {{
    clearMarkers();
    return {{ ok: false, reason: "missing" }};
  }}
  const style = window.getComputedStyle(element);
  const visible = element.getClientRects().length > 0
    && style.display !== "none"
    && style.visibility !== "hidden"
    && style.opacity !== "0"
    && element.getAttribute("aria-hidden") !== "true";
  if (!visible || element.disabled || element.readOnly) {{
    clearMarkers();
    return {{ ok: false, reason: "unavailable" }};
  }}
  if (element instanceof HTMLInputElement
      && !["text", "search", "email", "url", "tel", "number"].includes(
          (element.type || "text").toLowerCase()
        )) {{
    clearMarkers();
    return {{ ok: false, reason: "unsupported" }};
  }}
  element.focus({{ preventScroll: true }});
  if (element instanceof HTMLInputElement) {{
    const setter = Object.getOwnPropertyDescriptor(
      HTMLInputElement.prototype, "value"
    )?.set;
    if (setter) setter.call(element, value);
    else element.value = value;
  }} else if (element instanceof HTMLTextAreaElement) {{
    const setter = Object.getOwnPropertyDescriptor(
      HTMLTextAreaElement.prototype, "value"
    )?.set;
    if (setter) setter.call(element, value);
    else element.value = value;
  }} else if (element.isContentEditable) {{
    element.textContent = value;
  }} else {{
    clearMarkers();
    return {{ ok: false, reason: "unsupported" }};
  }}
  element.dispatchEvent(new InputEvent("input", {{
    bubbles: true,
    inputType: "insertText",
    data: value
  }}));
  element.dispatchEvent(new Event("change", {{ bubbles: true }}));
  clearMarkers();
  return {{ ok: true, fieldRef: ref }};
}})()
"""


PREPARE_SEND_ACTIONS_SCRIPT = r"""
(() => {
  const fieldMarker = "data-hen-nave-ai-fill-ref";
  const buttonMarker = "data-hen-nave-ai-send-ref";
  const sendFor = "data-hen-nave-ai-send-for";
  document.querySelectorAll(`[${buttonMarker}]`).forEach(
    (element) => {
      element.removeAttribute(buttonMarker);
      element.removeAttribute(sendFor);
    }
  );
  const field = document.querySelector(`[${fieldMarker}]`);
  if (!field) return { ok: false, reason: "missing_field" };
  const fieldRef = field.getAttribute(fieldMarker);
  const isVisible = (element) => {
    const style = window.getComputedStyle(element);
    return element.getClientRects().length > 0
      && style.display !== "none"
      && style.visibility !== "hidden"
      && style.opacity !== "0"
      && element.getAttribute("aria-hidden") !== "true";
  };
  if (!isVisible(field) || field.disabled || field.readOnly) {
    return { ok: false, reason: "unavailable_field" };
  }
  const referencedLabels = (field.getAttribute("aria-labelledby") || "")
    .split(/\s+/)
    .map((id) => document.getElementById(id)?.innerText || "")
    .join(" ");
  const fieldDescription = [
    referencedLabels,
    field.getAttribute("aria-label"),
    field.getAttribute("placeholder"),
    field.getAttribute("data-placeholder"),
    field.getAttribute("name"),
    field.getAttribute("title"),
    field.labels ? Array.from(field.labels).map((item) => item.innerText).join(" ") : "",
    field.closest("label")?.innerText || "",
  ].filter(Boolean).join(" ").toLowerCase();
  if (!/(comment|reply|comentar|comentário|responder|resposta)/i.test(fieldDescription)) {
    return { ok: false, reason: "not_comment_field" };
  }
  const fieldValue = field instanceof HTMLInputElement
      || field instanceof HTMLTextAreaElement
    ? field.value
    : field.innerText || field.textContent || "";
  if (String(fieldValue || "").length > 2000) {
    return { ok: false, reason: "text_too_long" };
  }
  const allowed = new Set([
    "comment", "reply", "send", "send reply", "post", "post comment",
    "publish", "publish comment", "add comment",
    "comentar", "comentário", "comentar publicação", "responder",
    "enviar", "enviar comentário", "publicar", "publicar comentário",
    "adicionar comentário",
  ]);
  const labelOf = (element) => String(
    element.getAttribute("aria-label")
      || element.getAttribute("title")
      || element.innerText
      || element.value
      || ""
  ).replace(/\s+/g, " ").trim().toLowerCase();
  const isAllowedAction = (element) => {
    const label = labelOf(element);
    return allowed.has(label)
      && isVisible(element)
      && !element.disabled
      && element.getAttribute("aria-disabled") !== "true";
  };
  const selector = "button, [role='button'], input[type='submit']";
  const collect = (root) => root
    ? Array.from(root.querySelectorAll(selector)).filter(isAllowedAction)
    : [];
  let actions = [];
  const form = field.closest("form");
  if (form) actions = collect(form);
  let ancestor = field.parentElement;
  for (let depth = 0; !actions.length && ancestor && depth < 8; depth += 1) {
    actions = collect(ancestor);
    ancestor = ancestor.parentElement;
  }
  actions = Array.from(new Set(actions)).slice(0, 10);
  const listed = actions.map((element, index) => {
    const ref = `${Date.now().toString(36)}-${index}-${Math.random().toString(36).slice(2, 8)}`;
    element.setAttribute(buttonMarker, ref);
    element.setAttribute(sendFor, fieldRef);
    return { ref, label: labelOf(element) };
  });
  return {
    ok: true,
    fieldRef,
    fieldLabel: field.getAttribute("aria-label")
      || field.getAttribute("placeholder")
      || field.getAttribute("name")
      || "campo escolhido",
    fieldText: String(fieldValue || ""),
    actions: listed,
  };
})()
"""


def build_click_send_script(
    button_ref: str,
    field_ref: str,
    expected_text: str,
) -> str:
    """Clica somente no botão de envio escolhido após confirmação explícita."""
    button_json = json.dumps(str(button_ref), ensure_ascii=True)
    field_json = json.dumps(str(field_ref), ensure_ascii=True)
    text_json = json.dumps(str(expected_text), ensure_ascii=True)
    return f"""
(() => {{
  const fieldMarker = "data-hen-nave-ai-fill-ref";
  const buttonMarker = "data-hen-nave-ai-send-ref";
  const sendFor = "data-hen-nave-ai-send-for";
  const fieldRef = {field_json};
  const buttonRef = {button_json};
  const expectedText = {text_json};
  const clearMarkers = () => document.querySelectorAll(
    `[${{fieldMarker}}], [${{buttonMarker}}]`
  ).forEach((element) => {{
    element.removeAttribute(fieldMarker);
    element.removeAttribute(buttonMarker);
    element.removeAttribute(sendFor);
  }});
  const field = Array.from(document.querySelectorAll(`[${{fieldMarker}}]`))
    .find((element) => element.getAttribute(fieldMarker) === fieldRef);
  const button = Array.from(document.querySelectorAll(`[${{buttonMarker}}]`))
    .find((element) => element.getAttribute(buttonMarker) === buttonRef);
  if (!field || !button || button.getAttribute(sendFor) !== fieldRef) {{
    clearMarkers();
    return {{ ok: false, reason: "stale" }};
  }}
  const fieldStyle = window.getComputedStyle(field);
  const fieldVisible = field.getClientRects().length > 0
    && fieldStyle.display !== "none"
    && fieldStyle.visibility !== "hidden"
    && fieldStyle.opacity !== "0"
    && field.getAttribute("aria-hidden") !== "true";
  const referencedLabels = (field.getAttribute("aria-labelledby") || "")
    .split(/\\s+/)
    .map((id) => document.getElementById(id)?.innerText || "")
    .join(" ");
  const fieldDescription = [
    referencedLabels,
    field.getAttribute("aria-label"),
    field.getAttribute("placeholder"),
    field.getAttribute("data-placeholder"),
    field.getAttribute("name"),
    field.getAttribute("title"),
    field.labels ? Array.from(field.labels).map((item) => item.innerText).join(" ") : "",
    field.closest("label")?.innerText || "",
  ].filter(Boolean).join(" ").toLowerCase();
  const fieldText = field instanceof HTMLInputElement
      || field instanceof HTMLTextAreaElement
    ? field.value
    : field.innerText || field.textContent || "";
  if (!fieldVisible || field.disabled || field.readOnly
      || !/(comment|reply|comentar|comentário|responder|resposta)/i.test(fieldDescription)
      || String(fieldText || "") !== expectedText) {{
    clearMarkers();
    return {{ ok: false, reason: "text_or_field_changed" }};
  }}
  const style = window.getComputedStyle(button);
  const visible = button.getClientRects().length > 0
    && style.display !== "none"
    && style.visibility !== "hidden"
    && style.opacity !== "0"
    && button.getAttribute("aria-hidden") !== "true";
  const label = String(
    button.getAttribute("aria-label")
      || button.getAttribute("title")
      || button.innerText
      || button.value
      || ""
  ).replace(/\\s+/g, " ").trim().toLowerCase();
  const allowed = new Set([
    "comment", "reply", "send", "send reply", "post", "post comment",
    "publish", "publish comment", "add comment",
    "comentar", "comentário", "comentar publicação", "responder",
    "enviar", "enviar comentário", "publicar", "publicar comentário",
    "adicionar comentário",
  ]);
  if (!visible || button.disabled
      || button.getAttribute("aria-disabled") === "true"
      || !allowed.has(label)) {{
    clearMarkers();
    return {{ ok: false, reason: "unavailable" }};
  }}
  button.click();
  clearMarkers();
  return {{ ok: true, label }};
}})()
"""


def format_page_context(snapshot: Any) -> str:
    """Combina texto visível e metadados de campos, sem ler valores digitados."""
    if isinstance(snapshot, str):
        return snapshot.strip()
    if not isinstance(snapshot, dict):
        return ""
    page_text = snapshot.get("text")
    page_text = page_text.strip() if isinstance(page_text, str) else ""
    fields = snapshot.get("fields")
    lines = []
    if isinstance(fields, list):
        for index, field in enumerate(fields[:40], start=1):
            if not isinstance(field, dict):
                continue
            label = str(field.get("label") or f"Campo {index}").strip()[:160]
            field_type = str(field.get("type") or "texto").strip()[:40]
            lines.append(f"{index}. {label} (tipo: {field_type})")
    parts = []
    if lines:
        parts.append(
            "Campos de texto editáveis visíveis (valores atuais não coletados):\n"
            + "\n".join(lines)
        )
    if page_text:
        parts.append("Texto visível da página:\n" + page_text)
    return "\n\n".join(parts)
