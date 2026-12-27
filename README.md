# RigTune — Pre-Launch Game Graphics Optimizer (Windows Desktop App)

Auto-detects your PC/laptop hardware (CPU, GPU, VRAM, RAM, AC/battery power, free SSD space) and recommends tailored in-game graphics settings before you launch a game.

## Features
- **38 Popular PC Games + Live Search Bar** — Instantly filter by game name or genre (Valorant, CS2, Cyberpunk 2077, Black Myth: Wukong, Elden Ring, Ghost of Tsushima, Baldur's Gate 3, Forza Horizon 5, Marvel Rivals, GTA V, RDR2, and more).
- **PC & Laptop Model Dropdown** — 14 built-in laptop/desktop presets (including **ASUS TUF A15 RTX 2050**, Lenovo LOQ/Legion, HP Victus, Acer Nitro, MSI Katana, Dell G15, ROG Zephyrus G14, Budget Office Laptop, and Desktop rigs).
- **CPU, GPU, Total RAM & Resolution Dropdowns** — Mix and match specs for any PC or auto-detect your current machine.
- **Pre-Launch Checklist** — 7-step gaming laptop readiness checklist.
- **RAM & Power Boost** — View top memory-consuming apps and switch Windows to the **High performance** power plan.
- **Export `.ps1`** — Save a safe, non-destructive pre-launch PowerShell script for any game.

## Download `RigTune.exe` (GitHub Actions)
Go to the **Actions** tab → open the latest **Build Windows EXE** workflow run → download **`RigTune-Windows-EXE`** under **Artifacts**. Extract it and double-click `RigTune.exe`.

## Build `RigTune.exe` Locally on Windows
1. Install Python 3.10+ on Windows (check **"Add Python to PATH"**).
2. Double-click **`build_exe.bat`**.
3. Grab your standalone executable at **`dist\RigTune.exe`**.

## Run from Source
```bash
python rigtune_app.py              # auto-detects your hardware
python rigtune_app.py --demo-tuf   # preview with ASUS TUF A15 specs
```
