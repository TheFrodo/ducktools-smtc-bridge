"""Kleiner HTTP-Server (Standardbibliothek, kein Flask).

Endpunkte:
  GET /              Statusseite mit Live-Vorschau
  GET /now-playing   aktueller Medienstatus als JSON (kompatibel zu nutty's SMTC-Bridge)
  GET /sessions      aktive Medienquellen (HTML, ?format=json für JSON)
  GET /health        {"ok": true, ...}
"""

from __future__ import annotations

import json
import logging
import sys
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from . import APP_NAME, APP_VERSION, pages, paths
from .config import Settings
from .media import MediaService

log = logging.getLogger(__name__)


class BridgeServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False  # Port-Konflikte sollen auffallen

    def __init__(self, settings: Settings, media: MediaService) -> None:
        self.settings = settings
        self.media = media
        self._static = {
            "/favicon.ico": ("image/x-icon", paths.resource("icon.ico")),
            "/logo.png": ("image/png", paths.resource("logo.png")),
            "/license": ("text/plain; charset=utf-8", paths.bundled("LICENSE")),
            "/third-party-notices": ("text/plain; charset=utf-8", paths.bundled("THIRD-PARTY-NOTICES.txt")),
        }
        super().__init__((settings.host, settings.port), Handler)

    def handle_error(self, request, client_address) -> None:
        exc = sys.exc_info()[1]
        if isinstance(exc, (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, TimeoutError)):
            return  # Client hat die Verbindung geschlossen – normal bei OBS/Browsern
        log.exception("Fehler bei Anfrage von %s", client_address)

    def static(self, path: str) -> tuple[str, bytes] | None:
        entry = self._static.get(path)
        if not entry:
            return None
        try:
            return entry[0], entry[1].read_bytes()
        except OSError:
            return None


class Handler(BaseHTTPRequestHandler):
    server: BridgeServer
    server_version = f"DuckToolsSMTCBridge/{APP_VERSION}"
    protocol_version = "HTTP/1.1"

    # --- Hilfen --------------------------------------------------------------

    def log_message(self, fmt: str, *args) -> None:  # Zugriffe nicht loggen
        pass

    def _cors(self) -> None:
        allowed = self.server.settings.allowed_origins
        origin = self.headers.get("Origin")
        if "*" in allowed:
            self.send_header("Access-Control-Allow-Origin", "*")
        elif origin and origin in allowed:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        # Chrome/OBS: https-Seiten dürfen sonst nicht auf 127.0.0.1 zugreifen (Private Network Access)
        self.send_header("Access-Control-Allow-Private-Network", "true")

    def _send(self, status: int, ctype: str, body: bytes, cache: bool = False) -> None:
        self.send_response(status)
        self._cors()
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "public, max-age=86400" if cache else "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, data, status: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self._send(status, "application/json; charset=utf-8", body)

    def _html(self, html: str, status: int = 200) -> None:
        self._send(status, "text/html; charset=utf-8", html.encode("utf-8"))

    # --- Routen --------------------------------------------------------------

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self._cors()
        self.send_header("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", self.headers.get("Access-Control-Request-Headers") or "*")
        self.send_header("Access-Control-Max-Age", "86400")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_HEAD(self) -> None:
        self.do_GET()

    def do_GET(self) -> None:
        url = urlsplit(self.path)
        path = url.path.rstrip("/") or "/"
        query = parse_qs(url.query)
        s = self.server.settings
        try:
            if path == "/now-playing":
                self._json(self.server.media.snapshot())
            elif path == "/sessions":
                data = self.server.media.snapshot()
                apps: list[str] = []
                for sess in data.get("sessions", []):
                    a = sess.get("source_app_id")
                    if a and a not in apps:
                        apps.append(a)
                if query.get("format", [""])[0] == "json":
                    self._json({"current_session_id": data.get("current_session_id"), "sessions": apps})
                else:
                    self._html(pages.sessions_page(apps, data.get("current_session_id"), data.get("error")))
            elif path == "/health":
                self._json({"ok": True, "app": APP_NAME, "app_version": APP_VERSION})
            elif path == "/":
                self._html(pages.status_page(s.base_url, s.ducktools_url, f"{s.host}:{s.port}"))
            elif (asset := self.server.static(path)) is not None:
                self._send(200, asset[0], asset[1], cache=True)
            else:
                self._json({"error": "not found"}, 404)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        except Exception as e:
            log.exception("Fehler bei %s", self.path)
            try:
                self._json({"error": f"{type(e).__name__}: {e}"}, 500)
            except OSError:
                pass


def start(settings: Settings, media: MediaService) -> BridgeServer:
    """Startet den Server in einem Hintergrund-Thread. Wirft OSError, wenn der Port belegt ist."""
    srv = BridgeServer(settings, media)
    threading.Thread(target=srv.serve_forever, name="http", daemon=True).start()
    log.info("Server läuft auf %s:%s", settings.host, settings.port)
    return srv
