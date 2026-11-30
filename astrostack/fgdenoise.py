"""Débruitage léger de l'avant-plan, en LINÉAIRE (avant l'étirement pour l'affichage).

Filtre bilatéral : lisse le grain et garde les contours. La force est réglée par le bruit
estimé dans l'avant-plan lui-même. Le ciel n'est pas touché : la correction est appliquée
avec le masque d'avant-plan adouci (fondu).
"""
from __future__ import annotations

import cv2
import numpy as np

LEVEL = 65535.0


def estimate_noise(xn: np.ndarray, fgw: np.ndarray) -> float:
    """Écart-type du bruit estimé par la haute fréquence (MAD) dans le cœur de l'avant-plan."""
    hp = xn - cv2.GaussianBlur(xn, (0, 0), 1.0)
    m = fgw > 0.99
    if int(m.sum()) < 2000:
        m = fgw > 0.5
    if not m.any():
        return 0.0
    return float(1.4826 * np.median(np.abs(hp[m])))


def denoise_foreground(img: np.ndarray, fg_w: np.ndarray | None, strength: float = 0.4) -> np.ndarray:
    """img : HxWx3 float32 linéaire (0..65535). fg_w : HxW float 0..1 (1 = avant-plan).

    strength : 0..1. 0 = aucun effet.
    """
    s = float(np.clip(strength, 0.0, 1.0))
    if s <= 0.0 or fg_w is None:
        return img
    fgw = np.clip(np.asarray(fg_w, dtype=np.float32), 0.0, 1.0)
    if fgw.ndim == 3:
        fgw = fgw[..., 0]
    if fgw.max() <= 0.01:
        return img

    x = np.asarray(img, dtype=np.float32)
    xn = np.clip(x / LEVEL, 0.0, 1.0)
    sig = estimate_noise(xn, fgw)
    if sig <= 0.0:
        return img

    # largeur de la bande de couleur proportionnelle au bruit
    sigma_r = max(2.5 * sig, 1e-5) * (0.5 + s)
    filt = cv2.bilateralFilter(xn, 7, float(sigma_r), 2.0)
    den = xn + s * (filt - xn)

    w = fgw[..., None]
    out = x * (1.0 - w) + den * LEVEL * w
    return np.clip(out, 0.0, LEVEL).astype(np.float32)


def denoise_chroma(img: np.ndarray, fg_w: np.ndarray | None, strength: float = 0.5) -> np.ndarray:
    """Réduit le bruit CHROMATIQUE de l'avant-plan, en linéaire.

    Principe : la luminance L (moyenne pondérée Rec.709) est conservée telle quelle ; seules les
    différences de couleur (R-L, G-L, B-L) sont lissées. Le grain de luminance et les détails
    restent nets, les taches colorées disparaissent.

    strength : 0..1. 0 = aucun effet. À 1, le rayon de lissage atteint environ 4 px.
    """
    s = float(np.clip(strength, 0.0, 1.0))
    if s <= 0.0 or fg_w is None:
        return img
    fgw = np.clip(np.asarray(fg_w, dtype=np.float32), 0.0, 1.0)
    if fgw.ndim == 3:
        fgw = fgw[..., 0]
    if fgw.max() <= 0.01:
        return img

    x = np.asarray(img, dtype=np.float32)
    L = 0.2126 * x[..., 0] + 0.7152 * x[..., 1] + 0.0722 * x[..., 2]
    chroma = x - L[..., None]                      # différences de couleur, luminance retirée
    sigma = 0.5 + 3.5 * s                          # 0.5 à 4 px
    k = int(2 * round(3 * sigma) + 1)
    chroma_s = cv2.GaussianBlur(chroma, (k, k), sigma)
    den = L[..., None] + chroma_s                  # luminance d'origine + chroma lissée

    w = fgw[..., None]
    out = x * (1.0 - w) + den * w
    return np.clip(out, 0.0, LEVEL).astype(np.float32)
