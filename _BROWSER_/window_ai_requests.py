# 📁 _BROWSER_/window_ai_requests.py
"""Execução assíncrona das solicitações do assistente de IA."""

from __future__ import annotations

from _CONFIGURA_ import TEXTO_UI
from _LOGS_ import log
from _SERVICOS_.ai_provider_store import ProviderStoreError
from _THREADS_.ai_assistant import AiProviderWorker
from PySide6.QtCore import Qt
from PySide6.QtWebEngineWidgets import QWebEngineView


class BrowserWindowAIRequestsMixin:
    """Extrai texto da página, executa o worker e trata seu resultado."""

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
                "document.body ? document.body.innerText : ''",
                lambda text: self._start_ai_worker(
                    view,
                    provider,
                    question,
                    summarize,
                    list(history or []),
                    text,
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
        page_text,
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
        if not isinstance(page_text, str):
            log.aviso(
                "BrowserWindow",
                "_start_ai_worker",
                f"extração inválida; tipo={type(page_text).__name__}",
            )
            self.ai_dock.show_error(TEXTO_UI["ai_no_page"])
            return
        if not page_text.strip():
            log.aviso(
                "BrowserWindow",
                "_start_ai_worker",
                "extração concluída sem texto legível; caracteres=0",
            )
            self.ai_dock.show_error(TEXTO_UI["ai_page_text_empty"])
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
