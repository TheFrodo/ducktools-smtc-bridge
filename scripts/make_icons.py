"""Erzeugt assets/icon.ico, assets/tray.png und assets/logo.png aus dem DuckTools-Maskottchen.

Aufruf: python scripts/make_icons.py <pfad-zu-maskottchen.webp>
"""

import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"


def square_head(img: Image.Image) -> Image.Image:
    """Schneidet den Entenkopf quadratisch aus (Maskottchen ist 360×360)."""
    w, h = img.size
    box = (int(w * 0.20), int(h * 0.0), int(w * 0.86), int(h * 0.66))
    head = img.crop(box)
    side = max(head.size)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(head, ((side - head.width) // 2, (side - head.height) // 2))
    return canvas


def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else ASSETS / "maskottchen.webp"
    img = Image.open(src).convert("RGBA")
    ASSETS.mkdir(exist_ok=True)

    head = square_head(img)
    head.resize((256, 256), Image.LANCZOS).save(
        ASSETS / "icon.ico", sizes=[(16, 16), (20, 20), (24, 24), (32, 32), (40, 40), (48, 48), (64, 64), (128, 128), (256, 256)]
    )
    head.resize((64, 64), Image.LANCZOS).save(ASSETS / "tray.png")
    img.resize((192, 192), Image.LANCZOS).save(ASSETS / "logo.png", optimize=True)
    print("Icons erzeugt in", ASSETS)


if __name__ == "__main__":
    main()
