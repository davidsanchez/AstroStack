"""Widgets réutilisables de l'interface.

- CollapsibleBox : section repliable (cadre + case à cocher d'en-tête).
- FileList : liste de fichiers qui dit quand elle est vide.
- Segmented : choix entre deux modes, dont l'actif reste visible.
- StatusLabel : état courant sur une ligne (info, ok, erreur).
- PathLabel : chemin de dossier raccourci à la largeur disponible.
- EmptyState : page affichée à la place d'un aperçu absent.
"""
import os

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QCheckBox, QGroupBox, QHBoxLayout, QLabel, QListWidget, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from .i18n import t
from .theme import TOKENS


class CollapsibleBox(QGroupBox):
    """Section repliable : look d'avant (cadre de groupbox + case à cocher en titre),
    mais avec une QCheckBox d'en-tête réellement cliquable — un QGroupBox checkable
    stylé en QSS ne répondait plus au clic (bug Qt connu). Le contenu se replie
    SUR LA HAUTEUR."""

    def __init__(self, title: str, checked: bool = True, parent=None):
        super().__init__(parent)
        self.setObjectName("CollapsibleBox")
        self._content = QWidget()
        self._content.setObjectName("cbContent")
        self._lay = QVBoxLayout(self._content)
        self._lay.setContentsMargins(0, 0, 0, 0)
        self._lay.setSpacing(3)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(8, 1, 4, 4)
        outer.setSpacing(2)
        self._title = title
        self._count = 0
        self.chk = QCheckBox()
        self.chk.setObjectName("cbHeader")
        self.chk.setChecked(checked)
        self.chk.setCursor(Qt.PointingHandCursor)
        self.chk.setToolTip(t("Cliquer pour déplier ou replier cette section."))
        self.chk.toggled.connect(self._content.setVisible)
        self.chk.toggled.connect(self._on_toggled_arrow)
        self._on_toggled_arrow(checked)
        outer.addWidget(self.chk)
        outer.addWidget(self._content)
        self._content.setVisible(checked)

    def addWidget(self, w) -> None:
        self._lay.addWidget(w)

    def addLayout(self, l) -> None:
        self._lay.addLayout(l)

    def set_count(self, n: int) -> None:
        """Nombre d'éléments, visible même quand la section est repliée."""
        self._count = n
        self._on_toggled_arrow(self.chk.isChecked())

    def set_content_enabled(self, on: bool) -> None:
        """Grise le contenu ; l'en-tête reste cliquable."""
        self._content.setEnabled(on)

    def _on_toggled_arrow(self, checked: bool) -> None:
        """v0.8.8 : petite flèche dans le titre — ▾ (ouverte) / ▸ (fermée) —
        à la place de la case à cocher (indicateur masqué en QSS)."""
        count = f" · {self._count}" if self._count else ""
        self.chk.setText(("▼ " if checked else "▶ ") + self._title + count)


class FileList(QListWidget):
    """Liste de fichiers ; affiche `empty_text` tant qu'elle est vide."""

    def __init__(self, empty_text: str, parent=None):
        super().__init__(parent)
        self._empty_text = empty_text

    def paintEvent(self, ev) -> None:
        super().paintEvent(ev)
        if self.count() == 0:
            p = QPainter(self.viewport())
            p.setPen(QColor(TOKENS["text_dim"]))
            p.drawText(self.viewport().rect().adjusted(8, 4, -8, -4),
                       Qt.AlignCenter | Qt.TextWordWrap, self._empty_text)
            p.end()


class _Segment(QPushButton):
    """Moitié d'un Segmented : cliquer sur le mode déjà actif ne le désactive pas."""

    def __init__(self, text: str, name: str):
        super().__init__(text)
        self.setObjectName(name)
        self.setCheckable(True)
        self.setFocusPolicy(Qt.TabFocus)

    def nextCheckState(self) -> None:
        self.setChecked(True)


class Segmented(QWidget):
    """Deux modes côte à côte. `right` porte l'état (coché = mode de droite)."""

    def __init__(self, left: str, right: str, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.left = _Segment(left, "segLeft")
        self.right = _Segment(right, "segRight")
        self.left.setChecked(True)
        lay.addWidget(self.left)
        lay.addWidget(self.right)
        self.right.toggled.connect(lambda on: self.left.setChecked(not on))
        self.left.toggled.connect(lambda on: self.right.setChecked(not on))


class StatusLabel(QLabel):
    """État courant sur une ligne ; le texte complet est dans l'infobulle."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("status")
        self.setTextFormat(Qt.PlainText)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self._full = ""

    def set_status(self, text: str, kind: str = "info") -> None:
        self._full = " ".join(text.split())
        self.setToolTip(self._full)
        if self.property("kind") != kind:
            self.setProperty("kind", kind)
            self.style().unpolish(self)
            self.style().polish(self)
        self._elide()

    def full_text(self) -> str:
        return self._full

    def _elide(self) -> None:
        self.setText(self.fontMetrics().elidedText(self._full, Qt.ElideRight, max(20, self.width() - 2)))

    def resizeEvent(self, ev) -> None:
        super().resizeEvent(ev)
        self._elide()

    def sizeHint(self) -> QSize:
        return QSize(100, self.fontMetrics().height() + 4)


class PathLabel(QLabel):
    """Chemin sur une ligne, raccourci par la gauche (« …/parent/dossier ») pour garder la fin,
    la plus parlante. N'élargit jamais son conteneur ; le chemin complet est dans l'infobulle."""

    def __init__(self, path: str = "", parent=None):
        super().__init__(parent)
        self.setTextFormat(Qt.PlainText)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self._path = ""
        self.set_path(path)

    def set_path(self, path: str) -> None:
        self._path = path
        self.setToolTip(path)
        self._elide()

    def path(self) -> str:
        return self._path

    def _elide(self) -> None:
        fm, width = self.fontMetrics(), max(20, self.width() - 2)
        full = os.path.normpath(self._path) if self._path else ""
        home = os.path.expanduser("~")
        if full == home or full.startswith(home.rstrip(os.sep) + os.sep):
            full = "~" + full[len(home.rstrip(os.sep)):]
        text = full
        parts = full.split(os.sep)
        while fm.horizontalAdvance(text) > width and len(parts) > 1:
            parts.pop(0)
            text = "…" + os.sep + os.sep.join(parts)
        # le nom du dossier seul est encore trop long : on coupe en son milieu
        self.setText(fm.elidedText(text, Qt.ElideMiddle, width))

    def resizeEvent(self, ev) -> None:
        super().resizeEvent(ev)
        self._elide()

    def minimumSizeHint(self) -> QSize:
        return QSize(20, self.fontMetrics().height() + 4)

    def sizeHint(self) -> QSize:
        return QSize(100, self.fontMetrics().height() + 4)


class EmptyState(QWidget):
    """Ce qu'il manque pour avoir un aperçu, et le bouton qui y remédie."""

    def __init__(self, title: str, text: str, action: str | None = None, on_action=None, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setSpacing(10)
        self._title = QLabel()
        self._title.setObjectName("emptyTitle")
        self._text = QLabel()
        self._text.setObjectName("emptyText")
        for lab in (self._title, self._text):
            lab.setAlignment(Qt.AlignCenter)
            lab.setWordWrap(True)
            lab.setTextFormat(Qt.PlainText)
        lay.addStretch(1)
        lay.addWidget(self._title)
        lay.addWidget(self._text)
        if action:
            btn = QPushButton(action)
            btn.setObjectName("primary")
            btn.clicked.connect(lambda: on_action())
            lay.addSpacing(6)
            lay.addWidget(btn, 0, Qt.AlignHCenter)
        lay.addStretch(1)
        self.set_text(title, text)

    def set_text(self, title: str, text: str) -> None:
        self._title.setText(title)
        self._text.setText(text)
