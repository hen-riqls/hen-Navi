# 📁 _APP_/performance_status.py
"""Monitor compartilhado e leitura compacta de recursos na barra de status."""

from PySide6.QtCore import QObject, QThreadPool, QTimer, Qt, Signal
from PySide6.QtWidgets import QLabel

from _CONFIGURA_ import TEXTO_UI
from _SERVICOS_.performance_diagnostics import (
    NetworkMetricsSampler,
    ProcessMetricsUnavailable,
    ProcessTreeSampler,
)
from _THREADS_.performance_worker import PerformanceSampleTask


class PerformanceMonitor(QObject):
    """Amostra o processo do app e filhos a cada poucos segundos."""

    updated = Signal(object)
    SAMPLE_INTERVAL_MS = 3000

    def __init__(self, parent=None):
        super().__init__(parent)
        self._sampler = None
        self._network_sampler = None
        self._started = False
        self._stopping = False
        self._sample_in_flight = False
        self._sample_task = None
        self._snapshot = {
            "cpu_percent": None,
            "memory_bytes": None,
            "process_count": None,
            "partial": False,
            "error": "",
            "network_sampled": False,
            "network_ip_addresses": (),
            "network_download_bytes_per_second": None,
            "network_upload_bytes_per_second": None,
            "network_downloaded_bytes": 0,
            "network_uploaded_bytes": 0,
            "network_error": "",
        }
        self._sample_timer = QTimer(self)
        self._sample_timer.setInterval(self.SAMPLE_INTERVAL_MS)
        self._sample_timer.timeout.connect(self.refresh)

    @property
    def snapshot(self) -> dict:
        return dict(self._snapshot)

    def start(self):
        if self._started:
            return
        self._started = True
        self._stopping = False
        self._sample_timer.start()
        QTimer.singleShot(0, self.refresh)

    def stop(self):
        self._stopping = True
        self._sample_timer.stop()

    def refresh(self):
        if (
            self._snapshot["error"]
            or self._stopping
            or self._sample_in_flight
        ):
            return
        try:
            if self._sampler is None:
                self._sampler = ProcessTreeSampler()
            if self._network_sampler is None:
                self._network_sampler = NetworkMetricsSampler()
        except ProcessMetricsUnavailable as error:
            self._set_unavailable(str(error))
            return

        self._sample_in_flight = True
        self._sample_task = PerformanceSampleTask(
            self._sampler,
            self._network_sampler,
        )
        self._sample_task.signals.sample_ready.connect(self._on_sample_ready)
        self._sample_task.signals.sample_failed.connect(self._on_sample_failed)
        self._sample_task.signals.finished.connect(self._on_sample_finished)
        QThreadPool.globalInstance().start(self._sample_task)

    def _set_unavailable(self, error: str):
        self._snapshot = {
            "cpu_percent": None,
            "memory_bytes": None,
            "process_count": None,
            "partial": False,
            "error": error,
            "network_sampled": False,
            "network_ip_addresses": (),
            "network_download_bytes_per_second": None,
            "network_upload_bytes_per_second": None,
            "network_downloaded_bytes": 0,
            "network_uploaded_bytes": 0,
            "network_error": error,
        }
        self._sample_timer.stop()
        self.updated.emit(self.snapshot)

    def _on_sample_ready(self, snapshot: dict):
        if self._stopping:
            return
        self._snapshot = dict(snapshot)
        self._snapshot["error"] = ""
        self.updated.emit(self.snapshot)

    def _on_sample_failed(self, error: str):
        if not self._stopping:
            self._set_unavailable(error)

    def _on_sample_finished(self):
        self._sample_task = None
        self._sample_in_flight = False


class PerformanceStatusReadout(QLabel):
    """Exibe CPU/RAM no lado direito da barra de status."""

    def __init__(self, monitor: PerformanceMonitor, parent=None):
        super().__init__(parent)
        self.setObjectName("performanceStatusReadout")
        self.setAccessibleName(TEXTO_UI["performance_panel_title"])
        self.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.setMinimumWidth(190)
        self.setContentsMargins(6, 0, 8, 0)
        self.setText(TEXTO_UI["performance_status_waiting"])
        self.setToolTip(TEXTO_UI["performance_status_tooltip"])
        monitor.updated.connect(self._update_snapshot)
        self._update_snapshot(monitor.snapshot)

    def _update_snapshot(self, snapshot: dict):
        error = str(snapshot.get("error") or "")
        if error:
            self.setText(TEXTO_UI["performance_status_unavailable"])
            self.setToolTip(
                TEXTO_UI["performance_dependency_missing"]
                if "psutil" in error.lower()
                else TEXTO_UI["performance_metrics_unavailable"]
            )
            return

        cpu_percent = snapshot.get("cpu_percent")
        memory_bytes = snapshot.get("memory_bytes")
        cpu_text = "—" if cpu_percent is None else f"{cpu_percent:.1f}%"
        memory_text = (
            "—"
            if memory_bytes is None
            else f"{memory_bytes / (1024 * 1024):.0f} MiB"
        )
        self.setText(
            TEXTO_UI["performance_status_format"].format(
                cpu=cpu_text,
                memory=memory_text,
            )
        )
        self.setToolTip(TEXTO_UI["performance_status_tooltip"])
