"""Pinceau qui s'arrête aux bords : scènes synthétiques, puis l'éditeur Qt."""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from astrostack.smartbrush import EdgeMap, SmartStroke, dab_centers  # noqa: E402

H, W, RIDGE = 240, 361, 120   # largeur impaire : pas d'alignement implicite des lignes


def scene(ridge=True):
    """Ciel en dégradé, étoiles et bruit ; sol sombre sous la crête."""
    rng = np.random.default_rng(0)
    lum = np.repeat(np.linspace(70, 130, H)[:, None], W, 1)
    for _ in range(80):
        y, x = rng.integers(2, H - 2), rng.integers(2, W - 2)
        lum[y - 1:y + 2, x - 1:x + 2] = 240
    if ridge:
        lum[RIDGE:] = 20
    img = lum[..., None] + rng.normal(0, 8, (H, W, 3))
    return np.clip(img, 0, 255).astype(np.uint8)


def paint(img, points, r):
    s, out, last = SmartStroke(EdgeMap(img)), np.zeros(img.shape[:2], bool), None
    for p in points:
        for c in dab_centers(last, p, r):
            hit = s.dab(*c, r)
            if hit is not None:
                out[hit[0], hit[1]] |= hit[2]
        last = p
    return out


def test_foreground_stroke_does_not_spill_over_the_ridge():
    m = paint(scene(), [(60, 135), (300, 135)], 40)
    assert m[:RIDGE - 2].sum() == 0
    assert m[RIDGE + 2:RIDGE + 40, 60:300].all()


def test_stroke_stays_on_its_side_when_the_cursor_crosses():
    m = paint(scene(), [(180, 200), (180, 20)], 20)
    assert m[:RIDGE - 2].sum() == 0 and m[RIDGE + 2:200, 180].all()
    m = paint(scene(), [(180, 20), (180, 220)], 20)
    assert m[RIDGE + 2:].sum() == 0 and m[20:RIDGE - 2, 180].all()


def test_gradient_and_stars_are_not_edges():
    m = paint(scene(ridge=False), [(180, 120)], 60)
    yy, xx = np.ogrid[:H, :W]
    assert np.array_equal(m, (xx - 180) ** 2 + (yy - 120) ** 2 <= 3600)


def test_thin_overlap_with_the_sky_is_still_cut():
    # le ciel n'occupe qu'un mince croissant du disque
    m = paint(scene(), [(180, RIDGE + 36)], 40)
    assert m[:RIDGE - 2].sum() == 0


def test_flat_image_and_strokes_outside_the_frame():
    flat = np.full((50, 60, 3), 90, np.uint8)
    assert paint(flat, [(30, 25)], 10).any()
    m = paint(scene(), [(180, 200), (180, 400), (180, 236), (-200, -200), (3, 3)], 10)
    assert m[230, 180] and m[3, 3]


@pytest.fixture
def editor():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets", exc_type=ImportError)
    from PySide6.QtWidgets import QApplication
    from astrostack.maskwidget import MaskEditor
    from astrostack.preview import u8_rgb_to_qimage

    app = QApplication.instance() or QApplication([])
    e = MaskEditor()
    e._app = app
    e.set_image(u8_rgb_to_qimage(scene()))
    e.setFixedSize(W, H)
    e.brush_size = 60
    return e


def drag(e, a, b):
    from PySide6.QtCore import QEvent, QPointF, Qt
    from PySide6.QtGui import QMouseEvent

    def ev(kind, p, buttons):
        return QMouseEvent(kind, QPointF(*p), QPointF(*p), Qt.LeftButton, buttons, Qt.NoModifier)

    e.mousePressEvent(ev(QEvent.MouseButtonPress, a, Qt.LeftButton))
    e.mouseMoveEvent(ev(QEvent.MouseMove, b, Qt.LeftButton))
    e.mouseReleaseEvent(ev(QEvent.MouseButtonRelease, b, Qt.NoButton))


def test_editor_paints_erases_and_can_ignore_edges(editor):
    drag(editor, (60, 135), (300, 135))      # un seul déplacement rapide : pas de trous
    m = editor.get_mask()
    assert m[:RIDGE - 2].sum() == 0 and m[RIDGE + 2:150, 60:300].all()
    editor.follow_edges = False
    drag(editor, (60, 135), (300, 135))
    assert editor.get_mask()[110, 60:300].all()
    editor.follow_edges = True
    editor.erase = True
    drag(editor, (30, 100), (330, 100))      # la gomme côté ciel ne mord pas sur le sol
    m = editor.get_mask()
    assert m[:RIDGE - 2].sum() == 0 and m[RIDGE + 2:150, 60:300].all()
    editor.paint_fit, editor.erase = True, False
    drag(editor, (60, 100), (300, 100))
    f = editor.get_fit_mask()
    assert f[RIDGE + 2:].sum() == 0 and f[80:RIDGE - 2, 60:300].all()


def test_undo_redo_covers_strokes_buttons_and_pl_zone(editor):
    states = [editor.get_mask()]
    drag(editor, (60, 135), (300, 135))
    states.append(editor.get_mask())
    editor.invert_mask()
    states.append(editor.get_mask())
    editor.clear_mask()
    states.append(editor.get_mask())
    editor.set_mask(np.full((H, W), 255, np.uint8), undoable=True)   # masque ML
    states.append(editor.get_mask())
    for want in reversed(states[:-1]):
        editor.undo()
        assert np.array_equal(editor.get_mask(), want)
    assert not editor.can_undo()
    for want in states[1:]:
        editor.redo()
        assert np.array_equal(editor.get_mask(), want)
    assert not editor.can_redo()
    editor.paint_fit = True
    drag(editor, (60, 60), (200, 60))
    editor.undo()
    assert editor.get_fit_mask() is None and np.array_equal(editor.get_mask(), states[-1])
    drag(editor, (60, 60), (200, 60))        # une nouvelle action oublie ce qui était annulé
    assert not editor.can_redo()


def test_history_ignores_no_ops_is_bounded_and_resets_with_the_image(editor):
    from astrostack.maskwidget import UNDO_LEVELS

    editor.clear_mask()
    editor.erase = True
    drag(editor, (60, 60), (200, 60))        # gomme sur du vide : rien à annuler
    assert not editor.can_undo()
    for _ in range(UNDO_LEVELS + 5):
        editor.invert_mask()
    assert len(editor._undo) == UNDO_LEVELS
    editor.set_image(editor.image())
    assert not editor.can_undo() and not editor.can_redo()
