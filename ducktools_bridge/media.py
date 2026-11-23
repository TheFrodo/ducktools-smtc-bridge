"""Liest die Windows-Mediensteuerung (Global System Media Transport Controls).

Alle WinRT-Aufrufe laufen in einer eigenen asyncio-Schleife in einem Hintergrund-Thread.
HTTP-Anfragen holen sich über `MediaService.snapshot()` einen Schnappschuss; kommen Anfragen
schneller als `min_interval`, wird der letzte Schnappschuss wiederverwendet.

Das JSON-Format ist kompatibel zur SMTC-Bridge von nutty (gleiche Feldnamen), damit
bestehende Now-Playing-Overlays ohne Änderung funktionieren.
"""

from __future__ import annotations

import asyncio
import base64
import datetime as dt
import hashlib
import logging
import platform
import threading
import time
from collections import OrderedDict
from typing import Any

from winrt.windows.media.control import (
    GlobalSystemMediaTransportControlsSessionManager as SessionManager,
)
from winrt.windows.storage.streams import Buffer, InputStreamOptions

from . import APP_NAME, APP_VERSION

log = logging.getLogger(__name__)

MAX_THUMB_BYTES = 8 * 1024 * 1024
THUMB_CACHE_SIZE = 32
# Windows meldet "nie aktualisiert" als 1601-01-01
_MIN_VALID_TIME = dt.datetime(2000, 1, 1, tzinfo=dt.timezone.utc)


def _ms(td: dt.timedelta | None) -> int:
    return int(td.total_seconds() * 1000) if td else 0


def _enum(v: Any) -> int:
    try:
        return int(v) if v is not None else 0
    except (TypeError, ValueError):
        return 0


def _iso(t: dt.datetime | None) -> str | None:
    if not t:
        return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone.utc)
    if t < _MIN_VALID_TIME:
        return None
    return t.isoformat(timespec="milliseconds")


def _sniff_mime(data: bytes, hint: str | None) -> str:
    if data.startswith(b"\x89PNG"):
        return "image/png"
    if data.startswith(b"\xff\xd8"):
        return "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if data[:2] == b"BM":
        return "image/bmp"
    if hint and hint.startswith("image/"):
        return hint
    return "image/jpeg"


class MediaService:
    def __init__(self, min_interval: float = 0.5) -> None:
        self.min_interval = min_interval
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run, name="smtc", daemon=True)
        self._manager: SessionManager | None = None
        self._lock: asyncio.Lock | None = None
        self._last: dict | None = None
        self._last_at = 0.0
        self._thumbs: OrderedDict[str, str] = OrderedDict()

    # --- Thread / Loop -------------------------------------------------------

    def start(self) -> None:
        self._thread.start()

    def _run(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def snapshot(self, timeout: float = 5.0) -> dict:
        fut = asyncio.run_coroutine_threadsafe(self._snapshot(), self._loop)
        try:
            return fut.result(timeout)
        except Exception as e:  # Timeout o.ä. – Overlay soll trotzdem gültiges JSON bekommen
            fut.cancel()
            log.warning("Schnappschuss fehlgeschlagen: %r", e)
            return self._payload(None, [], error=f"{type(e).__name__}: {e}")

    def app_ids(self, timeout: float = 5.0) -> list[str]:
        data = self.snapshot(timeout)
        seen: list[str] = []
        for s in data.get("sessions", []):
            app = s.get("source_app_id")
            if app and app not in seen:
                seen.append(app)
        return seen

    # --- SMTC ----------------------------------------------------------------

    async def _snapshot(self) -> dict:
        if self._lock is None:
            self._lock = asyncio.Lock()
        async with self._lock:
            now = time.monotonic()
            if self._last is not None and now - self._last_at < self.min_interval:
                return self._last
            try:
                payload = await self._read()
            except Exception as e:
                log.exception("SMTC lesen fehlgeschlagen")
                self._manager = None
                payload = self._payload(None, [], error=f"{type(e).__name__}: {e}")
            self._last, self._last_at = payload, time.monotonic()
            return payload

    async def _get_manager(self, fresh: bool = False) -> SessionManager | None:
        if fresh or self._manager is None:
            log.info("SMTC-Manager wird angefordert")
            self._manager = await SessionManager.request_async()
        return self._manager

    async def _read(self) -> dict:
        manager = await self._get_manager()
        if manager is None:
            return self._payload(None, [])
        try:
            current = manager.get_current_session()
            sessions = list(manager.get_sessions())
        except OSError:
            # COM-Kontext ungültig geworden (z.B. nach Standby) – einmal neu anfordern
            manager = await self._get_manager(fresh=True)
            if manager is None:
                return self._payload(None, [])
            current = manager.get_current_session()
            sessions = list(manager.get_sessions())

        current_id = current.source_app_user_model_id if current else None
        out = []
        for session in sessions:
            try:
                out.append(await self._read_session(session))
            except Exception:
                log.exception("Sitzung konnte nicht gelesen werden")
        return self._payload(current_id, out)

    async def _read_session(self, session) -> dict:
        app_id = session.source_app_user_model_id
        pb = session.get_playback_info()
        tl = session.get_timeline_properties()
        props = None
        try:
            props = await session.try_get_media_properties_async()
        except OSError:
            pass  # Player liefert gerade nichts (z.B. beim Trackwechsel)

        rate = pb.playback_rate if pb else None
        playback = {
            "PlaybackStatus": _enum(pb.playback_status) if pb else 0,
            "PlaybackType": _enum(pb.playback_type) if pb else 0,
            "PlaybackRate": float(rate) if rate is not None else None,
            "IsShuffleActive": bool(pb.is_shuffle_active) if pb and pb.is_shuffle_active is not None else False,
            "AutoRepeatMode": _enum(pb.auto_repeat_mode) if pb else 0,
        }
        timeline = {
            "Position": _ms(tl.position) if tl else 0,
            "StartTime": _ms(tl.start_time) if tl else 0,
            "EndTime": _ms(tl.end_time) if tl else 0,
            "MinSeekTime": _ms(tl.min_seek_time) if tl else 0,
            "MaxSeekTime": _ms(tl.max_seek_time) if tl else 0,
            "LastUpdatedTime": _iso(tl.last_updated_time) if tl else None,
        }
        if props is not None:
            media = {
                "Title": props.title or "",
                "Artist": props.artist or "",
                "AlbumTitle": props.album_title or "",
                "AlbumArtist": props.album_artist or "",
                "Subtitle": props.subtitle or "",
                "TrackNumber": int(props.track_number or 0),
                "AlbumTrackCount": int(props.album_track_count or 0),
                "Genres": [str(g) for g in (props.genres or [])],
                "Thumbnail": await self._thumbnail(props.thumbnail),
            }
        else:
            media = {
                "Title": "Unknown", "Artist": "Unknown", "AlbumTitle": "Unknown", "AlbumArtist": "Unknown",
                "Subtitle": "", "TrackNumber": 0, "AlbumTrackCount": 0, "Genres": [], "Thumbnail": None,
            }
        return {
            "source_app_id": app_id,
            "media_properties": media,
            "playback_info": playback,
            "timeline_properties": timeline,
        }

    async def _thumbnail(self, ref) -> str | None:
        """Cover als data:-URL. Gleiche Bilder (per Hash) werden nur einmal kodiert."""
        if ref is None:
            return None
        try:
            stream = await ref.open_read_async()
            size = int(stream.size)
            if size <= 0 or size > MAX_THUMB_BYTES:
                return None
            buf = await stream.read_async(Buffer(size), size, InputStreamOptions.READ_AHEAD)
            data = bytes(memoryview(buf))[: buf.length]
            hint = getattr(stream, "content_type", None)
            stream.close()
        except OSError:
            return None

        key = hashlib.blake2b(data, digest_size=16).hexdigest()
        cached = self._thumbs.get(key)
        if cached is not None:
            self._thumbs.move_to_end(key)
            return cached
        url = f"data:{_sniff_mime(data, hint)};base64,{base64.b64encode(data).decode('ascii')}"
        self._thumbs[key] = url
        while len(self._thumbs) > THUMB_CACHE_SIZE:
            self._thumbs.popitem(last=False)
        return url

    @staticmethod
    def _payload(current_id: str | None, sessions: list, error: str | None = None) -> dict:
        p = {
            "app": APP_NAME,
            "app_version": APP_VERSION,
            "os": f"{platform.system()} {platform.release()}",
            "current_session_id": current_id,
            "sessions": sessions,
        }
        if error:
            p["error"] = error
        return p
