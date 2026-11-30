"""Empilement des images recalées, avec séparation ciel / avant-plan.

- La zone de ciel (1 - masque) est empilée à partir des images RECALÉES sur la référence.
- L'avant-plan (masque peint) est empilé SANS recalage : il reste fixe et net.
  v1.3.0 : rejet sigma sur l'avant-plan (fg_clip) : les intrus (avion, satellite, luciole,
  pixel chaud) sont exclus avant la moyenne. Actif en mode sigma uniquement.
- Le raccord est adouci par un masque "feathered" (flou gaussien sur le bord du masque).

Chaque frame recalée est pondérée par son masque de validité (les pixels hors de l'image
source après warp ne comptent pas). Là où aucune frame ne couvre, on retombe sur la référence.
"""
from __future__ import annotations

import warnings

import numpy as np

from .stars import warp_to_ref_valid_band


def feather(mask_u8: np.ndarray, sigma: float) -> np.ndarray:
    """Masque uint8 (255 = avant-plan) -> float32 0..1 adouci (bords en dégradé)."""
    import cv2

    m = mask_u8.astype(np.float32) / 255.0
    k = int(max(3, round(sigma))) | 1
    return cv2.GaussianBlur(m, (k, k), sigma)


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
    fg_clip: bool = True,
) -> np.ndarray:
    """Empile les images, par bandes de lignes pour borner la mémoire.

    get_frame(i) -> image float32 HxWx3 calibrée (i dans [0, n[).
    transforms[i] -> matrice 2x3/3x3 forward frame->référence, tuple ("remap", mx, my), ou None.
    fg_w : float32 HxW, 1.0 = avant-plan (fixe), 0.0 = ciel (recalé).
    fg_clip : rejet sigma de l'avant-plan (mode sigma seulement).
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

        out[r0:r1] = _stack_rows(get_frame, transforms, fg_w[r0:r1], (w, h), r0, r1, mode, kappa, cb,
                                 fast, fg_clip)
    return out


def _stack_rows(get_frame, transforms, fg_b, size, r0, r1, mode, kappa, cb, fast=False, fg_clip=True):
    """Empile les lignes [r0, r1) de la référence."""
    w, h = size
    bh = r1 - r0
    n = len(transforms)
    sky3 = (1.0 - fg_b)[..., None]
    fg3 = fg_b[..., None]
    reuse = fast and mode == "sigma"
    clip_fg = fg_clip and mode == "sigma"

    if mode == "robust":
        return _stack_robust_rows(get_frame, transforms, fg_b, size, r0, r1, kappa, cb)

    if reuse:
        wbuf = np.empty((n, bh, w, 3), np.float32)
        vbuf = np.empty((n, bh, w), np.float32)

    # --- passe 1 : statistiques ciel (poids de validité) et avant-plan ---
    acc = np.zeros((bh, w, 3), np.float32)
    acc2 = np.zeros((bh, w, 3), np.float32)
    cnt = np.zeros((bh, w, 1), np.float32)
    fg_acc = np.zeros((bh, w, 3), np.float32)
    fg_acc2 = np.zeros((bh, w, 3), np.float32)
    fg_cnt = np.zeros((bh, w, 1), np.float32)
    ref_img = None

    for i in range(n):
        img = np.asarray(get_frame(i), dtype=np.float32)
        if img.shape[:2] != (h, w):
            raise ValueError(
                f"Image {i} : taille {img.shape[:2]} différente de la référence {(h, w)} "
                "(le redimensionnement automatique a échoué)."
            )
        wimg, val = warp_to_ref_valid_band(img, transforms[i], size, r0, r1)
        if reuse:
            wbuf[i] = wimg
            vbuf[i] = val
        v3 = val[..., None]
        if i == 0:
            ref_img = img[r0:r1].copy()  # la référence couvre tout le canevas, jamais warpée
        if fast:
            wt = sky3 * v3
            acc += wimg * wt
            acc2 += wimg * wimg * wt
            cnt += wt
        else:
            acc += wimg * sky3 * v3
            acc2 += (wimg * wimg) * sky3 * v3
            cnt += sky3 * v3
        f = img[r0:r1]
        fg_acc += f * fg3
        fg_acc2 += f * f * fg3
        fg_cnt += fg3
        cb(2, i, f"Statistiques ciel {i + 1}/{n}")

    safe = cnt > 0
    cnt_safe = np.maximum(cnt, 1e-6)
    mean = np.where(safe, acc / cnt_safe, 0.0).astype(np.float32)
    var = np.where(safe, np.maximum(acc2 / cnt_safe - mean ** 2, 0.0), 0.0).astype(np.float32)
    std = np.sqrt(var)
    del acc2

    # moyenne et écart-type de l'avant-plan (fixe : pas de recalage)
    fg_cnt_safe = np.maximum(fg_cnt, 1e-6)
    fg_mean = np.where(fg_cnt > 0, fg_acc / fg_cnt_safe, 0.0).astype(np.float32)
    if clip_fg:
        fg_var = np.maximum(fg_acc2 / fg_cnt_safe - fg_mean ** 2, 0.0)
        fg_lim = (kappa * np.sqrt(fg_var) + 1e-3).astype(np.float32)
        fgk_acc = np.zeros((bh, w, 3), np.float32)
        fgk_cnt = np.zeros((bh, w, 1), np.float32)
    del fg_acc2

    # --- passe 2 : sigma clipping dans le ciel et dans l'avant-plan ---
    if mode == "sigma":
        acc3 = np.zeros_like(acc)
        cnt3 = np.zeros((bh, w, 1), np.float32)
        lim = kappa * std
        for i in range(n):
            need_img = clip_fg or not reuse
            img = np.asarray(get_frame(i), dtype=np.float32) if need_img else None
            if img is not None and img.shape[:2] != (h, w):
                raise ValueError(f"Image {i} : taille {img.shape[:2]} != référence {(h, w)}")
            if reuse:
                wimg, val = wbuf[i], vbuf[i]
            else:
                wimg, val = warp_to_ref_valid_band(img, transforms[i], size, r0, r1)
            valid = (np.abs(wimg - mean) <= lim).all(axis=2, keepdims=True) & safe & (val[..., None] > 0.5)
            if fast:
                vs = valid * sky3
                acc3 += wimg * vs
                cnt3 += vs
            else:
                acc3 += wimg * valid * sky3
                cnt3 += valid * sky3
            if clip_fg:
                f = img[r0:r1]
                keep = (np.abs(f - fg_mean) <= fg_lim).all(axis=2, keepdims=True) * fg3
                fgk_acc += f * keep
                fgk_cnt += keep
            cb(3, i, f"Sigma clipping {i + 1}/{n}")
        if reuse:
            del wbuf, vbuf
        fallback = np.where(safe, mean, ref_img if ref_img is not None else 0.0)
        sky_img = np.where(cnt3 > 0, acc3 / np.maximum(cnt3, 1e-6), fallback)
    else:
        sky_img = np.where(safe, mean, ref_img if ref_img is not None else 0.0)

    # avant-plan : moyenne des poses conservées ; repli sur la moyenne simple si trop peu de poses
    if clip_fg:
        fg_img = np.where(fgk_cnt >= min(3, n), fgk_acc / np.maximum(fgk_cnt, 1e-6), fg_mean)
    else:
        fg_img = fg_mean

    return sky_img * sky3 + fg_img * fg3


def _stack_robust_rows(get_frame, transforms, fg_b, size, r0, r1, kappa, cb):
    """Rejet centré sur la MÉDIANE (MAD) pour les lignes [r0, r1), puis moyenne des valeurs conservées."""
    w, h = size
    bh = r1 - r0
    n = len(transforms)
    sky2 = (1.0 - fg_b) > 0.5
    buf = np.empty((n, bh, w, 3), np.float32)
    val = np.zeros((n, bh, w), bool)
    fg_acc = np.zeros((bh, w, 3), np.float32)
    fg_cnt = np.zeros((bh, w, 1), np.float32)
    fg3 = fg_b[..., None]
    for i in range(n):
        img = np.asarray(get_frame(i), dtype=np.float32)
        if img.shape[:2] != (h, w):
            raise ValueError(f"Image {i} : taille {img.shape[:2]} différente de la référence {(h, w)}.")
        wimg, v = warp_to_ref_valid_band(img, transforms[i], size, r0, r1)
        buf[i] = wimg
        val[i] = (v > 0.5) & sky2
        fg_acc += img[r0:r1] * fg3
        fg_cnt += fg3
        cb(2, i, f"Statistiques ciel {i + 1}/{n}")
    fg_img = np.where(fg_cnt > 0, fg_acc / np.maximum(fg_cnt, 1e-6), 0.0)

    sky_img = np.zeros((bh, w, 3), np.float32)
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
        sky_img[..., c] = np.where(k > 0, mean_ok, np.where(has, med, buf[0][..., c]))
        cb(3, c, f"Rejet robuste du ciel — canal {c + 1}/3")
    return sky_img * (1.0 - fg3) + fg_img * fg3
