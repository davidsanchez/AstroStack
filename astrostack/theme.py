"""Feuille de style sombre de l'interface (Qt).

Les couleurs sont celles du thème « sombre » (Fusion + QSS), identique sur macOS et Windows.
Chaque couleur a un rôle nommé dans TOKENS ; les widgets se distinguent par leur objectName
(primary, danger, segLeft, segRight, status…), jamais par un style écrit dans le code.
"""
from . import ui_icons  # noqa: F401  (enregistre les flèches et la coche :/astrostack/*.png)

TOKENS = {
    "bg": "#1b1b1f",          # fond de la fenêtre
    "panel": "#202027",       # sections repliables
    "well": "#232329",        # listes, barres, zones en creux
    "control": "#2e2e36",     # boutons et champs
    "control_hi": "#3a3a44",  # survol
    "control_off": "#222228",
    "line": "#3a3a42",
    "line_hi": "#45454f",
    "text": "#e8e8ec",
    "text_dim": "#a5a5b0",    # aides, états
    "text_off": "#6f6f7a",
    "accent": "#4a90d9",
    "accent_hi": "#6db3f2",
    "accent_text": "#9ecbff",  # titres de section
    "action": "#2f5d8a",      # action principale
    "action_hi": "#386da1",
    "ok": "#3ddc84",
    "error": "#ff7b72",
}

_QSS = """
QMainWindow, QWidget { background-color: @bg; color: @text; }
QLabel, QCheckBox, QRadioButton { background: transparent; color: @text; }
QLabel:disabled, QCheckBox:disabled, QRadioButton:disabled { color: @text_off; }
QToolTip { background-color: @control; color: @text; border: 1px solid @line_hi; padding: 4px; }

/* sections */
QGroupBox { border: 1px solid @line; border-radius: 6px; margin-top: 12px; padding: 4px 6px 6px 6px; font-weight: 600; }
QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; left: 8px; padding: 0 4px; color: @accent_text; }
QGroupBox#CollapsibleBox { margin-top: 4px; padding: 2px 6px 6px 6px; background-color: @panel; }
QGroupBox#CollapsibleBox QWidget#cbContent { background: transparent; }
QCheckBox#cbHeader { font-weight: 600; color: @accent_text; font-size: 12px; spacing: 4px; padding: 2px; border: 1px solid transparent; border-radius: 4px; }
QCheckBox#cbHeader:focus { border-color: @accent; }
QCheckBox#cbHeader::indicator { width: 0px; height: 0px; border: none; background: transparent; image: none; }
QLabel#refName { color: @accent_text; font-weight: 600; }
QLabel#hint { color: @text_dim; }

/* boutons */
QPushButton { background-color: @control; border: 1px solid @line_hi; border-radius: 4px; padding: 4px 8px; color: @text; }
QPushButton:hover { background-color: @control_hi; }
QPushButton:pressed { background-color: @well; }
QPushButton:focus { border-color: @accent; }
QPushButton:disabled { color: @text_off; background-color: @control_off; border-color: @line; }
QPushButton#primary { font-weight: bold; padding: 6px 10px; background-color: @action; border-color: @accent; }
QPushButton#primary:hover { background-color: @action_hi; }
QPushButton#primary:focus { border-color: @accent_text; }
QPushButton#primary:disabled { color: @text_off; background-color: @control_off; border-color: @line; }
QPushButton#danger { padding: 6px 10px; color: @error; }
QPushButton#danger:disabled { color: @text_off; }
QPushButton#segLeft, QPushButton#segRight { padding: 4px 12px; background-color: @well; color: @text_dim; }
QPushButton#segLeft { border-top-right-radius: 0; border-bottom-right-radius: 0; }
QPushButton#segRight { border-top-left-radius: 0; border-bottom-left-radius: 0; border-left: none; }
QPushButton#segLeft:hover, QPushButton#segRight:hover { color: @text; background-color: @control_hi; }
QPushButton#segLeft:checked, QPushButton#segRight:checked { background-color: @action; color: @text; font-weight: 600; }
QPushButton#segLeft:focus, QPushButton#segRight:focus { border: 1px solid @accent_text; }
QPushButton#segLeft:disabled, QPushButton#segRight:disabled { color: @text_off; }
QToolButton { background-color: transparent; border: none; color: @text_dim; font-weight: bold; font-size: 13px; padding: 0 4px; }
QToolButton:hover { color: @error; }
QToolButton:disabled { color: @text_off; }

/* listes et journal */
QListWidget { background-color: @well; border: 1px solid @line; border-radius: 6px; color: @text; }
QListWidget:focus { border-color: @accent; }
QListWidget::item { padding: 1px; }
QListWidget QWidget#fileRow { background: transparent; }
QPlainTextEdit { background-color: #141417; color: #b5e8b0; border: 1px solid @line; border-radius: 4px; }

/* réglages */
QComboBox, QSpinBox, QDoubleSpinBox { background-color: @control; color: @text; border: 1px solid @line_hi; border-radius: 4px; padding: 2px 4px; min-height: 18px; }
QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus { border-color: @accent; }
QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled { background-color: @control_off; color: @text_off; border-color: @line; }
QComboBox QAbstractItemView { background-color: @control; color: @text; selection-background-color: @accent; }
QComboBox::drop-down { width: 20px; border: none; }
QComboBox::down-arrow { image: url(:/astrostack/down.png); width: 10px; height: 10px; }
QComboBox::down-arrow:disabled { image: url(:/astrostack/down_off.png); }
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button { subcontrol-origin: border; width: 16px; border: none; background: transparent; }
QAbstractSpinBox::up-button { subcontrol-position: top right; }
QAbstractSpinBox::down-button { subcontrol-position: bottom right; }
QAbstractSpinBox::up-button:hover, QAbstractSpinBox::down-button:hover { background-color: @control_hi; }
QAbstractSpinBox::up-arrow { image: url(:/astrostack/up.png); width: 9px; height: 9px; }
QAbstractSpinBox::down-arrow { image: url(:/astrostack/down.png); width: 9px; height: 9px; }
QAbstractSpinBox::up-arrow:disabled, QAbstractSpinBox::up-arrow:off { image: url(:/astrostack/up_off.png); }
QAbstractSpinBox::down-arrow:disabled, QAbstractSpinBox::down-arrow:off { image: url(:/astrostack/down_off.png); }
QCheckBox, QRadioButton { spacing: 6px; }
QCheckBox::indicator, QRadioButton::indicator { width: 14px; height: 14px; border: 1px solid #6a6a76; border-radius: 3px; background-color: @control; }
QRadioButton::indicator { border-radius: 8px; }
QCheckBox::indicator:hover, QCheckBox::indicator:focus, QRadioButton::indicator:hover, QRadioButton::indicator:focus { border-color: @accent_text; }
QCheckBox::indicator:checked { background-color: @accent; border-color: @accent_hi; image: url(:/astrostack/check.png); }
QRadioButton::indicator:checked { border-color: @accent_hi; background-color: qradialgradient(cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 @text, stop:0.45 @text, stop:0.55 @accent, stop:1 @accent); }
QCheckBox::indicator:disabled, QRadioButton::indicator:disabled { background-color: @well; border-color: @line; }
QCheckBox::indicator:checked:disabled { image: url(:/astrostack/check_off.png); }
QSlider { background: transparent; }
QSlider::groove:horizontal { height: 6px; background: #34343f; border-radius: 3px; }
QSlider::sub-page:horizontal { background: @accent; border-radius: 3px; }
QSlider::handle:horizontal { background: @accent_text; width: 14px; height: 14px; margin: -4px 0; border-radius: 7px; }
QSlider::handle:horizontal:focus { background: @text; }
QSlider::sub-page:horizontal:disabled, QSlider::handle:horizontal:disabled { background: @line_hi; }

/* pied de panneau : action principale, avancement, état */
QWidget#footer { border-top: 1px solid @line; }
QProgressBar { background-color: @well; border: 1px solid @line; border-radius: 4px; text-align: center; color: @text; max-height: 16px; }
QProgressBar::chunk { background-color: @accent; border-radius: 3px; }
QLabel#status { color: @text_dim; }
QLabel#status[kind="ok"] { color: @ok; }
QLabel#status[kind="error"] { color: @error; }

/* aperçus */
QTabWidget::pane { border: 1px solid @line; border-radius: 4px; }
QWidget#zoomBar QPushButton { padding: 2px 8px; }
QWidget#zoomBar QPushButton:checked { background-color: @action; }
QTabBar::tab { background: @well; color: #c9c9d1; padding: 7px 12px; border-top-left-radius: 4px; border-top-right-radius: 4px; }
QTabBar::tab:hover { color: @text; }
QTabBar::tab:selected { background: @control; color: @accent_text; }
QLabel#emptyTitle { font-size: 17px; font-weight: 600; }
QLabel#emptyText { color: @text_dim; }

QScrollArea { background-color: transparent; border: none; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 0; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 0; }
QScrollBar::handle { background: @line_hi; border-radius: 4px; margin: 1px; }
QScrollBar::handle:vertical { min-height: 28px; }
QScrollBar::handle:horizontal { min-width: 28px; }
QScrollBar::handle:hover { background: @text_off; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QSplitter::handle { background-color: #2b2b33; }
QSplitter::handle:horizontal { width: 3px; }
"""


def _build(qss: str) -> str:
    # noms les plus longs d'abord : @text_dim ne doit pas être lu comme @text
    for name in sorted(TOKENS, key=len, reverse=True):
        qss = qss.replace("@" + name, TOKENS[name])
    return qss


DARK_QSS = _build(_QSS)
