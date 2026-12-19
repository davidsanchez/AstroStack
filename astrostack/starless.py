"""Suppression des étoiles (v1.3.2) — méthode classique, sans modèle.

Entrée : image ÉTIRÉE (TIFF 16 bits de préférence, ou PNG/JPEG), ou image LINÉAIRE
(non étirée) de l'empilement avec linear=True (v2.1.0) : les étoiles sont alors détectées
sur une copie étirée, mais retirées sur l'image linéaire, qui reste linéaire en sortie.
Sorties, dans le dossier de sortie choisi :
  <nom>_sansetoiles.tif       image sans étoiles (16 bits, étirée ou linéaire comme l'entrée)
  <nom>_etoiles.tif           étoiles seules : image d'entrée − image sans étoiles
  <nom>_masqueetoiles.png     masque des étoiles (255 = étoile)
  <nom>_sansetoiles_apercu.png aperçu 8 bits

v1.3.2 : dossier de sortie, fichier « étoiles seules », plus de fichier de masque du ciel.
"""
from __future__ import annotations

import os

import cv2
import numpy as np

from .i18n import t

SUFFIXES = ("_sansetoiles.tif", "_etoiles.tif", "_masqueetoiles.png", "_sansetoiles_apercu.png")


def load_stretched(path: str) -> np.ndarray:
    """Lit un TIFF/PNG/JPEG en float32 0..65535, SANS conversion sRGB ni linéaire."""
    ext = os.path.splitext(path)[1].lower()
    if ext in (".tif", ".tiff"):
        import tifffile

        arr = tifffile.imread(path)
    else:
        import imageio.v3 as iio

        arr = iio.imread(path)
    if arr.ndim == 2:
        arr = np.stack([arr] * 3, axis=-1)
    arr = arr[..., :3]
    if arr.dtype == np.uint8:
        return arr.astype(np.float32) * 257.0
    return arr.astype(np.float32)


def _as_bool(m: np.ndarray) -> np.ndarray:
    """Masque -> bool. Accepte bool, uint8 (0/255) ou float."""
    if m.dtype == bool:
        return m
    return np.asarray(m) > 127


def detect_stars(img: np.ndarray, *, threshold_sigma: float = 4.0, max_star_radius: int = 12,
                 min_area: int = 3, grow: int = 2) -> np.ndarray:
    """Masque uint8 HxW (255 = étoile). Plus threshold_sigma est bas, plus il y a d'étoiles."""
    lum = (img.mean(axis=2) / 65535.0).astype(np.float32)
    r = max(2, int(max_star_radius))
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    background = cv2.morphologyEx(lum, cv2.MORPH_OPEN, k)
    top = cv2.GaussianBlur(lum - background, (0, 0), 1.0)

    med = float(np.median(top))
    mad = max(float(np.median(np.abs(top - med))) * 1.4826, 1e-4)
    cand = (top > med + threshold_sigma * mad).astype(np.uint8)

    n, labels, stats, _ = cv2.connectedComponentsWithStats(cand, connectivity=8)
    keep = np.zeros(n, dtype=bool)
    keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= min_area
    mask = keep[labels].astype(np.uint8) * 255

    if grow > 0:
        g = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1))
        mask = cv2.dilate(mask, g)
    return mask


def _star_mask(img: np.ndarray, fg_b: np.ndarray | None, threshold_sigma: float,
               max_star_radius: int, grow: int) -> np.ndarray:
    """Étoiles SUR LE CIEL uniquement : tout ce qui est avant-plan est retiré du masque."""
    mask = detect_stars(img, threshold_sigma=threshold_sigma, max_star_radius=max_star_radius, grow=grow)
    if fg_b is not None:
        mask[fg_b] = 0
    return mask


def _normalized_fill(img: np.ndarray, missing: np.ndarray, exclude: np.ndarray | None = None,
                     sigmas: tuple[float, ...] = (1.5, 3.0, 6.0, 12.0, 24.0)) -> np.ndarray:
    """Remplit les pixels `missing` par moyenne pondérée des pixels valides voisins.
    Les pixels `exclude` (avant-plan) ne servent jamais de source et ne sont jamais modifiés."""
    out = img.astype(np.float32).copy()
    excl = np.zeros(missing.shape, bool) if exclude is None else exclude
    filled = ~missing & ~excl
    for s in sigmas:
        todo = ~filled & ~excl
        if not todo.any():
            break
        w = filled.astype(np.float32)
        num = cv2.GaussianBlur(out * w[..., None], (0, 0), s)
        den = cv2.GaussianBlur(w, (0, 0), s)
        ok = todo & (den > 1e-3)
        est = num / np.maximum(den, 1e-6)[..., None]
        out[ok] = est[ok]
        filled |= ok
    return out


def fill_stars(img: np.ndarray, mask: np.ndarray, *, exclude: np.ndarray | None = None,
               feather: float = 1.5, max_side_fill: int = 1500) -> np.ndarray:
    """Image sans étoiles. `exclude` (bool HxW) = avant-plan : jamais utilisé ni modifié."""
    H, W = mask.shape
    m = mask > 0
    if not m.any():
        return img.copy()
    ex = np.zeros((H, W), bool) if exclude is None else np.asarray(exclude, dtype=bool)

    f = max(1, int(np.ceil(max(H, W) / max_side_fill)))
    if f > 1:
        ws, hs = W // f, H // f
        src = cv2.resize(img, (ws, hs), interpolation=cv2.INTER_AREA)
        ms = cv2.resize(m.astype(np.float32), (ws, hs), interpolation=cv2.INTER_AREA) > 0.05
        exs = cv2.resize(ex.astype(np.float32), (ws, hs), interpolation=cv2.INTER_AREA) > 0.5
        bg_small = _normalized_fill(src, ms, exs)
        bg = cv2.resize(bg_small, (W, H), interpolation=cv2.INTER_LINEAR)
    else:
        bg = _normalized_fill(img, m, ex)

    a = np.clip(cv2.GaussianBlur(m.astype(np.float32), (0, 0), feather), 0.0, 1.0)
    a = (a * (~ex))[..., None]
    return (img * (1.0 - a) + bg * a).astype(np.float32)


def _restore_foreground(starless: np.ndarray, img: np.ndarray, fg_b: np.ndarray | None) -> np.ndarray:
    """Remet l'avant-plan peint à l'identique, avec un raccord doux d'un pixel."""
    if fg_b is None or not fg_b.any():
        return starless
    w = np.clip(cv2.GaussianBlur(fg_b.astype(np.float32), (0, 0), 1.0), 0.0, 1.0)[..., None]
    return starless * (1.0 - w) + img * w


def remove_stars(img: np.ndarray, *, threshold_sigma: float = 4.0, max_star_radius: int = 12,
                 grow: int = 2, fg_mask: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Point d'entrée unique : (image sans étoiles float32, masque uint8)."""
    fg_b = None if fg_mask is None else _as_bool(np.asarray(fg_mask))
    mask = _star_mask(img, fg_b, threshold_sigma, max_star_radius, grow)
    starless = fill_stars(img, mask, exclude=fg_b)
    return _restore_foreground(starless, img, fg_b), mask


def _free_base(out_dir: str, stem: str) -> str:
    """Préfixe de sortie libre : aucun des fichiers SUFFIXES ne doit exister déjà."""
    base = os.path.join(out_dir, stem)
    cand, i = base, 1
    while any(os.path.exists(cand + s) for s in SUFFIXES):
        i += 1
        cand = f"{base}_{i}"
    return cand


def _stretch_like(x: np.ndarray, ref: np.ndarray) -> np.ndarray:
    """Aperçu 8 bits de `x` avec l'étirement (percentiles + gamma) calculé sur `ref`,
    pour que l'image sans étoiles ait le même rendu que l'image d'origine."""
    r = np.clip(np.asarray(ref, np.float32) / 65535.0, 0.0, 1.0)
    lo, hi = np.percentile(r, 0.1), np.percentile(r, 99.8)
    if hi <= lo:
        hi = lo + 1e-6
    y = np.clip((np.asarray(x, np.float32) / 65535.0 - lo) / (hi - lo), 0.0, 1.0) ** (1.0 / 1.5)
    return (y * 255.0).round().astype(np.uint8)


def run_starless_job(src_path: str | None = None, *, img: np.ndarray | None = None,
                     name: str | None = None, out_dir: str | None = None,
                     stretch_input: bool = False, linear: bool = False,
                     fg_mask: np.ndarray | None = None,
                     threshold_sigma: float = 4.0, max_star_radius: int = 12, grow: int = 2,
                     progress_cb=None, should_cancel=None) -> dict:
    """Traite une image et écrit les fichiers dans `out_dir`.

    img : image float32 0..65535 fournie en mémoire, par exemple l'image de l'onglet
          « Résultat ». Si None, l'image est lue depuis src_path.
    linear : img est LINÉAIRE (non étirée). La détection se fait sur une copie étirée ;
             le retrait et les fichiers de sortie restent linéaires. L'aperçu est étiré.
    name : nom de base des fichiers de sortie (défaut : nom de src_path).
    """
    from .imaging import stretch_u16
    from .pipeline import CancelledError

    def say(msg: str) -> None:
        if progress_cb:
            progress_cb(msg)

    def check() -> None:
        if should_cancel is not None and should_cancel():
            raise CancelledError("Annulation demandée par l'utilisateur.")

    check()
    if img is None:
        if src_path is None:
            raise ValueError("Aucune image à traiter.")
        say(t("Lecture de {n}…").format(n=os.path.basename(src_path)))
        img = load_stretched(src_path)
        if stretch_input:
            say(t("Image linéaire : étirement appliqué avant traitement."))
            img = stretch_u16(img).astype(np.float32)
    else:
        img = np.asarray(img, dtype=np.float32)
    H, W = img.shape[:2]

    if name is None:
        name = os.path.splitext(os.path.basename(src_path or "image"))[0]

    fg_b = None
    if fg_mask is not None:
        fm = np.asarray(fg_mask)
        if fm.shape != (H, W):
            fm = cv2.resize(fm, (W, H), interpolation=cv2.INTER_NEAREST)
        fg_b = _as_bool(fm)
        if not fg_b.any():
            fg_b = None
    if fg_b is None:
        say(t("Aucun avant-plan protégé : étoiles retirées sur toute l'image."))
    else:
        say(t("Avant-plan protégé : {p:.1f} % de l'image (jamais modifié).").format(p=100.0 * float(fg_b.mean())))

    check()
    say(t("Détection des étoiles sur le ciel (seuil {s} σ, taille max {r} px)…").format(
        s=threshold_sigma, r=max_star_radius))
    if linear:
        say(t("Image linéaire : détection sur une copie étirée, retrait sur l'image linéaire."))
        det = stretch_u16(img).astype(np.float32)
    else:
        det = img
    mask = _star_mask(det, fg_b, threshold_sigma, max_star_radius, grow)
    del det
    pct = 100.0 * float((mask > 0).mean())

    check()
    say(t("Suppression des étoiles ({p:.2f} % de l'image)…").format(p=pct))
    starless = _restore_foreground(fill_stars(img, mask, exclude=fg_b), img, fg_b)
    # étoiles seules : ce qui a été retiré. L'avant-plan protégé vaut 0 (inchangé).
    stars = np.clip(img - starless, 0.0, 65535.0)

    check()
    import imageio.v3 as iio
    import tifffile

    out_dir = out_dir or os.path.dirname(os.path.abspath(src_path or "."))
    os.makedirs(out_dir, exist_ok=True)
    base = _free_base(out_dir, name)

    p_tif = base + "_sansetoiles.tif"
    p_stars = base + "_etoiles.tif"
    p_mask = base + "_masqueetoiles.png"
    p_prev = base + "_sansetoiles_apercu.png"
    tifffile.imwrite(p_tif, np.clip(starless, 0, 65535).round().astype(np.uint16), photometric="rgb")
    tifffile.imwrite(p_stars, stars.round().astype(np.uint16), photometric="rgb")
    iio.imwrite(p_mask, mask)
    if linear:
        iio.imwrite(p_prev, _stretch_like(starless, img))
    else:
        iio.imwrite(p_prev, (np.clip(starless / 65535.0, 0, 1) * 255).round().astype(np.uint8))
    files = [os.path.basename(p) for p in (p_tif, p_stars, p_mask, p_prev)]

    summary = t("Terminé : {p:.2f} % de l'image masquée. Dossier : {d}. Fichiers : {f}").format(
        p=pct, d=out_dir, f=", ".join(files))
    say(summary)
    return {"starless": p_tif, "stars": p_stars, "mask": p_mask, "preview": p_prev,
            "out_dir": out_dir, "summary": summary}