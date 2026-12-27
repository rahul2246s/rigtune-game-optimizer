@echo off
setlocal
echo === Building RigTune.exe ===

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Install Python 3.10+ from https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [1/2] Installing/updating PyInstaller...
python -m pip install --upgrade pyinstaller

echo [2/2] Compiling RigTune.exe (single-file, windowed)...
python -m PyInstaller --onefile --windowed --clean --name RigTune --hidden-import game_booster --hidden-import optimizer --hidden-import telemetry rigtune_app.py

if exist "dist\RigTune.exe" (
    echo.
    echo [SUCCESS] Built: dist\RigTune.exe
    echo You can copy dist\RigTune.exe anywhere on your Windows PC and double-click it!
) else (
    echo.
    echo [ERROR] Build failed. Check the output above.
)

pause
