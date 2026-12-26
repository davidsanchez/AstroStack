"""Éditeur de masque d'avant-plan : on peint l'avant-plan avec un pinceau (comme dans
un outil de retouche photo), sur l'aperçu de l'image de référence.

Le masque vaut 255 là où l'utilisateur a peint (avant-plan, qui restera fixe),
0 ailleurs (ciel, qui sera recalé pour aligner les étoiles).
"""
from __future__ import annotations

import zlib

import cv2
import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen
from PySide6.QtWidgets import QWidget

from .i18n import t
from .smartbrush import EdgeMap, SmartStroke, dab_centers
from .zoomview import ZoomMixin

UNDO_LEVELS = 50   # actions annulables par image (masques compressés en mémoire)


class MaskEditor(ZoomMixin, QWidget):
    image_changed = Signal()  # image chargée ou retirée
    history_changed = Signal()  # annuler / rétablir (in)disponible

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_zoom()
        self._pos_w: tuple[float, float] | None = None  # position du pinceau (pixels du widget)
        self.setMouseTracking(True)
        self._qimg: QImage | None = None
        self._mask: np.ndarray | None = None  # uint8 HxW, 255 = avant-plan peint
        self._margin_cache: np.ndarray | None = None  # extension (dilatation) affichée en orange
        # calques RGBA pré-calculés (rouge, bleu, orange), mis à jour par zone au pinceau
        self._rgba: dict[str, np.ndarray | None] = {"red": None, "blue": None, "orange": None}
        self._fit: np.ndarray | None = None   # uint8 HxW, 255 = zone exclue du CALCUL PL (nuages)
        self.paint_fit = False                # True : le pinceau peint la zone d'exclusion PL
        self.brush_size = 40  # diamètre en pixels de l'aperçu
        self.erase = False
        self._undo: list[tuple[bytes, bytes]] = []   # états (masque, zone PL) avant chaque action
        self._redo: list[tuple[bytes, bytes]] = []
        self._before: tuple[np.ndarray, np.ndarray] | None = None  # état au début du trait
        self.setFocusPolicy(Qt.ClickFocus)    # Ctrl+Z agit sur le masque, pas sur le dernier champ édité
        self.follow_edges = True              # le trait s'arrête aux sauts de luminosité
        self._edges: EdgeMap | None = None    # calculé au premier trait sur l'image
        self._stroke: SmartStroke | None = None
        self._last: tuple[int, int] | None = None  # dernier point peint du trait en cours
        self._pos: tuple[int, int] | None = None
        self._painting = False
        self.setToolTip(t("Peignez l’avant-plan en rouge ; les zones non peintes sont alignées comme le ciel."))

    # --- contenu ---
    def set_image(self, qimg: QImage) -> None:
        self._qimg = qimg
        self._forget_edges()
        self._mask = np.zeros((qimg.height(), qimg.width()), dtype=np.uint8)
        self._fit = np.zeros((qimg.height(), qimg.width()), dtype=np.uint8)
        self._margin_cache = None
        self._invalidate("red", "blue", "orange")
        self._clear_history()
        self.refresh_zoom()
        self.image_changed.emit()

    def clear_image(self) -> None:
        self._qimg = None
        self._forget_edges()
        self._mask = None
        self._fit = None
        self._margin_cache = None
        self._invalidate("red", "blue", "orange")
        self._clear_history()
        self._zoom = None
        self._pos_w = None
        self._pos = None
        self._painting = False
        self.setFixedSize(1, 1)
        self.update()
        self.image_changed.emit()

    # --- historique (annuler / rétablir) ---
    def can_undo(self) -> bool:
        return bool(self._undo)

    def can_redo(self) -> bool:
        return bool(self._redo)

    def undo(self) -> None:
        self._step(self._undo, self._redo)

    def redo(self) -> None:
        self._step(self._redo, self._undo)

    def _step(self, src: list, dst: list) -> None:
        if not src or self._painting:
            return
        dst.append(self._pack(self._mask, self._fit))
        self._mask, self._fit = (np.frombuffer(zlib.decompress(b), np.uint8).reshape(self._mask.shape).copy()
                                 for b in src.pop())
        self._margin_cache = None
        self._invalidate("red", "blue", "orange")
        self.update()
        self.history_changed.emit()

    @staticmethod
    def _pack(mask: np.ndarray, fit: np.ndarray) -> tuple[bytes, bytes]:
        return zlib.compress(mask.tobytes(), 1), zlib.compress(fit.tobytes(), 1)

    def _record(self, mask: np.ndarray, fit: np.ndarray) -> None:
        """Mémorise l'état d'avant une action, si elle a changé quelque chose."""
        if np.array_equal(mask, self._mask) and np.array_equal(fit, self._fit):
            return
        self._undo.append(self._pack(mask, fit))
        del self._undo[:-UNDO_LEVELS]
        self._redo.clear()
        self.history_changed.emit()

    def _clear_history(self) -> None:
        self._undo.clear()
        self._redo.clear()
        self._before = None
        self.history_changed.emit()

    def _forget_edges(self) -> None:
        self._edges = None
        self._stroke = None
        self._last = None

    def _edge_map(self) -> EdgeMap:
        if self._edges is None:
            q = self._qimg.convertToFormat(QImage.Format_RGBA8888)
            a = np.frombuffer(q.constBits(), np.uint8, count=q.height() * q.width() * 4)
            self._edges = EdgeMap(a.reshape(q.height(), q.width(), 4)[..., :3])
        return self._edges

    def _content_size(self) -> tuple[int, int]:
        if self._qimg is None:
            return (0, 0)
        return (self._qimg.width(), self._qimg.height())

    def _invalidate(self, *layers: str) -> None:
        """Oublie les calques RGBA (reconstruits au prochain affichage)."""
        for k in layers:
            self._rgba[k] = None

    def image(self) -> QImage | None:
        """QImage actuellement affichée (pour alimenter le masque ML)."""
        return self._qimg

    def set_mask(self, mask_u8: np.ndarray, undoable: bool = False) -> None:
        """Pose un masque externe (ex. masque ML), redimensionné à l'aperçu si besoin.
        undoable : action de l'utilisateur, annulable ; sinon c'est un nouveau point de départ."""
        if self._qimg is None:
            return
        m = np.asarray(mask_u8)
        if m.ndim == 3:
            m = m[..., 0]
        if m.shape != (self._qimg.height(), self._qimg.width()):
            import cv2

            m = cv2.resize(m, (self._qimg.width(), self._qimg.height()), interpolation=cv2.INTER_LINEAR)
        old = self._mask
        self._mask = m.astype(np.uint8)
        if undoable:
            self._record(old, self._fit)
        else:
            self._clear_history()
        self._margin_cache = None
        self._invalidate("red", "orange")
        self.update()

    def get_fit_mask(self) -> np.ndarray | None:
        """Zone exclue du calcul PL (255 = exclue), ou None si rien n'est peint."""
        if self._fit is None or not self._fit.any():
            return None
        return self._fit.copy()

    def clear_fit_mask(self) -> None:
        if self._fit is not None:
            old, self._fit = self._fit, np.zeros_like(self._fit)
            self._record(self._mask, old)
            self._invalidate("blue")
            self.update()

    def has_image(self) -> bool:
        return self._qimg is not None

    def get_mask(self) -> np.ndarray | None:
        return None if self._mask is None else self._mask.copy()

    def clear_mask(self) -> None:
        if self._mask is not None:
            old, self._mask = self._mask, np.zeros_like(self._mask)
            self._record(old, self._fit)
            self._margin_cache = None
            self._invalidate("red", "orange")
            self.update()

    def invert_mask(self) -> None:
        if self._mask is not None:
            old, self._mask = self._mask, np.where(self._mask > 0, 0, 255).astype(np.uint8)
            self._record(old, self._fit)
            self._margin_cache = None
            self._invalidate("red", "orange")
            self.update()

    # --- peinture ---
    def _img_pos(self, ev) -> tuple[int, int] | None:
        """Coordonnées image (pixels du masque) sous le curseur, en tenant compte du zoom."""
        if self._qimg is None or self.width() <= 0:
            return None
        iw, ih = self._qimg.width(), self._qimg.height()
        x, y = ev.position().x(), ev.position().y()
        ix = int(x * iw / self.width())
        iy = int(y * ih / self.height())
        if 0 <= ix < iw and 0 <= iy < ih and 0 <= x < self.width() and 0 <= y < self.height():
            return ix, iy
        return None

    def _brush_px(self) -> float:
        """Rayon du pinceau en pixels du widget (il suit le zoom)."""
        if self._qimg is None or self.width() <= 0:
            return max(1.0, self.brush_size / 2)
        return max(1.0, self.brush_size / 2) * self.width() / self._qimg.width()

    def _paint(self, ev) -> None:
        if self._mask is None or self._qimg is None or self.width() <= 0:
            return
        target = self._fit if self.paint_fit else self._mask
        if target is None:
            return
        # position non bornée à l'image : un trait qui longe le cadre n'est pas interrompu
        pos = (int(ev.position().x() * self._qimg.width() / self.width()),
               int(ev.position().y() * self._qimg.height() / self.height()))
        r = max(1, self.brush_size // 2)
        for x, y in dab_centers(self._last, pos, r):
            self._dab(target, x, y, r)
        self._last = pos
        self.update()

    def _dab(self, target: np.ndarray, x: int, y: int, r: int) -> None:
        """Pose le pinceau en un point ; seule la boîte autour de lui est mise à jour."""
        if self._stroke is not None:
            hit = self._stroke.dab(x, y, r)
            if hit is None:
                return
            rows, cols, m = hit
        else:
            H, W = target.shape
            rows = slice(max(0, y - r), max(0, min(H, y + r + 1)))
            cols = slice(max(0, x - r), max(0, min(W, x + r + 1)))
            yy, xx = np.ogrid[rows, cols]
            m = (xx - x) ** 2 + (yy - y) ** 2 <= r * r
        sub = target[rows, cols]
        sub[m] = 0 if self.erase else 255
        # calque déjà construit : on ne met à jour que la boîte du pinceau
        rgba = self._rgba["blue" if self.paint_fit else "red"]
        if rgba is not None:
            rgba[rows, cols, 3] = (sub > 0).astype(np.uint8) * 110

    def mousePressEvent(self, ev) -> None:
        if ev.button() == Qt.LeftButton and self._qimg is not None:
            self._painting = True
            self._before = (self._mask.copy(), self._fit.copy())
            self._last = None
            self._stroke = SmartStroke(self._edge_map()) if self.follow_edges else None
            self._paint(ev)

    def mouseMoveEvent(self, ev) -> None:
        self._pos = self._img_pos(ev)
        self._pos_w = (ev.position().x(), ev.position().y()) if self._pos is not None else None
        if self._painting and (ev.buttons() & Qt.LeftButton):
            self._paint(ev)
        self.update()

    def mouseReleaseEvent(self, ev) -> None:
        if ev.button() != Qt.LeftButton or not self._painting:
            return
        self._painting = False
        if self._before is not None:   # un trait entier = une seule action
            self._record(*self._before)
            self._before = None
        self._stroke = None
        self._last = None
        # la marge (dilatation) n'est recalculée qu'à la fin du trait, pas à chaque point
        self._margin_cache = None
        self._invalidate("orange")
        self.update()

    # --- dessin ---
    def _margin(self) -> np.ndarray:
        """v1.2.0 : pixels ajoutés par la dilatation de marge (même règle que le pipeline)."""
        if self._margin_cache is None:
            import cv2
            base = (self._mask > 0).astype(np.uint8)
            k = max(3, int(round(min(base.shape) * 0.005))) | 1
            dil = cv2.dilate(base, np.ones((k, k), np.uint8))
            self._margin_cache = ((dil > 0) & (base == 0)).astype(np.uint8)
        return self._margin_cache

    def _layer(self, kind: str) -> np.ndarray | None:
        """Calque RGBA (h, w, 4) du rouge (masque), du bleu (zone PL) ou de l'orange (marge)."""
        if self._rgba[kind] is not None:
            return self._rgba[kind]
        if kind == "red":
            if self._mask is None or self._qimg is None:
                return None
            a = np.zeros(self._mask.shape + (4,), np.uint8)
            a[..., 0] = 255
            a[..., 3] = (self._mask > 0).astype(np.uint8) * 110
        elif kind == "blue":
            if self._fit is None or self._qimg is None:
                return None
            a = np.zeros(self._fit.shape + (4,), np.uint8)
            a[..., 1] = 140  # bleu : zone exclue du calcul PL seulement
            a[..., 2] = 255
            a[..., 3] = (self._fit > 0).astype(np.uint8) * 110
        else:  # orange : extension par dilatation (marge)
            if self._mask is None or self._qimg is None or not self._mask.any():
                return None
            mg = self._margin()
            a = np.zeros(self._mask.shape + (4,), np.uint8)
            a[..., 0] = 255
            a[..., 1] = 140
            a[..., 3] = mg * 150
        self._rgba[kind] = a
        return a

    def paintEvent(self, ev) -> None:
        p = QPainter(self)
        full = QRectF(0, 0, self.width(), self.height())
        if self._qimg is not None:
            p.drawImage(full, self._qimg)
        else:
            p.fillRect(self.rect(), QColor(30, 30, 30))
        if self._qimg is not None:
            for kind in ("red", "orange", "blue"):
                a = self._layer(kind)
                if a is None or (kind == "blue" and not self._fit.any()):
                    continue
                h, w = a.shape[:2]
                ov = QImage(a.data, w, h, 4 * w, QImage.Format_RGBA8888)  # partage la mémoire du calque
                p.drawImage(full, ov)
        if self._pos_w is not None:
            r = self._brush_px()
            p.setPen(QPen(QColor(255, 255, 255), 1))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(*self._pos_w), r, r)
        p.end()
