# -*- mode: python ; coding: utf-8 -*-
# PyInstaller-Build: pyinstaller --noconfirm bridge.spec
import re
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

root = Path(SPECPATH)
version = re.search(r'APP_VERSION = "([^"]+)"', (root / "ducktools_bridge" / "__init__.py").read_text("utf-8")).group(1)
parts = tuple(int(p) for p in (version.split(".") + ["0", "0", "0"])[:4])
work = Path(workpath)
work.mkdir(parents=True, exist_ok=True)
vi = work / "version_info.txt"
vi.write_text((root / "version_info.py").read_text("utf-8").replace("{vt}", repr(parts)).replace("{v}", version), "utf-8")

a = Analysis(
    [str(root / "run.pyw")],
    pathex=[str(root)],
    datas=[
        (str(root / "assets" / "icon.ico"), "assets"),
        (str(root / "assets" / "tray.png"), "assets"),
        (str(root / "assets" / "logo.png"), "assets"),
        (str(root / "LICENSE"), "."),
        (str(root / "THIRD-PARTY-NOTICES.txt"), "."),
    ],
    hiddenimports=collect_submodules("winrt") + ["pystray._win32"],
    excludes=["tkinter", "unittest", "pydoc", "test"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="DuckTools-SMTC-Bridge",
    console=False,
    upx=False,
    icon=str(root / "assets" / "icon.ico"),
    version=str(vi),
)
