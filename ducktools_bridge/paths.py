"""Pfade für Ressourcen, Einstellungen und Logs (Skript und PyInstaller-Exe)."""

import os
import sys
from pathlib import Path

FROZEN = bool(getattr(sys, "frozen", False))


_BUNDLE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))


def resource(name: str) -> Path:
    """Datei aus assets/ – im Exe-Build aus dem entpackten Bundle."""
    return _BUNDLE / "assets" / name


def bundled(name: str) -> Path:
    """Datei aus dem Projektstamm (LICENSE, THIRD-PARTY-NOTICES.txt)."""
    return _BUNDLE / name


def app_dir() -> Path:
    """Ordner der Exe bzw. des Projekts."""
    if FROZEN:
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    """%APPDATA%\\DuckTools\\SMTC-Bridge – Einstellungen."""
    root = Path(os.environ.get("APPDATA") or Path.home())
    d = root / "DuckTools" / "SMTC-Bridge"
    d.mkdir(parents=True, exist_ok=True)
    return d


def log_dir() -> Path:
    """%LOCALAPPDATA%\\DuckTools\\SMTC-Bridge\\logs"""
    root = Path(os.environ.get("LOCALAPPDATA") or Path.home())
    d = root / "DuckTools" / "SMTC-Bridge" / "logs"
    d.mkdir(parents=True, exist_ok=True)
    return d
