"""Empilement des images recalées, avec traitement IDENTIQUE pour le ciel et l'avant-plan.

- Ciel : pixels recalés sur la référence (warp), pondérés par leur validité (bords).
- Avant-plan : pixels bruts non recalés (il reste fixe), poids 1.
- Le même chemin de calcul s'applique aux deux : moyenne, puis rejet sigma (passe 2)
  ou rejet robuste (MAD) sur TOUS les pixels. Le masque exclut aussi du ciel les
  pixels dont la source appartient à l'avant-plan.

Le débruitage post-empilement est fait dans pipeline.py, sur l'image entière.
"""
from __future__ import annotations

import numpy as np

from .stars import warp_to_ref_valid_band


def feather(mask_u8: np.ndarray, sigma: float) -> np.ndarray:
    """Masque uint8 (255 = avant-plan) -> float32 0..1 adouci (bords en dégradé)."""
    import cv2

    m = mask_u8.astype(np.float32) / 255.0
    k = int(max(3, round(sigma))) | 1
    return cv2.GaussianBlur(m, (k, k), sigma)


def _clean_weight(fg_full, transform, size, r0, r1, val):
    """Retire du poids les pixels dont la source appartient à l'avant-plan."""
    if fg_full is None or transform is None:
        return val
    fg_src, _ = warp_to_ref_valid_band(fg_full, transform, size, r0, r1)
    return val * (1.0 - np.clip(fg_src, 0.0, 1.0))


STACK_BAND_BYTES = 1_500_000_000  # mémoire de travail visée par bande de lignes
_ROW_ARRAYS = 12  # tableaux (bande, w, 3) float32 simultanés en mode sigma


def _band_plan(h: int, w: int, n: int, mode: str, budget: int, reuse: bool = False) -> tuple[int, int]:
    """Hauteur de bande et nombre de bandes pour rester sous `budget` octets."""
    if mode == "robust":
        factor = max(_ROW_ARRAYS, n + 8)
    elif reuse:
        factor = max(_ROW_ARRAYS, 2 * n + 8)
    else:
        factor = _ROW_ARRAYS
    per_row = max(1, w * 3 * 4 * factor)
    bh = max(1, min(h, budget // per_row))
    nb = -(-h // bh)
    bh = -(-h // nb)
    return bh, nb


def stack_frames(
    get_frame,
    transforms: list,
    fg_w: np.ndarray,
    mode: str = "sigma",
    kappa: float = 2.5,
    progress_cb=None,
    band_bytes: int | None = None,
    fast: bool = False,
) -> np.ndarray:
    """Empile les images, par bandes de lignes pour borner la mémoire.

    get_frame(i) -> image float32 HxWx3 calibrée (i dans [0, n[).
    transforms[i] -> matrice 2x3/3x3, tuple ("remap", mx, my), ou None (référence).
    fg_w : float32 HxW, 1.0 = avant-plan (fixe), 0.0 = ciel (recalé).
    fast : mode « Rapide » — sigma : les poses recalées de la passe 1 sont gardées en
           mémoire au lieu d'être recalculées en passe 2 (même résultat).
    Retourne l'image float32 HxWx3 (0..65535).
    """
    h, w = fg_w.shape
    n = len(transforms)
    reuse = fast and mode == "sigma"
    bh, nb = _band_plan(h, w, n, mode, band_bytes or STACK_BAND_BYTES, reuse=reuse)
    out = np.empty((h, w, 3), np.float32)
    for k in range(nb):
        r0, r1 = k * bh, min(h, (k + 1) * bh)

        def cb(stage, i, msg, _k=k):
            if progress_cb:
                tag = f" [bande {_k + 1}/{nb}]" if nb > 1 else ""
                progress_cb(stage, i, n, msg + tag)

        out[r0:r1] = _stack_rows(
            get_frame, transforms, fg_w[r0:r1], (w, h), r0, r1, mode, kappa, cb, fast, fg_full=fg_w
        )
    return out


def _frame_samples(get_frame, transforms, i, size, r0, r1, fg3, fg_full=None):
    """Échantillon de la pose i pour les lignes [r0, r1).

    Ciel : pixel recalé (warp), pondéré par sa validité et son masque source.
    Avant-plan : pixel brut non recalé, poids 1.
    Au bord du masque, les deux se mélangent, normalisés par le poids total.
    Retourne (échantillon HxWx3, poids HxWx1, bande brute HxWx3).
    """
    w, h = size
    img = np.asarray(get_frame(i), dtype=np.float32)
    if img.shape[:2] != (h, w):
        raise ValueError(f"Image {i} : taille {img.shape[:2]} différente de la référence {(h, w)}.")
    wimg, val = warp_to_ref_valid_band(img, transforms[i], size, r0, r1)
    val = _clean_weight(fg_full, transforms[i], size, r0, r1, val)
    img_b = img[r0:r1]
    sky3 = 1.0 - fg3
    wsky = sky3 * val[..., None]
    den = wsky + fg3
    samp = (wimg * wsky + img_b * fg3) / np.maximum(den, 1e-6)
    return samp.astype(np.float32), den.astype(np.float32), img_b


def _stack_rows(get_frame, transforms, fg_b, size, r0, r1, mode, kappa, cb, fast=False, fg_full=None):
    """Empile les lignes [r0, r1) : même moyenne et même rejet pour ciel et avant-plan."""
    w, h = size
    bh = r1 - r0
    n = len(transforms)
    fg3 = fg_b[..., None]
    if mode == "robust":
        return _stack_robust_rows(get_frame, transforms, size, r0, r1, fg3, kappa, cb, fg_full=fg_full)

    reuse = fast and mode == "sigma"
    if reuse:
        sbuf = np.empty((n, bh, w, 3), np.float32)
        dbuf = np.empty((n, bh, w, 1), np.float32)

    acc = np.zeros((bh, w, 3), np.float32)
    acc2 = np.zeros((bh, w, 3), np.float32)
    cnt = np.zeros((bh, w, 1), np.float32)
    ref_img = None
    for i in range(n):
        s, d, img_b = _frame_samples(get_frame, transforms, i, size, r0, r1, fg3, fg_full)
        if reuse:
            sbuf[i] = s
            dbuf[i] = d
        if i == 0:
            ref_img = img_b.copy()  # la référence couvre tout le canevas
        acc += s * d
        acc2 += s * s * d
        cnt += d
        cb(2, i, f"Statistiques {i + 1}/{n}")

    safe = cnt > 0
    cnt_safe = np.maximum(cnt, 1e-6)
    mean = np.where(safe, acc / cnt_safe, 0.0).astype(np.float32)
    var = np.where(safe, np.maximum(acc2 / cnt_safe - mean ** 2, 0.0), 0.0).astype(np.float32)
    std = np.sqrt(var)
    del acc2
    fallback = np.where(safe, mean, ref_img if ref_img is not None else 0.0)
    if mode != "sigma":
        return fallback.astype(np.float32)

    lim = kappa * std
    acc3 = np.zeros((bh, w, 3), np.float32)
    cnt3 = np.zeros((bh, w, 1), np.float32)
    for i in range(n):
        if reuse:
            s, d = sbuf[i], dbuf[i]
        else:
            s, d, _ = _frame_samples(get_frame, transforms, i, size, r0, r1, fg3, fg_full)
        valid = (np.abs(s - mean) <= lim).all(axis=2, keepdims=True) & safe & (d > 0.5)
        wv = valid * d
        acc3 += s * wv
        cnt3 += wv
        cb(3, i, f"Sigma clipping {i + 1}/{n}")
    if reuse:
        del sbuf, dbuf
    return np.where(cnt3 > 0, acc3 / np.maximum(cnt3, 1e-6), fallback).astype(np.float32)


def _stack_robust_rows(get_frame, transforms, size, r0, r1, fg3, kappa, cb, fg_full=None):
    """Rejet centré sur la médiane (MAD), appliqué à tous les pixels, ciel et avant-plan."""
    w, h = size
    bh = r1 - r0
    n = len(transforms)
    buf = np.empty((n, bh, w, 3), np.float32)
    val = np.zeros((n, bh, w), bool)
    for i in range(n):
        s, d, _ = _frame_samples(get_frame, transforms, i, size, r0, r1, fg3, fg_full)
        buf[i] = s
        val[i] = d[..., 0] > 0.5
        cb(2, i, f"Statistiques {i + 1}/{n}")

    import warnings

    out = np.empty((bh, w, 3), np.float32)
    for c in range(3):
        X = np.where(val, buf[..., c], np.nan)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            med = np.nanmedian(X, axis=0)
            mad = np.nanmedian(np.abs(X - med), axis=0) * 1.4826 + 1e-3
        ok = val & (np.abs(buf[..., c] - med) <= kappa * mad)
        k = ok.sum(0)
        mean_ok = (buf[..., c] * ok).sum(0) / np.maximum(k, 1)
        has = np.isfinite(med)
        out[..., c] = np.where(k > 0, mean_ok, np.where(has, med, buf[0][..., c]))
        cb(3, c, f"Rejet robuste — canal {c + 1}/3")
    return out