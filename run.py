#!/usr/bin/env python3
"""Lance l'interface graphique d'AstroStack."""
import os
import sys

if sys.platform.startswith("linux") and getattr(sys, "frozen", False):
    # PyInstaller fait pointer LD_LIBRARY_PATH vers ses bibliothèques. On rend la valeur d'origine
    # pour que les programmes lancés ensuite (gestionnaire de fichiers) utilisent celles du système.
    _orig = os.environ.pop("LD_LIBRARY_PATH_ORIG", None)
    if _orig is None:
        os.environ.pop("LD_LIBRARY_PATH", None)
    else:
        os.environ["LD_LIBRARY_PATH"] = _orig

from astrostack.mainwindow import main  # noqa: E402

if __name__ == "__main__":
    main()
