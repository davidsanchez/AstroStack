"""La mémoire de l'empilement ne doit pas dépendre du nombre d'images (300 JPEG de 15 Mpx)."""
import cv2
import numpy as np
import pytest

from astrostack import pipeline, rawio
from astrostack.memory import available_memory, is_memory_error
from astrostack.stacker import stack_frames
from astrostack.stars import TpsWarp, _local_tps_warp, warp_to_ref_valid, warp_to_ref_valid_band


def _tps(full_wh=(300, 200), det=(100, 150), s=0.5):
    rng = np.random.default_rng(0)
    src = np.column_stack([rng.uniform(0, det[1], 60), rng.uniform(0, det[0], 60)])
    dst = src + np.column_stack([np.sin(src[:, 1] / 30), np.cos(src[:, 0] / 40)])
    return _local_tps_warp(det, src, dst, s, full_wh)


def test_tps_warp_stays_small_at_full_resolution():
    warp = _tps(full_wh=(4752, 3168), det=(1067, 1600), s=1600 / 4752)
    assert isinstance(warp, TpsWarp)
    assert warp.nbytes < 1_000_000
    mx, my = warp.maps()
    assert mx.shape == my.shape == (3168, 4752) and mx.dtype == np.float32


def test_tps_warp_equals_explicit_maps():
    warp = _tps()
    img = (np.random.default_rng(1).random((200, 300, 3)) * 60000).astype(np.float32)
    maps = ("remap", *warp.maps())
    assert np.array_equal(warp_to_ref_valid(img, warp, (300, 200))[0], warp_to_ref_valid(img, maps, (300, 200))[0])
    band, _ = warp_to_ref_valid_band(img, warp, (300, 200), 40, 90)
    assert np.array_equal(band, warp_to_ref_valid_band(img, maps, (300, 200), 40, 90)[0])


@pytest.mark.parametrize("mode, fast, reads", [("mean", False, 1), ("sigma", False, 2), ("sigma", True, 2)])
def test_each_frame_is_read_at_most_twice_with_little_memory(mode, fast, reads):
    rng = np.random.default_rng(2)
    frames = [(rng.random((40, 30, 3)) * 60000).astype(np.float32) for _ in range(6)]
    calls = [0] * 6

    def get(i):
        calls[i] += 1
        return frames[i]

    stack_frames(get, [None] * 6, np.zeros((40, 30), np.float32), mode=mode, band_bytes=5000, fast=fast)
    assert calls == [reads] * 6


def test_uncovered_pixels_use_the_first_frame():
    frames = [np.full((10, 12, 3), v, np.float32) for v in (100.0, 200.0)]
    shift = np.array([[1, 0, 4.0], [0, 1, 0]], np.float64)
    for mode in ("mean", "sigma"):
        out = stack_frames(lambda i: frames[i], [shift, shift], np.zeros((10, 12), np.float32), mode=mode)
        assert (out[:, :3] == 100.0).all()


def test_cache_budget_follows_available_memory():
    shape = (3168, 4752)
    assert pipeline.cache_budget(shape, 2, 2_000_000_000) == 0
    assert 0 < pipeline.cache_budget(shape, 2, 6_000_000_000) < 6_000_000_000 / 2
    assert pipeline.cache_budget(shape, 2, 64_000_000_000) == pipeline.CACHE_MAX_BYTES
    assert pipeline.cache_budget(shape, 2, None) == pipeline.CACHE_DEFAULT_BYTES
    assert available_memory() is None or available_memory() > 0


def test_pack_frame_is_lossless():
    whole = np.arange(12, dtype=np.float32).reshape(2, 2, 3)
    assert pipeline.pack_frame(whole).dtype == np.uint16
    frac = whole + 0.25
    assert pipeline.pack_frame(frac) is frac


def test_jpeg_decoding_table_matches_formula():
    v = np.arange(256, dtype=np.uint8)
    expected = (rawio.srgb_to_linear(v.astype(np.float32) / 255.0) * 65535.0).astype(np.uint16)
    assert np.array_equal(rawio._SRGB8_TO_LINEAR16[v], expected)


def _write_lights(tmp_path, n=5):
    paths = []
    for i in range(n):
        p = tmp_path / f"l{i}.png"
        cv2.imwrite(str(p), np.random.default_rng(i).integers(0, 255, (60, 80, 3), dtype=np.uint8))
        paths.append(str(p))
    return paths


def test_result_does_not_depend_on_the_cache(tmp_path, monkeypatch):
    paths = _write_lights(tmp_path)
    results = []
    for avail in (0, 64_000_000_000):
        monkeypatch.setattr(pipeline, "available_memory", lambda a=avail: a)
        results.append(pipeline.run_pipeline(paths, ref_index=2))
    assert np.array_equal(*results)


def test_out_of_memory_is_not_reported_as_an_unreadable_image(tmp_path, monkeypatch):
    paths = _write_lights(tmp_path)
    real = pipeline.load_image_linear

    def load(path, **kw):
        if path == paths[3]:
            raise cv2.error("OpenCV: (-4:Insufficient memory) Failed to allocate 1 bytes")
        return real(path, **kw)

    monkeypatch.setattr(pipeline, "load_image_linear", load)
    with pytest.raises(cv2.error) as err:
        pipeline.run_pipeline(paths, ref_index=0)
    assert is_memory_error(err.value)
