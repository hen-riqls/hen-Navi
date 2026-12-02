# 📁 _THREADS_/performance_worker.py
"""Amostragem de recursos fora da thread da interface."""

from PySide6.QtCore import QObject, QRunnable, Signal

from _LOGS_ import log
from _SERVICOS_.performance_diagnostics import (
    NetworkMetricsUnavailable,
    ProcessMetricsUnavailable,
)


class PerformanceSampleSignals(QObject):
    sample_ready = Signal(object)
    sample_failed = Signal(str)
    finished = Signal()


class PerformanceSampleTask(QRunnable):
    """Executa uma amostra de desempenho sem bloquear a janela."""

    def __init__(self, process_sampler, network_sampler):
        super().__init__()
        self._process_sampler = process_sampler
        self._network_sampler = network_sampler
        self.signals = PerformanceSampleSignals()

    def run(self):
        try:
            try:
                snapshot = self._process_sampler.sample()
            except ProcessMetricsUnavailable as error:
                self.signals.sample_failed.emit(str(error))
                return
            except Exception as error:
                log.erro("PerformanceSampleTask", "run", str(error))
                self.signals.sample_failed.emit("Não foi possível medir CPU/RAM.")
                return

            try:
                snapshot.update(self._network_sampler.sample())
                snapshot["network_error"] = ""
            except NetworkMetricsUnavailable as error:
                snapshot.update(
                    {
                        "network_ip_addresses": (),
                        "network_sampled": False,
                        "network_download_bytes_per_second": None,
                        "network_upload_bytes_per_second": None,
                        "network_downloaded_bytes": 0,
                        "network_uploaded_bytes": 0,
                        "network_error": str(error),
                    }
                )
            except Exception as error:
                log.erro("PerformanceSampleTask", "run", str(error))
                snapshot.update(
                    {
                        "network_ip_addresses": (),
                        "network_sampled": False,
                        "network_download_bytes_per_second": None,
                        "network_upload_bytes_per_second": None,
                        "network_downloaded_bytes": 0,
                        "network_uploaded_bytes": 0,
                        "network_error": "Não foi possível medir a rede.",
                    }
                )

            self.signals.sample_ready.emit(snapshot)
        finally:
            self.signals.finished.emit()
