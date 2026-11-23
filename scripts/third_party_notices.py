"""Erzeugt THIRD-PARTY-NOTICES.txt aus den Lizenzdateien der installierten (gebündelten) Pakete.

Aufruf mit dem Python der Build-Umgebung: python scripts/third_party_notices.py
"""

import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "THIRD-PARTY-NOTICES.txt"

# Pakete, die in der Exe landen (inkl. Abhängigkeiten)
PACKAGES = [
    ("pystray", "https://github.com/moses-palmer/pystray"),
    ("six", "https://github.com/benjaminp/six"),
    ("pillow", "https://github.com/python-pillow/Pillow"),
    ("winrt-runtime", "https://github.com/pywinrt/pywinrt"),
    ("winrt-Windows.Foundation", "https://github.com/pywinrt/pywinrt"),
    ("winrt-Windows.Foundation.Collections", "https://github.com/pywinrt/pywinrt"),
    ("winrt-Windows.Media", "https://github.com/pywinrt/pywinrt"),
    ("winrt-Windows.Media.Control", "https://github.com/pywinrt/pywinrt"),
    ("winrt-Windows.Storage.Streams", "https://github.com/pywinrt/pywinrt"),
]

HEADER = """\
DuckTools SMTC-Bridge – Hinweise zu Drittanbieter-Software
==========================================================

Die Datei DuckTools-SMTC-Bridge.exe enthält neben dem eigenen Code (MIT, siehe LICENSE) folgende
Software Dritter. Deren Lizenzen gelten jeweils für diese Bestandteile.

Hinweis zu pystray (LGPL-3.0): pystray ist unverändert enthalten. Der vollständige Quellcode der
Bridge und ein Build-Skript (build.bat) liegen im Repository; damit lässt sich die Exe mit einer
eigenen oder geänderten pystray-Version neu bauen.

Der PyInstaller-Bootloader steht unter der GPL-2.0 mit Ausnahme für gebündelte Programme
(https://github.com/pyinstaller/pyinstaller/blob/develop/COPYING.txt) und stellt keine
Anforderungen an das erzeugte Programm.

Übersicht
---------
"""

SEP = "\n\n" + "=" * 100 + "\n"


def license_texts(dist: metadata.Distribution) -> list[tuple[str, str]]:
    out = []
    for f in dist.files or []:
        parts = f.parts
        name = parts[-1].upper()
        in_meta = parts[0].endswith(".dist-info")
        if in_meta and (name.startswith(("LICENSE", "COPYING", "NOTICE")) or "licenses" in parts):
            text = f.read_text(encoding="utf-8").strip()
            if text:
                out.append((parts[-1], text))
    return out


def main() -> None:
    overview, sections, seen = [], [], {}
    py_license = Path(sys.base_prefix) / "LICENSE.txt"
    overview.append(f"- Python {sys.version.split()[0]} – PSF License – https://www.python.org/")
    if py_license.is_file():
        sections.append(f"Python {sys.version.split()[0]}\n\n{py_license.read_text(encoding='utf-8').strip()}")

    for name, url in PACKAGES:
        dist = metadata.distribution(name)
        meta = dist.metadata
        lic = meta.get("License-Expression") or meta.get("License") or "siehe Lizenztext"
        overview.append(f"- {dist.name} {dist.version} – {lic} – {url}")
        for fname, text in license_texts(dist):
            key = text
            if key in seen:  # gleiche Lizenz (z.B. alle winrt-Pakete) nur einmal abdrucken
                seen[key].append(dist.name)
                continue
            seen[key] = [dist.name]
            sections.append((dist.name, fname, text))

    body = []
    for s in sections:
        if isinstance(s, str):
            body.append(s)
        else:
            name, fname, text = s
            names = ", ".join(seen[text])
            body.append(f"{names} – {fname}\n\n{text}")

    OUT.write_text(HEADER + "\n".join(overview) + SEP + SEP.join(body) + "\n", encoding="utf-8", newline="\n")
    print(f"{OUT.name}: {len(overview)} Komponenten, {len(body)} Lizenztexte")


if __name__ == "__main__":
    main()
