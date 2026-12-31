"""Mémoire disponible sur la machine, sans dépendance supplémentaire."""
from __future__ import annotations

import os
import sys


def available_memory() -> int | None:
    """Octets de mémoire vive utilisables, ou None si l'information n'est pas accessible.

    macOS ne donne pas de valeur simple : on prend la moitié de la mémoire installée.
    """
    try:
        if sys.platform == "win32":
            import ctypes

            class _Status(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] + [
                    (name, ctypes.c_ulonglong) for name in (
                        "ullTotalPhys", "ullAvailPhys", "ullTotalPageFile", "ullAvailPageFile",
                        "ullTotalVirtual", "ullAvailVirtual", "ullAvailExtendedVirtual")]

            st = _Status()
            st.dwLength = ctypes.sizeof(st)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
                return None
            return int(min(st.ullAvailPhys, st.ullAvailPageFile))
        if sys.platform.startswith("linux"):
            with open("/proc/meminfo", encoding="ascii") as f:
                for line in f:
                    if line.startswith("MemAvailable:"):
                        return int(line.split()[1]) * 1024
            return None
        return os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") // 2
    except Exception:  # noqa: BLE001 — simple indication : jamais bloquant
        return None


def is_memory_error(exc: BaseException) -> bool:
    """Vrai pour un manque de mémoire signalé par Python, NumPy ou OpenCV."""
    if isinstance(exc, MemoryError):
        return True
    import cv2

    return isinstance(exc, cv2.error) and (getattr(exc, "code", None) == -4 or "Insufficient memory" in str(exc))
