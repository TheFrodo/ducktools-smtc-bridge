"""Einstellungen aus settings.ini.

Liegt neben der Exe eine settings.ini, wird diese benutzt (portabler Modus).
Sonst %APPDATA%\\DuckTools\\SMTC-Bridge\\settings.ini – wird beim ersten Start angelegt.
"""

import configparser
import logging
from dataclasses import dataclass
from pathlib import Path

from . import paths

log = logging.getLogger(__name__)

DEFAULT_INI = """\
; DuckTools SMTC-Bridge – Einstellungen
; Nach Änderungen im Tray-Menü "Neu starten" wählen.

[SERVER]
; 127.0.0.1 = nur dieser PC (empfohlen).
; 0.0.0.0   = auch andere Geräte im Netzwerk (z.B. ein zweiter Streaming-PC).
host = 127.0.0.1
port = 5000

; Welche Webseiten die Daten lesen dürfen. * = alle (nötig für OBS-Browserquellen),
; sonst durch Komma getrennt, z.B. https://twitch.ducktools.de, null
allowed_origins = *

[DUCKTOOLS]
url = https://twitch.ducktools.de
"""


@dataclass(frozen=True)
class Settings:
    path: Path
    host: str
    port: int
    allowed_origins: tuple[str, ...]
    ducktools_url: str

    @property
    def display_host(self) -> str:
        return "127.0.0.1" if self.host in ("0.0.0.0", "", "::") else self.host

    @property
    def base_url(self) -> str:
        return f"http://{self.display_host}:{self.port}"


def settings_path() -> Path:
    portable = paths.app_dir() / "settings.ini"
    if portable.is_file():
        return portable
    return paths.data_dir() / "settings.ini"


def load() -> Settings:
    path = settings_path()
    if not path.exists():
        try:
            path.write_text(DEFAULT_INI, encoding="utf-8")
        except OSError as e:
            log.warning("settings.ini konnte nicht angelegt werden: %s", e)

    cp = configparser.ConfigParser()
    cp.read_string(DEFAULT_INI)
    try:
        cp.read(path, encoding="utf-8")
    except (configparser.Error, UnicodeDecodeError) as e:
        log.error("settings.ini fehlerhaft, nutze Standardwerte: %s", e)

    host = cp.get("SERVER", "host", fallback="127.0.0.1").strip() or "127.0.0.1"
    try:
        port = cp.getint("SERVER", "port", fallback=5000)
        if not 1 <= port <= 65535:
            raise ValueError(port)
    except ValueError:
        log.error("Ungültiger Port in settings.ini, nutze 5000")
        port = 5000
    origins = tuple(
        o.strip() for o in cp.get("SERVER", "allowed_origins", fallback="*").split(",") if o.strip()
    ) or ("*",)
    url = cp.get("DUCKTOOLS", "url", fallback="https://twitch.ducktools.de").strip().rstrip("/")
    if not url.startswith(("http://", "https://")):
        url = "https://twitch.ducktools.de"

    return Settings(path=path, host=host, port=port, allowed_origins=origins, ducktools_url=url)
