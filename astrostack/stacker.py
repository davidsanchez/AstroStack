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

from .stars import expand_transform, warp_to_ref_valid_band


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


STACK_BAND_BYTES = 1_500_000_000  # mémoire de travail visée (mode robust, poses gardées en mode Rapide)
TILE_BYTES = 300_000_000  # tableaux temporaires d'une tranche de lignes (moyenne, sigma)
_ROW_ARRAYS = 12  # tableaux (lignes, w, 3) float32 simultanés
STACK_PLANES = 10  # plans HxW float32 gardés pendant tout l'empilement en mode sigma


def _split_rows(h: int, w: int, factor: int, budget: int) -> list[tuple[int, int]]:
    """Découpe [0, h) en tranches de lignes tenant dans `budget` (factor = tableaux HxWx3 float32)."""
    bh = max(1, min(h, budget // max(1, w * 3 * 4 * factor)))
    nb = -(-h // bh)
    bh = -(-h // nb)
    return [(r, min(h, r + bh)) for r in range(0, h, bh)]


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
    """Empile les images avec une mémoire bornée, quel que soit leur nombre.

    get_frame(i) -> image float32 HxWx3 calibrée (i dans [0, n[).
    transforms[i] -> matrice 2x3/3x3, TpsWarp, tuple ("remap", mx, my), ou None (référence).
    fg_w : float32 HxW, 1.0 = avant-plan (fixe), 0.0 = ciel (recalé).
    fast : mode « Rapide » — sigma : les poses recalées de la passe 1 sont gardées en mémoire au
           lieu d'être recalculées en passe 2, si elles tiennent dans band_bytes (même résultat).
    Moyenne : chaque image est lue une fois ; sigma : deux fois. Le mode robust a besoin de toutes
    les poses à la fois : il procède par bandes et relit les images à chaque bande.
    Retourne l'image float32 HxWx3 (0..65535).
    """
    h, w = fg_w.shape
    n = len(transforms)
    budget = band_bytes or STACK_BAND_BYTES

    def cb(stage, i, msg):
        if progress_cb:
            progress_cb(stage, i, n, msg)

    if mode != "robust":
        return _stack_mean_sigma(get_frame, transforms, fg_w, mode, kappa, cb, budget, fast)

    bands = _split_rows(h, w, max(_ROW_ARRAYS, n + 8), budget)
    out = np.empty((h, w, 3), np.float32)
    for k, (r0, r1) in enumerate(bands):
        tag = f" [bande {k + 1}/{len(bands)}]" if len(bands) > 1 else ""
        out[r0:r1] = _stack_robust_rows(
            get_frame, transforms, (w, h), r0, r1, fg_w[r0:r1][..., None], kappa,
            lambda stage, i, msg, _t=tag: cb(stage, i, msg + _t), fg_full=fg_w,
        )
    return out


def _load_checked(get_frame, i, h, w):
    img = np.asarray(get_frame(i), dtype=np.float32)
    if img.shape[:2] != (h, w):
        raise ValueError(f"Image {i} : taille {img.shape[:2]} différente de la référence {(h, w)}.")
    return img


def _frame_samples(img, transform, size, r0, r1, fg3, fg_full=None):
    """Échantillon d'une pose pour les lignes [r0, r1).

    Ciel : pixel recalé (warp), pondéré par sa validité et son masque source.
    Avant-plan : pixel brut non recalé, poids 1.
    Au bord du masque, les deux se mélangent, normalisés par le poids total.
    Retourne (échantillon HxWx3, poids HxWx1).
    """
    wimg, val = warp_to_ref_valid_band(img, transform, size, r0, r1)
    val = _clean_weight(fg_full, transform, size, r0, r1, val)
    wsky = (1.0 - fg3) * val[..., None]
    den = wsky + fg3
    samp = (wimg * wsky + img[r0:r1] * fg3) / np.maximum(den, 1e-6)
    return samp.astype(np.float32), den.astype(np.float32)


def _stack_mean_sigma(get_frame, transforms, fg_w, mode, kappa, cb, budget, fast):
    """Moyenne, puis rejet sigma. On parcourt les images, et pour chacune les tranches de lignes :
    seuls les cumuls (STACK_PLANES plans) restent en mémoire."""
    h, w = fg_w.shape
    n = len(transforms)
    size = (w, h)
    fg3 = fg_w[..., None]
    tiles = _split_rows(h, w, _ROW_ARRAYS, min(budget, TILE_BYTES))
    keep = fast and mode == "sigma" and n * h * w * 16 <= budget
    kept: list = []

    def samples(i):
        """(r0, r1, échantillon, poids) de la pose i, tranche par tranche."""
        img = _load_checked(get_frame, i, h, w)
        M = expand_transform(transforms[i])  # une seule fois par pose, pas par tranche
        for r0, r1 in tiles:
            yield (r0, r1, *_frame_samples(img, M, size, r0, r1, fg3[r0:r1], fg_w))

    acc = np.zeros((h, w, 3), np.float32)
    acc2 = np.zeros((h, w, 3), np.float32) if mode == "sigma" else None
    cnt = np.zeros((h, w, 1), np.float32)
    for i in range(n):
        parts = []
        for r0, r1, s, d in samples(i):
            acc[r0:r1] += s * d
            if acc2 is not None:
                acc2[r0:r1] += s * s * d
            cnt[r0:r1] += d
            if keep:
                parts.append((r0, r1, s, d))
        if keep:
            kept.append(parts)
        cb(2, i, f"Statistiques {i + 1}/{n}")

    # acc devient la moyenne, acc2 la limite de rejet : pas de tableau supplémentaire
    ref_img = None
    for r0, r1 in tiles:
        safe = cnt[r0:r1] > 0
        cnt_safe = np.maximum(cnt[r0:r1], 1e-6)
        mean = np.where(safe, acc[r0:r1] / cnt_safe, 0.0).astype(np.float32)
        if acc2 is not None:
            var = np.where(safe, np.maximum(acc2[r0:r1] / cnt_safe - mean ** 2, 0.0), 0.0).astype(np.float32)
            acc2[r0:r1] = kappa * np.sqrt(var)
        if not safe.all():  # aucune pose ne couvre ces pixels : on garde la première
            if ref_img is None:
                ref_img = _load_checked(get_frame, 0, h, w)
            mean = np.where(safe, mean, ref_img[r0:r1])
        acc[r0:r1] = mean
    del ref_img
    if mode != "sigma":
        return acc

    mean, lim = acc, acc2
    acc3 = np.zeros((h, w, 3), np.float32)
    cnt3 = np.zeros((h, w, 1), np.float32)
    for i in range(n):
        for r0, r1, s, d in (kept[i] if keep else samples(i)):
            valid = (np.abs(s - mean[r0:r1]) <= lim[r0:r1]).all(axis=2, keepdims=True) & (cnt[r0:r1] > 0) & (d > 0.5)
            wv = valid * d
            acc3[r0:r1] += s * wv
            cnt3[r0:r1] += wv
        cb(3, i, f"Sigma clipping {i + 1}/{n}")
    for r0, r1 in tiles:
        c = cnt3[r0:r1]
        mean[r0:r1] = np.where(c > 0, acc3[r0:r1] / np.maximum(c, 1e-6), mean[r0:r1])
    return mean


def _stack_robust_rows(get_frame, transforms, size, r0, r1, fg3, kappa, cb, fg_full=None):
    """Rejet centré sur la médiane (MAD), appliqué à tous les pixels, ciel et avant-plan."""
    w, h = size
    bh = r1 - r0
    n = len(transforms)
    buf = np.empty((n, bh, w, 3), np.float32)
    val = np.zeros((n, bh, w), bool)
    for i in range(n):
        s, d = _frame_samples(_load_checked(get_frame, i, h, w), expand_transform(transforms[i]), size,
                              r0, r1, fg3, fg_full)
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
