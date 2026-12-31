"""États de l'interface : vide, prêt, en cours, terminé, erreur, annulé (Qt sans écran)."""
import os
import sys
import time

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets", exc_type=ImportError)
import tifffile  # noqa: E402
from PySide6.QtCore import QSettings  # noqa: E402
from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from astrostack import mainwindow as mw  # noqa: E402


@pytest.fixture
def win(tmp_path, monkeypatch):
    # réglages isolés : le test ne touche pas ceux de l'utilisateur
    monkeypatch.setattr(mw, "SETTINGS", QSettings(str(tmp_path / "s.ini"), QSettings.IniFormat))
    for name in ("warning", "critical", "information"):
        monkeypatch.setattr(QMessageBox, name, lambda *a, **k: None)
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.Yes)
    app = QApplication.instance() or QApplication([])
    app.setStyleSheet(mw.DARK_QSS)
    w = mw.MainWindow()
    w._out_dir = str(tmp_path / "out")
    os.makedirs(w._out_dir)
    w.show()
    yield w
    for wk in (w._worker, w._star_worker):
        if wk is not None:
            wk.wait(60000)
    w.close()


@pytest.fixture
def frames(tmp_path):
    rng = np.random.default_rng(0)
    base = np.full((240, 360, 3), 1500.0)
    for _ in range(70):
        y, x = rng.integers(4, 180), rng.integers(4, 356)
        base[y - 1:y + 2, x - 1:x + 2] += rng.uniform(8000, 40000)
    out = []
    for i in range(3):
        p = str(tmp_path / f"IMG_{i}.tif")
        tifffile.imwrite(p, np.clip(base + rng.normal(0, 40, base.shape), 0, 65535).astype(np.uint16))
        out.append(p)
    return out


def _add(w, paths):
    for p in paths:
        w._add_item(w.list_lights, w._lights, p)
    w._on_lists_changed()


def _wait(cond, timeout=90):
    end = time.time() + timeout
    while not cond() and time.time() < end:
        QApplication.processEvents()
        time.sleep(0.01)
    assert cond()


def test_empty_then_ready(win, frames):
    assert win.ref_stack.currentIndex() == 0
    assert not win.btn_run.isEnabled() and not win.slider_brush.isEnabled()
    _add(win, frames)
    assert win.ref_stack.currentIndex() == 1
    assert win.btn_run.isEnabled() and win.slider_brush.isEnabled()
    assert "3" in win.lbl_status.full_text()


def test_unreadable_reference_is_shown_and_recoverable(win, frames, tmp_path):
    bad = tmp_path / "abime.tif"
    bad.write_bytes(b"pas une image")
    _add(win, [str(bad)])
    assert win.lbl_status.property("kind") == "error" and "abime.tif" in win.lbl_status.full_text()
    assert win.ref_stack.currentIndex() == 0
    win._remove_item(win.list_lights, win._lights, win.list_lights.item(0))
    _add(win, frames)
    assert win.lbl_status.property("kind") == "info" and win.ref_stack.currentIndex() == 1


def test_clicking_current_reference_keeps_mask(win, frames):
    _add(win, frames)
    win.mask_editor.set_mask(np.full(win.mask_editor.get_mask().shape, 255, np.uint8))
    win._on_light_clicked(win.list_lights.item(win._ref_index()))
    assert win.mask_editor.get_mask().any()


def test_stack_then_stars_then_reset(win, frames):
    _add(win, frames)
    win._run()
    assert win._stacking and win.btn_stop.isEnabled() and not win.btn_run.isEnabled()
    assert not win.list_lights.isEnabled()
    _wait(lambda: not win._stacking)
    assert win.lbl_status.property("kind") == "ok", win.log.toPlainText()
    assert os.path.exists(win._last_out)
    win.btn_star.click()
    assert win.btn_star.isChecked() and win.btn_star_run.isEnabled()
    win._run_star()
    _wait(lambda: not win._star_busy)
    assert win.lbl_star_status.property("kind") == "ok", win.star_log.toPlainText()
    win._star_worker.wait(5000)
    win._worker.wait(5000)
    win._reset_workspace()
    assert not win._lights and win.ref_stack.currentIndex() == 0
    assert not win.btn_star.isChecked() and not win.btn_run.isEnabled()


def test_cancel(win, frames):
    _add(win, frames)
    win._run()
    win._on_stop()
    _wait(lambda: not win._stacking)
    assert win.btn_run.isEnabled() and not win.btn_stop.isEnabled()
    assert win.lbl_status.property("kind") == "info"


def test_segment_cannot_be_unset_by_clicking_twice(win):
    win.btn_expert.click()
    win.btn_expert.click()
    assert win.btn_expert.isChecked() and not win.log.isHidden()


@pytest.mark.parametrize("expert", [False, True])
def test_toggling_sections_keeps_window_size(win, expert):
    win.btn_expert.setChecked(expert)
    win.resize(1000, 700)
    QApplication.processEvents()
    size = win.size()
    boxes = [b for b in win.findChildren(mw.CollapsibleBox) if not b.isHidden()]
    assert len(boxes) == (6 if expert else 2)
    for box in boxes:
        for _ in range(2):   # déplier puis replier (ou l'inverse)
            box.chk.click()
            for _ in range(5):
                QApplication.processEvents()
            assert win.size() == size


def test_ctrl_z_undoes_the_mask_even_after_editing_a_field(win, frames):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest

    _add(win, frames)
    win.btn_expert.setChecked(True)   # le facteur du dégradé ciel n'est visible qu'en expert
    win.activateWindow()
    ed, spin = win.mask_editor, win.spin_top_boost
    assert not win.btn_mask_undo.isEnabled()
    spin.setFocus()
    spin.lineEdit().selectAll()
    QTest.keyClicks(spin, "1")
    value = spin.value()
    QTest.mouseClick(ed, Qt.LeftButton, Qt.NoModifier, QPoint(ed.width() // 2, ed.height() // 2))
    assert ed.get_mask().any() and win.btn_mask_undo.isEnabled()
    QTest.keyClick(QApplication.focusWidget(), Qt.Key_Z, Qt.ControlModifier)
    assert not ed.get_mask().any() and spin.value() == value
    assert not win.btn_mask_undo.isEnabled() and win.btn_mask_redo.isEnabled()
    QTest.keyClick(QApplication.focusWidget(), Qt.Key_Z, Qt.ControlModifier | Qt.ShiftModifier)
    assert ed.get_mask().any()
    win.btn_mask_undo.click()
    assert not ed.get_mask().any()


def test_sky_gradient_is_expert_only(win):
    ws = (win.chk_top_sky, win.spin_top_boost, win.chk_star_top, win.spin_star_boost)
    win.btn_expert.setChecked(True)
    assert not any(w.isHidden() for w in ws)
    win.btn_expert.setChecked(False)
    assert all(w.isHidden() for w in ws)
    assert win.chk_top_sky.isChecked() and win.spin_top_boost.value() == 0.5   # toujours appliqué


def test_long_output_path_does_not_widen_left_panel(win, monkeypatch):
    long = os.path.join(os.sep, "Volumes", "Photos_astro", "Voie_lactee_" * 8, "traitements")
    monkeypatch.setattr(mw.QFileDialog, "getExistingDirectory", lambda *a, **k: long)
    panels = [p.findChild(mw.QScrollArea).widget() for p in (win.stack_panel, win.star_panel)]
    before = [p.minimumSizeHint().width() for p in panels]
    win._browse_out()
    QApplication.processEvents()
    assert [p.minimumSizeHint().width() for p in panels] == before
    for lab in (win.edit_out, win.lbl_star_out):
        assert lab.path() == long and lab.toolTip() == long
    lab = win.edit_out
    assert lab.text() != long and lab.text().endswith("traitements")
    assert lab.fontMetrics().horizontalAdvance(lab.text()) <= lab.width()
