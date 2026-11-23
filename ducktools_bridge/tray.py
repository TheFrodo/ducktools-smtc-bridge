"""Tray-Icon mit Menü."""

from __future__ import annotations

import logging
import os
import webbrowser

import pystray
from PIL import Image

from . import APP_NAME, APP_VERSION, paths, system
from .config import Settings

log = logging.getLogger(__name__)


def run(settings: Settings, server_error: str | None) -> None:
    s = settings
    ok = server_error is None

    def open_url(url: str):
        return lambda icon, item: webbrowser.open(url)

    def toggle_autostart(icon, item):
        try:
            system.set_autostart(not system.autostart_enabled())
        except OSError as e:
            log.exception("Autostart konnte nicht geändert werden")
            icon.notify(f"Autostart konnte nicht geändert werden: {e}", APP_NAME)

    def edit_settings(icon, item):
        try:
            os.startfile(str(s.path), "edit")  # Editor (meist Notepad)
        except OSError:
            system.open_path(s.path.parent)

    def restart(icon, item):
        system.restart()
        icon.stop()

    def quit_(icon, item):
        icon.stop()

    status = f"Läuft auf {s.host}:{s.port}" if ok else f"Fehler: Port {s.port} nicht verfügbar"

    menu = pystray.Menu(
        pystray.MenuItem(f"{APP_NAME} v{APP_VERSION}", None, enabled=False),
        pystray.MenuItem(status, None, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Statusseite öffnen", open_url(f"{s.base_url}/"), default=True, enabled=ok),
        pystray.MenuItem("Daten ansehen (JSON)", open_url(f"{s.base_url}/now-playing"), enabled=ok),
        pystray.MenuItem("Aktive Quellen", open_url(f"{s.base_url}/sessions"), enabled=ok),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Now-Playing-Overlay einrichten", open_url(f"{s.ducktools_url}/now-playing")),
        pystray.MenuItem("DuckTools öffnen", open_url(f"{s.ducktools_url}/")),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Mit Windows starten", toggle_autostart, checked=lambda item: system.autostart_enabled()),
        pystray.MenuItem("Einstellungen bearbeiten", edit_settings),
        pystray.MenuItem("Log-Ordner öffnen", lambda icon, item: system.open_path(paths.log_dir())),
        pystray.MenuItem("Lizenzen", open_url(f"{s.base_url}/third-party-notices"), enabled=ok),
        pystray.MenuItem("Neu starten", restart),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Beenden", quit_),
    )

    image = Image.open(paths.resource("tray.png"))
    icon = pystray.Icon("DuckToolsSMTCBridge", image, f"{APP_NAME} – {status}", menu=menu)

    def setup(icon: pystray.Icon) -> None:
        icon.visible = True
        if ok:
            icon.notify(f"Läuft auf {s.base_url} – bereit für das Now-Playing-Overlay.", f"{APP_NAME} v{APP_VERSION}")
        else:
            icon.notify(
                f"Port {s.port} ist belegt ({server_error}). Läuft noch eine andere SMTC-Bridge? "
                "Port in den Einstellungen ändern und neu starten.",
                APP_NAME,
            )

    icon.run(setup=setup)
