"""Thread de calcul : lance le pipeline hors de l'interface (annulable, avec progression)."""
import threading

from PySide6.QtCore import QObject, QThread, Signal

from .i18n import t
from .memory import is_memory_error
from .pipeline import run_pipeline


def _error_text(exc: Exception) -> str:
    """Message affiché à l'utilisateur ; un manque de mémoire est expliqué."""
    if is_memory_error(exc):
        return t("Mémoire insuffisante. Fermez d'autres applications, ou choisissez une résolution de 50 % ou 25 %.") + f"\n({exc})"
    return f"{type(exc).__name__} : {exc}"


class StackWorker(QThread):
    progressed = Signal(int, int, int, str)
    done = Signal(object)
    failed = Signal(str)
    cancelled = Signal()

    def __init__(self, cfg: dict, parent=None):
        super().__init__(parent)
        self._cfg = cfg
        self._cancel = False

    def cancel(self) -> None:
        """Demande l'annulation coopérative (vérifiée à chaque étape du pipeline)."""
        self._cancel = True

    def run(self) -> None:
        from .pipeline import CancelledError

        try:
            result = run_pipeline(
                progress_cb=lambda s, i, n, m: self.progressed.emit(s, i, n, m),
                should_cancel=lambda: self._cancel,
                **self._cfg,
            )
            self.done.emit(result)
        except CancelledError:
            self.cancelled.emit()
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(_error_text(exc))


class StarWorker(QThread):
    """Thread de suppression des étoiles (annulable, comme StackWorker)."""

    progressed = Signal(str)
    done = Signal(object)
    failed = Signal(str)
    cancelled = Signal()

    def __init__(self, cfg: dict, parent=None):
        super().__init__(parent)
        self._cfg = cfg
        self._cancel = False

    def cancel(self) -> None:
        self._cancel = True

    def run(self) -> None:
        from .pipeline import CancelledError
        from .starless import run_starless_job

        try:
            res = run_starless_job(
                progress_cb=self.progressed.emit,
                should_cancel=lambda: self._cancel,
                **self._cfg,
            )
            self.done.emit(res)
        except CancelledError:
            self.cancelled.emit()
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(_error_text(exc))


class ModelDownloader(QObject):
    """Télécharge le modèle du masque automatique sans bloquer l'interface.

    Thread Python « daemon » plutôt que QThread : une connexion qui ne répond pas ne retarde pas
    la fermeture de l'application.
    """

    progressed = Signal(int, int)   # octets reçus, total (0 = inconnu)
    done = Signal()
    failed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._cancel = False
        self._running = False

    def is_running(self) -> bool:
        return self._running

    def start(self) -> None:
        if self._running:
            return
        self._running, self._cancel = True, False
        threading.Thread(target=self._run, name="model-download", daemon=True).start()

    def cancel(self) -> None:
        self._cancel = True

    def _run(self) -> None:
        from .mlmask import DownloadCancelled, ensure_model

        try:
            ensure_model(bytes_cb=self.progressed.emit, should_cancel=lambda: self._cancel)
            error = None
        except DownloadCancelled:
            self._running = False
            return
        except Exception as exc:  # noqa: BLE001
            error = f"{type(exc).__name__} : {exc}"
        self._running = False
        if self._cancel:   # fenêtre fermée entre-temps
            return
        if error is None:
            self.done.emit()
        else:
            self.failed.emit(error)
