# 🦆 DuckTools SMTC-Bridge

Kleines Tray-Programm für Windows, das die **Windows-Mediensteuerung (SMTC)** als lokale REST-API bereitstellt.
Damit zeigt das **Now-Playing-Overlay von DuckTools** den aktuellen Song – aus Spotify, YouTube Music, dem Browser
oder jedem anderen Player, der in der Windows-Lautstärke-/Medienanzeige auftaucht. Keine Spotify-API, kein Login.

Das JSON-Format ist **kompatibel zur [SMTC-Bridge von nutty](https://github.com/nuttylmao/smtc-bridge)**
(gleicher Port, gleiche Feldnamen). Overlays, die für das Original gebaut sind, funktionieren unverändert.
Der Code ist eine eigenständige Neuentwicklung.

## Schnellstart

1. `DuckTools-SMTC-Bridge.exe` aus den [Releases](../../releases) laden und starten.
2. Die Ente erscheint unten rechts im Infobereich. Rechtsklick → **Mit Windows starten**.
3. In DuckTools unter **Overlays → Now Playing** das Overlay einstellen und als **Browser-Quelle** in OBS einfügen.

Die Statusseite <http://127.0.0.1:5000/> zeigt live, was die Bridge gerade sieht.

## Tray-Menü

| Eintrag | Funktion |
|---|---|
| Statusseite öffnen (Doppelklick) | Live-Vorschau des aktuellen Songs, Links, Technik-Infos |
| Daten ansehen (JSON) | `/now-playing` im Browser |
| Aktive Quellen | alle erkannten Player (Namen für den App-Filter im Overlay) |
| Now-Playing-Overlay einrichten | öffnet die Overlay-Einstellungen in DuckTools |
| Mit Windows starten | Autostart an/aus (Registry `HKCU\…\Run`, keine Admin-Rechte nötig) |
| Einstellungen bearbeiten | öffnet `settings.ini` |
| Log-Ordner öffnen / Neu starten / Beenden | |

## API

| Methode | Pfad | Antwort |
|---|---|---|
| `GET` | `/now-playing` | aktueller Medienstatus aller Player (JSON, siehe unten) |
| `GET` | `/sessions` | aktive Player als HTML-Liste, mit `?format=json` als JSON |
| `GET` | `/health` | `{"ok": true, "app": "...", "app_version": "..."}` |
| `GET` | `/` | Statusseite |

Alle Antworten erlauben CORS und senden `Access-Control-Allow-Private-Network: true`, damit https-Seiten
(z.B. das DuckTools-Overlay in OBS oder Chrome) auf `127.0.0.1` zugreifen dürfen.

```jsonc
{
  "app": "DuckTools SMTC-Bridge",
  "app_version": "1.0.0",
  "os": "Windows 11",
  "current_session_id": "Spotify.exe",        // Player, den Windows gerade "im Fokus" hat
  "sessions": [
    {
      "source_app_id": "Spotify.exe",
      "media_properties": {
        "Title": "…", "Artist": "…", "AlbumTitle": "…", "AlbumArtist": "…", "Subtitle": "",
        "TrackNumber": 13, "AlbumTrackCount": 0, "Genres": [],
        "Thumbnail": "data:image/png;base64,…"  // echter Bildtyp (PNG/JPEG/…), null ohne Cover
      },
      "playback_info": {
        "PlaybackStatus": 4,                    // 0 geschlossen, 1 geöffnet, 2 wechselt, 3 gestoppt, 4 spielt, 5 pausiert
        "PlaybackType": 1,                      // 0 unbekannt, 1 Musik, 2 Video, 3 Bild
        "PlaybackRate": 1.0,                    // oder null
        "IsShuffleActive": false,
        "AutoRepeatMode": 0                     // 0 aus, 1 Titel, 2 Liste
      },
      "timeline_properties": {
        "Position": 24688, "StartTime": 0, "EndTime": 197142,          // Millisekunden
        "MinSeekTime": 0, "MaxSeekTime": 197142,
        "LastUpdatedTime": "2026-11-23T11:52:16.741+00:00"             // Position gilt zu diesem Zeitpunkt
      }
    }
  ]
}
```

`Position` ist der Stand zum Zeitpunkt `LastUpdatedTime` – Overlays rechnen bei laufender Wiedergabe selbst weiter.
Bei einem Fehler enthält die Antwort zusätzlich `"error"`.

## Einstellungen

`%APPDATA%\DuckTools\SMTC-Bridge\settings.ini` (wird beim ersten Start angelegt). Liegt eine `settings.ini`
direkt neben der Exe, wird stattdessen diese benutzt (portabler Modus).

```ini
[SERVER]
host = 127.0.0.1          ; 0.0.0.0 = auch andere Geräte im Netzwerk
port = 5000
allowed_origins = *       ; oder z.B. https://twitch.ducktools.de, null

[DUCKTOOLS]
url = https://twitch.ducktools.de
```

Nach Änderungen im Tray-Menü **Neu starten**. Ist der Port belegt (z.B. weil noch nuttys Bridge läuft),
meldet die Bridge das per Benachrichtigung und im Tray-Menü.

Logs: `%LOCALAPPDATA%\DuckTools\SMTC-Bridge\logs\bridge.log`

## Unterschiede zum Original

- Cover mit korrektem Bildtyp (das Original kennzeichnet z.B. Spotify-PNGs als JPEG)
- Private-Network-Access-Header für Zugriffe von https-Seiten
- Statusseite mit Live-Vorschau, Quellenliste auch als JSON, `/health`
- Autostart über die Registry statt PowerShell-Verknüpfung
- Hinweis statt stillem Beenden, wenn die Bridge schon läuft; Hinweis bei belegtem Port
- schlanker: Standard-HTTP-Server statt Flask, aktuelle `winrt-*`-Pakete statt des archivierten `winsdk`

## Selbst bauen

Voraussetzung: Python 3.12 (`py -3.12`).

```bat
build.bat
```

Ergebnis: `dist\DuckTools-SMTC-Bridge.exe`. Die Build-Umgebung liegt unter `%LOCALAPPDATA%\DuckTools\smtc-bridge-build`.
Zum Entwickeln ohne Exe: `python -m ducktools_bridge` (mit installierten `requirements.txt`).

**Release:** Version in `ducktools_bridge/__init__.py` erhöhen, committen, Tag `vX.Y.Z` pushen –
GitHub Actions baut die Exe und legt das Release an. Tags mit Bindestrich (z.B. `v1.1.0-beta.1`) werden als
Pre-Release veröffentlicht. Der Download-Button in DuckTools nimmt immer das neueste Release, auch ein Pre-Release.

Icons neu erzeugen: `python scripts/make_icons.py assets/maskottchen.webp`

## Aufbau

```
ducktools_bridge/
├─ __main__.py   Start, Einzelinstanz, Fehlerbehandlung
├─ media.py      SMTC lesen (WinRT, eigener asyncio-Thread, Cover-Cache)
├─ server.py     HTTP-Server und Endpunkte
├─ pages.py      Statusseite & Quellenliste im DuckTools-Look
├─ tray.py       Tray-Icon und Menü
├─ system.py     Autostart, Mutex, Logging, Meldungen
├─ config.py     settings.ini
└─ paths.py      Pfade (Skript & Exe)
```

## Lizenz

- **Code:** [MIT](LICENSE).
- **Ausgenommen:** DuckTools-Name, Maskottchen und Logo (`assets/`). Alle Rechte vorbehalten. Sie dürfen nur
  unverändert zum Bauen und Weitergeben dieser Software genutzt werden. Wer forkt, ersetzt sie bitte durch eigene Grafiken.
- **Drittanbieter:** Die Exe enthält Python, pystray (LGPL-3.0), Pillow und pywinrt. Die Lizenztexte stehen in
  [THIRD-PARTY-NOTICES.txt](THIRD-PARTY-NOTICES.txt) (erzeugt mit `scripts/third_party_notices.py`), liegen jedem
  Release bei und sind in der laufenden Bridge unter `/third-party-notices` bzw. im Tray-Menü → *Lizenzen* abrufbar.

## Danke

Idee und API-Format stammen von der [SMTC-Bridge](https://github.com/nuttylmao/smtc-bridge) von **nutty**
([nutty.gg](https://nutty.gg/)). Diese Bridge ist eine eigenständige Neuentwicklung und steht in keiner Verbindung zu nutty.
