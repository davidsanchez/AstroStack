"""Téléchargement du modèle du masque automatique (serveur local, aucun accès Internet)."""
import hashlib
import http.server
import os
import sys
import threading

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from astrostack import mlmask  # noqa: E402
from test_ui_states import _add, _wait, frames, win  # noqa: E402,F401

DATA = os.urandom(300_000)


@pytest.fixture
def server(tmp_path, monkeypatch):
    state = {"status": 200, "hits": 0, "gate": threading.Event(), "cut": False}
    state["gate"].set()

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            state["hits"] += 1
            state["gate"].wait(20)
            self.send_response(state["status"])
            self.send_header("Content-Length", str(len(DATA)))
            self.end_headers()
            self.wfile.write(DATA[:1000] if state["cut"] else DATA)

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    monkeypatch.delenv("ASTROSTACK_ONNX_URL", raising=False)
    monkeypatch.setenv("ASTROSTACK_ONNX_MODEL", str(tmp_path / "cache" / "m.onnx"))
    monkeypatch.setattr(mlmask, "DEFAULT_MODEL_URL", f"http://127.0.0.1:{srv.server_port}/m.onnx")
    monkeypatch.setattr(mlmask, "MODEL_SHA256", hashlib.sha256(DATA).hexdigest())
    yield state
    state["gate"].set()
    srv.shutdown()


def _cache():
    d = os.path.dirname(mlmask.model_path())
    return os.listdir(d) if os.path.isdir(d) else []


def test_download_then_cached(server):
    seen = []
    p = mlmask.ensure_model(bytes_cb=lambda a, b: seen.append((a, b)))
    assert open(p, "rb").read() == DATA and seen[-1] == (len(DATA), len(DATA))
    mlmask.ensure_model()
    assert server["hits"] == 1 and _cache() == ["m.onnx"]


@pytest.mark.parametrize("fault", ["sha", "cut", "404"])
def test_bad_download_leaves_nothing(server, monkeypatch, fault):
    if fault == "sha":
        monkeypatch.setattr(mlmask, "MODEL_SHA256", "0" * 64)
    elif fault == "cut":
        server["cut"] = True
    else:
        server["status"] = 404
    with pytest.raises(Exception):
        mlmask.ensure_model()
    assert not mlmask.model_ready() and _cache() == []


@pytest.fixture
def with_ort(monkeypatch):
    import importlib.util
    real = importlib.util.find_spec
    monkeypatch.setattr(importlib.util, "find_spec",
                        lambda n, *a: object() if n == "onnxruntime" else real(n, *a))
    monkeypatch.setattr(mlmask, "require_onnxruntime", lambda: object())


def test_startup_download_is_in_background(server, win, with_ort):  # noqa: F811
    before = win.lbl_status.full_text()
    server["gate"].clear()
    win.start_model_download()
    assert win._model_dl.is_running()          # l'appel rend la main tout de suite
    assert "Premier lancement" in win.lbl_status.full_text()
    server["gate"].set()
    _wait(lambda: win.lbl_status.full_text() == "Masque automatique prêt.")
    assert mlmask.model_ready()
    win._restore_model_status()
    assert win.lbl_status.full_text() == before
    win.start_model_download()                 # déjà là : rien à faire
    assert server["hits"] == 1


def test_startup_failure_is_quiet_then_click_reports(server, win, with_ort, frames, monkeypatch):  # noqa: F811
    from astrostack import mainwindow as mw
    boxes = []
    monkeypatch.setattr(mw.QMessageBox, "critical", lambda *a, **k: boxes.append(a[2]))
    server["status"] = 404
    win.start_model_download()
    _wait(lambda: "nouvel essai" in win.lbl_status.full_text())
    assert not boxes
    _add(win, frames)
    _wait(win.mask_editor.has_image)
    win._ml_mask()
    _wait(lambda: boxes)
    assert "connexion Internet" in boxes[0]


def test_click_during_download_runs_mask_after(server, win, with_ort, frames, monkeypatch):  # noqa: F811
    import numpy as np
    calls = []
    monkeypatch.setattr(mlmask, "sky_to_foreground_mask",
                        lambda im, **k: calls.append(1) or np.full(im.shape[:2], 255, np.uint8))
    _add(win, frames)
    _wait(win.mask_editor.has_image)
    server["gate"].clear()
    win.start_model_download()
    win._ml_mask()
    assert not calls
    server["gate"].set()
    _wait(lambda: calls)
    assert calls == [1] and win.mask_editor.get_mask().any()
    assert win.lbl_status.full_text() == "Prêt : 3 images."


def test_no_download_without_onnxruntime(server, win, monkeypatch):  # noqa: F811
    import importlib.util
    monkeypatch.setattr(importlib.util, "find_spec", lambda n, *a: None)
    win.start_model_download()
    assert not win._model_dl.is_running() and server["hits"] == 0
