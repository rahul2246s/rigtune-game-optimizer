#!/usr/bin/env python3
"""
RigTune CLI — Auto-detects PC/laptop specs and recommends in-game graphics
settings & pre-launch checks before running a game.

Zero third-party dependencies required (uses standard library + OS commands).
Works on Windows (full GPU/VRAM/battery detection) and Linux/macOS (basic check).
"""

import json
import os
import platform
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

GAMES_DB_URL = "https://raw.githubusercontent.com/rahul2246s/rigtune-game-optimizer/main/data/games.json"


# Heuristic GPU database: (keyword_lowercase, score_vs_rtx2050, default_vram_gb, dlss)
GPU_DB = [
    ("rtx 4090", 300, 24, True),
    ("rtx 4080", 240, 16, True),
    ("rtx 4070 ti", 210, 12, True),
    ("rtx 4070", 175, 12, True),
    ("rtx 4060 ti", 132, 8, True),
    ("rtx 4060", 105, 8, True),
    ("rtx 4050", 82, 6, True),
    ("rtx 3080", 160, 10, True),
    ("rtx 3070 ti", 140, 8, True),
    ("rtx 3070", 125, 8, True),
    ("rtx 3060 ti", 112, 8, True),
    ("rtx 3060", 78, 6, True),
    ("rtx 3050 ti", 58, 4, True),
    ("rtx 3050", 50, 4, True),
    ("rtx 2060", 66, 6, True),
    ("rtx 2050", 42, 4, True),
    ("gtx 1660 ti", 58, 6, False),
    ("gtx 1660", 52, 6, False),
    ("gtx 1650 ti", 38, 4, False),
    ("gtx 1650", 34, 4, False),
    ("gtx 1060", 40, 6, False),
    ("gtx 1050 ti", 24, 4, False),
    ("rx 7900", 230, 16, False),
    ("rx 7800", 180, 16, False),
    ("rx 7700", 145, 12, False),
    ("rx 7600", 108, 8, False),
    ("rx 6700", 128, 12, False),
    ("rx 6650", 104, 8, False),
    ("rx 6600", 92, 8, False),
    ("rx 6500", 38, 4, False),
    ("arc a770", 98, 16, False),
    ("arc a750", 88, 8, False),
    ("arc a580", 70, 8, False),
    ("iris xe", 18, 2, False),
    ("uhd graphics", 12, 1, False),
    ("radeon 780m", 28, 2, False),
    ("radeon 680m", 24, 2, False),
    ("radeon graphics", 18, 2, False),
]

# Heuristic CPU database: (keyword_lowercase, score_vs_r7_7435hs)
CPU_DB = [
    ("9800x3d", 150), ("7800x3d", 140), ("14900", 142), ("13900", 135),
    ("14700", 128), ("13700", 122), ("7950x", 134), ("7900x", 126),
    ("7700x", 118), ("7600x", 108), ("14600", 116), ("13600", 112),
    ("12700", 108), ("13620h", 102), ("12650h", 96), ("12500h", 90),
    ("12450h", 84), ("12400", 94), ("13400", 100), ("11800h", 88),
    ("11400h", 76), ("10300h", 60), ("7840hs", 108), ("7735hs", 96),
    ("7435hs", 92), ("7535hs", 86), ("6800h", 94), ("5800x3d", 122),
    ("5800h", 88), ("5600x", 92), ("5600h", 78), ("5500u", 62),
    ("4800h", 76), ("4600h", 68), ("i3-", 52), ("ryzen 3", 54),
]

# 36 popular PC games across esports, AAA, open-world, RPG, racing, survival & shooters
GAMES = {
    # Esports & Competitive Shooters
    "valorant": {"name": "Valorant", "genre": "Esports FPS", "base_fps": 185, "vram": 2.1, "ram": 8, "cpu_w": 0.70, "dlss": False, "fsr": False},
    "cs2": {"name": "Counter-Strike 2", "genre": "Esports FPS", "base_fps": 135, "vram": 3.1, "ram": 8, "cpu_w": 0.60, "dlss": False, "fsr": True},
    "fortnite": {"name": "Fortnite", "genre": "Battle Royale", "base_fps": 110, "vram": 3.2, "ram": 12, "cpu_w": 0.50, "dlss": True, "fsr": True},
    "apex": {"name": "Apex Legends", "genre": "Battle Royale", "base_fps": 105, "vram": 3.0, "ram": 12, "cpu_w": 0.45, "dlss": False, "fsr": False},
    "warzone": {"name": "Call of Duty: Warzone", "genre": "Battle Royale", "base_fps": 68, "vram": 4.2, "ram": 16, "cpu_w": 0.55, "dlss": True, "fsr": True},
    "mw3": {"name": "Call of Duty: Modern Warfare III", "genre": "Shooter", "base_fps": 78, "vram": 4.0, "ram": 16, "cpu_w": 0.45, "dlss": True, "fsr": True},
    "pubg": {"name": "PUBG: Battlegrounds", "genre": "Battle Royale", "base_fps": 96, "vram": 3.3, "ram": 12, "cpu_w": 0.50, "dlss": False, "fsr": False},
    "r6siege": {"name": "Rainbow Six Siege", "genre": "Tactical FPS", "base_fps": 155, "vram": 2.8, "ram": 8, "cpu_w": 0.45, "dlss": True, "fsr": False},
    "overwatch2": {"name": "Overwatch 2", "genre": "Hero Shooter", "base_fps": 138, "vram": 2.9, "ram": 8, "cpu_w": 0.50, "dlss": True, "fsr": True},
    "rocketleague": {"name": "Rocket League", "genre": "Sports / Esports", "base_fps": 170, "vram": 2.0, "ram": 8, "cpu_w": 0.45, "dlss": False, "fsr": False},
    "lol": {"name": "League of Legends", "genre": "MOBA", "base_fps": 210, "vram": 1.6, "ram": 8, "cpu_w": 0.65, "dlss": False, "fsr": False},
    "dota2": {"name": "Dota 2", "genre": "MOBA", "base_fps": 145, "vram": 2.4, "ram": 8, "cpu_w": 0.60, "dlss": False, "fsr": True},
    "marvelrivals": {"name": "Marvel Rivals", "genre": "Hero Shooter", "base_fps": 74, "vram": 4.3, "ram": 16, "cpu_w": 0.45, "dlss": True, "fsr": True},
    "helldivers2": {"name": "Helldivers 2", "genre": "Co-op Shooter", "base_fps": 56, "vram": 4.2, "ram": 16, "cpu_w": 0.50, "dlss": False, "fsr": True},

    # Open World & Action Adventure
    "gtav": {"name": "GTA V", "genre": "Open World", "base_fps": 92, "vram": 2.9, "ram": 8, "cpu_w": 0.40, "dlss": False, "fsr": False},
    "rdr2": {"name": "Red Dead Redemption 2", "genre": "Open World", "base_fps": 52, "vram": 3.9, "ram": 12, "cpu_w": 0.30, "dlss": True, "fsr": True},
    "cyberpunk": {"name": "Cyberpunk 2077", "genre": "AAA Open World", "base_fps": 44, "vram": 4.5, "ram": 16, "cpu_w": 0.40, "dlss": True, "fsr": True},
    "spiderman": {"name": "Marvel's Spider-Man Remastered", "genre": "Action Adventure", "base_fps": 62, "vram": 4.1, "ram": 16, "cpu_w": 0.45, "dlss": True, "fsr": True},
    "spiderman_mm": {"name": "Marvel's Spider-Man: Miles Morales", "genre": "Action Adventure", "base_fps": 58, "vram": 4.2, "ram": 16, "cpu_w": 0.45, "dlss": True, "fsr": True},
    "godofwar": {"name": "God of War", "genre": "Action Adventure", "base_fps": 58, "vram": 3.9, "ram": 12, "cpu_w": 0.30, "dlss": True, "fsr": True},
    "ghostoftsushima": {"name": "Ghost of Tsushima", "genre": "Open World", "base_fps": 55, "vram": 4.3, "ram": 16, "cpu_w": 0.30, "dlss": True, "fsr": True},
    "tlou1": {"name": "The Last of Us Part I", "genre": "Story Action", "base_fps": 40, "vram": 5.2, "ram": 16, "cpu_w": 0.40, "dlss": True, "fsr": True},
    "horizonzd": {"name": "Horizon Zero Dawn", "genre": "Open World", "base_fps": 60, "vram": 3.9, "ram": 12, "cpu_w": 0.30, "dlss": True, "fsr": True},
    "acmirage": {"name": "Assassin's Creed Mirage", "genre": "Action Stealth", "base_fps": 56, "vram": 4.1, "ram": 12, "cpu_w": 0.35, "dlss": True, "fsr": True},
    "far_cry6": {"name": "Far Cry 6", "genre": "Open World FPS", "base_fps": 64, "vram": 4.2, "ram": 12, "cpu_w": 0.40, "dlss": False, "fsr": True},

    # RPG & Soulslike
    "eldenring": {"name": "Elden Ring", "genre": "Action RPG", "base_fps": 58, "vram": 3.6, "ram": 12, "cpu_w": 0.35, "dlss": False, "fsr": False},
    "witcher3": {"name": "The Witcher 3 (Next-Gen)", "genre": "RPG", "base_fps": 54, "vram": 3.9, "ram": 12, "cpu_w": 0.35, "dlss": True, "fsr": True},
    "hogwarts": {"name": "Hogwarts Legacy", "genre": "AAA RPG", "base_fps": 42, "vram": 4.9, "ram": 16, "cpu_w": 0.40, "dlss": True, "fsr": True},
    "baldursgate3": {"name": "Baldur's Gate 3", "genre": "CRPG", "base_fps": 66, "vram": 3.8, "ram": 16, "cpu_w": 0.50, "dlss": True, "fsr": True},
    "starfield": {"name": "Starfield", "genre": "Sci-Fi RPG", "base_fps": 38, "vram": 4.8, "ram": 16, "cpu_w": 0.45, "dlss": True, "fsr": True},
    "blackmyth": {"name": "Black Myth: Wukong", "genre": "Action RPG", "base_fps": 39, "vram": 5.0, "ram": 16, "cpu_w": 0.30, "dlss": True, "fsr": True},
    "genshin": {"name": "Genshin Impact", "genre": "Action RPG", "base_fps": 60, "vram": 2.4, "ram": 8, "cpu_w": 0.35, "dlss": False, "fsr": False},

    # Racing, Sports & Sandbox / Survival
    "fh5": {"name": "Forza Horizon 5", "genre": "Racing", "base_fps": 72, "vram": 3.8, "ram": 12, "cpu_w": 0.30, "dlss": True, "fsr": True},
    "f124": {"name": "F1 24", "genre": "Racing Sim", "base_fps": 82, "vram": 3.6, "ram": 12, "cpu_w": 0.35, "dlss": True, "fsr": True},
    "eafc25": {"name": "EA Sports FC 25", "genre": "Sports", "base_fps": 90, "vram": 3.0, "ram": 8, "cpu_w": 0.35, "dlss": False, "fsr": False},
    "minecraft": {"name": "Minecraft (Shaders)", "genre": "Sandbox", "base_fps": 88, "vram": 2.8, "ram": 8, "cpu_w": 0.55, "dlss": False, "fsr": False},
    "palworld": {"name": "Palworld", "genre": "Survival", "base_fps": 60, "vram": 3.9, "ram": 16, "cpu_w": 0.40, "dlss": True, "fsr": True},
    "rust": {"name": "Rust", "genre": "Survival", "base_fps": 70, "vram": 3.7, "ram": 16, "cpu_w": 0.60, "dlss": True, "fsr": False},
    "ark_sa": {"name": "ARK: Survival Ascended", "genre": "Survival", "base_fps": 32, "vram": 5.8, "ram": 16, "cpu_w": 0.40, "dlss": True, "fsr": True},
}


def get_resource_path(rel_path):
    """Resolves bundled resource paths cleanly in both dev and PyInstaller builds."""
    base = getattr(sys, "_MEIPASS", str(Path(__file__).resolve().parent))
    return Path(base) / rel_path


def get_user_games_db_path():
    if platform.system() == "Windows":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    p = Path(base) / "RigTune" / "games.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _is_valid_games_dict(data):
    if not isinstance(data, dict) or len(data) < 5:
        return False
    required = {"name", "base_fps", "vram", "ram", "cpu_w", "dlss", "fsr"}
    return all(isinstance(v, dict) and required.issubset(v.keys()) for v in data.values())


def load_games_database():
    """Loads user-synced games.json -> bundled data/games.json -> built-in fallback."""
    for candidate in (get_user_games_db_path(), get_resource_path("data/games.json")):
        if candidate.exists():
            try:
                loaded = json.loads(candidate.read_text(encoding="utf-8"))
                if _is_valid_games_dict(loaded):
                    GAMES.clear()
                    GAMES.update(loaded)
                    return str(candidate), len(GAMES)
            except Exception:
                continue
    return "built-in", len(GAMES)


def sync_games_from_github(url=GAMES_DB_URL, timeout=8):
    """Downloads latest data/games.json from GitHub and saves it locally."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "RigTune-Desktop"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
        data = json.loads(raw)
        if not _is_valid_games_dict(data):
            return False, "Downloaded JSON did not match expected games schema.", len(GAMES)
        dst = get_user_games_db_path()
        dst.write_text(json.dumps(data, indent=2), encoding="utf-8")
        GAMES.clear()
        GAMES.update(data)
        return True, f"Synced {len(GAMES)} games from GitHub!", len(GAMES)
    except Exception as exc:
        return False, f"Could not sync games DB: {exc}", len(GAMES)


# Auto-load external JSON DB on import when available
load_games_database()


def run_cmd(cmd):
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL, text=True, timeout=5)
        return out.strip()
    except Exception:
        return ""


def detect_specs():
    system = platform.system()
    cpu_name = platform.processor() or "Unknown CPU"
    gpu_name = "Unknown GPU"
    vram_gb = 4.0
    ram_gb = 16.0
    on_ac = True

    if system == "Windows":
        ps_cpu = run_cmd(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"])
        if ps_cpu:
            cpu_name = ps_cpu.splitlines()[0].strip()

        ps_ram = run_cmd(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory"])
        if ps_ram.isdigit():
            ram_gb = round(int(ps_ram) / (1024 ** 3))

        nv = run_cmd(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"])
        if nv:
            parts = [p.strip() for p in nv.splitlines()[0].split(",")]
            if len(parts) == 2:
                gpu_name = parts[0]
                try:
                    vram_gb = round(float(parts[1]) / 1024.0, 1)
                except ValueError:
                    pass
        else:
            ps_gpu = run_cmd(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_VideoController | Select-Object -First 1).Name"])
            if ps_gpu:
                gpu_name = ps_gpu.splitlines()[0].strip()

        ps_bat = run_cmd(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Battery).BatteryStatus"])
        if ps_bat.strip().isdigit():
            on_ac = (int(ps_bat.strip()) == 2)

    else:
        if os.path.exists("/proc/cpuinfo"):
            with open("/proc/cpuinfo", "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if line.startswith("model name"):
                        cpu_name = line.split(":", 1)[1].strip()
                        break
        if os.path.exists("/proc/meminfo"):
            with open("/proc/meminfo", "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if line.startswith("MemTotal:"):
                        kb = int(line.split()[1])
                        ram_gb = round(kb / (1024 ** 2))
                        break
        nv = run_cmd(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"])
        if nv:
            parts = [p.strip() for p in nv.splitlines()[0].split(",")]
            if len(parts) == 2:
                gpu_name = parts[0]
                vram_gb = round(float(parts[1]) / 1024.0, 1)

    disk_free_gb = round(shutil.disk_usage(os.path.abspath(os.sep)).free / (1024 ** 3), 1)
    return {
        "os": system,
        "cpu": cpu_name,
        "gpu": gpu_name,
        "vram_gb": vram_gb,
        "ram_gb": ram_gb,
        "on_ac": on_ac,
        "disk_free_gb": disk_free_gb,
    }


def match_gpu(gpu_name, detected_vram):
    low = (gpu_name or "").lower()
    for key, score, default_vram, dlss in GPU_DB:
        if key in low:
            return score, (detected_vram or default_vram), dlss
    return 42, (detected_vram or 4.0), ("rtx" in low)


def match_cpu(cpu_name):
    low = (cpu_name or "").lower()
    for key, score in CPU_DB:
        if key in low:
            return score
    return 90


def detect_dlss_generation(gpu_name):
    """Returns 'dlss3' (RTX 40/50 Frame Gen), 'dlss2' (RTX 20/30 Super Res), or 'none'."""
    low = (gpu_name or "").lower()
    if any(k in low for k in ("rtx 40", "rtx 50")):
        return "dlss3"
    if any(k in low for k in ("rtx 20", "rtx 30")):
        return "dlss2"
    return "none"


def recommend(specs, game_key, mode="balanced", res="1080p", calibration_factor=1.0):
    game = GAMES[game_key]
    gpu_score, vram_gb, has_dlss = match_gpu(specs["gpu"], specs["vram_gb"])
    dlss_gen = detect_dlss_generation(specs["gpu"])
    cpu_score = match_cpu(specs.get("cpu", ""))
    gpu_ratio = gpu_score / 42.0
    cpu_ratio = cpu_score / 92.0
    res_mult = {"720p": 1.45, "900p": 1.2, "1080p": 1.0, "1440p": 0.68, "4k": 0.4}[res]
    res_vram = {"720p": -0.5, "900p": -0.25, "1080p": 0.0, "1440p": 1.1, "4k": 2.6}[res]
    power_mult = 1.0 if specs["on_ac"] else 0.56
    mode_mult = {"competitive": 1.38, "balanced": 1.0, "quality": 0.78}[mode]
    mode_vram = {"competitive": -0.7, "balanced": 0.0, "quality": 0.8}[mode]

    perf = gpu_ratio * (1 - game["cpu_w"]) + cpu_ratio * game["cpu_w"]
    raw_fps = game["base_fps"] * perf * res_mult * power_mult * mode_mult

    upscale = "Native"
    up_boost = 1.0
    upscale_note = "Native resolution — crispest image."
    if game["dlss"] and has_dlss:
        if mode == "competitive" or raw_fps < 48:
            upscale, up_boost = "DLSS Performance", 1.32
        elif raw_fps < 75 or res in ("1440p", "4k"):
            upscale, up_boost = "DLSS Balanced", 1.20
        else:
            upscale, up_boost = "DLSS Quality", 1.12

        if dlss_gen == "dlss3":
            upscale_note = "RTX 40-series: supports DLSS 3 Frame Generation for extra smoothness."
            if raw_fps < 65:
                upscale = f"{upscale} + Frame Gen"
                up_boost *= 1.28
        else:
            upscale_note = "RTX 20/30-series: DLSS Super Resolution only (no DLSS Frame Gen; try FSR 3 FG if supported)."
    elif game["fsr"]:
        if mode == "competitive" or raw_fps < 55:
            upscale, up_boost = "FSR Balanced / Performance", 1.22
            upscale_note = "Best FPS lift without DLSS hardware."
        else:
            upscale, up_boost = "FSR Quality", 1.10
            upscale_note = "Gentle FPS lift with clean sharpening."

    est_vram = max(1.2, round(game["vram"] + res_vram + mode_vram, 1))
    vram_pct = round((est_vram / max(vram_gb, 1.0)) * 100)
    vram_pen = 0.78 if vram_pct > 105 else (0.9 if vram_pct > 95 else 1.0)
    ram_pct = round((game["ram"] / max(float(specs["ram_gb"]), 1.0)) * 100)
    ram_pen = 0.85 if specs["ram_gb"] < game["ram"] else 1.0

    # Clamp calibration safely to prevent crazy numbers
    cal = max(0.5, min(2.0, float(calibration_factor or 1.0)))
    mid = max(18, round(raw_fps * up_boost * vram_pen * ram_pen * cal))
    low = max(12, round(mid * 0.84))
    high = round(mid * 1.12)

    is_low_vram = vram_gb <= 4.5
    tier = {"competitive": 0, "balanced": 1, "quality": 2}[mode]
    textures = (
        "Low / Medium"
        if (is_low_vram and game["vram"] >= 4.2)
        else ("Medium" if is_low_vram else ["Medium", "High", "Ultra"][tier])
    )
    shadows = ["Low", "Low / Medium" if is_low_vram else "Medium", "High" if gpu_score >= 90 else "Medium"][tier]
    volumetrics = ["Off / Low", "Low", "Medium / High" if gpu_score >= 100 else "Medium"][tier]
    rt = "Medium" if (gpu_score >= 150 and tier == 2) else "Off"

    # Relative GPU vs CPU pressure (0–100 scale)
    raw_gpu_load = (1.0 / max(gpu_ratio, 0.25)) * (1.0 - game["cpu_w"]) * (1.0 / max(res_mult, 0.35)) * mode_mult
    raw_cpu_load = (1.0 / max(cpu_ratio, 0.25)) * game["cpu_w"] * 1.15
    gpu_pct = min(100, max(20, round(62 + (raw_gpu_load - raw_cpu_load) * 28)))
    cpu_pct = min(100, max(20, round(52 + (raw_cpu_load - raw_gpu_load) * 26)))
    if not specs["on_ac"]:
        gpu_pct = min(100, gpu_pct + 20)

    if not specs["on_ac"]:
        primary = "Battery Power Limit"
        lower_first = "Plug in AC charger immediately (GPU clocks drop 40–60% on battery)."
    elif vram_pct >= 95:
        primary = f"VRAM Limit ({vram_gb} GB)"
        lower_first = f"Lower Textures to {textures} & close browser hardware acceleration."
    elif ram_pct >= 95:
        primary = f"RAM Limit ({specs['ram_gb']} GB)"
        lower_first = "Close Chrome/Discord/background apps before launching."
    elif cpu_pct > gpu_pct + 12:
        primary = "CPU-Bound"
        lower_first = "Lower Crowd Density, Draw Distance / LOD, and Physics."
    else:
        primary = "GPU-Bound (Normal)"
        lower_first = "Lower Volumetric Fog, Shadows, or bump Upscaling to Performance."

    is_nvidia = "nvidia" in specs["gpu"].lower() or "rtx" in specs["gpu"].lower() or "gtx" in specs["gpu"].lower()
    driver_tweaks = [
        f"Power Mgmt: Prefer maximum performance ({'NVIDIA Control Panel' if is_nvidia else 'AMD Adrenalin'})",
        f"Low Latency: {'NVIDIA Reflex On + Boost' if is_nvidia and mode == 'competitive' else ('NVIDIA Reflex On' if is_nvidia else 'AMD Anti-Lag On')}",
        "Shader Cache: 10 GB+ (reduces stutter in open-world games)" if is_nvidia else "Shader Cache: Reset only after major driver updates",
        f"Frame Cap: {'Cap at 141 FPS (144Hz G-Sync/FreeSync)' if mode == 'competitive' else ('Lock 60 FPS for cooler temps' if mid >= 60 else 'Cap at 45 FPS / enable VRR')}",
    ]

    return {
        "game": game["name"],
        "genre": game["genre"],
        "mode": mode,
        "resolution": res,
        "estimated_fps": f"{low}-{high} FPS",
        "estimated_mid_fps": mid,
        "calibration_factor": round(cal, 2),
        "estimated_vram": f"{est_vram} / {vram_gb} GB ({vram_pct}%)",
        "dlss_generation": dlss_gen,
        "upscale_note": upscale_note,
        "bottleneck": {
            "primary": primary,
            "gpu_pct": gpu_pct,
            "cpu_pct": cpu_pct,
            "vram_pct": min(100, vram_pct),
            "ram_pct": min(100, ram_pct),
            "lower_first": lower_first,
        },
        "driver_tweaks": driver_tweaks,
        "settings": {
            "Textures": textures,
            "Upscaling": upscale,
            "Shadows": shadows,
            "Volumetric Fog / Clouds": volumetrics,
            "Ray Tracing": rt,
            "Anisotropic Filtering": "16x",
            "Motion Blur": "Off",
            "Frame Rate Cap": "141 FPS (or Uncapped)" if mode == "competitive" else ("60 FPS Lock" if mid >= 60 else "45 FPS / VRR"),
        },
        "warnings": [
            w for w in [
                "Plug in AC charger before gaming!" if not specs["on_ac"] else "",
                f"High VRAM usage ({vram_pct}%) — keep Textures on {textures}!" if vram_pct >= 95 else "",
                f"Low RAM ({specs['ram_gb']}GB) — close browser tabs before playing!" if specs["ram_gb"] < game["ram"] else "",
                f"Low SSD free space ({specs['disk_free_gb']}GB) — free up 20GB+ for shader cache." if specs["disk_free_gb"] < 20 else "",
            ] if w
        ],
    }


def main():
    specs = detect_specs()
    if "--demo-tuf" in sys.argv:
        specs.update({
            "cpu": "AMD Ryzen 7 7435HS (8C/16T)",
            "gpu": "NVIDIA GeForce RTX 2050 Laptop GPU",
            "vram_gb": 4.0,
            "ram_gb": 16,
            "on_ac": True,
        })

    print("=" * 56)
    print("  RigTune CLI — Pre-Launch PC Gaming Optimizer")
    print("=" * 56)
    print(f"CPU:       {specs['cpu']}")
    print(f"GPU:       {specs['gpu']} ({specs['vram_gb']} GB VRAM)")
    print(f"RAM:       {specs['ram_gb']} GB")
    print(f"Power:     {'AC Plugged In' if specs['on_ac'] else 'ON BATTERY (throttled)'}")
    print(f"Free Disk: {specs['disk_free_gb']} GB")
    print("-" * 56)

    if len(sys.argv) > 1 and sys.argv[1] in GAMES:
        game_key = sys.argv[1]
        mode = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] in ("competitive", "balanced", "quality") else "balanced"
    elif "--demo-tuf" in sys.argv:
        game_key, mode = "cyberpunk", "balanced"
    else:
        print(f"Available games ({len(GAMES)}):", ", ".join(GAMES.keys()))
        game_key = input("Choose game key [cyberpunk]: ").strip().lower() or "cyberpunk"
        if game_key not in GAMES:
            print(f"Unknown game '{game_key}'. Defaulting to cyberpunk.")
            game_key = "cyberpunk"
        mode = input("Profile (competitive / balanced / quality) [balanced]: ").strip().lower() or "balanced"
        if mode not in ("competitive", "balanced", "quality"):
            mode = "balanced"

    res = recommend(specs, game_key, mode=mode)
    print(f"\nGame:          {res['game']} ({res['genre']} • {res['mode']}, {res['resolution']})")
    print(f"Est. FPS:      {res['estimated_fps']}")
    print(f"Est. VRAM:     {res['estimated_vram']}")
    print("\nRecommended Graphics Settings:")
    for k, v in res["settings"].items():
        print(f"  - {k:<24} {v}")

    if res["warnings"]:
        print("\nPre-Launch Warnings:")
        for w in res["warnings"]:
            print(f"  [!] {w}")
    else:
        print("\n[OK] System looks ready to launch!")

    if "--json" in sys.argv:
        print("\n" + json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
