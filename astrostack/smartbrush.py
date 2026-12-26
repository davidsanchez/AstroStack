"""Pinceau qui s'arrête aux bords : dans le disque du pinceau, seul le côté du bord
où le trait a commencé est peint.

Un bord est un saut net de luminosité (crête sur le ciel, toit, arbre). Un dégradé
progressif (halo d'horizon, Voie lactée) n'en est pas un, les étoiles non plus.
Sans dépendance à Qt : testable seul.
"""
from __future__ import annotations

import cv2
import numpy as np

STEP_FRACTION = 0.35   # saut minimal, en fraction de l'écart ciel / avant-plan de l'image
STEP_FLOOR = 8.0       # saut minimal absolu (niveaux 0-255), au-dessus du bruit
SPECK_PX = 60          # îlots plus petits que cela : rattachés à ce qui les entoure


class EdgeMap:
    """Luminance lissée et sauts de luminosité de l'aperçu, calculés une fois par image."""

    def __init__(self, rgb_u8: np.ndarray):
        lum = cv2.cvtColor(np.ascontiguousarray(rgb_u8), cv2.COLOR_RGB2GRAY)
        # la médiane efface étoiles et bruit en gardant les bords à leur place
        self.lum = cv2.GaussianBlur(cv2.medianBlur(lum, 5), (0, 0), 1.0)
        k = np.ones((7, 7), np.uint8)
        step = cv2.subtract(cv2.dilate(self.lum, k), cv2.erode(self.lum, k))
        self.min_step = max(STEP_FLOOR, STEP_FRACTION * self._global_contrast())
        # poids nul hors des bords ; le carré favorise le bord le plus marqué du disque
        s = np.where(step >= self.min_step, step, 0).astype(np.float32)
        self.weight = s * s

    def _global_contrast(self) -> float:
        thr, hi = cv2.threshold(self.lum, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
        bright = hi > 0
        if bright.all() or not bright.any():
            return 0.0
        return float(self.lum[bright].mean() - self.lum[~bright].mean())


def _drop_specks(side: np.ndarray, max_px: int) -> np.ndarray:
    """Rattache à leur entourage les îlots (étoiles, grains) des deux côtés du bord."""
    out = side.astype(np.uint8)
    for value in (0, 1):
        n, labels, stats, _ = cv2.connectedComponentsWithStats((out == value).astype(np.uint8), connectivity=4)
        if n <= 2:
            continue
        x, y, w, h = (stats[:, i] for i in range(4))
        small = stats[:, cv2.CC_STAT_AREA] <= max_px
        # un îlot coupé par le cadre peut appartenir à une grande zone : on n'y touche pas
        small &= (x > 0) & (y > 0) & (x + w < out.shape[1]) & (y + h < out.shape[0])
        small[0] = False
        out[small[labels]] = 1 - value
    return out > 0


class SmartStroke:
    """Un trait, du clic au relâchement. Il reste du côté du bord où il a commencé."""

    def __init__(self, edges: EdgeMap):
        self.edges = edges
        self.done = np.zeros(edges.lum.shape, bool)   # pixels déjà peints par ce trait
        self._started = False

    def dab(self, x: int, y: int, r: int) -> tuple[slice, slice, np.ndarray] | None:
        """Pixels à peindre pour un pinceau de rayon r centré en (x, y) :
        (lignes, colonnes, masque booléen), ou None si rien n'est à peindre."""
        H, W = self.done.shape
        if x + r < 0 or y + r < 0 or x - r >= W or y - r >= H:
            self._started = False   # sorti de l'image : au retour, on repart du côté sous le curseur
            return None
        # marge : un bord juste à l'extérieur du disque donne déjà le bon seuil
        pad = r + 6
        y0, y1 = max(0, y - pad), min(H, y + pad + 1)
        x0, x1 = max(0, x - pad), min(W, x + pad + 1)
        box = (slice(y0, y1), slice(x0, x1))
        yy, xx = np.ogrid[y0:y1, x0:x1]
        d2 = (xx - x) ** 2 + (yy - y) ** 2
        paint = d2 <= r * r
        done = self.done[box]
        known = done & paint
        if self._started and not known.any():
            return None   # le trait a quitté sa zone en traversant un bord
        w = self.edges.weight[box]
        total = float(w.sum())
        if total > 0:
            lum = self.edges.lum[box]
            thr = float((w * lum).sum()) / total
            bright = _drop_specks(lum > thr, SPECK_PX)
            # côté du trait : ce qu'il a déjà peint ici, sinon ce qui est sous le curseur
            ref = known if self._started else d2 <= max(4, int(d2.min()))
            paint = paint & (bright == (bright[ref].mean() > 0.5))
        if not paint.any():
            return None
        self._started = True
        done |= paint
        return box[0], box[1], paint


def dab_centers(a: tuple[int, int] | None, b: tuple[int, int], r: int) -> list[tuple[int, int]]:
    """Centres intermédiaires entre deux positions de la souris : pas de trous si elle va vite."""
    if a is None:
        return [b]
    n = max(1, int(np.ceil(np.hypot(b[0] - a[0], b[1] - a[1]) / max(1.0, r * 0.5))))
    return [(round(a[0] + (b[0] - a[0]) * i / n), round(a[1] + (b[1] - a[1]) * i / n)) for i in range(1, n + 1)]
