# RigTune — Pre-Launch Game Graphics Optimizer (Windows Desktop App)

Auto-detects your PC/laptop hardware (CPU, GPU, VRAM, RAM, AC/battery power, free SSD space), recommends tailored graphics settings, safely backs up & applies game configs, monitors live GPU thermals, and boosts Windows before you launch any game.

## Download `RigTune.exe`
- **Recommended**: Download the latest `RigTune.exe` from the [**Releases**](https://github.com/rahul2246s/rigtune-game-optimizer/releases) page.
- **Nightly / Latest Commit**: Download **`RigTune-Windows-EXE`** from the [**Actions**](https://github.com/rahul2246s/rigtune-game-optimizer/actions) tab.

## Features
- **38+ Popular PC Games + Live Search Bar + Custom Games (`+ Custom`)** — External `data/games.json` database with one-click **Sync DB** from GitHub so new games never require rebuilding `RigTune.exe`.
- **14 PC & Laptop Model Presets** — Includes **ASUS TUF A15 (Ryzen 7 7435HS • RTX 2050 • 16GB)**, Lenovo LOQ/Legion, HP Victus, Acer Nitro, MSI Katana, Dell G15, ROG Zephyrus G14, and Desktop rigs, plus **CPU, GPU, RAM & Resolution dropdowns**.
- **Automatic Optimization (Phase 1)** — Scans installed Steam/Epic/Riot games, backs up and auto-applies configs (*Valorant, Fortnite, GTA V, RDR2, Cyberpunk 2077, CS2*), and runs **Launch & Boost** sessions that switch to High Performance power plan and restore your previous plan on exit.
- **Hardware & Thermal Intelligence (Phase 2)** — Live NVIDIA GPU temperature/load/VRAM/clocks/power monitor, **GPU/CPU/VRAM/RAM bottleneck breakdown**, DLSS 2 vs DLSS 3 Frame Gen detection, driver tweaks, and **persistent FPS calibration**.
- **Safety & UX (Phases 3–4)** — Custom `rigtune.ico` icon, `★` favorites, saved rig/session persistence, **Backup Rollback History** viewer, and safe **Close Selected App** RAM cleaner.

## Build Locally on Windows
1. Install Python 3.10+ (check **"Add Python to PATH"**).
2. Double-click **`build_exe.bat`**.
3. Run **`dist\RigTune.exe`**.

## Run from Source
```bash
python rigtune_app.py              # auto-detects your hardware
python rigtune_app.py --demo-tuf   # preview with ASUS TUF A15 specs
```
