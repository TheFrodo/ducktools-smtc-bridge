@echo off
setlocal
cd /d "%~dp0"

rem Build-Umgebung außerhalb des (Nextcloud-)Projektordners
set "BUILD=%LOCALAPPDATA%\DuckTools\smtc-bridge-build"
set "VENV=%BUILD%\venv"

if not exist "%VENV%\Scripts\python.exe" (
    echo --- Lege Python-Umgebung an ---
    py -3.12 -m venv "%VENV%" || python -m venv "%VENV%" || goto :fail
)

echo --- Installiere Abhaengigkeiten ---
"%VENV%\Scripts\python.exe" -m pip install --upgrade pip >nul
"%VENV%\Scripts\python.exe" -m pip install -r requirements.txt pyinstaller || goto :fail

echo --- Lizenzhinweise ---
"%VENV%\Scripts\python.exe" scripts\third_party_notices.py || goto :fail

echo --- Baue Exe ---
"%VENV%\Scripts\pyinstaller.exe" --noconfirm --clean --distpath dist --workpath "%BUILD%\work" bridge.spec || goto :fail

echo.
echo Fertig: dist\DuckTools-SMTC-Bridge.exe
if "%1"=="" pause
exit /b 0

:fail
echo.
echo Build fehlgeschlagen.
if "%1"=="" pause
exit /b 1
