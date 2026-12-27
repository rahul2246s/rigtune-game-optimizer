#!/usr/bin/env python3
"""
RigTune Auto-Optimizer Engine (Phase 1)

Provides safe, reversible pre-launch automation:
- Scans installed Steam, Epic Games, and Valorant installations
- Safely backs up and applies graphics settings for supported games:
  * Valorant (GameUserSettings.ini)
  * Fortnite (GameUserSettings.ini)
  * GTA V (settings.xml)
  * Red Dead Redemption 2 (system.xml)
  * Cyberpunk 2077 (UserSettings.json)
  * Counter-Strike 2 (autoexec.cfg)
- One-click backup restore (Undo)
- Power plan save/boost/restore helpers for Launch & Boost sessions
"""

import configparser
import datetime
import json
import os
import platform
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

# Mapping of Steam AppIDs -> RigTune game keys
STEAM_APPID_MAP = {
    "730": "cs2",
    "271590": "gtav",
    "1174180": "rdr2",
    "1091500": "cyberpunk",
    "1245620": "eldenring",
    "292030": "witcher3",
    "1551360": "fh5",
    "990080": "hogwarts",
    "1086940": "baldursgate3",
    "1716740": "starfield",
    "2358720": "blackmyth",
    "1593500": "godofwar",
    "1817070": "spiderman",
    "1817190": "spiderman_mm",
    "2215430": "ghostoftsushima",
    "1888930": "tlou1",
    "1151640": "horizonzd",
    "553850": "helldivers2",
    "1172470": "apex",
    "578080": "pubg",
    "359550": "r6siege",
    "2357570": "overwatch2",
    "252950": "rocketleague",
    "570": "dota2",
    "2767030": "marvelrivals",
    "1938090": "warzone",
    "2488620": "f124",
    "2669320": "eafc25",
    "1623730": "palworld",
    "252490": "rust",
    "2399830": "ark_sa",
    "2369390": "far_cry6",
    "3035570": "acmirage",
}

EPIC_NAME_KEYWORDS = {
    "fortnite": "fortnite",
    "grand theft auto v": "gtav",
    "gta v": "gtav",
    "cyberpunk 2077": "cyberpunk",
    "red dead redemption 2": "rdr2",
    "hogwarts legacy": "hogwarts",
    "rocket league": "rocketleague",
    "genshin impact": "genshin",
    "god of war": "godofwar",
    "miles morales": "spiderman_mm",
    "spider-man": "spiderman",
}

SUPPORTED_AUTO_CONFIG = {
    "valorant",
    "fortnite",
    "gtav",
    "rdr2",
    "cyberpunk",
    "cs2",
}


def get_appdata_dir():
    """Returns RigTune's persistent local app directory."""
    if platform.system() == "Windows":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    p = Path(base) / "RigTune"
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_backup_dir(game_key):
    p = get_appdata_dir() / "backups" / game_key
    p.mkdir(parents=True, exist_ok=True)
    return p


def load_user_config():
    cfg_path = get_appdata_dir() / "config.json"
    if cfg_path.exists():
        try:
            return json.loads(cfg_path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"custom_exes": {}, "custom_configs": {}}


def save_user_config(cfg):
    cfg_path = get_appdata_dir() / "config.json"
    cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")


# ---------- Installed Game Scanners ----------

def parse_steam_library_folders(vdf_path):
    """Parses Steam's libraryfolders.vdf and returns a list of Path objects."""
    libs = []
    p = Path(vdf_path)
    if not p.exists():
        return libs
    try:
        text = p.read_text(encoding="utf-8", errors="ignore")
        for match in re.finditer(r'"path"\s+"([^"]+)"', text):
            raw = match.group(1).replace("\\\\", "\\")
            lib_path = Path(raw)
            if lib_path.exists():
                libs.append(lib_path)
    except Exception:
        pass
    return libs


def scan_steam_games(steam_roots=None):
    """Returns dict of {game_key: {'source': 'Steam', 'appid': ..., 'install_dir': ..., 'launch_uri': ...}}."""
    found = {}
    if steam_roots is None:
        steam_roots = []
        if platform.system() == "Windows":
            for cand in [
                Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Steam",
                Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Steam",
                Path(r"D:\SteamLibrary"),
                Path(r"E:\SteamLibrary"),
            ]:
                if cand.exists():
                    steam_roots.append(cand)
        else:
            for cand in [
                Path.home() / ".local" / "share" / "Steam",
                Path.home() / ".steam" / "steam",
            ]:
                if cand.exists():
                    steam_roots.append(cand)

    library_dirs = set()
    for root in steam_roots:
        library_dirs.add(Path(root))
        vdf = Path(root) / "steamapps" / "libraryfolders.vdf"
        for lib in parse_steam_library_folders(vdf):
            library_dirs.add(lib)

    for lib in library_dirs:
        steamapps = lib / "steamapps"
        if not steamapps.exists():
            continue
        for acf in steamapps.glob("appmanifest_*.acf"):
            try:
                text = acf.read_text(encoding="utf-8", errors="ignore")
                appid_m = re.search(r'"appid"\s+"(\d+)"', text)
                dir_m = re.search(r'"installdir"\s+"([^"]+)"', text)
                if not appid_m:
                    continue
                appid = appid_m.group(1)
                game_key = STEAM_APPID_MAP.get(appid)
                if game_key:
                    install_dir = str(steamapps / "common" / dir_m.group(1)) if dir_m else ""
                    found[game_key] = {
                        "source": "Steam",
                        "appid": appid,
                        "install_dir": install_dir,
                        "launch_uri": f"steam://rungameid/{appid}",
                    }
            except Exception:
                continue
    return found


def scan_epic_games(manifest_dir=None):
    """Scans Epic Games Launcher .item manifests."""
    found = {}
    if manifest_dir is None:
        if platform.system() != "Windows":
            return found
        prog_data = os.environ.get("PROGRAMDATA", r"C:\ProgramData")
        manifest_dir = Path(prog_data) / "Epic" / "EpicGamesLauncher" / "Data" / "Manifests"
    else:
        manifest_dir = Path(manifest_dir)

    if not manifest_dir.exists():
        return found

    for item in manifest_dir.glob("*.item"):
        try:
            data = json.loads(item.read_text(encoding="utf-8", errors="ignore"))
            display = str(data.get("DisplayName", "")).lower()
            loc = str(data.get("InstallLocation", ""))
            exe = str(data.get("LaunchExecutable", ""))
            for kw, key in EPIC_NAME_KEYWORDS.items():
                if kw in display and key not in found:
                    exe_path = str(Path(loc) / exe) if (loc and exe) else ""
                    found[key] = {
                        "source": "Epic",
                        "install_dir": loc,
                        "exe_path": exe_path,
                    }
                    break
        except Exception:
            continue
    return found


def scan_riot_valorant():
    found = {}
    if platform.system() == "Windows":
        local_app = Path(os.environ.get("LOCALAPPDATA", ""))
        if (local_app / "ShooterGame" / "Saved" / "Config").exists():
            found["valorant"] = {
                "source": "Riot",
                "install_dir": str(local_app / "ShooterGame"),
            }
    return found


def scan_all_installed_games():
    """Combines Steam, Epic, Riot, and user-linked custom .exe paths."""
    installed = {}
    installed.update(scan_steam_games())
    for k, v in scan_epic_games().items():
        installed.setdefault(k, v)
    for k, v in scan_riot_valorant().items():
        installed.setdefault(k, v)

    user_cfg = load_user_config()
    for game_key, exe_path in user_cfg.get("custom_exes", {}).items():
        if exe_path and Path(exe_path).exists():
            installed.setdefault(game_key, {"source": "Custom"})
            installed[game_key]["exe_path"] = exe_path
    return installed


# ---------- Config File Discovery ----------

def find_game_config_path(game_key, installed_info=None):
    """Finds the config file path for a supported game on Windows (or custom override)."""
    user_cfg = load_user_config()
    override = user_cfg.get("custom_configs", {}).get(game_key)
    if override and Path(override).exists():
        return Path(override)

    home = Path.home()
    local_app = Path(os.environ.get("LOCALAPPDATA", home / "AppData" / "Local"))
    docs = home / "Documents"

    if game_key == "valorant":
        cfg_root = local_app / "ShooterGame" / "Saved" / "Config"
        if cfg_root.exists():
            candidates = list(cfg_root.glob("*/Windows/GameUserSettings.ini"))
            if not candidates:
                candidates = list(cfg_root.glob("*/WindowsClient/GameUserSettings.ini"))
            if candidates:
                # Most recently modified profile
                return max(candidates, key=lambda p: p.stat().st_mtime)

    elif game_key == "fortnite":
        p = local_app / "FortniteGame" / "Saved" / "Config" / "WindowsClient" / "GameUserSettings.ini"
        if p.exists():
            return p

    elif game_key == "gtav":
        p = docs / "Rockstar Games" / "GTA V" / "settings.xml"
        if p.exists():
            return p

    elif game_key == "rdr2":
        p = docs / "Rockstar Games" / "Red Dead Redemption 2" / "settings" / "system.xml"
        if p.exists():
            return p

    elif game_key == "cyberpunk":
        p = local_app / "CD Projekt Red" / "Cyberpunk 2077" / "UserSettings.json"
        if p.exists():
            return p

    elif game_key == "cs2":
        info = installed_info or {}
        install_dir = info.get("install_dir")
        if install_dir:
            cfg_dir = Path(install_dir) / "game" / "csgo" / "cfg"
            if cfg_dir.exists():
                return cfg_dir / "autoexec.cfg"

    return None


# ---------- Backup & Restore ----------

def backup_config_file(game_key, config_path):
    """Creates a timestamped backup copy and records metadata."""
    p = Path(config_path)
    if not p.exists():
        return None
    bdir = get_backup_dir(game_key)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
    backup_path = bdir / f"{ts}__{p.name}"
    shutil.copy2(p, backup_path)

    meta_path = bdir / "latest.json"
    meta = {
        "game_key": game_key,
        "original_path": str(p),
        "backup_path": str(backup_path),
        "timestamp": ts,
    }
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return backup_path


def get_latest_backup(game_key):
    meta_path = get_backup_dir(game_key) / "latest.json"
    if not meta_path.exists():
        return None
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if Path(meta.get("backup_path", "")).exists():
            return meta
    except Exception:
        pass
    return None


def restore_latest_backup(game_key):
    """Restores the most recent backed-up config file for game_key."""
    meta = get_latest_backup(game_key)
    if not meta:
        return False, "No backup found for this game."
    src = Path(meta["backup_path"])
    dst = Path(meta["original_path"])
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return True, f"Restored backup from {meta['timestamp']} to:\n{dst}"


def list_backups(game_key):
    """Returns all saved backups for game_key, newest first."""
    bdir = get_backup_dir(game_key)
    meta = get_latest_backup(game_key)
    original_path = meta.get("original_path", "") if meta else ""
    items = []
    for p in sorted(bdir.glob("*__*"), reverse=True):
        if p.is_file():
            ts, _, orig_name = p.name.partition("__")
            items.append({
                "timestamp": ts,
                "filename": orig_name or p.name,
                "backup_path": str(p),
                "original_path": original_path,
                "size_kb": round(p.stat().st_size / 1024, 1),
            })
    return items


def restore_backup_by_path(game_key, backup_path):
    """Restores a specific historical backup file to the game's original config path."""
    meta = get_latest_backup(game_key)
    if not meta or not meta.get("original_path"):
        return False, "Original config path metadata is missing for this game."
    src = Path(backup_path)
    dst = Path(meta["original_path"])
    if not src.exists():
        return False, f"Backup file not found: {src}"
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return True, f"Restored {src.name} to:\n{dst}"


# ---------- Config Writers ----------

def _level_to_int(label, mapping, default=1):
    low = str(label or "").lower()
    for key, val in mapping.items():
        if key in low:
            return val
    return default


def _apply_unreal_scalability_ini(config_path, rec):
    """Updates Unreal Engine GameUserSettings.ini (Valorant / Fortnite)."""
    s = rec["settings"]
    tex = _level_to_int(s["Textures"], {"low / medium": 1, "low": 0, "medium": 1, "high": 2, "ultra": 3}, 1)
    shd = _level_to_int(s["Shadows"], {"low / medium": 1, "low": 0, "medium": 1, "high": 2, "ultra": 3}, 0)
    vol = _level_to_int(s["Volumetric Fog / Clouds"], {"off": 0, "low": 0, "medium": 1, "high": 2}, 0)

    cp = configparser.ConfigParser(strict=False)
    cp.optionxform = str  # preserve case
    cp.read(config_path, encoding="utf-8")

    sec = "ScalabilityGroups"
    if not cp.has_section(sec):
        cp.add_section(sec)
    cp.set(sec, "sg.TextureQuality", str(tex))
    cp.set(sec, "sg.ShadowQuality", str(shd))
    cp.set(sec, "sg.EffectsQuality", str(vol))
    cp.set(sec, "sg.FoliageQuality", str(shd))
    cp.set(sec, "sg.PostProcessQuality", str(vol))

    with open(config_path, "w", encoding="utf-8") as f:
        cp.write(f, space_around_delimiters=False)
    return [f"sg.TextureQuality={tex}", f"sg.ShadowQuality={shd}", f"sg.EffectsQuality={vol}", f"sg.FoliageQuality={shd}"]


def _apply_gtav_xml(config_path, rec):
    s = rec["settings"]
    shd = _level_to_int(s["Shadows"], {"low / medium": 1, "low": 0, "medium": 1, "high": 2, "ultra": 3}, 1)
    tex = _level_to_int(s["Textures"], {"low": 0, "medium": 1, "high": 2, "ultra": 2}, 1)
    vol = _level_to_int(s["Volumetric Fog / Clouds"], {"off": 0, "low": 0, "medium": 1, "high": 2}, 0)

    tree = ET.parse(config_path)
    root = tree.getroot()
    gfx = root.find("graphics")
    changes = []
    if gfx is not None:
        updates = {
            "ShadowQuality": str(shd),
            "TextureQuality": str(tex),
            "ShaderQuality": str(tex),
            "ParticleQuality": str(vol),
            "ReflectionQuality": str(shd),
            "PostFX": str(vol),
            "GrassQuality": str(vol),
        }
        for tag, val in updates.items():
            node = gfx.find(tag)
            if node is not None:
                node.set("value", val)
                changes.append(f"{tag}={val}")
    tree.write(config_path, encoding="utf-8", xml_declaration=True)
    return changes


def _apply_rdr2_xml(config_path, rec):
    s = rec["settings"]
    lvl = lambda k: "kSettingLevel_Low" if "low" in k.lower() or "off" in k.lower() else ("kSettingLevel_Medium" if "medium" in k.lower() else "kSettingLevel_High")
    shd = lvl(s["Shadows"])
    vol = lvl(s["Volumetric Fog / Clouds"])
    tex = lvl(s["Textures"])

    tree = ET.parse(config_path)
    root = tree.getroot()
    adv = root.find("advancedGraphics")
    changes = []
    if adv is not None:
        for tag, val in [
            ("shadowQuality", shd),
            ("volumetricsQuality", vol),
            ("waterQuality", vol),
            ("reflectionQuality", shd),
            ("textureQuality", tex),
        ]:
            node = adv.find(tag)
            if node is not None:
                node.text = val
                changes.append(f"{tag}={val}")
    tree.write(config_path, encoding="utf-8", xml_declaration=True)
    return changes


def _apply_cyberpunk_json(config_path, rec):
    """Updates known Cyberpunk 2077 UserSettings.json graphics keys safely."""
    s = rec["settings"]
    tex = "Low" if "low" in s["Textures"].lower() and "medium" not in s["Textures"].lower() else ("Medium" if "medium" in s["Textures"].lower() else "High")
    shd = "Low" if "low" in s["Shadows"].lower() else ("Medium" if "medium" in s["Shadows"].lower() else "High")
    vol = "Low" if ("low" in s["Volumetric Fog / Clouds"].lower() or "off" in s["Volumetric Fog / Clouds"].lower()) else "Medium"
    rt_on = s["Ray Tracing"].lower() != "off"

    data = json.loads(config_path.read_text(encoding="utf-8"))
    changes = []
    groups = data.get("data", [])
    if isinstance(groups, list):
        target_map = {
            "TextureQuality": tex,
            "VolumetricFogResolution": vol,
            "VolumetricCloudsQuality": vol,
            "LocalShadowQuality": shd,
            "DistantShadowsResolution": shd,
            "RayTracing": rt_on,
        }
        for grp in groups:
            for opt in grp.get("options", []):
                name = opt.get("name")
                if name in target_map:
                    opt["value"] = target_map[name]
                    changes.append(f"{name}={target_map[name]}")
    config_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return changes


def _apply_cs2_autoexec(config_path, rec):
    """Writes a clean RigTune block into CS2's autoexec.cfg without deleting user binds."""
    cap_str = rec["settings"]["Frame Rate Cap"]
    fps_max = "141" if "141" in cap_str else ("60" if "60" in cap_str else "0")

    block = (
        "\n// --- RigTune Auto-Optimize Begin ---\n"
        f"fps_max {fps_max}\n"
        "r_fullscreen_gamma 2.2\n"
        "engine_low_latency_sleep_after_client_tick true\n"
        "// --- RigTune Auto-Optimize End ---\n"
    )
    config_path.parent.mkdir(parents=True, exist_ok=True)
    existing = config_path.read_text(encoding="utf-8", errors="ignore") if config_path.exists() else ""
    cleaned = re.sub(
        r"\n?// --- RigTune Auto-Optimize Begin ---.*?// --- RigTune Auto-Optimize End ---\n?",
        "",
        existing,
        flags=re.S,
    )
    config_path.write_text(cleaned.rstrip() + block, encoding="utf-8")
    return [f"fps_max={fps_max}", "engine_low_latency_sleep_after_client_tick=true"]


def apply_auto_optimization(game_key, rec, config_path):
    """Backs up the config file and applies recommended graphics settings."""
    if game_key not in SUPPORTED_AUTO_CONFIG:
        return False, f"Auto-apply is not yet implemented for '{game_key}'.", []

    p = Path(config_path)
    backup_path = backup_config_file(game_key, p) if p.exists() else None

    try:
        if game_key in ("valorant", "fortnite"):
            changes = _apply_unreal_scalability_ini(p, rec)
        elif game_key == "gtav":
            changes = _apply_gtav_xml(p, rec)
        elif game_key == "rdr2":
            changes = _apply_rdr2_xml(p, rec)
        elif game_key == "cyberpunk":
            changes = _apply_cyberpunk_json(p, rec)
        elif game_key == "cs2":
            changes = _apply_cs2_autoexec(p, rec)
        else:
            return False, "Unsupported game.", []

        msg = f"Applied {len(changes)} setting(s) to {p.name}."
        if backup_path:
            msg += f" Backup saved ({backup_path.name})."
        return True, msg, changes
    except Exception as exc:
        return False, f"Failed to update config: {exc}", []


# ---------- Power Plan Save / Boost / Restore ----------

def get_active_power_plan_guid():
    if platform.system() != "Windows":
        return None
    try:
        out = subprocess.check_output(["powercfg", "/getactivescheme"], text=True, stderr=subprocess.DEVNULL, timeout=5)
        m = re.search(r"([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})", out)
        return m.group(1) if m else None
    except Exception:
        return None


def set_power_plan_guid(guid):
    if platform.system() != "Windows" or not guid:
        return False, "Power plan restore is only available on Windows."
    try:
        subprocess.check_call(["powercfg", "-setactive", guid], timeout=5)
        return True, f"Restored power plan: {guid}"
    except Exception as exc:
        return False, f"Could not restore power plan: {exc}"


def activate_high_performance_plan():
    """Saves current plan GUID and switches to High/Ultimate Performance."""
    if platform.system() != "Windows":
        return False, None, "Power plan boost is only available on Windows."
    prev = get_active_power_plan_guid()
    try:
        out = subprocess.check_output(["powercfg", "-list"], text=True, stderr=subprocess.DEVNULL, timeout=5)
        for line in out.splitlines():
            if "high performance" in line.lower() or "ultimate performance" in line.lower():
                m = re.search(r"([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})", line)
                if m:
                    guid = m.group(1)
                    subprocess.check_call(["powercfg", "-setactive", guid], timeout=5)
                    return True, prev, f"Activated High Performance plan ({guid})."
        return False, prev, "No 'High performance' plan found; kept current plan."
    except Exception as exc:
        return False, prev, f"Could not switch power plan: {exc}"
