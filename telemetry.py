#!/usr/bin/env python3
"""
RigTune Hardware Telemetry Module (Phase 2)

Zero third-party dependencies:
- Reads live NVIDIA GPU temperature, utilization, VRAM used/total, clocks, and
  power draw via `nvidia-smi` (if installed).
- Reads live system RAM used/total via PowerShell CIM (Windows) or /proc/meminfo (Linux).
- Evaluates thermal health status for gaming laptops and desktops.
"""

import platform
import subprocess


def _run_cmd(cmd, timeout=4):
    try:
        return subprocess.check_output(
            cmd, stderr=subprocess.DEVNULL, text=True, timeout=timeout
        ).strip()
    except Exception:
        return ""


def get_nvidia_telemetry():
    """Returns dict of live NVIDIA GPU stats or None if unavailable."""
    query = (
        "name,temperature.gpu,utilization.gpu,"
        "memory.used,memory.total,clocks.gr,clocks.mem,power.draw"
    )
    out = _run_cmd(["nvidia-smi", f"--query-gpu={query}", "--format=csv,noheader,nounits"])
    if not out:
        return None
    parts = [p.strip() for p in out.splitlines()[0].split(",")]
    if len(parts) < 8:
        return None

    def _to_float(val, default=0.0):
        try:
            return float(val)
        except Exception:
            return default

    temp = _to_float(parts[1])
    util = _to_float(parts[2])
    vram_used = _to_float(parts[3])
    vram_total = max(_to_float(parts[4], 1.0), 1.0)
    clk_core = _to_float(parts[5])
    clk_mem = _to_float(parts[6])
    power_w = _to_float(parts[7])

    if temp >= 86:
        thermal_status = "Hot — Thermal Throttling Risk"
        thermal_level = "hot"
    elif temp >= 76:
        thermal_status = "Warm (Normal Under Load)"
        thermal_level = "warm"
    else:
        thermal_status = "Cool"
        thermal_level = "cool"

    return {
        "available": True,
        "name": parts[0],
        "temp_c": round(temp),
        "util_pct": round(util),
        "vram_used_mb": round(vram_used),
        "vram_total_mb": round(vram_total),
        "vram_pct": round((vram_used / vram_total) * 100),
        "core_mhz": round(clk_core),
        "mem_mhz": round(clk_mem),
        "power_w": round(power_w, 1),
        "thermal_status": thermal_status,
        "thermal_level": thermal_level,
    }


def get_system_ram_telemetry():
    """Returns dict with total_gb, used_gb, free_gb, pct."""
    system = platform.system()
    if system == "Windows":
        ps = (
            "$os = Get-CimInstance Win32_OperatingSystem; "
            "$t = [math]::Round($os.TotalVisibleMemorySize/1MB, 1); "
            "$f = [math]::Round($os.FreePhysicalMemory/1MB, 1); "
            "Write-Output \"$t,$f\""
        )
        out = _run_cmd(["powershell", "-NoProfile", "-Command", ps])
        if "," in out:
            try:
                t, f = [float(x.strip()) for x in out.split(",", 1)]
                u = round(max(t - f, 0.0), 1)
                return {
                    "total_gb": t,
                    "used_gb": u,
                    "free_gb": f,
                    "pct": round((u / max(t, 0.1)) * 100),
                }
            except Exception:
                pass
    else:
        try:
            mem = {}
            with open("/proc/meminfo", "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    parts = line.split()
                    if len(parts) >= 2 and parts[1].isdigit():
                        mem[parts[0].rstrip(":")] = int(parts[1])
            total_kb = mem.get("MemTotal", 0)
            avail_kb = mem.get("MemAvailable", mem.get("MemFree", 0))
            if total_kb > 0:
                t = round(total_kb / (1024 ** 2), 1)
                f = round(avail_kb / (1024 ** 2), 1)
                u = round(max(t - f, 0.0), 1)
                return {
                    "total_gb": t,
                    "used_gb": u,
                    "free_gb": f,
                    "pct": round((u / max(t, 0.1)) * 100),
                }
        except Exception:
            pass

    return {"total_gb": 0.0, "used_gb": 0.0, "free_gb": 0.0, "pct": 0}


def get_telemetry_snapshot():
    """Returns combined GPU + RAM snapshot."""
    gpu = get_nvidia_telemetry()
    ram = get_system_ram_telemetry()
    return {
        "gpu": gpu or {"available": False, "reason": "No NVIDIA GPU / nvidia-smi not detected"},
        "ram": ram,
    }
