"""Images illisibles : ignorées et signalées, l'empilement continue."""
import os
import sys

import numpy as np
import pytest
import tifffile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from astrostack.pipeline import CancelledError, run_pipeline  # noqa: E402
from test_ui_states import _add, _wait, frames, win  # noqa: E402,F401


@pytest.fixture
def bad(tmp_path):
    def make(name="abime.tif"):
        p = tmp_path / name
        p.write_bytes(b"pas une image")
        return str(p)
    return make


def _run(lights, **kw):
    log, meta = [], {}
    out = run_pipeline(lights, refine_ecc=False, refine_local=False, meta_out=meta,
                       progress_cb=lambda s, i, n, m: log.append(m), **kw)
    return out, "\n".join(log), meta["skipped"]


@pytest.mark.parametrize("mode", ["sigma", "mean", "robust"])
@pytest.mark.parametrize("pos", [0, 1, 3])
def test_bad_light_gives_same_result_as_without_it(frames, bad, mode, pos):  # noqa: F811
    b = bad()
    lights = frames[:pos] + [b] + frames[pos:]
    ref = lights.index(frames[1])
    out, log, skipped = _run(lights, ref_index=ref, mode=mode)
    expected, _, none = _run(frames, ref_index=1, mode=mode)
    assert np.array_equal(out, expected)
    assert skipped == [b] and none == []
    assert log.count("illisible, fichier ignoré : abime.tif") == 1 and "3 image(s) empilée(s) sur 4" in log


def test_bad_reference_is_replaced(frames, bad):  # noqa: F811
    lights = [frames[0], bad(), frames[1], frames[2]]
    out, log, skipped = _run(lights, ref_index=1)
    assert np.array_equal(out, _run(frames, ref_index=0)[0])
    assert skipped == [lights[1]] and "Nouvelle référence : IMG_0.tif" in log


def test_bad_raw_missing_file_and_several_threads(frames, bad, tmp_path):  # noqa: F811
    extra = [bad("casse.CR2"), str(tmp_path / "absent.tif"), bad("vide.png")]
    out, _, skipped = _run(extra[:1] + frames[:2] + extra[1:] + frames[2:], ref_index=1, load_threads=3)
    assert np.array_equal(out, _run(frames, ref_index=0)[0])
    assert sorted(skipped) == sorted(extra)


def test_bad_calibration_files(frames, bad, tmp_path):  # noqa: F811
    good = str(tmp_path / "dark.tif")
    tifffile.imwrite(good, np.full((240, 360, 3), 300, np.uint16))
    b = bad()
    out, log, skipped = _run(frames, darks=[b, good], load_threads=2)
    assert np.array_equal(out, _run(frames, darks=[good])[0]) and skipped == [b]
    assert "Dark illisible" in log
    out, log, _ = _run(frames, flats=[b])
    assert np.array_equal(out, _run(frames)[0]) and "Aucun fichier flat lisible" in log


def test_no_readable_light_is_an_error(bad):
    with pytest.raises(RuntimeError, match="Aucune des images"):
        _run([bad("a.tif"), bad("b.CR2")])


def test_cancel_still_works_while_skipping(frames, bad):  # noqa: F811
    with pytest.raises(CancelledError):
        _run([bad()] + frames, should_cancel=lambda: True)


def test_ui_skips_bad_reference_and_reports(win, frames, bad):  # noqa: F811
    lights = [frames[0], frames[1], bad(), frames[2]]   # l'image du milieu est illisible
    _add(win, lights)
    assert win.mask_editor.has_image() and win._ref_index() == 1
    assert win.lbl_status.property("kind") == "info"
    assert "abime.tif" in win.log.toPlainText()
    win._run()
    _wait(lambda: not win._stacking)
    assert win.lbl_status.property("kind") == "ok", win.log.toPlainText()
    assert "1 fichier(s) illisible(s)" in win.lbl_status.full_text()
    assert os.path.exists(win._last_out)


def test_ui_reports_image_found_bad_while_stacking(win, frames, bad):  # noqa: F811
    b = bad()
    _add(win, frames + [b])   # référence = frames[2], lisible
    assert b not in win._bad_lights
    win._run()
    _wait(lambda: not win._stacking)
    assert b in win._bad_lights and win.lbl_status.property("kind") == "ok"
    win._on_light_clicked(win.list_lights.item(3))   # clic : nouvel essai, puis repli
    assert win._ref_index() == 2 and win.mask_editor.has_image()


def test_bayer_path_skips_bad_raws(tmp_path, frames, bad, monkeypatch):  # noqa: F811
    """Chemin « tout RAW », avec un faux décodeur : .CR2 = TIFF renommé."""
    from astrostack import pipeline, rawio

    def bayer(p):
        return tifffile.imread(p)[..., 0], np.zeros((2, 2), int), np.zeros(4, np.float32), 65535

    seen = []

    def light(p, dark, bias, flat, **kw):
        seen.append(float(dark[0].mean()))
        return tifffile.imread(p)

    monkeypatch.setattr(pipeline, "load_bayer", bayer)
    monkeypatch.setattr(rawio, "load_bayer", bayer)
    monkeypatch.setattr(pipeline, "load_raw_calibrated_bayer", light)
    raws = []
    for f in frames:
        raws.append(f.replace(".tif", ".CR2"))
        os.rename(f, raws[-1])
    dark = str(tmp_path / "dark.CR2")
    tifffile.imwrite(dark, np.full((240, 360, 3), 300, np.uint16))
    b_ref, b_dark = bad("ref.CR2"), bad("dark_abime.CR2")
    out, log, skipped = _run([b_ref] + raws, ref_index=0, darks=[b_dark, dark])
    assert out.shape == (240, 360, 3) and sorted(skipped) == sorted([b_ref, b_dark])
    assert set(seen) == {300.0}   # moyenne sur le seul dark lisible
    assert "Nouvelle référence : IMG_0.CR2" in log
