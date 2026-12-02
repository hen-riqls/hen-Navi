# 📁 _IA_/browser_requests.py
"""Execução assíncrona das solicitações do assistente de IA."""

from __future__ import annotations

from urllib.parse import urlsplit

from _CONFIGURA_ import TEXTO_UI
from _LOGS_ import log
from _IA_.provider_store import ProviderStore, ProviderStoreError
from _IA_.page_forms import (
    CLEAR_FILL_MARKERS_SCRIPT,
    CLEAR_SEND_ACTION_MARKERS_SCRIPT,
    PAGE_CONTEXT_SCRIPT,
    PREPARE_FILL_FIELDS_SCRIPT,
    PREPARE_SEND_ACTIONS_SCRIPT,
    build_click_send_script,
    build_fill_script,
    format_page_context,
)
from _IA_.settings import AiSettingsDialog
from _IA_.worker import AiProviderWorker
from _ULTILIDADES_.popups import criar_popup, popup_pergunta
from PySide6.QtCore import Qt
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QCheckBox, QInputDialog, QMessageBox


class BrowserWindowAIRequestsMixin:
    """Integra a IA com a janela, as abas e os provedores do navegador."""

    def _initialize_ai(self, config_directory) -> None:
        self.ai_store = ProviderStore(config_directory)
        self._ai_workers: list[AiProviderWorker] = []
        self._active_ai_worker: AiProviderWorker | None = None
        self._ai_request_generation = 0
        self._ai_pending_context_key = ""
        self._ai_pending_send_view = None
        self._ai_pending_send_field_ref = ""

    def _ai_context_key(self, view) -> str:
        return str(id(view)) if view is not None else "no-page"

    def _set_ai_context(self, view) -> None:
        if hasattr(self, "ai_dock"):
            self.ai_dock.set_context_key(self._ai_context_key(view))
            self.ai_dock.set_send_comment_available(
                view is self._ai_pending_send_view
            )

    def _release_ai_context(self, view) -> None:
        context_key = self._ai_context_key(view)
        if self._ai_pending_context_key == context_key:
            self._ai_request_generation += 1
            self._ai_pending_context_key = ""
            self.ai_dock.set_busy(False, TEXTO_UI["ai_cancelled"])
        if (
            self._active_ai_worker is not None
            and getattr(self._active_ai_worker, "ai_context_key", "") == context_key
        ):
            self._active_ai_worker.cancel()
        if self._ai_pending_send_view is view:
            self._clear_pending_ai_send(view)
        self.ai_dock.release_context(context_key)

    def _shutdown_ai_workers(self) -> None:
        self._ai_request_generation += 1
        self._ai_pending_context_key = ""
        for worker in list(self._ai_workers):
            worker.cancel()
        for worker in list(self._ai_workers):
            worker.wait(2500)

    def _refresh_ai_provider(self) -> None:
        try:
            provider = self.ai_store.active_provider()
        except ProviderStoreError as error:
            self.ai_dock.set_provider(None)
            self.ai_dock.show_error(str(error))
            return
        self.ai_dock.set_provider(provider)

    def open_ai_settings(self, *_):
        AiSettingsDialog(self.ai_store, self).exec()

    def _confirm_ai_cloud_send(self, provider: dict) -> bool:
        if self.private:
            message = TEXTO_UI["ai_private_cloud_consent_message"].format(
                provider=provider["name"]
            )
        elif provider.get("suppress_cloud_warning"):
            return True
        else:
            message = TEXTO_UI["ai_cloud_consent_message"].format(
                provider=provider["name"]
            )

        dialog = criar_popup(
            TEXTO_UI["ai_cloud_consent_title"],
            message,
            self,
            icone=QMessageBox.Icon.Warning,
            botoes=(
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No
            ),
            botao_padrao=QMessageBox.StandardButton.No,
        )
        checkbox = None
        if not self.private:
            checkbox = QCheckBox(TEXTO_UI["ai_consent_dismiss_checkbox"], dialog)
            dialog.setCheckBox(checkbox)
        dialog.setDefaultButton(QMessageBox.StandardButton.No)
        if dialog.exec() != QMessageBox.StandardButton.Yes:
            return False
        if checkbox is not None and checkbox.isChecked():
            try:
                self.ai_store.set_cloud_warning_dismissed(provider["id"], True)
            except ProviderStoreError:
                pass
        return True

    def _confirm_ai_insecure_key(self, provider: dict) -> bool:
        if (
            not provider.get("credential_id")
            or urlsplit(provider.get("base_url", "")).scheme.lower() != "http"
        ):
            return True
        answer = popup_pergunta(
            TEXTO_UI["ai_insecure_title"],
            TEXTO_UI["ai_insecure_key_warning"],
            self,
        )
        return answer == QMessageBox.StandardButton.Yes

    def _handle_ai_request(self, question: str, summarize: bool, history):
        view = self._current_view()
        if view is None:
            self.ai_dock.show_error(TEXTO_UI["ai_no_page"])
            return
        if self._active_ai_worker and self._active_ai_worker.isRunning():
            log.aviso(
                "BrowserWindow",
                "_handle_ai_request",
                "solicitação ignorada: já existe uma chamada de IA em andamento",
            )
            self.ai_dock.show_error(TEXTO_UI["ai_request_in_progress"])
            return
        try:
            provider = self.ai_store.active_provider()
        except ProviderStoreError as error:
            log.erro("BrowserWindow", "_handle_ai_request", str(error))
            self.ai_dock.show_error(str(error))
            return
        if provider is None:
            log.aviso(
                "BrowserWindow",
                "_handle_ai_request",
                "solicitação bloqueada: nenhuma conexão ativa",
            )
            self.ai_dock.show_error(TEXTO_UI["ai_no_provider"])
            return
        if not provider.get("model"):
            log.aviso(
                "BrowserWindow",
                "_handle_ai_request",
                "solicitação bloqueada: modelo não selecionado",
            )
            self.ai_dock.show_error(TEXTO_UI["ai_model_unselected"])
            return
        if provider.get("platform") in {"groq", "openrouter"} and not provider.get(
            "credential_id"
        ):
            self.ai_dock.show_error(TEXTO_UI["ai_cloud_service_required"])
            return
        is_cloud = provider.get("kind") != "ollama"
        if is_cloud and not self._confirm_ai_cloud_send(provider):
            self.ai_dock.show_error(TEXTO_UI["ai_ready"])
            return
        if not self._confirm_ai_insecure_key(provider):
            self.ai_dock.show_error(TEXTO_UI["ai_ready"])
            return

        page = view.page()
        if page is None:
            log.aviso(
                "BrowserWindow",
                "_handle_ai_request",
                "solicitação bloqueada: aba sem página WebEngine",
            )
            self.ai_dock.show_error(TEXTO_UI["ai_no_page"])
            return
        context_key = self._ai_context_key(view)
        self.ai_dock.set_context_key(context_key)
        self._ai_request_generation += 1
        request_generation = self._ai_request_generation
        self._ai_pending_context_key = context_key
        is_translation = question == TEXTO_UI["ai_translate_prompt"]
        status = (
            (
                TEXTO_UI["ai_translate_local_notice"]
                if is_translation
                else TEXTO_UI["ai_local_notice"]
            )
            if not is_cloud
            else (
                TEXTO_UI["ai_translate_extracting"]
                if is_translation
                else TEXTO_UI["ai_extracting"]
            )
        )
        self.ai_dock.set_busy(True, status)
        action_name = (
            "tradução"
            if is_translation
            else "resumo"
            if summarize
            else "pergunta"
        )
        log.info(
            "BrowserWindow",
            "_handle_ai_request",
            f"solicitação aceita; ação={action_name}; "
            f"plataforma={provider.get('platform', '')}; "
            f"modelo={provider.get('model', '')}; extração da página iniciada",
        )
        try:
            page.runJavaScript(
                PAGE_CONTEXT_SCRIPT,
                lambda snapshot: self._start_ai_worker(
                    view,
                    provider,
                    question,
                    summarize,
                    list(history or []),
                    snapshot,
                    context_key,
                    request_generation,
                ),
            )
        except Exception as error:
            log.erro(
                "BrowserWindow",
                "_handle_ai_request",
                f"não foi possível iniciar a extração; tipo={type(error).__name__}",
            )
            self.ai_dock.show_error(TEXTO_UI["ai_page_extract_failed"])

    def _start_ai_worker(
        self,
        view,
        provider: dict,
        question: str,
        summarize: bool,
        history: list[dict[str, str]],
        page_snapshot,
        context_key: str,
        request_generation: int,
    ):
        if (
            self._closing
            or request_generation != self._ai_request_generation
            or self.tabs.indexOf(view) < 0
        ):
            log.aviso(
                "BrowserWindow",
                "_start_ai_worker",
                "extração descartada: janela fechando, solicitação antiga ou aba fechada",
            )
            return
        self._ai_pending_context_key = ""
        page_text = format_page_context(page_snapshot)
        if not page_text:
            log.aviso(
                "BrowserWindow",
                "_start_ai_worker",
                f"extração inválida; tipo={type(page_snapshot).__name__}",
            )
            self.ai_dock.show_error(TEXTO_UI["ai_no_page"])
            return
        log.info(
            "BrowserWindow",
            "_start_ai_worker",
            f"texto da página extraído; caracteres={len(page_text)}",
        )
        is_translation = question == TEXTO_UI["ai_translate_prompt"]
        if provider.get("kind") == "ollama":
            local_notice = (
                TEXTO_UI["ai_translate_local_notice"]
                if is_translation
                else TEXTO_UI["ai_local_notice"]
            )
            self.ai_dock.show_local_notice(local_notice)
            self.ai_dock.set_busy(True, local_notice)
        worker = AiProviderWorker(
            "ask",
            provider,
            str(self.ai_store.config_directory),
            page_text=page_text,
            question=question,
            summarize=summarize,
            history=history,
            parent=self,
        )
        worker.ai_context_key = context_key
        worker.ai_question = question
        worker.ai_summarize = summarize
        self._ai_workers.append(worker)
        self._active_ai_worker = worker
        worker.answerReady.connect(
            lambda answer, truncated, w=worker: self._on_ai_answer(
                w,
                answer,
                truncated,
            ),
            Qt.ConnectionType.QueuedConnection,
        )
        worker.failed.connect(
            lambda message, w=worker: self._on_ai_failure(w, message),
            Qt.ConnectionType.QueuedConnection,
        )
        worker.finished.connect(
            lambda w=worker: self._on_ai_worker_finished(w),
            Qt.ConnectionType.QueuedConnection,
        )
        worker.start()

    def _on_ai_answer(
        self,
        worker: AiProviderWorker,
        answer: str,
        truncated: bool,
    ):
        if self._closing:
            log.aviso("BrowserWindow", "_on_ai_answer", "resposta descartada: janela fechando")
            return
        if not any(
            isinstance(self.tabs.widget(index), QWebEngineView)
            and self._ai_context_key(self.tabs.widget(index))
            == worker.ai_context_key
            for index in range(self.tabs.count())
        ):
            log.aviso("BrowserWindow", "_on_ai_answer", "resposta descartada: aba de origem fechada")
            return
        log.ok(
            "BrowserWindow",
            "_on_ai_answer",
            f"resposta exibida; caracteres={len(answer)}; "
            f"texto_cortado={truncated}",
        )
        self.ai_dock.show_answer(
            answer,
            question=worker.ai_question,
            summarize=worker.ai_summarize,
            truncated=truncated,
            context_key=worker.ai_context_key,
        )

    def _on_ai_failure(self, worker: AiProviderWorker, message: str):
        if self._closing:
            return
        log.erro(
            "BrowserWindow",
            "_on_ai_failure",
            f"plataforma={worker.provider.get('platform', '')}; "
            f"modelo={worker.provider.get('model', '')}; erro={message}",
        )
        self.ai_dock.show_error(
            TEXTO_UI["ai_cancelled"] if worker.isInterruptionRequested() else message,
            context_key=worker.ai_context_key,
        )

    def _on_ai_worker_finished(self, worker: AiProviderWorker):
        if worker in self._ai_workers:
            self._ai_workers.remove(worker)
        if self._active_ai_worker is worker:
            self._active_ai_worker = None

    def _cancel_ai_request(self):
        self._ai_request_generation += 1
        self._ai_pending_context_key = ""
        worker = self._active_ai_worker
        if worker is not None and worker.isRunning():
            worker.cancel()
            self.ai_dock.set_busy(True, TEXTO_UI["ai_cancelled"])
        else:
            self.ai_dock.set_busy(False, TEXTO_UI["ai_cancelled"])

    def _fill_ai_response(self, response: str) -> None:
        view = self._current_view()
        text = str(response or "").strip()
        if view is None or not text:
            self.ai_dock.show_error(TEXTO_UI["ai_fill_no_response"])
            return
        page = view.page()
        if page is None:
            self.ai_dock.show_error(TEXTO_UI["ai_no_page"])
            return
        self._clear_pending_ai_send()
        self.ai_dock.set_busy(True, TEXTO_UI["ai_fill_scanning"])
        try:
            page.runJavaScript(
                PREPARE_FILL_FIELDS_SCRIPT,
                lambda fields, source_view=view, value=text:
                self._choose_ai_fill_field(source_view, value, fields),
            )
        except Exception as error:
            log.erro(
                "BrowserWindow",
                "_fill_ai_response",
                f"não foi possível listar campos; tipo={type(error).__name__}",
            )
            self.ai_dock.set_busy(False, TEXTO_UI["ai_fill_failed"])

    def _choose_ai_fill_field(self, view, response: str, fields) -> None:
        self.ai_dock.set_busy(False)
        if self._closing or self.tabs.indexOf(view) < 0:
            return
        if self._current_view() is not view:
            self._clear_ai_fill_markers(view)
            return
        valid_fields = [
            item
            for item in fields
            if isinstance(item, dict)
            and isinstance(item.get("ref"), str)
            and isinstance(item.get("label"), str)
        ] if isinstance(fields, list) else []
        if not valid_fields:
            self._clear_ai_fill_markers(view)
            self.ai_dock.show_error(TEXTO_UI["ai_fill_no_fields"])
            return

        choices = [
            f"{index + 1}. {item['label']} ({item.get('type') or 'texto'})"
            for index, item in enumerate(valid_fields)
        ]
        selected, accepted = QInputDialog.getItem(
            self,
            TEXTO_UI["ai_fill_choose_title"],
            TEXTO_UI["ai_fill_choose_label"],
            choices,
            0,
            False,
        )
        if not accepted:
            self._clear_ai_fill_markers(view)
            self.ai_dock.show_error(TEXTO_UI["ai_fill_cancelled"])
            return
        selected_index = choices.index(selected)
        field = valid_fields[selected_index]
        if popup_pergunta(
            TEXTO_UI["ai_fill_confirm_title"],
            TEXTO_UI["ai_fill_confirm_message"].format(label=field["label"]),
            self,
        ) != QMessageBox.StandardButton.Yes:
            self._clear_ai_fill_markers(view)
            self.ai_dock.show_error(TEXTO_UI["ai_fill_cancelled"])
            return
        if self._current_view() is not view or self.tabs.indexOf(view) < 0:
            self._clear_ai_fill_markers(view)
            self.ai_dock.show_error(TEXTO_UI["ai_no_page"])
            return
        try:
            view.page().runJavaScript(
                build_fill_script(field["ref"], response),
                lambda result, source_view=view:
                self._on_ai_fill_result(source_view, result),
            )
        except Exception as error:
            log.erro(
                "BrowserWindow",
                "_choose_ai_fill_field",
                f"não foi possível preencher o campo; tipo={type(error).__name__}",
            )
            self._clear_ai_fill_markers(view)
            self.ai_dock.show_error(TEXTO_UI["ai_fill_failed"])

    @staticmethod
    def _clear_ai_fill_markers(view) -> None:
        try:
            page = view.page() if view is not None else None
            if page is not None:
                page.runJavaScript(CLEAR_FILL_MARKERS_SCRIPT)
        except RuntimeError:
            pass

    def _on_ai_fill_result(self, view, result) -> None:
        if self._closing:
            return
        if (
            isinstance(result, dict)
            and result.get("ok") is True
            and isinstance(result.get("fieldRef"), str)
            and result["fieldRef"]
            and self.tabs.indexOf(view) >= 0
        ):
            self._ai_pending_send_view = view
            self._ai_pending_send_field_ref = str(result.get("fieldRef") or "")
            self.ai_dock.set_send_comment_available(
                self._current_view() is view
            )
            self.ai_dock.show_error(TEXTO_UI["ai_fill_success"])
        else:
            self._clear_pending_ai_send(view)
            self.ai_dock.show_error(TEXTO_UI["ai_fill_stale"])

    def _clear_pending_ai_send(self, view=None) -> None:
        pending_view = self._ai_pending_send_view
        if pending_view is None or (view is not None and pending_view is not view):
            return
        self._clear_ai_fill_markers(pending_view)
        self._ai_pending_send_view = None
        self._ai_pending_send_field_ref = ""
        if hasattr(self, "ai_dock"):
            self.ai_dock.set_send_comment_available(False)

    def _send_ai_comment(self) -> None:
        view = self._current_view()
        if (
            view is None
            or view is not self._ai_pending_send_view
            or not self._ai_pending_send_field_ref
        ):
            self.ai_dock.show_error(TEXTO_UI["ai_send_no_action"])
            return
        page = view.page()
        if page is None:
            self._clear_pending_ai_send(view)
            self.ai_dock.show_error(TEXTO_UI["ai_send_failed"])
            return
        self.ai_dock.set_busy(True, TEXTO_UI["ai_send_scanning"])
        try:
            page.runJavaScript(
                PREPARE_SEND_ACTIONS_SCRIPT,
                lambda snapshot, source_view=view:
                self._choose_ai_send_action(source_view, snapshot),
            )
        except Exception as error:
            log.erro(
                "BrowserWindow",
                "_send_ai_comment",
                f"não foi possível localizar ação de comentário; tipo={type(error).__name__}",
            )
            self.ai_dock.set_busy(False, TEXTO_UI["ai_send_failed"])

    def _choose_ai_send_action(self, view, snapshot) -> None:
        self.ai_dock.set_busy(False)
        if (
            self._closing
            or self.tabs.indexOf(view) < 0
            or self._current_view() is not view
            or self._ai_pending_send_view is not view
        ):
            self._clear_pending_ai_send(view)
            return
        if (
            not isinstance(snapshot, dict)
            or snapshot.get("ok") is not True
            or snapshot.get("fieldRef") != self._ai_pending_send_field_ref
        ):
            reason = snapshot.get("reason") if isinstance(snapshot, dict) else ""
            self._clear_pending_ai_send(view)
            message = {
                "not_comment_field": TEXTO_UI["ai_send_no_action"],
                "text_too_long": TEXTO_UI["ai_send_text_too_long"],
            }.get(reason, TEXTO_UI["ai_send_failed"])
            self.ai_dock.show_error(message)
            return
        raw_actions = snapshot.get("actions")
        actions = [
            item
            for item in raw_actions
            if isinstance(item, dict)
            and isinstance(item.get("ref"), str)
            and isinstance(item.get("label"), str)
        ] if isinstance(raw_actions, list) else []
        if not actions:
            self._clear_ai_send_action_markers(view)
            self.ai_dock.show_error(TEXTO_UI["ai_send_no_action"])
            return
        field_text = str(snapshot.get("fieldText") or "")
        if not field_text.strip():
            self._clear_ai_send_action_markers(view)
            self.ai_dock.show_error(TEXTO_UI["ai_fill_no_response"])
            return
        action = actions[0]
        if len(actions) > 1:
            choices = [
                f"{index + 1}. {item['label']}"
                for index, item in enumerate(actions)
            ]
            selected, accepted = QInputDialog.getItem(
                self,
                TEXTO_UI["ai_send_choose_title"],
                TEXTO_UI["ai_send_choose_label"],
                choices,
                0,
                False,
            )
            if not accepted:
                self._clear_ai_send_action_markers(view)
                self.ai_dock.show_error(TEXTO_UI["ai_send_cancelled"])
                return
            action = actions[choices.index(selected)]

        host = urlsplit(view.url().toString()).hostname or "página atual"
        confirmation = TEXTO_UI["ai_send_confirm_message"].format(
            host=host,
            field=str(snapshot.get("fieldLabel") or "campo escolhido"),
            button=action["label"],
            text=field_text,
        )
        if popup_pergunta(
            TEXTO_UI["ai_send_confirm_title"],
            confirmation,
            self,
        ) != QMessageBox.StandardButton.Yes:
            self._clear_ai_send_action_markers(view)
            self.ai_dock.show_error(TEXTO_UI["ai_send_cancelled"])
            return
        if self._current_view() is not view or self.tabs.indexOf(view) < 0:
            self._clear_pending_ai_send(view)
            self.ai_dock.show_error(TEXTO_UI["ai_send_failed"])
            return
        self.ai_dock.set_busy(True, TEXTO_UI["ai_sending"])
        try:
            view.page().runJavaScript(
                build_click_send_script(
                    action["ref"],
                    self._ai_pending_send_field_ref,
                    field_text,
                ),
                lambda result, source_view=view:
                self._on_ai_send_result(source_view, result),
            )
        except Exception as error:
            log.erro(
                "BrowserWindow",
                "_choose_ai_send_action",
                f"não foi possível acionar envio; tipo={type(error).__name__}",
            )
            self._clear_pending_ai_send(view)
            self.ai_dock.set_busy(False, TEXTO_UI["ai_send_failed"])

    @staticmethod
    def _clear_ai_send_action_markers(view) -> None:
        try:
            page = view.page() if view is not None else None
            if page is not None:
                page.runJavaScript(CLEAR_SEND_ACTION_MARKERS_SCRIPT)
        except RuntimeError:
            pass

    def _on_ai_send_result(self, view, result) -> None:
        self.ai_dock.set_busy(False)
        if isinstance(result, dict) and result.get("ok") is True:
            self._clear_pending_ai_send(view)
            self.ai_dock.show_error(TEXTO_UI["ai_send_requested"])
        else:
            self._clear_pending_ai_send(view)
            self.ai_dock.show_error(TEXTO_UI["ai_send_failed"])
