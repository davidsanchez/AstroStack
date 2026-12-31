"""Interface graphique PySide6 (Qt) — macOS et Windows. Thème sombre « moderne » (Fusion).

v1.3.0 :
  - nouveau mode étoiles : suppression des étoiles et aperçu du masque.

v0.8.18 :
  - fichier repris TEL QUEL (mainwindow-6.py) : flèches ▼/▶, « Darks » repliée par défaut,
    bouton « Masque ML (ONNX)… » déplacé SOUS la ligne Seuil/Bande/Rés., libellé
    « Affiner la luminance », boîte « Stacking Options », panneau 360 px ;
  - bouton « Reset » à côté de Seuil/Bande/Rés. : remet les paramètres de LUMINANCE
    aux valeurs par défaut (« Affiner la luminance » cochée, Seuil 0 = auto,
    Bande 40 px, Rés. 2000 px) — méthode _reset_lum_params.

v0.8.17 :
  - panneau gauche : AUCUNE barre de scroll horizontale possible — policy AlwaysOff +
    horizontalScrollBar().setVisible(False) + QSS « QScrollBar:horizontal { height: 0px; } »
    sur panel_scroll (catch-all QAbstractScrollArea sur log/listes inclus) ; panel.setMinimumWidth(0),
    combo_lp.setMinimumWidth(0). Seule la barre VERTICALE peut encore apparaître (AsNeeded).

v0.8.16 :
  - PLUS DE BARRE DE SCROLL HORIZONTALE dans le panneau gauche : le log revient à la ligne
    (WidgetWidth) + ScrollBarAlwaysOff, les listes ont ScrollBarAlwaysOff + ElideMiddle,
    panel_scroll reste ScrollBarAlwaysOff (seule la barre verticale peut apparaître) ;
    la ligne Seuil/Bande/Rés. est encore resserrée (marges 0, spins 46/46/62 px) et
    combo_lp_mask.setMinimumWidth(0) pour tenir dans les 340 px sans déborder.

v0.8.15 :
  - box PL : nouveau spin « Fondu » (auto/0-200 px, défaut « auto » = min(h,l)/96, 0 = masque dur)
    = lp_feather exposé en UI (avant : CLI --lp-feather seul) — anti-halo réglable autour de
    l'avant-plan ; transmis au pipeline ET à « Réappliquer la PL » (méthode _lp_feather_value).

v0.8.14 (sur base v0.8.12, tuilage v0.8.13 abandonné) — pack « détail du bord » :
  - « Bande » (0-200 px, défaut 40) : dans une bande de ±N px autour du bord du masque ONNX,
    le bord est RECALÉ sur la luminance pleine résolution (lum <= seuil) — les fines branches
    sombres sur ciel lumineux sont détectées à la résolution de l'image, le ciel loin du bord
    reste intact (pas d'artefacts) ;
  - « Seuil » (0-255, défaut 0 = Otsu auto) : seuil de luminance réglable pour l'affinage ;
  - « Rés. » (800-3200 px, défaut 2000) : résolution de travail du masque ML (1200 avant) ;
  - les 3 réglages tiennent en UNE ligne compacte dans la box Masque (panneau 340 px préservé) ;
  - CLI : --mask-edge-band N (0 = off, défaut 40), --mask-lum-thr existe, --mask-max-side N (défaut 2000).

v0.8.12 :
  - SUPPRESSION de l'élargissement +2 px du masque ML d'empilement (grow 2 -> 0, il
    rognait le ciel au bord des objets) ;
  - affinage luminance ANCRÉ sur le masque ONNX de base : un pixel ne change de classe
    que s'il est RELIÉ (dilatation ~2,5 % du petit côté) au blob ONNX correspondant —
    fini les îlots rouges sans lien en haut de l'image (coins vignettés sombres) ;
  - granularité : lissage médian 5x5 du masque binaire (bords en escalier du sur-
    échantillonage 512 px) + suppression des petites composantes isolées (< 0,15 % de
    l'image) ; CLI : --auto-mask ml applique grow=0 comme l'UI.

v0.8.11 :
  - masque ML d'EMPILEMENT affiné par la LUMINOSITÉ (case « Affiner avec la luminance »,
    cochée par défaut) : après le masque ONNX, les pixels SOMBRES (seuil Otsu auto)
    sont forcés en avant-plan, et les grandes zones TRÈS LUMINEUSES (lueur d'horizon,
    que le modèle ONNX classe « avant-plan ») basculent en ciel — CLI : --no-mask-lum,
    --mask-lum-thr N ;
  - en « ML GraXpert », le combo « Masque PL » est aussi GRISÉ (correction globale, sans masque) ;
  - contraste renforcé pour tous les widgets désactivés (texte #6f6f7a sur fond #222228).

v0.8.10 :
  - méthode « ML GraXpert » = correction sur TOUTE l'image : « Ciel uniquement » est
    automatiquement grisé + décoché (le modèle ONNX protège l'avant-plan, y compris la
    lueur d'horizon classée « avant-plan » par le masque) — c'est ce qui laissait le
    gradient en bas de l'image ; le pipeline force aussi sky_only=False pour GraXpert.

v0.8.9 :
  - « Masque PL = ML ONNX (auto) » : masque ONNX 100 % BRUT — plus AUCUN lissage de proba
    (proba_blur=0), ni morphologie, ni smooth 3x3, ni dilatation, ni dégradé vertical :
    seul le seuil 0,5 de la probabilité « ciel » est utilisé ;
  - le masque PL réellement utilisé est sauvegardé en « <sortie>_maskPL.png » (pipeline,
    réapplication UI et --lp-redo) avec le % de ciel, pour diagnostiquer la lueur d'horizon.

v0.8.8 :
  - boîtes repliables : petite FLÈCHE dans le titre — ▾ ouverte / ▸ fermée — à la place de
    la case à cocher (indicateur masqué en QSS) ;
  - « astrostack_result_avant_PL.tif » n'est écrit qu UNE SEULE FOIS (si le fichier existe
    déjà, il est conservé tel quel) ;
  - fond « synthetic flat » plus « serré » (max_small 768, sigma min/12) pour mieux capturer
    la lueur d'horizon sans manger les étoiles.

v0.8.7 :
  - « Masque PL = ML ONNX (auto) » utilise désormais le masque ONNX **BRUT** pour la
    correction PL : plus de dilatation +2 px (grow=0) ni de dégradé vertical « haut = ciel »
    (top_gradient=False) — ces réglages restent réservés au masque d'EMPILEMENT.

v0.8.6 :
  - ANTI-HALO (fin) : le poids de fusion ciel/avant-plan est dilaté de 1,5*sigma avant
    lissage (au lieu de 0,5*sigma) — le bord du ciel reçoit ~93 % de la correction
    (au lieu de ~70 %), le halo résiduel collé à l'avant-plan doit disparaître ;
  - FORCE de la correction PL réglable jusqu'à 150 % (sur-correction possible du gradient).

v0.8.5 :
  - ANTI-HALO (suite) : le fond « synthetic flat » n'est estimé que sur du ciel « pur »
    (érosion du masque ciel avant le flou normalisé) et le poids de fusion est dilaté de
    sigma/2 avant lissage — la correction s'applique à fond côté ciel jusqu'au bord du
    masque ; le liseré clair autour de la balle doit disparaître ;
  - « Masque PL » dans la box Pollution lumineuse : « Peint (UI) » (défaut) ou
    « ML ONNX (auto) » — régénère le masque ONNX depuis la référence pour la correction PL
    (CLI : --lp-mask {painted,ml}) ; aussi pris en compte par « Réappliquer la PL ».

v0.8.4 :
  - CHECKBOX DES BOÎTES REPLIABLES distinctes des autres cases : pastille ronde 16 px
    (bordure bleue, remplie quand cochée) au lieu du carré 14 px standard (QSS #cbHeader) ;
  - SAUVEGARDE AVANT / APRÈS correction PL : si la PL est activée, le stack linéaire est
    aussi écrit dans « astrostack_result_avant_PL.tif » avant la correction ;
  - BOUTON « Réappliquer la PL sur le dernier stack » (box Pollution lumineuse) : réapplique
    la correction avec les réglages actuels sur le dernier empilement terminé, SANS refaire
    l'alignement ni le stacking (base non corrigée conservée en mémoire via meta_out) ;
    CLI : --lp-redo resultat.tif écrit <base>_pl.tif ;
  - fond « synthetic flat » estimé à 512 px (au lieu de 256) : halo résiduel encore réduit.

v0.8.3 :
  - raccourcis Ctrl+D / Ctrl+Maj+D CORRIGÉS : pointent enfin vers les DARKS
    (self._darks / list_darks, et non plus vers la liste des lights) ;
  - masque ONNX (ML) : avant-plan dilaté de 2 px partout (cv2.dilate, iterations=2) ;
  - correction PL : le fond « synthetic flat » est estimé UNIQUEMENT sur les pixels du
    ciel (flou normalisé masqué) — l'avant-plan lumineux (ex. balle de foin) ne contamine
    plus le fond, ce qui supprimait le halo résiduel ; lissage du bord du masque renforcé
    (sigma auto = min(h,l)/96 au lieu de /128).

v0.8.2 :
  - fichier utilisateur repris tel quel (mainwindow-4.py : panneau 340 px, libellé
    « Ciel uniquement ») ;
  - PANNEAU GAUCHE PLUS HAUT (fenêtre 1120x860 par défaut, min 880x620) et la fenêtre
    S'AGRANDIT EN HAUTEUR quand on déplie une boîte (et se réduit au repli) : les boîtes
    ne sont plus compressées (widgetResizable(True) + hauteurs mini listes/log) ; si ça
    ne tient pas à l'écran, la barre de défilement verticale du panneau prend le relais ;
  - correction PL : le masque de fusion ciel/avant-plan est LISSÉ (flou gaussien, sigma
    auto) — v0.8.2 dans lpcorrect.py, pour supprimer les halos au bord du masque peint.

v0.8.0 :
  - CORRECTION DE LA POLLUTION LUMINEUSE (post-empilement, linéaire, avant export TIFF) :
    nouvelle box repliée « Pollution lumineuse » (case + méthode + force % + « ciel
    uniquement ») ; méthodes : « Synthetic flat » (défaut, fond lissé estimé sur le ciel)
    et « ML GraXpert (ONNX) » (modèle officiel background-extraction 1.0.1, ~218 Mo,
    licence CC BY-NC-SA non commercial, téléchargé dans ~/.astrostack/) ; CLI :
    --lp-correct / --lp-method / --lp-strength / --no-lp-sky-only.
v0.7.15 :
  - fichier utilisateur repris tel quel (mainwindow-3.py : raccourcis Ctrl+D / Ctrl+Maj+D
    et gomme déplacée sur X) ;
  - TAILLE DU PINCEAU réglable au clavier et à la souris : touches + / - (et = / _ pour
    les claviers US) par pas de 10 px, et MOLETTE sur l'aperçu de la référence
    (eventFilter, +/- 10 px) ; toujours synchronisé avec le slider « Pinceau ».
v0.7.14 :
  - correction utilisateur reprise telle quelle (mainwindow-2.py) : panneau latéral FIXE
    à 320 px (min=max=320, widgetResizable False), « Options » déplacé SOUS « Masque
    d'avant-plan », libellé « Gradient Ciel favorisé », bouton « ▶ Lancer » ;
  - RACCOURCIS CLAVIER (QShortcut ; Ctrl = ⌘ sur macOS) : Ctrl+O ajouter des images,
    Ctrl+Maj+O ajouter un dossier, Ctrl+M masque ML, Ctrl+Entrée lancer, Échap arrêter,
    G gomme on/off, I inverser le masque, F1 aide.
v0.7.12 :
  - panneau latéral : retour à la largeur d'avant (min 208 / max 288, splitter ~256 px) —
    un min à 320 forçait le panneau à ~288–320 px, comprimait l'aperçu à droite (barre de
    défilement qui réapparaissait) ; contenu compacté (listes 60 px, log 80 px, espacements
    réduits) et fenêtre par défaut 1120x760 pour éviter la barre verticale du panneau.
v0.7.11 :
  - « Options » devient une CollapsibleBox repliable comme « Darks/Flats/Bias » ;
  - dégradé ONNX « haut = ciel » : FACTEUR RÉGLABLE (spin 0–3, défaut 0,5) à côté de la
    case à cocher, passé au masque via top_boost (0 = neutre, 1,0+ = fort).
v0.7.10 :
  - CORRECTION « Ajouter… » : le sélecteur embarqué (QFileDialog non natif dans une QDialog)
    pouvait s'ouvrir SANS liste de fichiers. Retour aux boîtes de dialogue NATIVES
    (QFileDialog.getOpenFileNames / getExistingDirectory) pour « Ajouter… », « Dossier… »
    et le dossier de sortie : navigation garantie ; sous macOS, le panneau natif affiche
    déjà les vignettes des images comme le Finder en mode icônes. Dernier dossier
    utilisé mémorisé (QSettings « last_dir ») ;
  - bouton « Lancer » : texte seul (sans emoji ni « empilement »).
v0.7.9 :
  - RÉFÉRENCE changeable en CLIQUANT sur une image de la liste (mise en gras) ; label
    simplifié « Référence : nom du fichier » ; défaut = image du milieu ;
  - bouton « ⏹ Arrêter » : annulation coopérative de l'empilement (should_cancel dans
    le pipeline, CancelledError) ;
  - réglage « classe ciel » retiré de l'UI (reste ASTROSTACK_SKY_CLASS en env) ;
  - masque ONNX : dégradé vertical « haut = ciel » sur la proba, avec case à cocher
    pour activer/désactiver ;
  - sélecteur d'images : dialogue dédié avec volet d'aperçu À DROITE (style Finder),
    image contenue avec barre de déroulement, vignette RAW embarquée.
v0.7.8 :
  - bouton « Auto » et son seuil (0–255) SUPPRIMÉS de l'UI (inutiles) — le CLI garde --auto-mask ;
  - classe « ciel » du modèle ONNX réglable DANS l'UI (spin 0–149, défaut 2 = ADE20K sky,
    pré-rempli depuis ASTROSTACK_SKY_CLASS si défini) et passée au masque ML, loguée.
v0.7.7 :
  - masque ML : inférence sur la RÉFÉRENCE à pleine résolution utile (plafond 1200 px,
    comme en v0.6.0), et non plus sur l'aperçu réduit à la fenêtre — c'est ce qui
    donnait « ~100 % de ciel » en v0.7.5/0.7.6. Le masque est ensuite redimensionné à
    l'aperçu. Repli luminance + logs de proba conservés.
v0.7.6 :
  - masque ONNX : plus de « toute l'image en avant-plan » sur ciel nocturne — repli
    luminance si le modèle ne reconnaît aucun ciel (proba < 0.02), correction du layout
    des logits (canaux dernier), diagnostics logués (proba ciel moyenne/max) ;
  - label « Référence : … » dans la boîte Masque : l'image de base (milieu de liste)
    est affichée dans l'UI ;
  - tooltips explicites pour « Auto » (seuil de luminance) et le chiffre à côté (0–255).
v0.7.5 :
  - CORRECTION crash aperçu sélecteur : currentChanged émet une str en PySide6/Qt6
    (plus une QUrl) — géré des deux côtés ;
  - case « Gomme » : état coché ENFIN VISIBLE en QSS sombre (indicateur bleu) + log
    « Gomme activée / Pinceau » ;
  - l'aperçu de la RÉFÉRENCE tient dans la fenêtre : réduit pour entrer dans la zone
    visible (plafond 1200 px), barre de déroulement si la fenêtre est plus petite.
v0.7.4 :
  - CORRECTION crash « Ajouter… » : QFileDialog.setPreviewWidget n'existe plus en Qt6 /
    PySide6 (AttributeError). Le volet d'aperçu est maintenant ajouté MANUELLEMENT dans
    le layout (grille) du dialogue non natif — rangée du bas, pleine largeur, hauteur fixe,
    image contenue avec barre de déroulement — avec repli sur l'API officielle si elle
    existe, et try/except : l'aperçu ne peut plus jamais empêcher la sélection de fichiers.
v0.7.3 :
  - espace alloué du panneau élargi (208–288 px, splitter 256/864) : les boîtes tiennent
    sans être coupées, défilement horizontal toujours off ;
  - sélecteur de fichiers : panneau d'APERÇU des images (comme avant), contenu DANS la
    boîte de dialogue (volet 212x180) avec barre de déroulement si l'image dépasse,
    vignette JPEG embarquée pour les RAW via rawpy ;
  - l'aperçu du RÉSULTAT est ajusté à la taille de la fenêtre (la barre de déroulement
    intervient si la fenêtre est plus petite).
v0.7.2 :
  - panneau 172–236 px avec contenu compacté pour TENIR dans la largeur allouée
    (pas de défilement horizontal : listes 72 px, textes raccourcis, cases pleine largeur) ;
  - boîtes repliables : retour au look d'avant « cadre + case à cocher », mais avec une
    QCheckBox d'en-tête réellement cliquable (le QGroupBox checkable + QSS ne répondait plus) ;
  - boîtes de dialogue de fichiers dimensionnées (720x460, non natives) : elles tiennent
    dans l'espace alloué.
v0.7.1 :
  - panneau de gauche encore réduit (168–248 px, splitter 216/904, listes 84 px) ;
  - sections repliables réparées : l'en-tête est un QToolButton cliquable (flèche ▾/▸),
    le QGroupBox checkable + QSS ne répondait plus au clic sur Flats/Bias.
v0.7.0 :
  - apparence sombre (QSS) + style Fusion ;
  - panneau de gauche plus étroit (230–320 px) ;
  - sections « Images / Darks / Flats / Bias » repliables individuellement (case à cocher,
    repliées sur la hauteur) — par défaut seules Images et Darks sont ouvertes ;
  - ajout de fichiers SANS réouverture de boîte de dialogue : deux boutons par liste
    (« Ajouter… » = fichiers, « Dossier… » = dossier entier) ;
  - chaque image a une croix ✕ à côté de son nom pour la supprimer de la liste ;
  - l'aperçu de la RÉFÉRENCE est chargé automatiquement dès que des lights sont ajoutées ;
  - la référence est par défaut l'image DU MILIEU de la liste (ref_index = N//2).
"""
from __future__ import annotations

from .i18n import language, set_language, t

import os
import sys

import numpy as np
from PySide6.QtCore import QEvent, Qt, QTimer, QSettings, QUrl
from PySide6.QtGui import QDesktopServices, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QAbstractScrollArea,
    QApplication,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QStackedWidget,
    QSplitter,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .maskwidget import MaskEditor
from .theme import DARK_QSS
from .widgets import CollapsibleBox, EmptyState, FileList, PathLabel, Segmented, StatusLabel
from .worker import ModelDownloader, StackWorker, StarWorker
from .preview import u16_to_qimage
from .rawio import SUPPORTED_EXTS, list_image_files, load_image_linear
from .zoomview import ZOOM_STEP, ResultCanvas, ZoomScroll

def _img_filter() -> str:
    """Filtre des boîtes de dialogue (traduit à l'utilisation, la langue étant lue au démarrage)."""
    return t("Images (*") + " *".join(SUPPORTED_EXTS) + ")"
SETTINGS = QSettings("AstroStack", "AstroStack")




class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        try:  # langue mémorisée (défaut : français) ; appliquée à la construction de l'interface
            set_language(str(SETTINGS.value("language", "fr")))
        except Exception:
            set_language("fr")
        self.setWindowTitle(t("AstroStack — empilement de paysages de nuit"))
        self.setMinimumSize(880, 620)
        self.resize(1120, 860)   # panneau gauche plus haut par défaut

        self._lights: list[str] = []
        self._ref_idx: int | None = None  # None = image du milieu par défaut ; set par clic dans la liste
        self._bad_lights: set[str] = set()   # images illisibles : ignorées, jamais choisies comme référence
        self._ref_error: str | None = None   # échec de lecture de la référence courante
        self._ref_cache = None  # ((chemin, date), image) — évite de re-décoder la référence RAW
        self._darks: list[str] = []
        self._flats: list[str] = []
        self._biases: list[str] = []
        self._out_dir = os.getcwd()
        self._last_dir = str(SETTINGS.value("last_dir", "")) or os.path.expanduser("~")
        self._worker: StackWorker | None = None
        self._result_full: QPixmap | None = None  # aperçu résultat, pleine résolution
        self._stack_base = None   # stack linéaire AVANT correction PL (pour réappliquer)
        self._meta: dict = {}     # meta_out rempli par le pipeline (sky, fg_w, stack_raw…)
        self._last_out: str | None = None   # TIFF du dernier empilement (source du mode étoiles)
        self._star_file: str | None = None  # image choisie dans le mode étoiles
        self._star_worker: StarWorker | None = None
        self._star_key = None
        self._star_full_shape: tuple[int, int] = (0, 0)
        self._star_mask_src: str | None = None   # source du masque ciel courant (« stack » ou chemin)
        self._star_mask_keep: np.ndarray | None = None   # masque ciel mis de côté (taille d'aperçu)
        self._star_mask_keep_src: str | None = None      # source à laquelle il appartient
        self._stack_run_mask: np.ndarray | None = None   # masque d'avant-plan du stacking en cours
        self._stack_fg_mask: np.ndarray | None = None    # masque d'avant-plan du dernier empilement terminé
        self._stack_fg_mask_new = False                   # True : pas encore repris dans le mode étoiles
        self._last_result: np.ndarray | None = None  # image linéaire affichée dans « Résultat »
        self._zoom_views_ready = False
        self._stacking = False    # empilement en cours
        self._star_busy = False   # retrait des étoiles en cours

        central = QWidget(self)
        self.setCentralWidget(central)
        root = QVBoxLayout(central)   # barre d'en-tête, puis panneau | aperçu
        root.setContentsMargins(4, 4, 4, 4)
        root.setSpacing(4)

        self.splitter = QSplitter(Qt.Horizontal)
        root.addWidget(self.splitter, 1)

        # ---------- panneau de gauche (étroit, scrollable, repliable) ----------
        left = QVBoxLayout()
        left.setContentsMargins(4, 4, 4, 4)
        left.setSpacing(3)

        box_img = CollapsibleBox(t("Images"), checked=True)   # ouvertes par défaut
        box_dark = CollapsibleBox(t("Darks (optionnel)"), checked=False)   # ouvertes par défaut
        box_flat = CollapsibleBox(t("Flats (optionnel)"), checked=False)  # repliées
        box_bias = CollapsibleBox(t("Bias (optionnel)"), checked=False)   # repliées
        self.list_lights = self._make_list_row(
            box_img, self._lights, t("Aucune image. Ajoutez les poses de votre série."), height=112)
        self.list_lights.setCursor(Qt.PointingHandCursor)
        self.list_lights.setToolTip(t("Cliquez sur une image pour en faire la RÉFÉRENCE (image de base de l'alignement)."))
        self.list_lights.itemClicked.connect(self._on_light_clicked)
        self.list_darks = self._make_list_row(box_dark, self._darks)
        self.list_darks.setToolTip(t("Images de calibration prises avec le capuchon, aux mêmes réglages que les lights."))
        self.list_flats = self._make_list_row(box_flat, self._flats)
        self.list_flats.setToolTip(t("Images uniformes de calibration pour corriger le vignettage et les poussières."))
        self.list_bias = self._make_list_row(box_bias, self._biases)
        self.list_bias.setToolTip(t("Images de calibration très courtes, capuchon fermé, pour corriger le signal de lecture."))
        for b in (box_img, box_dark, box_flat, box_bias):
            left.addWidget(b)

        box_out = QGroupBox(t("Dossier de sortie"))
        box_out.setToolTip(t("Dossier de destination des images produites par l’empilement."))
        lay_box_out = QVBoxLayout(box_out)
        lay_out = QHBoxLayout()
        lay_box_out.addLayout(lay_out)
        self.edit_out = PathLabel(self._out_dir)
        btn_browse = QPushButton(t("Choisir…"))
        btn_browse.setToolTip(t("Choisir le dossier où enregistrer le TIFF final et ses aperçus."))
        btn_browse.clicked.connect(self._browse_out)
        lay_out.addWidget(self.edit_out, 1)
        lay_out.addWidget(btn_browse)
        btn_open_out = QPushButton(t("Ouvrir"))
        btn_open_out.setToolTip(t("Ouvre le dossier de sortie dans le Finder ou l'Explorateur"))
        btn_open_out.clicked.connect(self._open_out_dir)
        lay_out.addWidget(btn_open_out)
        self.chk_stretched = QCheckBox(t("Écrire aussi un TIFF étiré"))
        self.chk_stretched.setToolTip(
            t("Crée à côté du TIFF linéaire une version 16 bits étirée (gamma 1/1,5), moins lumineuse. "
              "L'aperçu utilise le même gamma. Le TIFF linéaire reste celui à retoucher.")
        )
        self.chk_stretched.setChecked(True)
        lay_box_out.addWidget(self.chk_stretched)
        left.addWidget(box_out)


        box_mask = QGroupBox(t("Masque d'avant-plan"))
        box_mask.setToolTip(
            t("Peignez les éléments fixes en avant-plan ; les zones non peintes sont traitées comme le ciel.")
        )
        lay_mask = QVBoxLayout(box_mask)
        self.lbl_ref = QLabel(t("Référence : — (ajoutez des images)"))
        self.lbl_ref.setWordWrap(True)
        self.lbl_ref.setObjectName("refName")
        self.lbl_ref.setToolTip(t("Image de base utilisée pour l'alignement et l'aperçu : c'est l'image du MILIEU de la liste (modifiable en CLI avec --ref-index N)."))
        row_ref = QHBoxLayout()
        row_ref.addWidget(self.lbl_ref, 1)
        btn_mask = QPushButton(t("Recharger"))
        btn_mask.setToolTip(t("Recharge l'image de référence (celle choisie dans la liste, ou l'image du milieu). Le masque peint est effacé."))
        btn_mask.clicked.connect(lambda: self._load_reference_preview(force=True))
        row_ref.addWidget(btn_mask, 0, Qt.AlignTop)
        lay_mask.addLayout(row_ref)
        row_brush = QHBoxLayout()
        row_brush.addWidget(QLabel(t("Pinceau")))
        self.slider_brush = QSlider(Qt.Horizontal)
        self.slider_brush.setRange(4, 300)
        self.slider_brush.setValue(40)
        self.slider_brush.setToolTip(t("Diamètre du pinceau en pixels de l’aperçu. La molette sur l’image le modifie aussi."))
        self.slider_brush.valueChanged.connect(lambda v: setattr(self.mask_editor, "brush_size", v))
        row_brush.addWidget(self.slider_brush, 1)
        row_brush.addWidget(self._px_label(self.slider_brush))
        lay_mask.addLayout(row_brush)
        self.chk_edges = QCheckBox(t("S'arrêter aux bords"))
        self.chk_edges.setChecked(True)
        self.chk_edges.setToolTip(t("Le trait reste du côté où il commence et s’arrête là où la luminosité change nettement (crête, toit, arbre). Décochez pour peindre tout le disque."))
        self.chk_edges.toggled.connect(lambda v: setattr(self.mask_editor, "follow_edges", bool(v)))
        row_edges = QHBoxLayout()
        row_edges.addWidget(self.chk_edges, 1)
        self.btn_mask_undo, self.btn_mask_redo = self._history_buttons(lambda: self.mask_editor)
        row_edges.addWidget(self.btn_mask_undo)
        row_edges.addWidget(self.btn_mask_redo)
        lay_mask.addLayout(row_edges)
        row_tools = QHBoxLayout()
        self.chk_erase = QCheckBox(t("Gomme"))
        self.chk_erase.setToolTip(t("Active la gomme : les traits retirent le masque au lieu de peindre l’avant-plan."))
        self.chk_erase.toggled.connect(self._on_erase_toggled)
        row_tools.addWidget(self.chk_erase)
        row_tools.addStretch(1)
        lay_mask.addLayout(row_tools)
        btn_inv = QPushButton(t("Inverser"))
        btn_inv.setToolTip(t("Inverse le masque : peint ↔ non peint"))
        btn_inv.clicked.connect(lambda: self.mask_editor.invert_mask())
        row_tools.addWidget(btn_inv)
        btn_clear = QPushButton(t("Effacer"))
        btn_clear.setToolTip(t("Efface tout le masque peint (le masque bleu PL n'est pas touché)"))
        btn_clear.clicked.connect(lambda: self.mask_editor.clear_mask())
        row_tools.addWidget(btn_clear)


        btn_ml = QPushButton(t("Masque auto (ONNX)"))
        btn_ml.setToolTip(t("Détecte le ciel avec un modèle ONNX (SegFormer ADE20K), téléchargé au premier lancement. "
                            "Remplace le masque peint. Nécessite onnxruntime : pip install onnxruntime"))
        btn_ml.clicked.connect(self._ml_mask)
        lay_mask.addWidget(btn_ml)
        row_sky = QHBoxLayout()
        self.chk_top_sky = QCheckBox(t("Dégradé ciel"))
        self.chk_top_sky.setChecked(True)
        self.chk_top_sky.setToolTip(t("Masque ML : applique un dégradé vertical à la probabilité « ciel » — le HAUT de l'image est favorisé comme ciel (typique en astrophoto). Décochez pour désactiver."))
        row_sky.addWidget(self.chk_top_sky, 1)
        row_sky.addWidget(QLabel(t("Facteur")))
        self.spin_top_boost = QDoubleSpinBox()
        self.spin_top_boost.setRange(0.0, 3.0)
        self.spin_top_boost.setSingleStep(0.1)
        self.spin_top_boost.setDecimals(2)
        self.spin_top_boost.setValue(0.5)
        self.spin_top_boost.setMaximumWidth(80)
        self.spin_top_boost.setToolTip(t("Force du dégradé « haut = ciel » : 0 = neutre, 0,5 = normal (défaut), 1,0 et + = de plus en plus fort. N'agit que si la case est cochée."))
        row_sky.addWidget(self.spin_top_boost)
        lay_mask.addLayout(row_sky)
        self.chk_lum_refine = QCheckBox(t("Affiner la luminance"))
        self.chk_lum_refine.setChecked(True)
        self.chk_lum_refine.setToolTip(
            t("Corrige le masque auto avec la luminosité de la référence : les pixels sombres passent en "
              "avant-plan, les grandes zones très claires (lueur d'horizon) passent en ciel. "
              "Décochez pour garder la détection ONNX seule.")
        )
        lay_mask.addWidget(self.chk_lum_refine)
        form_lum = QFormLayout()   # une ligne par réglage : valeurs et unités lisibles en entier
        form_lum.setContentsMargins(20, 0, 0, 0)
        self.spin_lum_thr = QSpinBox()
        self.spin_lum_thr.setRange(0, 255)
        self.spin_lum_thr.setSpecialValueText("auto")
        self.spin_lum_thr.setValue(0)
        self.spin_lum_thr.setToolTip(
            t("Luminance (1 à 255) sous laquelle un pixel est classé avant-plan. "
              "Plus haut = plus de pixels sombres en avant-plan. « auto » : seuil d'Otsu.")
        )
        form_lum.addRow(t("Seuil"), self.spin_lum_thr)
        self.spin_edge_band = QSpinBox()
        self.spin_edge_band.setRange(0, 200)
        self.spin_edge_band.setSuffix(" px")
        self.spin_edge_band.setValue(40)
        self.spin_edge_band.setToolTip(
            t("Largeur de la bande, autour du bord du masque, où le bord est recalé sur l'image en pleine "
              "résolution : retrouve les branches fines devant un ciel clair. 0 = désactivé.")
        )
        form_lum.addRow(t("Bande"), self.spin_edge_band)
        self.spin_mask_res = QSpinBox()
        self.spin_mask_res.setRange(800, 3200)
        self.spin_mask_res.setSingleStep(400)
        self.spin_mask_res.setValue(2000)
        self.spin_mask_res.setSuffix(" px")
        self.spin_mask_res.setToolTip(
            t("Grand côté de l'image sur laquelle le masque est calculé. Plus grand = détails plus fins, "
              "mais plus lent. Recommandé : 2000 px.")
        )
        form_lum.addRow(t("Résolution"), self.spin_mask_res)
        self.btn_lum_reset = QPushButton(t("Par défaut"))   # remet les paramètres de luminance par défaut
        self.btn_lum_reset.setToolTip(
            t("Remet l'affinage par la luminance à ses valeurs d'origine : "
              "activé, seuil auto, bande 40 px, résolution 2000 px.")
        )
        self.btn_lum_reset.clicked.connect(self._reset_lum_params)
        form_lum.addRow(self.btn_lum_reset)
        lay_mask.addLayout(form_lum)
        # marge de recalage autour de l'avant-plan, UNIQUEMENT pour l'empilement
        # (pas affichée, pas exportée, pas utilisée par la PL). Augmenter pour les fantômes d'arbres.
        row_grow = QHBoxLayout()
        row_grow.setContentsMargins(0, 0, 0, 0)
        row_grow.addWidget(QLabel(t("Marge empilement (px)")))
        self.spin_stack_grow = QSpinBox()
        self.spin_stack_grow.setRange(0, 100)
        self.spin_stack_grow.setValue(2)
        self.spin_stack_grow.setMaximumWidth(64)
        self.spin_stack_grow.setToolTip(
            t("Élargit l'avant-plan de N px pour le SEUL empilement : le ciel n'est pas recalé "
            "sur les bords des arbres et des objets fixes (fantômes). Ne change pas le masque "
            "affiché ni la correction de pollution lumineuse. Défaut 20 px.")
        )
        row_grow.addWidget(self.spin_stack_grow)
        row_grow.addStretch(1)
        lay_mask.addLayout(row_grow)

        def _layout_widgets(lay):
            out = []
            for i in range(lay.count()):
                it = lay.itemAt(i)
                if it.widget() is not None:
                    out.append(it.widget())
                elif it.layout() is not None:
                    out += _layout_widgets(it.layout())
            return out
        # réglages avancés du masque, visibles seulement en mode expert
        self._expert_mask = (_layout_widgets(row_sky) + [self.chk_lum_refine, self.btn_lum_reset]
                             + _layout_widgets(form_lum))
        self._mask_tools = [self.slider_brush, self.chk_edges, self.chk_erase, btn_inv, btn_clear, btn_ml]
        self._btn_ref_reload = btn_mask
        left.addWidget(box_mask)


        box_opt = CollapsibleBox(t("Options d'empilement"), checked=True)   # repliable comme Darks/Flats/Bias
        form = QFormLayout()
        self.combo_mode = QComboBox()
        self.combo_mode.setMinimumWidth(0)
        self.combo_mode.addItems([t("Sigma clipping"), t("Moyenne simple")])
        self.combo_mode.setToolTip(
            t("Sigma clipping rejette les valeurs aberrantes entre les poses ; la moyenne simple "
              "inclut toutes les poses sans rejet.")
        )
        form.addRow(t("Empilement"), self.combo_mode)
        self.spin_kappa = QDoubleSpinBox()
        self.spin_kappa.setRange(1.0, 10.0)
        self.spin_kappa.setValue(2.5)
        self.spin_kappa.setMaximumWidth(90)
        self.spin_kappa.setToolTip(
            t("Seuil du rejet sigma : une valeur plus basse rejette davantage de pixels aberrants ; "
              "augmentez-la si des détails fixes manquent. Défaut : 2,5.")
        )
        form.addRow(t("Kappa (sigma)"), self.spin_kappa)
        self.combo_scale = QComboBox()
        self.combo_scale.setMinimumWidth(0)
        self.combo_scale.addItems(["100 %", "50 %", "25 %"])
        self.combo_scale.setToolTip(t("100 % = pleine résolution de travail"))
        form.addRow(t("Résolution"), self.combo_scale)
        self.chk_ecc = QCheckBox(t("Affiner l'alignement (ECC)"))
        self.chk_ecc.setChecked(True)
        self.chk_ecc.setToolTip(
            t("Après l'alignement par étoiles (homographie), un affinage photométrique ECC "
            "réajuste chaque pose sur le ciel : corrige les traînées résiduelles, surtout "
            "sur les bords de l'image. Désactivez uniquement si une pose résiste mal.")
        )
        form.addRow(self.chk_ecc)
        self.chk_local = QCheckBox(t("Warp local (TPS) — coins"))
        self.chk_local.setChecked(True)
        self.chk_local.setToolTip(
            t("Warp local par thin-plate spline à partir des étoiles appariées, réparties sur "
            "tout le champ (coins compris) : corrige ce qu'une homographie ne peut pas "
            "modéliser, notamment la distorsion de l'objectif — cause classique des traînées "
            "d'étoiles dans les coins. Désactivez si une pose pose problème.")
        )
        form.addRow(self.chk_local)
        # performances (mode expert) : algorithme de dématriçage et lectures RAW en parallèle
        self.combo_demosaic = QComboBox()
        self.combo_demosaic.setMinimumWidth(0)
        self.combo_demosaic.addItems([t("Auto"), "AHD", "PPG", t("Linéaire")])
        self.combo_demosaic.setToolTip(
            t("Algorithme de dématriçage des RAW. Auto : AHD en Précis, PPG en Rapide. "
              "Linéaire est le plus rapide mais le moins détaillé.")
        )
        form.addRow(t("Dématriçage"), self.combo_demosaic)
        self.spin_threads = QSpinBox()
        self.spin_threads.setRange(1, 6)
        self.spin_threads.setValue(2)
        self.spin_threads.setMaximumWidth(90)
        self.spin_threads.setToolTip(
            t("Nombre de RAW lus en parallèle. Ne change pas le résultat, mais consomme plus de mémoire.")
        )
        form.addRow(t("Lectures parallèles"), self.spin_threads)
        self.spin_denoise = QDoubleSpinBox()
        self.spin_denoise.setRange(0.0, 1.0)
        self.spin_denoise.setSingleStep(0.05)
        self.spin_denoise.setDecimals(2)
        self.spin_denoise.setValue(0.0)
        self.spin_denoise.setMaximumWidth(90)
        self.spin_denoise.setToolTip(
            t("Après l'empilement, débruite uniformément la chrominance puis la luminance du ciel et de l'avant-plan. "
              "Force de 0 à 1 ; 0 = désactivé.")
        )
        form.addRow(t("Débruitage uniforme"), self.spin_denoise)
        form.labelForField(self.spin_denoise).setToolTip(
            t("Après l'empilement, débruite uniformément la chrominance puis la luminance du ciel et de l'avant-plan. "
              "Force de 0 à 1 ; 0 = désactivé.")
        )
        self.spin_fg_chroma = QSpinBox()
        self.spin_fg_chroma.setRange(0, 100)
        self.spin_fg_chroma.setValue(50)
        self.spin_fg_chroma.setSuffix(" %")
        self.spin_fg_chroma.setMaximumWidth(90)
        self.spin_fg_chroma.setToolTip(
            t("Lisse le bruit de couleur de l'avant-plan sans toucher à sa luminance ni au ciel. "
              "Nécessite un masque d'avant-plan. 0 % = désactivé ; défaut : 50 %.")
        )
        form.addRow(t("Débruitage chromatique"), self.spin_fg_chroma)
        form.labelForField(self.spin_fg_chroma).setToolTip(
            t("Lisse le bruit de couleur de l'avant-plan sans toucher à sa luminance ni au ciel. "
              "Nécessite un masque d'avant-plan. 0 % = désactivé ; défaut : 50 %.")
        )
        self._expert_mask += [form.labelForField(self.combo_demosaic), self.combo_demosaic,
                              form.labelForField(self.spin_threads), self.spin_threads,
                              form.labelForField(self.spin_denoise), self.spin_denoise,
                              form.labelForField(self.spin_fg_chroma), self.spin_fg_chroma]
        box_opt.addLayout(form)
        left.addWidget(box_opt)

        box_lp = CollapsibleBox(t("Pollution lumineuse"), checked=False)   # repliée par défaut
        lay_lp = QVBoxLayout()
        lay_lp.setContentsMargins(2, 2, 2, 2)
        lay_lp.setSpacing(2)
        self.chk_lp = QCheckBox(t("Corriger la pollution lumineuse"))
        self.chk_lp.setToolTip(t("Post-empilement, en linéaire : soustrait le gradient de fond de ciel. "
                               "Le ciel est détecté par le masque automatique (ONNX) ; l'avant-plan n'est jamais modifié."))
        lay_lp.addWidget(self.chk_lp)
        row_lp2 = QHBoxLayout()
        row_lp2.addWidget(QLabel(t("Force")))
        self.spin_lp = QSlider(Qt.Horizontal)   # curseur (0–100 %, 100 % = maximum)
        self.spin_lp.setRange(0, 100)
        self.spin_lp.setValue(100)
        self.spin_lp.setToolTip(t("Force de la correction PL : 100 % = correction complète (maximum), 0 % = off."))
        self.lbl_lp_val = QLabel("100 %")
        self.lbl_lp_val.setMinimumWidth(40)
        self.spin_lp.valueChanged.connect(lambda v: self.lbl_lp_val.setText(f"{v} %"))
        row_lp2.addWidget(self.spin_lp, 1)
        row_lp2.addWidget(self.lbl_lp_val)
        row_lp2.addStretch(1)
        lay_lp.addLayout(row_lp2)
        row_lp3 = QHBoxLayout()
        row_lp3.addWidget(QLabel(t("Fondu")))
        self.spin_lp_feather = QDoubleSpinBox()
        self.spin_lp_feather.setRange(-1.0, 200.0)
        self.spin_lp_feather.setSingleStep(2.0)
        self.spin_lp_feather.setDecimals(0)
        self.spin_lp_feather.setValue(-1.0)
        self.spin_lp_feather.setSpecialValueText("auto")
        self.spin_lp_feather.setMaximumWidth(70)
        self.spin_lp_feather.setSuffix(" px")
        self.spin_lp_feather.setToolTip(
            t("Douceur de la transition entre ciel corrigé et avant-plan, pour éviter un halo. "
              "« auto » : adaptée à la taille de l'image. 0 = bord net.")
        )
        row_lp3.addWidget(self.spin_lp_feather)
        lay_lp.addLayout(row_lp3)
        # cible du fond et forme commune (défauts : médiane + forme commune)
        # zone à exclure du CALCUL de la PL (nuages), peinte en bleu. Décochée, le pinceau
        # revient à l'avant-plan rouge (masque d'alignement). Ce n'est pas de l'avant-plan : la zone
        # reste corrigée, elle ne sert qu'à estimer le fond.
        row_fit = QHBoxLayout()
        row_fit.setContentsMargins(0, 0, 0, 0)
        self.chk_fit = QCheckBox(t("Peindre zone PL (bleu)"))
        self.chk_fit.setToolTip(
            t("Coché : le pinceau peint en BLEU une zone exclue du calcul de la PL (nuages lumineux). "
            "Décoché : le pinceau revient à l'avant-plan rouge du masque d'alignement.")
        )
        self.chk_fit.toggled.connect(lambda v: setattr(self.mask_editor, "paint_fit", bool(v)))
        row_fit.addWidget(self.chk_fit)
        row_fit.addStretch(1)
        btn_reset_pl = QPushButton(t("Effacer zone bleue"))
        btn_reset_pl.setToolTip(t("Efface la zone bleue d'exclusion PL. Le masque d'alignement (rouge) n'est pas modifié."))
        btn_reset_pl.clicked.connect(lambda: self.mask_editor.clear_fit_mask())
        row_fit.addWidget(btn_reset_pl)
        lay_lp.addLayout(row_fit)
        self._mask_tools += [self.chk_fit, btn_reset_pl]
        row_lp4 = QHBoxLayout()
        row_lp4.setContentsMargins(0, 0, 0, 0)
        row_lp4.addWidget(QLabel(t("Cible")))
        self.combo_lp_target = QComboBox()
        self.combo_lp_target.addItems([t("Médiane (défaut)"), t("Ciel sombre")])
        self.combo_lp_target.setToolTip(
            t("Médiane : le niveau médian du ciel est conservé (le ciel sombre est éclairci au même niveau). "
            "Ciel sombre : seule la pollution est retirée, le ciel le plus sombre reste tel quel "
            "(les zones très éclairées sont plus assombries).")
        )
        row_lp4.addWidget(self.combo_lp_target, 1)
        lay_lp.addLayout(row_lp4)
        self.chk_lp_shared = QCheckBox(t("Forme commune (anti-dominante)"))
        self.chk_lp_shared.setChecked(True)
        self.chk_lp_shared.setToolTip(
            t("Ajuste une seule forme de gradient pour les trois couleurs, avec une amplitude par canal. "
            "Évite la dominante bleue sous les nuages chauds. Décochez pour un gradient indépendant par canal.")
        )
        lay_lp.addWidget(self.chk_lp_shared)
        self.btn_lp_redo = QPushButton(t("Réappliquer PL"))
        self.btn_lp_redo.setEnabled(False)
        self.btn_lp_redo.setToolTip(
            t("Recalcule la correction avec les réglages actuels sur le dernier empilement, sans le refaire, "
              "et enregistre un nouveau TIFF. Disponible après un empilement.")
        )
        self.btn_lp_redo.clicked.connect(self._redo_lp)
        lay_lp.addWidget(self.btn_lp_redo)
        box_lp.addLayout(lay_lp)
        left.addWidget(box_lp)


        # ---------- pied du panneau : toujours visible, quel que soit le défilement ----------
        footer = QVBoxLayout()
        footer.setContentsMargins(4, 8, 4, 4)
        footer.setSpacing(5)
        row_speed = QHBoxLayout()
        row_speed.addWidget(QLabel(t("Calcul")))
        row_speed.addStretch(1)
        seg_speed = Segmented(t("Précis"), t("Rapide"))   # Précis (défaut) = résultat de référence
        self.btn_speed = seg_speed.right
        for b in (seg_speed.left, seg_speed.right):
            b.setToolTip(
                t("Précis : résultat de référence.\n"
                "Rapide : RAW décodés à demi-taille si résolution ≤ 50 %, poses non recalculées en "
                "sigma clipping, calcul allégé. Peut légèrement dégrader la qualité.")
            )
        self.btn_speed.toggled.connect(self._set_speed_mode)
        row_speed.addWidget(seg_speed)
        footer.addLayout(row_speed)
        row_run = QHBoxLayout()
        self.btn_run = QPushButton(t("Lancer l'empilement"))
        self.btn_run.setObjectName("primary")
        self.btn_run.setToolTip(t("Calibrer, aligner et empiler les lights avec les réglages actuels."))
        self.btn_run.clicked.connect(self._run)
        row_run.addWidget(self.btn_run, 1)
        self.btn_stop = QPushButton(t("Arrêter"))
        self.btn_stop.setObjectName("danger")
        self.btn_stop.setEnabled(False)
        self.btn_stop.setToolTip(t("Annuler l'empilement en cours"))
        self.btn_stop.clicked.connect(self._on_stop)
        row_run.addWidget(self.btn_stop)
        footer.addLayout(row_run)

        self.progress = QProgressBar()
        self.progress.setToolTip(t("Avancement de l’étape de traitement en cours."))
        footer.addWidget(self.progress)
        self.lbl_status = StatusLabel()
        footer.addWidget(self.lbl_status)

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setToolTip(t("Messages, diagnostics et temps de chaque étape du traitement."))
        self.log.setMaximumBlockCount(500)
        self.log.setMinimumHeight(56)   # anti-compression
        self.log.setMaximumHeight(80)
        self.log.setLineWrapMode(QPlainTextEdit.WidgetWidth)          # le log revient à la ligne -> aucune barre horizontale
        self.log.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)   # aucune barre de scroll horizontale en bas du panneau
        footer.addWidget(self.log)
        left.addStretch(1)   # l'espace libre va ici, pas aux listes d'images

        panel = QWidget()
        panel.setLayout(left)
        self.panel_scroll = QScrollArea()
        self.panel_scroll.setWidgetResizable(True)   # le contenu ne se compresse plus (défilement si trop haut)
        self.panel_scroll.setFrameShape(QFrame.NoFrame)
        self.panel_scroll.setWidget(panel)
        self.panel_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)  # le contenu tient dans la largeur allouée
        self.panel_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)     # seule la barre VERTICALE reste possible (défilement haut/bas)
        # AUCUNE barre HORIZONTALE visible dans le panneau gauche, quoi qu'il arrive :
        # policy off + scrollbar elle-même cachée + QSS hauteur 0 sur toute barre horizontale
        # (y compris celles des widgets internes : log, listes…) — catch-all QAbstractScrollArea
        self.panel_scroll.horizontalScrollBar().setVisible(False)
        self.panel_scroll.widget().setMinimumWidth(0)
        for _w in self.panel_scroll.findChildren(QAbstractScrollArea):
            _w.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            _w.horizontalScrollBar().setVisible(False)
        self.panel_scroll.setStyleSheet(
            "QScrollArea { border: none; background: transparent; }"
            "QScrollArea QScrollBar:horizontal { height: 0px; }"  # même "shown", une barre horizontale fait 0 px de haut -> invisible
        )
        # éléments masqués en mode simple (les valeurs restent celles de l'interface)
        # (barre de progression et état restent visibles en mode simple)
        self._expert_only = [box_flat, box_bias, box_opt, box_lp, self.log]
        self._file_boxes = [(box_img, self._lights), (box_dark, self._darks),
                            (box_flat, self._flats), (box_bias, self._biases)]
        self.stack_panel = self._with_footer(self.panel_scroll, footer)
        self.star_panel = self._build_star_panel()
        self.left_stack = QStackedWidget()
        self.left_stack.addWidget(self.stack_panel)   # index 0 : mode normal
        self.left_stack.addWidget(self.star_panel)     # index 1 : mode étoiles
        self.left_stack.setMinimumWidth(360)
        self.left_stack.setMaximumWidth(360)
        # ---------- zone droite ----------
        right = QVBoxLayout()
        right.setContentsMargins(4, 4, 4, 4)
        # en-tête : ce qu'on fait (espace de travail), niveau de détail, session
        header = QHBoxLayout()
        header.setContentsMargins(4, 2, 4, 2)
        self.btn_toggle = QPushButton()
        self.btn_toggle.setCheckable(True)
        self.btn_toggle.setChecked(True)
        self.btn_toggle.setText(t("Masquer le panneau"))
        self.btn_toggle.setToolTip(t("Afficher / masquer le panneau de contrôle"))
        self.btn_toggle.toggled.connect(self._toggle_panel)
        seg_star = Segmented(t("Empilement"), t("Mode étoiles"))
        self.btn_star = seg_star.right
        seg_star.left.setToolTip(t("Calibrer, aligner et empiler une série d'images."))
        self.btn_star.setToolTip(t("Mode étoiles : supprime les étoiles de l'empilement ou d'une autre image."))
        self.btn_star.toggled.connect(self._set_star_mode)
        seg_expert = Segmented(t("Simple"), t("Expert"))
        self.btn_expert = seg_expert.right
        seg_expert.left.setToolTip(t("L'essentiel : images, darks, dossier de sortie, masque et lancement."))
        self.btn_expert.setToolTip(t("Tous les réglages et le journal de traitement."))
        self.btn_expert.toggled.connect(self._set_expert_mode)
        self.btn_reset = QPushButton(t("Réinitialiser"))
        self.btn_reset.setToolTip(
            t("Retire les images, masques et aperçus, puis remet les paramètres de traitement et de pollution "
              "lumineuse par défaut. Le dossier de sortie et les fichiers exportés sont conservés.")
        )
        self.btn_reset.clicked.connect(self._reset_workspace)
        # bascule de langue (FR / EN) : visible en mode simple et expert ; effet au prochain lancement
        self.btn_lang = QPushButton("English" if language() == "fr" else "Français")
        self.btn_lang.setToolTip("Switch language / Changer de langue (takes effect at next start / au prochain lancement)")
        self.btn_lang.clicked.connect(self._toggle_language)
        header.addWidget(seg_star)
        header.addSpacing(8)
        header.addWidget(seg_expert)
        header.addSpacing(8)
        header.addWidget(self.btn_toggle)
        header.addStretch(1)
        header.addWidget(self.btn_reset)
        header.addWidget(self.btn_lang)
        root.insertLayout(0, header)

        # barre de zoom : agit sur l'onglet affiché (Référence ou Résultat)
        zoom_w = QWidget()
        zoom_w.setObjectName("zoomBar")
        zoom_bar = QHBoxLayout(zoom_w)
        zoom_bar.setContentsMargins(0, 0, 0, 3)
        zoom_bar.setSpacing(4)
        btn_zm = QPushButton("−")
        btn_zp = QPushButton("+")
        btn_zfit = QPushButton(t("Ajuster"))
        btn_z100 = QPushButton("100 %")
        btn_zfit.setCheckable(True)   # allumé tant que l'aperçu est ajusté à la fenêtre
        self.btn_zfit = btn_zfit
        for b in (btn_zm, btn_zp):
            b.setFixedWidth(28)
        btn_zm.setToolTip(t("Dézoomer (Ctrl + molette)"))
        btn_zp.setToolTip(t("Zoomer (Ctrl + molette)"))
        btn_zfit.setToolTip(t("Ajuster à la fenêtre et centrer"))
        btn_z100.setToolTip(t("Taille réelle (100 %)"))
        self.lbl_zoom = QLabel("")
        self.lbl_zoom.setMinimumWidth(48)
        self.lbl_zoom.setAlignment(Qt.AlignCenter)
        self.lbl_zoom.setToolTip(t("Niveau de zoom de l’aperçu actuellement affiché."))
        btn_zm.clicked.connect(lambda: self._zoom_current(1.0 / ZOOM_STEP))
        btn_zp.clicked.connect(lambda: self._zoom_current(ZOOM_STEP))
        btn_zfit.clicked.connect(lambda: (self._zoom_view().zoom_fit(), self._update_zoom_label()))
        btn_z100.clicked.connect(lambda: (self._zoom_view().zoom_100(), self._update_zoom_label()))
        for w_ in (btn_zm, self.lbl_zoom, btn_zp, btn_zfit, btn_z100):
            zoom_bar.addWidget(w_)
        self._zoom_btns = [btn_zm, btn_zp, btn_zfit, btn_z100]
        try:
            expert0 = bool(SETTINGS.value("expert_mode", False, type=bool))
        except Exception:
            expert0 = False
        self.btn_expert.setChecked(expert0)   # déclenche _set_expert_mode
        self._set_expert_mode(expert0)
        try:
            fast0 = bool(SETTINGS.value("fast_mode", False, type=bool))
        except Exception:
            fast0 = False
        self.btn_speed.setChecked(fast0)
        self._set_speed_mode(fast0)

        self.tabs = QTabWidget()
        self.tabs.setCornerWidget(zoom_w, Qt.TopRightCorner)   # le zoom agit sur l'aperçu : il est avec lui
        self.mask_editor = MaskEditor()
        self.mask_scroll = ZoomScroll()
        self.mask_scroll.setWidget(self.mask_editor)
        self.mask_editor.installEventFilter(self)          # molette = pinceau ; Ctrl+molette = zoom
        self.mask_scroll.viewport().installEventFilter(self)
        key = QKeySequence("Ctrl+O").toString(QKeySequence.NativeText)
        self._ref_empty_texts = (
            t("Ajoutez votre série de poses"),
            t("RAW, TIFF ou PNG. L'image du milieu servira de référence : c'est sur elle que vous peindrez "
              "l'avant-plan à garder fixe. Raccourci : {k}").format(k=key),
        )
        self.ref_empty = EmptyState(*self._ref_empty_texts, t("Ajouter des images…"),
                                    lambda: self._add_files(self._lights, self.list_lights))
        self.ref_stack = QStackedWidget()
        self.ref_stack.addWidget(self.ref_empty)
        self.ref_stack.addWidget(self.mask_scroll)
        self.mask_editor.image_changed.connect(self._refresh_actions)
        self.mask_editor.history_changed.connect(self._refresh_history)
        self.tabs.addTab(self.ref_stack, t("Référence"))
        self.tabs.setTabToolTip(0, t("Image de référence : peignez ici les éléments fixes de l’avant-plan."))
        self.result_canvas = ResultCanvas(
            t("Aucun résultat pour l'instant. L'image empilée s'affichera ici."),
            t("Aperçu de l’empilement terminé."))
        self.result_scroll = ZoomScroll()
        self.result_scroll.setWidget(self.result_canvas)
        self.result_canvas.installEventFilter(self)
        self.result_scroll.viewport().installEventFilter(self)
        self.result_stack = QStackedWidget()
        self.result_stack.addWidget(self.result_scroll)      # page 0 : résultat de l'empilement
        self.tabs.addTab(self.result_stack, t("Résultat"))   # page 1 (mode étoiles) ajoutée ci-dessous
        self.tabs.setTabToolTip(1, t("Aperçu de l’image empilée ; utilisez les commandes de zoom pour l’inspecter."))
        self.starless_canvas = ResultCanvas(
            t("Aucune image sans étoiles. Passez en mode étoiles, puis « Retirer les étoiles »."),
            t("Aperçu de l'image sans étoiles."))
        self.starless_scroll = ZoomScroll()
        self.starless_scroll.setWidget(self.starless_canvas)
        self.starless_canvas.installEventFilter(self)
        self.starless_scroll.viewport().installEventFilter(self)
        self.starless_scroll.resized.connect(self._update_zoom_label)
        self.tabs.addTab(self.starless_scroll, t("Sans étoiles"))
        self._build_star_editor_tab()
        self.tabs.currentChanged.connect(lambda _i: self._update_zoom_label())
        self.mask_scroll.resized.connect(self._update_zoom_label)
        self.result_scroll.resized.connect(self._update_zoom_label)
        self._zoom_views_ready = True
        right.addWidget(self.tabs, 1)

        rightw = QWidget()
        rightw.setLayout(right)

        self.splitter.addWidget(self.left_stack)
        self.splitter.addWidget(rightw)
        self.splitter.setChildrenCollapsible(True)
        self.splitter.setSizes([256, 864])

        geo = SETTINGS.value("geometry")
        if geo is not None:
            self.restoreGeometry(geo)
        if SETTINGS.value("panel_visible", True, type=bool) is False:
            self.btn_toggle.setChecked(False)

        # ---------- raccourcis clavier (Ctrl = ⌘ sur macOS) ----------
        self._shortcuts = {
            "Ctrl+O": (t("Ajouter des images…"), lambda: self._add_files(self._lights, self.list_lights)),
            "Ctrl+Shift+O": (t("Ajouter un dossier d'images…"), lambda: self._add_dir(self._lights, self.list_lights)),
            "Ctrl+D": (t("Ajouter des darks…"), lambda: self._add_files(self._darks, self.list_darks)),
            "Ctrl+Shift+D": (t("Ajouter un dossier de darks…"), lambda: self._add_dir(self._darks, self.list_darks)),
            "Ctrl+M": (t("Générer le masque automatique (ONNX)"), self._ml_mask),
            "Ctrl+Return": (t("Lancer l'empilement"), self._run),
            "Escape": (t("Arrêter l'empilement"), self._on_stop),
            "Ctrl+Z": (t("Annuler la dernière action sur le masque"), lambda: self._active_editor().undo()),
            "Ctrl+Shift+Z": (t("Rétablir l'action annulée"), lambda: self._active_editor().redo()),
            "Ctrl+Y": (t("Rétablir l'action annulée"), lambda: self._active_editor().redo()),
            t("X"): (t("Gomme (on/off)"), self._toggle_erase),
            "B": (t("S'arrêter aux bords (on/off)"), self._toggle_edges),
            t("I"): (t("Inverser le masque"), self._invert_current),
            "+": (t("Pinceau plus gros"), lambda: self._bump_brush(+10)),
            "=": (t("Pinceau plus gros (clavier US)"), lambda: self._bump_brush(+10)),
            "-": (t("Pinceau plus petit"), lambda: self._bump_brush(-10)),
            "_": (t("Pinceau plus petit (clavier US)"), lambda: self._bump_brush(-10)),
        }
        for keys, (_tip, fn) in self._shortcuts.items():
            sc = QShortcut(QKeySequence(keys), self)
            sc.setContext(Qt.WindowShortcut)
            sc.activated.connect(fn)
        sc_help = QShortcut(QKeySequence("F1"), self)
        sc_help.setContext(Qt.WindowShortcut)
        sc_help.activated.connect(self._show_shortcuts)

        # modèle du masque automatique : téléchargé en arrière-plan (voir start_model_download)
        self._model_dl = ModelDownloader(self)
        self._model_dl.progressed.connect(self._on_model_progress)
        self._model_dl.done.connect(self._on_model_done)
        self._model_dl.failed.connect(self._on_model_failed)
        self._model_pending = None   # masque demandé pendant le téléchargement
        self._model_status_prev = {}

        central.setFocusPolicy(Qt.ClickFocus)   # pas de bouton entouré au démarrage
        central.setFocus()
        self._refresh_actions()
        self._status_ready()
        self._log(t("Prêt. Ajoutez des lights (RAW CR2/DNG/…) — l'aperçu de la référence (image du milieu) se charge automatiquement."))

    # ---------- persistance ----------
    def closeEvent(self, ev) -> None:
        self._zoom_views_ready = False
        self._model_dl.cancel()
        SETTINGS.setValue("geometry", self.saveGeometry())
        SETTINGS.setValue("panel_visible", self.btn_toggle.isChecked())
        super().closeEvent(ev)

    def _toggle_panel(self, checked: bool) -> None:
        self.left_stack.setVisible(checked)
        self.btn_toggle.setText(t("Masquer le panneau") if checked else t("Afficher le panneau"))

    # ---------- listes de fichiers (✕ par item, ajout fichiers/dossier séparé) ----------
    def _make_list_row(self, box: CollapsibleBox, backing: list[str],
                       empty_text: str | None = None, height: int = 60) -> QListWidget:
        lst = FileList(empty_text or t("Aucun fichier."))
        lst.setMinimumHeight(min(height, 80))   # anti-compression
        lst.setMaximumHeight(height)
        lst.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)  # pas de barre horizontale dans le panneau
        lst.setTextElideMode(Qt.ElideMiddle)                      # noms de fichiers longs tronqués avec « … »
        box.addWidget(lst)
        row = QHBoxLayout()
        btn_files = QPushButton(t("Ajouter…"))   # boîte de dialogue FICHiers (ne se rouvre pas ensuite)
        btn_files.setToolTip(t("Ajouter des fichiers à cette liste de calibration ou d’images."))
        btn_clear = QPushButton(t("Vider la liste"))  # remplace « Dossier… » (raccourci Ctrl+Maj+O conservé)
        btn_clear.setToolTip(t("Retire toutes les images de cette liste"))
        btn_files.clicked.connect(lambda: self._add_files(backing, lst))
        btn_clear.clicked.connect(lambda: self._clear_list(backing, lst))
        row.addWidget(btn_files)
        row.addWidget(btn_clear)
        box.addLayout(row)
        lst.clear_button = btn_clear   # actif seulement si la liste contient des fichiers
        return lst

    def _add_item(self, lst: QListWidget, backing: list[str], path: str) -> None:
        item = QListWidgetItem()
        item.setData(Qt.UserRole, path)
        w = QWidget()
        w.setObjectName("fileRow")
        w.setToolTip(path)
        h = QHBoxLayout(w)
        h.setContentsMargins(2, 0, 2, 0)
        h.setSpacing(4)
        btn = QToolButton()
        btn.setText("✕")
        btn.setCursor(Qt.PointingHandCursor)
        btn.setToolTip(t("Supprimer cette image de la liste"))
        btn.clicked.connect(lambda _checked=False, it=item: self._remove_item(lst, backing, it))
        # pastille verte sur la photo de référence (couleur fixée par _highlight_ref)
        dot = QLabel("●")
        dot.setObjectName("refdot")
        dot.setToolTip(t("Image de référence"))
        dot.setStyleSheet("color: transparent; font-size: 13px;")
        lab = QLabel(os.path.basename(path))
        lab.setObjectName("name")
        h.addWidget(btn)
        h.addWidget(dot)
        h.addWidget(lab, 1)
        item.setSizeHint(w.sizeHint())
        lst.addItem(item)
        lst.setItemWidget(item, w)
        backing.append(path)
        if backing is self._lights:
            self._bad_lights.discard(path)   # fichier ajouté de nouveau : nouvel essai

    def _remove_item(self, lst: QListWidget, backing: list[str], item: QListWidgetItem) -> None:
        row = lst.row(item)
        lst.takeItem(row)
        if 0 <= row < len(backing):
            backing.pop(row)
        self._on_lists_changed()

    def _add_files(self, backing: list[str], lst: QListWidget) -> None:
        if self._stacking:   # le pipeline lit ces listes pendant l'empilement
            self._status(t("Liste verrouillée pendant l'empilement."))
            return
        # Dialogue NATIF (navigation garantie) : sous macOS, le panneau affiche les
        # vignettes des images comme le Finder en mode icônes / colonnes.
        files, _sel = QFileDialog.getOpenFileNames(
            self,
            t("Choisir des images"),
            self._last_dir,
            _img_filter() + t(";;Tous les fichiers (*)"),
        )
        if not files:
            return
        self._last_dir = os.path.dirname(files[0]) or self._last_dir
        SETTINGS.setValue("last_dir", self._last_dir)
        for f in files:
            self._add_item(lst, backing, f)
        self._log(t("{n} fichier(s) ajouté(s) ({m} au total).").format(n=len(files), m=len(backing)))
        self._on_lists_changed()

    def _set_ref_label(self, name: str | None) -> None:
        """v1.2.0 : pastille verte quand une référence est active, grise sinon."""
        import html as _html
        if name:
            self.lbl_ref.setTextFormat(Qt.RichText)
            self.lbl_ref.setText(t("Référence : {name}").format(name=_html.escape(name)))
        else:
            self.lbl_ref.setTextFormat(Qt.PlainText)
            self.lbl_ref.setText(t("Référence : — (ajoutez des images)"))

    def _clear_list(self, backing: list[str], lst: QListWidget) -> None:
        backing.clear()
        lst.clear()
        self._log(t("Liste vidée."))
        self._on_lists_changed()

    def _add_dir(self, backing: list[str], lst: QListWidget) -> None:
        if self._stacking:   # le pipeline lit ces listes pendant l'empilement
            self._status(t("Liste verrouillée pendant l'empilement."))
            return
        d = QFileDialog.getExistingDirectory(self, t("Choisir un dossier d'images"), self._last_dir)
        if not d:
            return
        files = list_image_files(d)
        for f in files:
            self._add_item(lst, backing, f)
        self._log(t("{n} fichier(s) du dossier {d} ({m} au total).").format(n=len(files), d=os.path.basename(d), m=len(backing)))
        self._on_lists_changed()

    def _on_lists_changed(self) -> None:
        """Dès que la liste des lights change : ajuste la référence et recharge l'aperçu
        si l'utilisateur n'a pas encore peint de masque."""
        if self._ref_idx is not None and self._ref_idx >= len(self._lights):
            self._ref_idx = None
        if self._lights:
            self._load_reference_preview(force=False)
        else:
            self._ref_idx = None
            self._set_ref_label(None)
            if not self.mask_editor.has_image():
                self.ref_empty.set_text(*self._ref_empty_texts)   # l'erreur éventuelle ne concerne plus rien
        self._refresh_actions()
        self._status_ready()

    def _load_ref_linear(self, path: str):
        """Image de référence décodée, mise en cache tant que le fichier ne change pas."""
        try:
            key = (path, os.path.getmtime(path))
        except OSError:
            key = (path, None)
        if self._ref_cache is None or self._ref_cache[0] != key:
            self._ref_cache = None  # libère l'ancienne image avant de décoder la nouvelle
            self._ref_cache = (key, load_image_linear(path))
        return self._ref_cache[1]

    def _ref_index(self) -> int:
        if not self._lights:
            return 0
        # défaut : image du milieu
        idx = len(self._lights) // 2 if self._ref_idx is None else min(self._ref_idx, len(self._lights) - 1)
        good = [i for i, p in enumerate(self._lights) if p not in self._bad_lights]
        return min(good, key=lambda i: (abs(i - idx), i)) if good else idx

    def _highlight_ref(self) -> None:
        """Met en gras la ligne de la référence dans la liste des images."""
        idx = self._ref_index()
        for r in range(self.list_lights.count()):
            it = self.list_lights.item(r)
            w = self.list_lights.itemWidget(it)
            if w is None:
                continue
            lab = w.findChild(QLabel, "name")
            path = it.data(Qt.UserRole)
            bad = path in self._bad_lights
            w.setToolTip(path + ("\n" + t("Image illisible : elle sera ignorée.") if bad else ""))
            if lab is not None:
                f = lab.font()
                f.setBold(r == idx and not bad)
                f.setStrikeOut(bad)
                lab.setFont(f)
                lab.setEnabled(not bad)
            dot = w.findChild(QLabel, "refdot")
            if dot is not None:
                dot.setStyleSheet("color: #3ddc84; font-size: 13px;" if r == idx else "color: transparent; font-size: 13px;")

    def _on_light_clicked(self, item) -> None:
        """Clic sur une image de la liste -> elle devient la RÉFÉRENCE (image de base)."""
        row = self.list_lights.row(item)
        if not (0 <= row < len(self._lights)):
            return
        if row == self._ref_index() and self.mask_editor.has_image():
            return   # déjà la référence : ne pas effacer le masque peint
        self._ref_idx = row
        self._bad_lights.discard(self._lights[row])   # clic sur une image ignorée : nouvel essai
        idx = self._ref_index()
        self._log(
            t("Référence changée par clic : {name} (#{i}/{n}) — aperçu rechargé, masque réinitialisé.").format(
                name=os.path.basename(self._lights[idx]), i=idx + 1, n=len(self._lights))
        )
        self._load_reference_preview(force=True)

    # ---------- aperçu de la référence ----------
    def _load_reference_preview(self, force: bool = False) -> None:
        if not self._lights:
            return
        idx = self._ref_index()
        self._set_ref_label(os.path.basename(self._lights[idx]))
        self._highlight_ref()
        if not force and self.mask_editor.has_image():
            m = self.mask_editor.get_mask()
            if m is not None and m.any():
                return  # un masque a déjà été peint : on ne change pas l'aperçu
        self._log(
            t("Référence : {name} (#{i}/{n}) — aperçu chargé.").format(
                name=os.path.basename(self._lights[idx]), i=idx + 1, n=len(self._lights))
        )
        QApplication.processEvents()
        try:
            img = self._load_ref_linear(self._lights[idx]).astype("float32")
        except Exception as exc:
            name = os.path.basename(self._lights[idx])
            self._log(t("⚠ Image illisible, ignorée : {name} — {exc}").format(name=name, exc=exc))
            self._bad_lights.add(self._lights[idx])
            if any(p not in self._bad_lights for p in self._lights):
                self._load_reference_preview(force=True)   # l'image lisible la plus proche prend le relais
                return
            self._highlight_ref()
            self.mask_editor.clear_image()   # ne pas laisser l'aperçu d'une autre image
            self.ref_empty.set_text(
                t("Impossible de lire {name}").format(name=name),
                t("Choisissez une autre référence dans la liste, ou retirez ce fichier.") + f"\n{exc}")
            self.tabs.setCurrentIndex(0)
            self._ref_error = t("Impossible de lire {name}").format(name=name)
            self._status_ready()
            return
        self._ref_error = None
        h, w = img.shape[:2]
        # L'aperçu de la référence TIENT DANS LA FENÊTRE : on le réduit pour entrer dans
        # la zone visible (plafond 1200 px) ; la barre de déroulement intervient si la
        # fenêtre est ensuite plus petite. Le masque peint est re-redimensionné à la
        # pleine résolution par le pipeline, donc peindre sur l'aperçu réduit est sûr.
        scale = min(1.0, 2000.0 / max(h, w))   # l'aperçu s'ajuste à la fenêtre (zoom ensuite)
        if scale < 1.0:
            import cv2

            img = cv2.resize(img, (max(1, int(w * scale)), max(1, int(h * scale))), interpolation=cv2.INTER_AREA)
        self.mask_editor.set_image(u16_to_qimage(img))
        self.tabs.setCurrentIndex(0)
        self._status_ready()
        self._log(t("Peignez l'AVANT-PLAN (sol, arbres…) : il restera fixe. Le ciel non peint sera aligné."))

    def _browse_out(self):
        d = QFileDialog.getExistingDirectory(self, t("Dossier de sortie"), self._out_dir)
        if d:
            self._out_dir = d
            self.edit_out.set_path(d)
            if hasattr(self, "lbl_star_out"):
                self.lbl_star_out.set_path(d)

    def _open_out_dir(self) -> None:
        """Ouvre le dossier de sortie dans le gestionnaire de fichiers du système."""
        try:
            os.makedirs(self._out_dir, exist_ok=True)   # le dossier peut ne pas exister encore
        except OSError as exc:
            QMessageBox.warning(self, t("Dossier de sortie"), str(exc))
            return
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(self._out_dir)):
            self._log(t("Impossible d'ouvrir le dossier : {d}").format(d=self._out_dir))

    def _on_erase_toggled(self, v: bool) -> None:
        self.mask_editor.erase = v
        self._log(t("Gomme activée (efface le masque peint)") if v else t("Pinceau (peint l'avant-plan)"))

    def _toggle_language(self) -> None:
        new = "en" if language() == "fr" else "fr"
        try:
            SETTINGS.setValue("language", new)
        except Exception:
            pass
        QMessageBox.information(
            self, "Language / Langue",
            "Restart AstroStack to apply the language.\n\nRedémarrez AstroStack pour appliquer la langue.")

    def _set_speed_mode(self, fast: bool) -> None:
        """Précis (OFF, défaut) / Rapide (ON) ; le choix est mémorisé."""
        fast = bool(fast)
        try:
            SETTINGS.setValue("fast_mode", fast)
        except Exception:
            pass

    def _set_expert_mode(self, on: bool) -> None:
        """Mode expert (ON) : toutes les sections. Mode simple (OFF) : les sections de
        _expert_only sont masquées ; le choix est mémorisé."""
        on = bool(on)
        for w_ in self._expert_only + self._expert_mask + self._expert_star:
            w_.setVisible(on)
        try:
            SETTINGS.setValue("expert_mode", on)
        except Exception:
            pass

    # ---------- mode étoiles (v1.3.1 : masque de ciel) ----------
    def _build_star_editor_tab(self) -> None:
        """Page « mode étoiles » de l'onglet Résultat : image à traiter et masque ciel."""
        self.star_editor = MaskEditor()
        self.star_mask_scroll = ZoomScroll()
        self.star_mask_scroll.setWidget(self.star_editor)
        self.star_editor.installEventFilter(self)
        self.star_mask_scroll.viewport().installEventFilter(self)
        self.star_mask_scroll.resized.connect(self._update_zoom_label)
        self.star_empty = EmptyState(
            t("Choisissez l'image dont retirer les étoiles"),
            t("Lancez d'abord un empilement, ou ouvrez une image TIFF, PNG ou JPEG déjà étirée."),
            t("Choisir une image…"), self._pick_star_file)
        self.star_stack = QStackedWidget()
        self.star_stack.addWidget(self.star_empty)
        self.star_stack.addWidget(self.star_mask_scroll)
        self.star_editor.image_changed.connect(self._refresh_actions)
        self.star_editor.history_changed.connect(self._refresh_history)
        self.result_stack.addWidget(self.star_stack)   # page 1 : mode étoiles

    def _build_star_mask_box(self) -> QGroupBox:
        box = QGroupBox(t("Masque ciel"))
        lay = QVBoxLayout(box)
        note = QLabel(t("Peignez l'avant-plan en rouge : il ne sera jamais modifié. "
                        "Les étoiles ne sont retirées que sur le ciel non peint."))
        note.setWordWrap(True)
        note.setObjectName("hint")
        lay.addWidget(note)

        row_b = QHBoxLayout()
        row_b.addWidget(QLabel(t("Pinceau")))
        self.slider_star_brush = QSlider(Qt.Horizontal)
        self.slider_star_brush.setRange(4, 300)
        self.slider_star_brush.setValue(40)
        self.slider_star_brush.valueChanged.connect(lambda v: setattr(self.star_editor, "brush_size", v))
        row_b.addWidget(self.slider_star_brush, 1)
        row_b.addWidget(self._px_label(self.slider_star_brush))
        lay.addLayout(row_b)
        self.chk_star_edges = QCheckBox(t("S'arrêter aux bords"))
        self.chk_star_edges.setChecked(True)
        self.chk_star_edges.setToolTip(t("Le trait reste du côté où il commence et s’arrête là où la luminosité change nettement (crête, toit, arbre). Décochez pour peindre tout le disque."))
        self.chk_star_edges.toggled.connect(lambda v: setattr(self.star_editor, "follow_edges", bool(v)))
        row_edges = QHBoxLayout()
        row_edges.addWidget(self.chk_star_edges, 1)
        self.btn_star_undo, self.btn_star_redo = self._history_buttons(lambda: self.star_editor)
        row_edges.addWidget(self.btn_star_undo)
        row_edges.addWidget(self.btn_star_redo)
        lay.addLayout(row_edges)

        row_t = QHBoxLayout()
        self.chk_star_erase = QCheckBox(t("Gomme"))
        self.chk_star_erase.toggled.connect(lambda v: setattr(self.star_editor, "erase", bool(v)))
        btn_inv = QPushButton(t("Inverser"))
        btn_inv.setToolTip(t("Inverse le masque : peint ↔ non peint"))
        btn_inv.clicked.connect(lambda: self.star_editor.invert_mask())
        btn_clr = QPushButton(t("Effacer"))
        btn_clr.clicked.connect(lambda: self.star_editor.clear_mask())
        row_t.addWidget(self.chk_star_erase)
        row_t.addStretch(1)
        row_t.addWidget(btn_inv)
        row_t.addWidget(btn_clr)
        lay.addLayout(row_t)

        row_ml = QHBoxLayout()
        btn_ml = QPushButton(t("Masque auto (ONNX)"))
        btn_ml.setToolTip(t("Calcule le ciel avec le modèle ONNX (réglages en mode Expert). Remplace le masque peint."))
        btn_ml.clicked.connect(self._star_ml_mask)
        btn_rl = QPushButton(t("Recharger"))
        btn_rl.setToolTip(t("Recharge l'image. Le masque est effacé, ou remplacé par celui de l'empilement pour le résultat de l'empilement."))
        btn_rl.clicked.connect(lambda: self._load_star_preview(force=True, reset_mask=True))
        row_ml.addWidget(btn_ml, 1)
        row_ml.addWidget(btn_rl)
        lay.addLayout(row_ml)

        row_sky = QHBoxLayout()
        self.chk_star_top = QCheckBox(t("Dégradé ciel"))
        self.chk_star_top.setChecked(True)
        self.spin_star_boost = QDoubleSpinBox()
        self.spin_star_boost.setRange(0.0, 3.0)
        self.spin_star_boost.setSingleStep(0.1)
        self.spin_star_boost.setDecimals(2)
        self.spin_star_boost.setValue(0.5)
        self.spin_star_boost.setMaximumWidth(80)
        row_sky.addWidget(self.chk_star_top, 1)
        lbl_boost = QLabel(t("Facteur"))
        row_sky.addWidget(lbl_boost)
        row_sky.addWidget(self.spin_star_boost)
        lay.addLayout(row_sky)

        self.chk_star_lum = QCheckBox(t("Affiner la luminance"))
        self.chk_star_lum.setChecked(True)
        lay.addWidget(self.chk_star_lum)

        form_lum = QFormLayout()
        form_lum.setContentsMargins(20, 0, 0, 0)
        self.spin_star_thr = QSpinBox()
        self.spin_star_thr.setRange(0, 255)
        self.spin_star_thr.setSpecialValueText("auto")
        self.spin_star_thr.setValue(0)
        form_lum.addRow(t("Seuil"), self.spin_star_thr)
        self.spin_star_band = QSpinBox()
        self.spin_star_band.setRange(0, 200)
        self.spin_star_band.setSuffix(" px")
        self.spin_star_band.setValue(40)
        form_lum.addRow(t("Bande"), self.spin_star_band)
        self.spin_star_res = QSpinBox()
        self.spin_star_res.setRange(800, 3200)
        self.spin_star_res.setSingleStep(400)
        self.spin_star_res.setValue(2000)
        self.spin_star_res.setSuffix(" px")
        form_lum.addRow(t("Résolution"), self.spin_star_res)
        for mine, ref in ((self.chk_star_top, self.chk_top_sky), (self.spin_star_boost, self.spin_top_boost),
                          (self.chk_star_lum, self.chk_lum_refine), (self.spin_star_thr, self.spin_lum_thr),
                          (self.spin_star_band, self.spin_edge_band), (self.spin_star_res, self.spin_mask_res)):
            mine.setToolTip(ref.toolTip())   # mêmes réglages que le masque d'avant-plan

        btn_def = QPushButton(t("Par défaut"))
        btn_def.clicked.connect(self._reset_star_mask_params)
        form_lum.addRow(btn_def)
        lay.addLayout(form_lum)
        # comme pour l'empilement : dégradé ciel et affinage par la luminance sont réservés au mode expert
        self._expert_star = [self.chk_star_top, lbl_boost, self.spin_star_boost, self.chk_star_lum, btn_def]
        for sp in (self.spin_star_thr, self.spin_star_band, self.spin_star_res):
            self._expert_star += [form_lum.labelForField(sp), sp]
        self._star_mask_tools = [self.slider_star_brush, self.chk_star_edges, self.chk_star_erase, btn_inv, btn_clr, btn_ml, btn_rl]
        return box

    def _reset_star_mask_params(self) -> None:
        self.chk_star_top.setChecked(True)
        self.spin_star_boost.setValue(0.5)
        self.chk_star_lum.setChecked(True)
        self.spin_star_thr.setValue(0)
        self.spin_star_band.setValue(40)
        self.spin_star_res.setValue(2000)

    def _build_star_panel(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(4, 4, 4, 4)
        lay.setSpacing(4)

        box_src = QGroupBox(t("Image à traiter"))
        lay_src = QVBoxLayout(box_src)
        self.rb_star_stack = QRadioButton(t("Résultat de l'empilement"))
        self.rb_star_file = QRadioButton(t("Autre image…"))
        self.rb_star_stack.setChecked(True)
        self.rb_star_stack.toggled.connect(self._on_star_source_changed)
        self.rb_star_file.toggled.connect(self._on_star_source_changed)
        row = QHBoxLayout()
        row.addWidget(self.rb_star_file, 1)
        btn_pick = QPushButton(t("Choisir…"))
        btn_pick.clicked.connect(self._pick_star_file)
        row.addWidget(btn_pick)
        self.lbl_star_src = QLabel("—")
        self.lbl_star_src.setWordWrap(True)
        # v2.1.0 : par défaut, le résultat de l'empilement est traité NON étiré (linéaire)
        self.chk_star_stretched = QCheckBox(t("Traiter l'image étirée"))
        self.chk_star_stretched.setChecked(False)
        self.chk_star_stretched.setToolTip(t(
            "Décoché (défaut) : les étoiles sont retirées de l'image linéaire (non étirée) de "
            "l'empilement ; les fichiers de sortie restent linéaires. Coché : elles sont retirées "
            "de l'image étirée ; les fichiers de sortie sont étirés."))
        self.chk_star_stretched.toggled.connect(self._on_star_source_changed)
        row_st = QHBoxLayout()
        row_st.setContentsMargins(20, 0, 0, 0)
        row_st.addWidget(self.chk_star_stretched)
        lay_src.addWidget(self.rb_star_stack)
        lay_src.addLayout(row_st)
        lay_src.addLayout(row)
        lay_src.addWidget(self.lbl_star_src)
        lay.addWidget(box_src)

        box_out_s = QGroupBox(t("Dossier de sortie"))
        lay_out_s = QHBoxLayout(box_out_s)
        self.lbl_star_out = PathLabel(self._out_dir)
        btn_out_s = QPushButton(t("Choisir…"))
        btn_out_s.clicked.connect(self._browse_out)
        btn_open_s = QPushButton(t("Ouvrir"))
        btn_open_s.setToolTip(t("Ouvre le dossier de sortie dans le Finder ou l'Explorateur"))
        btn_open_s.clicked.connect(self._open_out_dir)
        lay_out_s.addWidget(self.lbl_star_out, 1)
        lay_out_s.addWidget(btn_out_s)
        lay_out_s.addWidget(btn_open_s)
        lay.addWidget(box_out_s)

        lay.addWidget(self._build_star_mask_box())

        box_par = QGroupBox(t("Réglages étoiles"))
        form = QFormLayout(box_par)
        self.spin_star_sigma = QDoubleSpinBox()
        self.spin_star_sigma.setRange(1.0, 10.0)
        self.spin_star_sigma.setSingleStep(0.5)
        self.spin_star_sigma.setDecimals(1)
        self.spin_star_sigma.setValue(4.0)
        self.spin_star_sigma.setToolTip(t("Seuil de détection en écarts-types. Plus bas = plus d'étoiles détectées."))
        form.addRow(t("Seuil (σ)"), self.spin_star_sigma)
        self.spin_star_size = QSpinBox()
        self.spin_star_size.setRange(3, 40)
        self.spin_star_size.setValue(12)
        self.spin_star_size.setSuffix(" px")
        self.spin_star_size.setToolTip(t("Rayon maximal d'étoile traitée."))
        form.addRow(t("Taille max des étoiles"), self.spin_star_size)
        self.spin_star_grow = QSpinBox()
        self.spin_star_grow.setRange(0, 10)
        self.spin_star_grow.setValue(2)
        self.spin_star_grow.setSuffix(" px")
        self.spin_star_grow.setToolTip(t("Marge ajoutée autour de chaque étoile, pour retirer son halo."))
        form.addRow(t("Marge autour"), self.spin_star_grow)
        lay.addWidget(box_par)

        lay.addStretch(1)
        footer = QVBoxLayout()   # toujours visible, comme pour l'empilement
        footer.setContentsMargins(4, 8, 4, 4)
        footer.setSpacing(5)
        row_btn = QHBoxLayout()
        self.btn_star_run = QPushButton(t("Retirer les étoiles"))
        self.btn_star_run.setObjectName("primary")
        self.btn_star_run.clicked.connect(self._run_star)
        row_btn.addWidget(self.btn_star_run, 1)
        self.btn_star_stop = QPushButton(t("Arrêter"))
        self.btn_star_stop.setObjectName("danger")
        self.btn_star_stop.setEnabled(False)
        self.btn_star_stop.clicked.connect(self._stop_star)
        row_btn.addWidget(self.btn_star_stop)
        footer.addLayout(row_btn)

        self.star_progress = QProgressBar()
        self.star_progress.setRange(0, 1)
        self.star_progress.setValue(0)
        footer.addWidget(self.star_progress)
        self.lbl_star_status = StatusLabel()
        footer.addWidget(self.lbl_star_status)

        self.star_log = QPlainTextEdit()
        self.star_log.setReadOnly(True)
        self.star_log.setMaximumBlockCount(300)
        self.star_log.setMinimumHeight(56)
        self.star_log.setMaximumHeight(80)
        self.star_log.setLineWrapMode(QPlainTextEdit.WidgetWidth)
        self.star_log.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        footer.addWidget(self.star_log)
        self._expert_star.append(self.star_log)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidget(w)
        return self._with_footer(scroll, footer)

    @staticmethod
    def _with_footer(scroll: QScrollArea, footer: QVBoxLayout) -> QWidget:
        """Panneau de gauche : réglages défilants, pied fixe (lancer, arrêter, avancement, état)."""
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(scroll, 1)
        foot = QWidget()
        foot.setObjectName("footer")
        foot.setAttribute(Qt.WA_StyledBackground, True)
        foot.setLayout(footer)
        lay.addWidget(foot)
        return page

    @staticmethod
    def _px_label(slider: QSlider) -> QLabel:
        lab = QLabel(f"{slider.value()} px")
        lab.setMinimumWidth(44)
        lab.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        slider.valueChanged.connect(lambda v: lab.setText(f"{v} px"))
        return lab

    # ---------- état de l'interface ----------
    def _status(self, text: str, kind: str = "info") -> None:
        self.lbl_status.set_status(text, kind)

    def _status_ready(self) -> None:
        """État hors traitement : ce qui manque, ou ce qui est prêt."""
        if self._stacking:
            return
        n = len(self._lights)
        if self._ref_error and n:
            self._status(self._ref_error, "error")
        elif not n:
            self._status(t("Ajoutez des images pour commencer."))
        elif n == 1:
            self._status(t("Prêt : 1 image."))
        else:
            self._status(t("Prêt : {n} images.").format(n=n))

    def _refresh_actions(self) -> None:
        """Active chaque commande seulement quand elle peut agir."""
        if not self._zoom_views_ready:
            return
        busy = self._stacking
        has_ref = self.mask_editor.has_image()
        self.btn_run.setEnabled(bool(self._lights) and not busy)
        self.btn_reset.setEnabled(not busy and not self._star_busy)
        self.btn_lp_redo.setEnabled(self._stack_base is not None and bool(self._lights) and not busy)
        for box, backing in self._file_boxes:
            box.set_count(len(backing))
            box.set_content_enabled(not busy)
        for lst in (self.list_lights, self.list_darks, self.list_flats, self.list_bias):
            lst.clear_button.setEnabled(lst.count() > 0)
        for w_ in self._mask_tools:
            w_.setEnabled(has_ref)
        self._btn_ref_reload.setEnabled(bool(self._lights) and not busy)
        self.ref_stack.setCurrentIndex(1 if has_ref else 0)
        has_star = self.star_editor.has_image()
        self.star_stack.setCurrentIndex(1 if has_star else 0)
        for w_ in self._star_mask_tools:
            w_.setEnabled(has_star)
        self.btn_star_run.setEnabled(has_star and self._star_input_ready() and not self._star_busy)
        self._update_zoom_label()

    def _star_input_ready(self) -> bool:
        return bool(self._star_file) if self.rb_star_file.isChecked() else self._last_result is not None

    def _set_running(self, on: bool) -> None:
        self._stacking = bool(on)
        self.btn_stop.setEnabled(self._stacking)
        self._refresh_actions()

    def _star_log(self, msg: str, kind: str = "info") -> None:
        self.star_log.appendPlainText(msg)
        self.lbl_star_status.set_status(msg, kind)

    def _set_star_mode(self, on: bool) -> None:
        if not on:
            self._stash_star_mask()
        on = bool(on)
        self.left_stack.setCurrentWidget(self.star_panel if on else self.stack_panel)
        self.result_stack.setCurrentIndex(1 if on else 0)
        if on:
            self.tabs.setCurrentIndex(1)
            self._on_star_source_changed()
        self._update_zoom_label()

    def _pick_star_file(self) -> None:
        f, _ = QFileDialog.getOpenFileName(
            self, t("Choisir une image étirée"), self._last_dir,
            t("Images (*.tif *.tiff *.png *.jpg *.jpeg);;Tous les fichiers (*)"))
        if f:
            self._star_file = f
            self.rb_star_file.setChecked(True)
            self._on_star_source_changed()

    def _star_input(self) -> dict | None:
        """Image à traiter : le résultat affiché ou le fichier choisi."""
        if self.rb_star_file.isChecked():
            if not self._star_file:
                return None
            return dict(
                name=os.path.splitext(os.path.basename(self._star_file))[0],
                img=None,
                path=self._star_file,
                stretch=False,
                linear=False,
            )
        if self._last_result is None:
            return None
        from .imaging import stretch_u16

        stem = os.path.splitext(os.path.basename(self._last_out or "astrostack_result.tif"))[0]
        if self.chk_star_stretched.isChecked():
            return dict(
                name=stem + "_etire",
                img=stretch_u16(self._last_result).astype(np.float32),
                path=None,
                stretch=False,
                linear=False,
            )
        return dict(
            name=stem,
            img=np.asarray(self._last_result, dtype=np.float32),
            path=None,
            stretch=False,
            linear=True,
        )

    def _on_star_source_changed(self, *_args) -> None:
        self.chk_star_stretched.setEnabled(self.rb_star_stack.isChecked())
        inp = self._star_input()
        if inp is None:
            self.lbl_star_src.setText(t("Aucune image : lancez un empilement ou choisissez une image."))
            self.lbl_star_status.set_status(t("Aucune image à traiter."))
            self._refresh_actions()
            return
        if inp["img"] is not None:
            kind = t("linéaire") if inp["linear"] else t("étirée")
            self.lbl_star_src.setText(
                t("Résultat de l'empilement : {n}").format(n=inp["name"]) + f" ({kind})")
        else:
            self.lbl_star_src.setText(os.path.basename(inp["path"]))
        self._load_star_preview()
        self._refresh_actions()

    def _stash_star_mask(self) -> None:
        """Met de côté le masque ciel courant, hors de l'éditeur (qui peut être rechargé)."""
        if not self.star_editor.has_image():
            return
        m = self.star_editor.get_mask()
        if m is not None and m.any():
            self._star_mask_keep = m
            self._star_mask_keep_src = self._star_mask_src

    def _load_star_preview(self, force: bool = False, reset_mask: bool = False) -> None:
        """Charge l'image à traiter dans l'onglet Résultat (mode étoiles).
        Le masque ciel est mis de côté avant tout rechargement, puis restauré si la source
        est la même et si la taille de l'aperçu n'a pas changé."""
        import cv2
        from .preview import u8_rgb_to_qimage
        from .starless import load_stretched

        inp = self._star_input()
        if inp is None:
            return
        if inp["img"] is not None:
            key = ("stack", id(self._last_result))
            src_id = "stack"
        else:
            src_id = inp["path"]
            try:
                key = (inp["path"], os.path.getmtime(inp["path"]))
            except OSError:
                key = (inp["path"], None)
        from_stack = src_id == "stack" and self._stack_fg_mask_new
        if not force and not from_stack and key == self._star_key and self.star_editor.has_image():
            return

        if from_stack:
            # nouvel empilement : son masque d'avant-plan remplace l'ancien masque ciel
            self._stack_fg_mask_new = False
            self._star_mask_keep = None
        elif not reset_mask:
            self._stash_star_mask()
        else:
            self._star_mask_keep = None
        self._star_mask_src = src_id
        self._star_key = key
        self._star_log(t("Chargement de {n}…").format(n=inp["name"]))
        QApplication.processEvents()
        try:
            img = inp["img"] if inp["img"] is not None else load_stretched(inp["path"])
        except Exception as exc:  # noqa: BLE001
            self._star_key = None
            self._star_full_shape = (0, 0)
            self.star_editor.clear_image()
            self._star_log(t("ERREUR lecture : {e}").format(e=exc), "error")
            return
        self._star_full_shape = img.shape[:2]
        if inp.get("linear"):
            from .imaging import stretch_u16

            img = stretch_u16(img)   # l'aperçu est toujours affiché étiré
        u8 = (np.clip(img / 65535.0, 0.0, 1.0) * 255.0).round().astype(np.uint8)
        h, w = u8.shape[:2]
        s = min(1.0, 2000.0 / max(h, w))
        if s < 1.0:
            u8 = cv2.resize(u8, (max(1, int(w * s)), max(1, int(h * s))), interpolation=cv2.INTER_AREA)
        self.star_editor.set_image(u8_rgb_to_qimage(u8))
        keep = self._star_mask_keep
        restored = False
        if keep is not None and not reset_mask and self._star_mask_keep_src == src_id:
            if keep.shape == self.star_editor.get_mask().shape:
                self.star_editor.set_mask(keep)
                self._star_log(t("Masque ciel conservé."))
                restored = True
            else:
                self._star_log(t("Masque ciel non conservé : la taille de l'image a changé."))
                self._star_mask_keep = None
        elif keep is not None and self._star_mask_keep_src != src_id:
            self._star_log(t("Masque ciel non conservé : la source a changé."))
            self._star_mask_keep = None
        # résultat de l'empilement sans masque ciel à restaurer : on reprend son masque d'avant-plan
        if not restored and not (src_id == "stack" and self._apply_stack_fg_mask()):
            self._star_log(t("Peignez l'avant-plan en rouge, ou utilisez « Masque auto (ONNX) »."))
        self._update_zoom_label()

    def _apply_stack_fg_mask(self) -> bool:
        """Pose le masque d'avant-plan du dernier empilement comme masque ciel.
        L'empilement est dans la géométrie de la référence : seul un redimensionnement
        est nécessaire (au plus proche, pour garder un masque 0/255 net)."""
        import cv2

        m = self._stack_fg_mask
        if m is None or not self.star_editor.has_image():
            return False
        target = self.star_editor.get_mask().shape
        if m.ndim == 3:
            m = m[..., 0]
        r_src = m.shape[1] / max(1, m.shape[0])
        r_dst = target[1] / max(1, target[0])
        if abs(r_src - r_dst) > 0.02 * r_dst:
            self._star_log(t("Masque de l'empilement non repris : proportions différentes de l'image."))
            return False
        if m.shape != target:
            m = cv2.resize(m, (target[1], target[0]), interpolation=cv2.INTER_NEAREST)
        self.star_editor.set_mask(np.where(m > 127, 255, 0).astype(np.uint8))
        self._star_log(t("Masque d'avant-plan de l'empilement repris : retouchez au pinceau si besoin."))
        return True

    def _star_ml_mask(self) -> None:
        """Masque ciel ONNX calculé sur l'image à traiter, avec les réglages du mode étoiles."""
        import cv2
        from .mlmask import require_onnxruntime, sky_to_foreground_mask
        from .preview import qimage_to_u8_rgb

        if not self.star_editor.has_image():
            QMessageBox.warning(self, t("Masque ciel"), t("Aucune image chargée."))
            return
        try:
            require_onnxruntime()
        except ImportError:
            QMessageBox.information(self, t("Masque ciel"),
                                    t("Le masque ML a besoin de onnxruntime :\n\n    pip install onnxruntime"))
            return
        if not self._model_or_download(self._star_ml_mask):
            return
        qimg = self.star_editor.image()
        if qimg is None:
            QMessageBox.warning(self, t("Masque ciel"), t("Aucune image chargée."))
            return
        u8 = qimage_to_u8_rgb(qimg)
        h, w = u8.shape[:2]
        mx = self.spin_star_res.value()
        if max(h, w) > mx:
            s = mx / max(h, w)
            u8 = cv2.resize(u8, (max(1, int(w * s)), max(1, int(h * s))), interpolation=cv2.INTER_AREA)
        self._star_log(t("Masque ML : inférence en cours…"))
        QApplication.processEvents()
        try:
            fg = sky_to_foreground_mask(
                u8,
                debug_cb=self._star_log,
                top_gradient=self.chk_star_top.isChecked(),
                top_boost=self.spin_star_boost.value(),
                grow=0,
                lum_refine=self.chk_star_lum.isChecked(),
                lum_thr=(self.spin_star_thr.value() or None),
                lum_edge=self.spin_star_band.value() > 0,
                edge_band=self.spin_star_band.value(),
            )
        except Exception as exc:  # noqa: BLE001
            self._star_log(t("ERREUR masque ML : {e}").format(e=exc), "error")
            QMessageBox.critical(self, t("Masque ciel"), str(exc))
            return
        self.star_editor.set_mask(fg, undoable=True)
        self._star_log(t("Masque ML appliqué : retouchez au pinceau si besoin."))

    def _run_star(self) -> None:
        inp = self._star_input()
        if inp is None:
            QMessageBox.warning(self, t("Mode étoiles"), t("Aucune image à traiter."))
            return
        if self._star_worker is not None and self._star_worker.isRunning():
            return
        self._load_star_preview()

        import cv2
        fg_full = None
        m = self.star_editor.get_mask() if self.star_editor.has_image() else None
        if m is not None and m.any():
            H, W = self._star_full_shape
            if m.shape != (H, W):
                m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)
            fg_full = (m > 127).astype(np.uint8) * 255
            self._star_log(t("Avant-plan protégé : {p:.1f} % de l'image.").format(
                p=100.0 * float((fg_full > 0).mean())))
        else:
            self._star_log(t("Aucun avant-plan peint : les étoiles sont retirées sur toute l'image."))

        cfg = dict(
            src_path=inp["path"],
            img=inp["img"],
            name=inp["name"],
            stretch_input=inp["stretch"],
            linear=inp["linear"],
            out_dir=self._out_dir,
            fg_mask=fg_full,
            threshold_sigma=self.spin_star_sigma.value(),
            max_star_radius=self.spin_star_size.value(),
            grow=self.spin_star_grow.value(),
        )
        self._star_busy = True
        self.btn_star_stop.setEnabled(True)
        self._refresh_actions()
        self.star_progress.setRange(0, 0)
        self._star_log(t("Traitement de {n}…").format(n=inp["name"]))
        if inp["img"] is not None:
            self._star_log(t("Image linéaire (non étirée) : sorties linéaires.") if inp["linear"]
                           else t("Image étirée : sorties étirées."))
        self._star_worker = StarWorker(cfg, self)
        self._star_worker.progressed.connect(self._star_log)
        self._star_worker.done.connect(self._on_star_done)
        self._star_worker.failed.connect(self._on_star_failed)
        self._star_worker.cancelled.connect(self._on_star_cancelled)
        self._star_worker.start()

    def _stop_star(self) -> None:
        if self._star_worker is not None and self._star_worker.isRunning():
            self._star_worker.cancel()
            self.btn_star_stop.setEnabled(False)
            self._star_log(t("Arrêt demandé…"))

    def _star_idle(self) -> None:
        self._star_busy = False
        self.btn_star_stop.setEnabled(False)
        self._refresh_actions()
        self.star_progress.setRange(0, 1)
        self.star_progress.setValue(1)

    def _on_star_done(self, res: dict) -> None:
        self._star_idle()
        self.starless_canvas.set_pixmap(QPixmap(res["preview"]))
        self.tabs.setCurrentIndex(2)   # « Sans étoiles »
        self._star_log(res["summary"], "ok")
        self._update_zoom_label()

    def _on_star_failed(self, msg: str) -> None:
        self._star_idle()
        self._star_log(t("ERREUR : ") + msg, "error")
        QMessageBox.critical(self, t("Erreur"), msg)

    def _on_star_cancelled(self) -> None:
        self._star_idle()
        self._star_log(t("Traitement annulé."))

    def _zoom_view(self):
        """Vue dont la barre de zoom règle l'échelle, selon l'onglet et le mode."""
        i = self.tabs.currentIndex()
        if i == 0:
            return self.mask_editor
        if i == 1:
            return self.star_editor if self.btn_star.isChecked() else self.result_canvas
        return self.starless_canvas

    def _zoom_current(self, factor: float) -> None:
        self._zoom_view().zoom_by(factor)
        self._update_zoom_label()

    def _update_zoom_label(self, *_args) -> None:
        if not self._zoom_views_ready:
            return
        view = self._zoom_view()
        has = view.has_image() if isinstance(view, MaskEditor) else view._pix is not None
        for b in self._zoom_btns:
            b.setEnabled(has)
        if not has:
            self.lbl_zoom.setText("—")
            self.btn_zfit.setChecked(False)
            return
        pct = round(view.zoom_scale() * 100)
        self.lbl_zoom.setText(f"{pct} %")
        self.btn_zfit.setChecked(view.zoom_is_fit())

    def _bump_brush(self, delta: int) -> None:
        """Taille du pinceau du mode actif (stacking ou étoiles)."""
        sl = self.slider_star_brush if self.btn_star.isChecked() else self.slider_brush
        v = min(sl.maximum(), max(sl.minimum(), sl.value() + delta))
        sl.setValue(v)
        self._log(t("Pinceau : {v} px").format(v=v))

    def _toggle_erase(self) -> None:
        cb = self.chk_star_erase if self.btn_star.isChecked() else self.chk_erase
        cb.setChecked(not cb.isChecked())

    def _toggle_edges(self) -> None:
        cb = self.chk_star_edges if self.btn_star.isChecked() else self.chk_edges
        cb.setChecked(not cb.isChecked())

    def _active_editor(self) -> MaskEditor:
        return self.star_editor if self.btn_star.isChecked() else self.mask_editor

    def _invert_current(self) -> None:
        self._active_editor().invert_mask()

    def _history_buttons(self, editor) -> tuple[QPushButton, QPushButton]:
        """Boutons annuler / rétablir ; editor() est résolu au clic (créé après le panneau)."""
        undo, redo = QPushButton(t("Annuler")), QPushButton(t("Rétablir"))
        undo.setToolTip(t("Annuler la dernière action sur le masque") + " (" + QKeySequence("Ctrl+Z").toString(QKeySequence.NativeText) + ")")
        redo.setToolTip(t("Rétablir l'action annulée") + " (" + QKeySequence("Ctrl+Shift+Z").toString(QKeySequence.NativeText) + ")")
        undo.clicked.connect(lambda: editor().undo())
        redo.clicked.connect(lambda: editor().redo())
        undo.setEnabled(False)
        redo.setEnabled(False)
        return undo, redo

    def _refresh_history(self) -> None:
        if not self._zoom_views_ready:
            return
        for ed, undo, redo in ((self.mask_editor, self.btn_mask_undo, self.btn_mask_redo),
                               (self.star_editor, self.btn_star_undo, self.btn_star_redo)):
            undo.setEnabled(ed.can_undo())
            redo.setEnabled(ed.can_redo())

    def eventFilter(self, obj, ev):
        """Molette : pinceau +/- 10 px ; Ctrl + molette : zoom de la vue active."""
        if ev.type() == QEvent.Wheel and self._zoom_views_ready:
            mask_views = (self.mask_editor, self.mask_scroll.viewport())
            res_views = (self.result_canvas, self.result_scroll.viewport())
            starless_views = (self.starless_canvas, self.starless_scroll.viewport())
            star_views = (self.star_editor, self.star_mask_scroll.viewport())
            if obj in mask_views + res_views + starless_views + star_views:
                delta = ev.angleDelta().y()
                if delta and (ev.modifiers() & Qt.ControlModifier):
                    if obj in star_views:
                        view = self.star_editor
                    elif obj in mask_views:
                        view = self.mask_editor
                    elif obj in starless_views:
                        view = self.starless_canvas
                    else:
                        view = self.result_canvas
                    view.zoom_by(ZOOM_STEP if delta > 0 else 1.0 / ZOOM_STEP)
                    self._update_zoom_label()
                    return True
                if delta and (obj in mask_views or obj in star_views):
                    self._bump_brush(+10 if delta > 0 else -10)
                    return True
        return super().eventFilter(obj, ev)

    def _show_shortcuts(self) -> None:
        """F1 : affiche les raccourcis clavier (boîte de dialogue + log)."""
        rows = "<br>".join(f"<b>{k}</b> — {lbl}" for k, (lbl, _fn) in self._shortcuts.items())
        QMessageBox.information(self, t("Raccourcis clavier"), rows + t("<br><b>F1</b> — cette aide"))
        self._log(t("Raccourcis : ") + " · ".join(f"{k} = {lbl}" for k, (lbl, _fn) in self._shortcuts.items()) + t(" · F1 = aide"))

    def _log(self, msg):
        self.log.appendPlainText(msg)

    # ---------- modèle du masque automatique ----------
    def start_model_download(self) -> None:
        """Au lancement : récupère le modèle s'il manque. Sans connexion, l'application reste
        utilisable ; nouvel essai au prochain lancement ou au clic sur « Masque auto (ONNX) »."""
        import importlib.util
        from .mlmask import model_ready

        # sans onnxruntime (installation pip sans l'extra « ml »), le modèle ne servirait à rien
        if model_ready() or importlib.util.find_spec("onnxruntime") is None:
            return
        self._begin_model_download()

    def _begin_model_download(self) -> None:
        if self._model_dl.is_running():
            return
        msg = t("Premier lancement : téléchargement du modèle de masque automatique (4,4 Mo)…")
        self._model_status(msg)
        for log in (self.log, self.star_log):
            log.appendPlainText(msg)
            log.appendPlainText(t("Modèle SegFormer de NVIDIA, sous sa propre licence : usage non commercial."))
        self._model_dl.start()

    def _model_or_download(self, action) -> bool:
        """True si le modèle est là ; sinon le télécharge et lance `action` à la fin."""
        from .mlmask import model_ready

        if model_ready():
            return True
        self._model_pending = action
        self._begin_model_download()
        return False

    def _model_status(self, text: str, kind: str = "info") -> None:
        """Message dans les deux barres d'état, sans masquer un traitement en cours."""
        for lab, busy in ((self.lbl_status, self._stacking), (self.lbl_star_status, self._star_busy)):
            if busy:
                continue
            prev = self._model_status_prev.get(lab)
            if prev is None or lab.full_text() != prev[2]:
                prev = (lab.full_text(), lab.property("kind") or "info", "")
            lab.set_status(text, kind)
            self._model_status_prev[lab] = (prev[0], prev[1], lab.full_text())

    def _restore_model_status(self) -> None:
        """Remet l'état précédent, sauf si un autre message l'a remplacé depuis."""
        for lab, (text, kind, shown) in self._model_status_prev.items():
            if lab.full_text() == shown:
                lab.set_status(text, kind)
        self._model_status_prev = {}

    def _on_model_progress(self, got: int, total: int) -> None:
        if total:
            self._model_status(t("Téléchargement du modèle de masque automatique : {p} %").format(
                p=min(100, got * 100 // total)))

    def _on_model_done(self) -> None:
        action, self._model_pending = self._model_pending, None
        for log in (self.log, self.star_log):
            log.appendPlainText(t("Masque automatique prêt."))
        if action is not None and not self._stacking and not self._star_busy:
            self._restore_model_status()
            action()
            return
        self._model_status(t("Masque automatique prêt."), "ok")
        QTimer.singleShot(5000, self._restore_model_status)

    def _on_model_failed(self, error: str) -> None:
        action, self._model_pending = self._model_pending, None
        for log in (self.log, self.star_log):
            log.appendPlainText(t("ERREUR téléchargement du modèle : {e}").format(e=error))
        if action is None:   # au lancement : une information, pas une boîte de dialogue
            self._model_status(t("Masque automatique non téléchargé : nouvel essai au prochain lancement."))
            QTimer.singleShot(10000, self._restore_model_status)
            return
        self._restore_model_status()
        QMessageBox.critical(
            self, t("Masque ML"),
            t("Le modèle du masque automatique n'a pas pu être téléchargé.\n\n"
              "Vérifiez la connexion Internet, puis réessayez. "
              "Le masque peut aussi être peint au pinceau.") + f"\n\n{error}")

    # ---------- masque ----------
    def _reset_lum_params(self) -> None:
        """v0.8.18 — bouton « Reset » : remet les paramètres de LUMINANCE aux valeurs par
        défaut (« Affiner la luminance » cochée, Seuil 0 = auto Otsu, Bande 40 px,
        Rés. 2000 px)."""
        self.chk_lum_refine.setChecked(True)
        self.spin_lum_thr.setValue(0)
        self.spin_edge_band.setValue(40)
        self.spin_mask_res.setValue(2000)
        self._log(t("Luminance : paramètres remis par défaut (case cochée, Seuil auto, Bande 40 px, Rés. 2000 px)."))

    def _ml_mask(self):
        if not self.mask_editor.has_image():
            QMessageBox.warning(self, t("Masque ML"), t("L'aperçu de la référence n'est pas chargé (ajoutez des lights)."))
            return
        from .mlmask import require_onnxruntime

        try:
            require_onnxruntime()
        except ImportError:
            QMessageBox.information(
                self,
                t("Masque ML"),
                t("Le masque ML a besoin de onnxruntime :\n\n    pip install onnxruntime\n\n"
                "Relancez ensuite."),
            )
            return
        if not self._model_or_download(self._ml_mask):
            return
        from .imaging import tonemap_u16
        from .mlmask import sky_to_foreground_mask

        self._log(t("Masque ML : inférence sur la RÉFÉRENCE ")
                  + f"(plafond {self.spin_mask_res.value()} px, comme en v0.6.0)…")
        QApplication.processEvents()
        # Le modèle voit la RÉFÉRENCE à pleine résolution utile — PAS l'aperçu
        # réduit à la taille de la fenêtre : sur une petite image le modèle répond « 100 % ciel ».
        ref_path = self._lights[self._ref_index()]
        try:
            img = self._load_ref_linear(ref_path).astype("float32")
        except Exception as exc:
            self._log(t("ERREUR lecture de la référence pour le masque ML : {exc}").format(exc=exc))
            return
        if img.ndim == 2:
            img = np.stack([img] * 3, axis=-1)
        h, w = img.shape[:2]
        max_side = self.spin_mask_res.value()  # résolution de travail réglable (défaut 2000 px)
        if max(h, w) > max_side:
            import cv2

            s = max_side / max(h, w)
            img = cv2.resize(img, (max(1, int(w * s)), max(1, int(h * s))), interpolation=cv2.INTER_AREA)
        img_u8 = tonemap_u16(img)
        try:
            fg = sky_to_foreground_mask(
                img_u8,
                debug_cb=self._log,
                top_gradient=self.chk_top_sky.isChecked(),
                top_boost=self.spin_top_boost.value(),
                grow=0,  # plus d'élargissement +2 px du masque ML (il rognait le ciel)
                lum_refine=self.chk_lum_refine.isChecked(),  # affinage luminance ancré (sombre -> avant-plan, lueur -> ciel)
                lum_thr=(self.spin_lum_thr.value() or None),  # seuil manuel 0..255 (0 = Otsu auto)
                lum_edge=self.spin_edge_band.value() > 0,     # bord recalé sur la luminance pleine résolution
                edge_band=self.spin_edge_band.value(),        # largeur de la bande (px)
            )
        except Exception as exc:  # noqa: BLE001
            self._log(t("ERREUR masque ML : {e}").format(e=exc))
            QMessageBox.critical(self, t("Masque ML"), str(exc))
            return
        self.mask_editor.set_mask(fg, undoable=True)  # set_mask redimensionne le masque à l'aperçu affiché
        self._log(t("Masque ML appliqué — retouchez au pinceau : rouge = avant-plan (fixe), le reste sera aligné."))

    # ---------- lancement ----------
    def _unique_out(self):
        if self._lights:
            ref_path = self._lights[self._ref_index()]
            stem = os.path.splitext(os.path.basename(ref_path))[0]
        else:
            stem = "AstroStack"
        name = f"{stem}_Astrostack"
        base = os.path.join(self._out_dir, f"{name}.tif")
        if not os.path.exists(base):
            return base
        i = 2
        while os.path.exists(os.path.join(self._out_dir, f"{name}_{i}.tif")):
            i += 1
        return os.path.join(self._out_dir, f"{name}_{i}.tif")

    def _run(self):
        if not self._lights:
            QMessageBox.warning(self, t("Empilement"), t("Ajoutez des lights."))
            return
        if self._worker is not None and self._worker.isRunning():
            return
        mask = self.mask_editor.get_mask() if self.mask_editor.has_image() else None
        # repris par le mode étoiles une fois l'empilement terminé
        self._stack_run_mask = mask.copy() if mask is not None and mask.any() else None
        scale = [1.0, 0.5, 0.25][self.combo_scale.currentIndex()]
        mode = ["sigma", "mean"][self.combo_mode.currentIndex()]
        ref_index = self._ref_index()
        out_path = self._unique_out()
        self._last_out = out_path
        cfg = dict(
            lights=self._lights,
            darks=self._darks or None,
            flats=self._flats or None,
            biases=self._biases or None,
            mask=mask,
            scale=scale,
            mode=mode,
            kappa=self.spin_kappa.value(),
            refine_ecc=self.chk_ecc.isChecked(),
            refine_local=self.chk_local.isChecked(),
            ref_index=ref_index,
            out_path=out_path,
            lp_correct=self.chk_lp.isChecked(),
            lp_strength=self.spin_lp.value() / 100.0,
            lp_top_gradient=self.chk_top_sky.isChecked(),  # même gradient « haut = ciel » pour la PL
            lp_top_boost=self.spin_top_boost.value(),
            lp_lum_refine=self.chk_lum_refine.isChecked(),  # mêmes réglages que le masque affiché
            lp_lum_thr=(self.spin_lum_thr.value() or None),
            lp_edge_band=self.spin_edge_band.value(),
            lp_fit_exclude=self.mask_editor.get_fit_mask(),  # zone exclue du calcul PL (bleu)
            lp_target="dark" if self.combo_lp_target.currentIndex() == 1 else "median",
            lp_shared_shape=self.chk_lp_shared.isChecked(),
            lp_feather=self._lp_feather_value(),  # fondu PL réglable en UI (« auto » par défaut)
            stack_grow=self.spin_stack_grow.value(),  # marge d'empilement (px)
            meta_out=self._meta,   # sky/fg_w/stack_raw pour réappliquer la PL
            fast=self.btn_speed.isChecked(),  # Précis / Rapide
            load_threads=self.spin_threads.value(),
            demosaic=["auto", "ahd", "ppg", "linear"][self.combo_demosaic.currentIndex()],
            stretched_tif=self.chk_stretched.isChecked(),
            post_denoise=self.spin_denoise.value(),
            fg_chroma=self.spin_fg_chroma.value() / 100.0,
        )
        self._set_running(True)
        self.progress.setValue(0)
        self._status(t("Empilement de {n} images…").format(n=len(self._lights)))
        self._log(
            t("Empilement de {n} lights (référence : {name}, #{i}) -> {out}").format(
                n=len(self._lights), name=os.path.basename(self._lights[ref_index]), i=ref_index + 1, out=out_path)
        )
        if self.btn_star.isChecked():
            self._stash_star_mask()
        self._worker = StackWorker(cfg, self)
        self._worker.progressed.connect(self._on_progress)
        self._worker.done.connect(self._on_done)
        self._worker.failed.connect(self._on_failed)
        self._worker.cancelled.connect(self._on_cancelled)
        self._worker.start()

    def _on_progress(self, stage, i, n, msg):
        if n:
            self.progress.setMaximum(n)
            self.progress.setValue(i)
        if msg:
            self._log(msg)
            if self.btn_stop.isEnabled():   # après « Arrêter », garder « Arrêt demandé… »
                self._status(msg)

    def _on_done(self, result):
        self._last_result = result   # même tableau que l'onglet « Résultat »
        # le masque d'avant-plan de cet empilement devient le masque ciel du mode étoiles
        self._stack_fg_mask = self._stack_run_mask
        self._stack_fg_mask_new = True
        raw = self._meta.get("stack_raw")  # stack AVANT correction PL
        self._stack_base = raw if raw is not None else result
        self._set_running(False)
        self.tabs.setCurrentIndex(1)
        qimg = u16_to_qimage(result)
        self._result_full = QPixmap.fromImage(qimg)  # pleine résolution conservée
        self._fit_result()
        if self.btn_star.isChecked():
            self._on_star_source_changed()   # recharge le nouveau résultat dans le mode étoiles
        done = t("Terminé : {f}").format(f=os.path.basename(self._last_out or ""))
        skipped = self._meta.get("skipped") or []
        if skipped:
            done = t("{n} fichier(s) illisible(s) ignoré(s)").format(n=len(skipped)) + " — " + done
            self._bad_lights.update(p for p in skipped if p in self._lights)
            self._highlight_ref()
        self._status(done, "ok")
        self._log(t("Terminé ! TIFF 16 bits + aperçu PNG + masque PNG écrits dans le dossier de sortie."))

    def _lp_feather_value(self):
        """v0.8.15 — spin « Fondu » de la box PL : -1 (« auto ») -> None (sigma auto = min(h,l)/96)."""
        v = self.spin_lp_feather.value()
        return None if v < 0 else float(v)

    def _redo_lp(self) -> None:
        """v0.8.4 — Réapplique la correction PL avec les réglages actuels sur le dernier
        stack terminé, SANS refaire l'alignement ni l'empilement : sauve un nouveau TIFF."""
        if self._stack_base is None:
            QMessageBox.warning(self, t("Correction PL"), t("Aucun empilement terminé pour le moment."))
            return
        from .lpcorrect import correct_light_pollution
        from .pipeline import _save_result

        img = self._stack_base
        from .lpcorrect import pl_sky_mask

        # masque PL calculé sur la RÉFÉRENCE (même image que le masque affiché), pas sur le stack
        import cv2 as _cv2

        try:
            ref_img = self._load_ref_linear(self._lights[self._ref_index()]).astype("float32")
        except Exception as exc:  # noqa: BLE001
            msg = t("Impossible de lire {name}").format(name=os.path.basename(self._lights[self._ref_index()]))
            self._log(f"{msg} — {exc}")
            QMessageBox.warning(self, t("Correction PL"), f"{msg}\n\n{exc}")
            return
        if ref_img.ndim == 2:
            ref_img = np.stack([ref_img] * 3, axis=-1)
        if ref_img.shape[:2] != img.shape[:2]:
            ref_img = _cv2.resize(ref_img, (img.shape[1], img.shape[0]), interpolation=_cv2.INTER_AREA)
        # le ciel défini par l'utilisateur (avant-plan peint, sans marge) prime sur le modèle
        fg_raw = self._meta.get("fg_raw")
        sky = pl_sky_mask(ref_img, img.shape[:2], fg_raw,
                          top_gradient=self.chk_top_sky.isChecked(), top_boost=self.spin_top_boost.value(),
                          lum_refine=self.chk_lum_refine.isChecked(),
                          lum_thr=(self.spin_lum_thr.value() or None),
                          edge_band=self.spin_edge_band.value(), debug_cb=self._log)
        fg_w = self._meta.get("fg_w")
        strength = self.spin_lp.value() / 100.0
        feather_v = self._lp_feather_value()
        out_path = self._unique_out()
        self._last_out = out_path
        try:
            import imageio.v3 as iio

            b0, _ = os.path.splitext(out_path)
            iio.imwrite(b0 + "_maskPL.png", (np.clip(sky, 0.0, 1.0) * 255.0).round().astype(np.uint8))
            self._log(t("Masque PL écrit : {b0}_maskPL.png — ciel = {p} de l'image").format(b0=b0, p=f"{float((sky > 0.5).mean()):.0%}"))
        except Exception:
            pass
        self._log(t("Réapplication PL — force {f} — sur le dernier stack -> {out}").format(f=f"{strength:.0%}", out=out_path))
        QApplication.setOverrideCursor(Qt.WaitCursor)
        QApplication.processEvents()
        try:
            if self.chk_lp.isChecked():
                fit_ex = self.mask_editor.get_fit_mask()
                if fit_ex is not None:
                    import cv2 as _cv2
                    fit_ex = _cv2.resize(fit_ex, (img.shape[1], img.shape[0]), interpolation=_cv2.INTER_NEAREST) > 127
                out = correct_light_pollution(
                    img, sky, strength=strength, feather=feather_v, debug_cb=self._log,
                    fit_exclude=fit_ex,
                    shared_shape=self.chk_lp_shared.isChecked(),
                    target="dark" if self.combo_lp_target.currentIndex() == 1 else "median",
                )
            else:
                out = img  # case PL décochée : on sauvegarde le stack tel quel
                self._log(t("Correction PL désactivée : sauvegarde du stack tel quel."))
            if self.spin_fg_chroma.value() > 0 and fg_w is not None:
                from .fgdenoise import denoise_chroma

                out = denoise_chroma(out, fg_w, strength=self.spin_fg_chroma.value() / 100.0)
            if fg_w is None:
                fg_w = np.zeros(out.shape[:2], np.float32)
            paths = _save_result(out_path, out, fg_w, fg_base=self._meta.get("fg_raw"))
            self._last_result = out     # la réapplication PL remplace le résultat affiché
            if self.btn_star.isChecked():
                self._on_star_source_changed()
            self._last_out = out_path
            qimg = u16_to_qimage(out)
            self._result_full = QPixmap.fromImage(qimg)
            self._fit_result()
            self.tabs.setCurrentIndex(1)
            self._status(t("Terminé : {f}").format(f=os.path.basename(out_path)), "ok")
            self._log(t("Réapplication terminée : ") + " ; ".join(f"{k} = {v}" for k, v in paths.items()))
        except Exception as exc:  # noqa: BLE001
            self._log(t("ERREUR correction PL : {e}").format(e=f"{type(exc).__name__} : {exc}"))
            self._status(t("ERREUR correction PL : {e}").format(e=exc), "error")
            QMessageBox.critical(self, t("Erreur"), f"{type(exc).__name__} : {exc}")
        finally:
            QApplication.restoreOverrideCursor()

    def _fit_result(self):
        """Affiche le résultat dans la vue zoomable (ajusté et centré par défaut)."""
        self.result_canvas.set_pixmap(self._result_full)
        self._update_zoom_label()

    def _on_failed(self, msg):
        self._set_running(False)
        self._status(t("ERREUR : ") + msg, "error")
        self._log(t("ERREUR : ") + msg)
        QMessageBox.critical(self, t("Erreur"), msg)

    def _on_stop(self) -> None:
        """Bouton ⏹ Arrêter : annulation coopérative de l'empilement en cours."""
        if self._worker is not None and self._worker.isRunning():
            self._log(t("Arrêt demandé — annulation de l'empilement…"))
            self._worker.cancel()
            self._status(t("Arrêt demandé…"))
            self.btn_stop.setEnabled(False)

    def _on_cancelled(self) -> None:
        self._set_running(False)
        self.progress.setValue(0)
        self._status(t("Empilement annulé."))
        self._log(t("Empilement annulé par l'utilisateur."))

    def _reset_workspace(self) -> None:
        """Efface les images chargées, masques et aperçus de la session courante."""
        if (self._worker is not None and self._worker.isRunning()
                or self._star_worker is not None and self._star_worker.isRunning()):
            return
        answer = QMessageBox.question(
            self,
            t("Réinitialiser"),
            t("Retirer toutes les images chargées, les masques et les aperçus, et remettre les paramètres de "
              "traitement et de pollution lumineuse par défaut ? Le dossier de sortie et les fichiers déjà "
              "exportés seront conservés."),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return

        for backing, lst in (
            (self._lights, self.list_lights),
            (self._darks, self.list_darks),
            (self._flats, self.list_flats),
            (self._biases, self.list_bias),
        ):
            backing.clear()
            lst.clear()

        self._ref_idx = None
        self._ref_cache = None
        self._result_full = None
        self._stack_base = None
        self._last_result = None
        self._last_out = None
        self._star_file = None
        self._star_key = None
        self._star_full_shape = (0, 0)
        self._star_mask_src = None
        self._star_mask_keep = None
        self._star_mask_keep_src = None
        self._stack_run_mask = None
        self._stack_fg_mask = None
        self._stack_fg_mask_new = False
        self.chk_star_stretched.setChecked(False)
        self._meta.clear()
        self._set_ref_label(None)
        self.mask_editor.clear_image()
        self.star_editor.clear_image()
        self.rb_star_stack.setChecked(True)
        self._reset_star_mask_params()
        self.slider_star_brush.setValue(40)
        self.chk_star_edges.setChecked(True)
        self.chk_star_erase.setChecked(False)
        self.spin_star_sigma.setValue(4.0)
        self.spin_star_size.setValue(12)
        self.spin_star_grow.setValue(2)
        self.mask_editor.erase = False
        self.mask_editor.paint_fit = False
        self.chk_erase.setChecked(False)
        self.chk_fit.setChecked(False)
        self.slider_brush.setValue(40)
        self.chk_edges.setChecked(True)
        self.chk_top_sky.setChecked(True)
        self.spin_top_boost.setValue(0.5)
        self.chk_lum_refine.setChecked(True)
        self.spin_stack_grow.setValue(20)
        self.spin_lum_thr.setValue(0)
        self.spin_edge_band.setValue(40)
        self.spin_mask_res.setValue(2000)
        self.combo_mode.setCurrentIndex(0)
        self.spin_kappa.setValue(2.5)
        self.combo_scale.setCurrentIndex(0)
        self.chk_ecc.setChecked(True)
        self.chk_local.setChecked(True)
        self.combo_demosaic.setCurrentIndex(0)
        self.spin_threads.setValue(2)
        self.chk_stretched.setChecked(True)
        self.spin_denoise.setValue(0.0)
        self.spin_fg_chroma.setValue(50)
        self.chk_lp.setChecked(False)
        self.spin_lp.setValue(100)
        self.spin_lp_feather.setValue(-1.0)
        self.combo_lp_target.setCurrentIndex(0)
        self.chk_lp_shared.setChecked(True)
        self.btn_speed.setChecked(False)
        self._set_speed_mode(False)
        self.btn_star.setChecked(False)
        self.result_canvas.set_pixmap(None)
        self.starless_canvas.set_pixmap(None)
        self.mask_editor.zoom_fit()
        self.star_editor.zoom_fit()
        self.result_canvas.zoom_fit()
        self.starless_canvas.zoom_fit()
        self.result_stack.setCurrentIndex(0)
        self.tabs.setCurrentIndex(0)
        for scroll in (
            self.mask_scroll, self.result_scroll, self.starless_scroll,
            self.star_mask_scroll,
        ):
            scroll.horizontalScrollBar().setValue(0)
            scroll.verticalScrollBar().setValue(0)
        self._ref_error = None
        self._bad_lights.clear()
        self.ref_empty.set_text(*self._ref_empty_texts)
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.log.clear()
        self.star_log.clear()
        self._on_star_source_changed()
        self._refresh_actions()
        self._status_ready()
        self._log(t("Session et paramètres réinitialisés."))


def main() -> None:
    if "--check-model" in sys.argv[1:]:   # vérification sans interface (CI)
        from .mlmask import check_model

        sys.exit(check_model())
    app = QApplication(sys.argv)
    app.setDesktopFileName("astrostack")  # Linux : icône et nom du menu (Wayland)
    app.setStyle("Fusion")  # rendu identique Mac/Windows, base du thème sombre
    app.setStyleSheet(DARK_QSS)
    win = MainWindow()
    win.show()
    QTimer.singleShot(0, win.start_model_download)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
