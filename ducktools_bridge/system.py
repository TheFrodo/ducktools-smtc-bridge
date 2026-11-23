"""Windows-Integration: Einzelinstanz, Autostart, Meldungsfenster, Logging."""

from __future__ import annotations

import ctypes
import logging
import os
import subprocess
import sys
import winreg
from logging.handlers import RotatingFileHandler

from . import APP_NAME, paths

_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_RUN_VALUE = "DuckTools SMTC-Bridge"
_MUTEX_NAME = "Local\\DuckTools.SMTCBridge"
_ERROR_ALREADY_EXISTS = 183

_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_kernel32.CreateMutexW.restype = ctypes.c_void_p
_kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
_kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
_mutex = None


def setup_logging() -> None:
    handler = RotatingFileHandler(paths.log_dir() / "bridge.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)
    if sys.stderr is not None and not paths.FROZEN:
        root.addHandler(logging.StreamHandler())


def acquire_single_instance() -> bool:
    """True, wenn dies die einzige laufende Instanz (pro Windows-Benutzer) ist."""
    global _mutex
    _mutex = _kernel32.CreateMutexW(None, False, _MUTEX_NAME)
    if ctypes.get_last_error() == _ERROR_ALREADY_EXISTS:
        _kernel32.CloseHandle(_mutex)
        _mutex = None
        return False
    return True


def release_single_instance() -> None:
    global _mutex
    if _mutex:
        _kernel32.CloseHandle(_mutex)
        _mutex = None


def message_box(text: str, error: bool = False) -> None:
    flags = 0x10 if error else 0x40  # MB_ICONERROR / MB_ICONINFORMATION
    ctypes.windll.user32.MessageBoxW(None, text, APP_NAME, flags | 0x10000)  # MB_SETFOREGROUND


def _launch_command() -> list[str]:
    if paths.FROZEN:
        return [sys.executable]
    exe = sys.executable
    pyw = os.path.join(os.path.dirname(exe), "pythonw.exe")
    return [pyw if os.path.exists(pyw) else exe, "-m", "ducktools_bridge"]


def autostart_enabled() -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY) as k:
            winreg.QueryValueEx(k, _RUN_VALUE)
            return True
    except OSError:
        return False


def set_autostart(enable: bool) -> None:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if enable:
            cmd = subprocess.list2cmdline(_launch_command())
            winreg.SetValueEx(k, _RUN_VALUE, 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(k, _RUN_VALUE)
            except FileNotFoundError:
                pass


def restart() -> None:
    """Startet die Bridge neu (neuer Prozess, dieser beendet sich danach)."""
    release_single_instance()
    cwd = str(paths.app_dir())
    subprocess.Popen(_launch_command(), cwd=cwd, close_fds=True, creationflags=0x00000008)  # DETACHED_PROCESS


def open_path(path) -> None:
    os.startfile(str(path))  # noqa: S606 – nur eigene Dateien/Ordner
