# 📁 _THREADS_/hen_tube.py
"""Operações de rede do hen-Tube executadas fora da interface."""

from __future__ import annotations

from threading import Event

from PySide6.QtCore import QObject, QRunnable, Signal


class HenTubeTaskSignals(QObject):
    result = Signal(str, int, object)
    failed = Signal(str, int, str)
    finished = Signal(int)


class HenTubeTask(QRunnable):
    """Executa uma consulta, stream ou miniatura sem bloquear a janela."""

    def __init__(
        self,
        service,
        operation: str,
        request_id: int,
        arguments: dict,
    ):
        super().__init__()
        self.service = service
        self.operation = str(operation)
        self.request_id = int(request_id)
        self.arguments = dict(arguments)
        self.cancel_event = Event()
        self.signals = HenTubeTaskSignals()
        self.setAutoDelete(False)

    def cancel(self) -> None:
        self.cancel_event.set()

    def run(self) -> None:
        try:
            if self.cancel_event.is_set():
                return
            if self.operation == "search":
                result = self.service.search(**self.arguments)
            elif self.operation == "recommendations":
                result = self.service.recommendations(**self.arguments)
            elif self.operation == "stream":
                result = self.service.get_stream(**self.arguments)
            elif self.operation == "thumbnail":
                result = self.service.get_thumbnail(**self.arguments)
            else:
                raise ValueError("Operação do hen-Tube desconhecida.")
            if not self.cancel_event.is_set():
                self.signals.result.emit(
                    self.operation,
                    self.request_id,
                    result,
                )
        except Exception as error:
            if not self.cancel_event.is_set():
                self.signals.failed.emit(
                    self.operation,
                    self.request_id,
                    str(error),
                )
        finally:
            self.signals.finished.emit(self.request_id)
