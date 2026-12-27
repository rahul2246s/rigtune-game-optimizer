#!/usr/bin/env python3
"""
RigTune Desktop — Pre-Launch Game Graphics Optimizer (Windows GUI)

Built with Python's standard library (tkinter) so it compiles cleanly into a
standalone Windows .exe with PyInstaller and zero extra runtime dependencies.
"""

import json
import os
import platform
import subprocess
import sys
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from game_booster import (
    GAMES,
    detect_specs,
    get_resource_path,
    match_cpu,
    match_gpu,
    recommend,
    sync_games_from_github,
)
from optimizer import (
    SUPPORTED_AUTO_CONFIG,
    activate_high_performance_plan,
    apply_auto_optimization,
    find_game_config_path,
    get_latest_backup,
    list_backups,
    load_user_config,
    restore_backup_by_path,
    restore_latest_backup,
    save_user_config,
    scan_all_installed_games,
    set_power_plan_guid,
)
from telemetry import get_telemetry_snapshot

# PC & Laptop model presets for quick one-click configuration
MODEL_PRESETS = [
    ("Auto-detected (This PC)", None, None, None, None, None),
    ("ASUS TUF A15 (Ryzen 7 7435HS • RTX 2050 • 16GB)", "AMD Ryzen 7 7435HS (8C/16T)", "NVIDIA GeForce RTX 2050 Laptop GPU", 4.0, 16, "1080p"),
    ("ASUS TUF F15 (i5-12500H • RTX 3050 • 16GB)", "Intel Core i5-12500H (12C/16T)", "NVIDIA GeForce RTX 3050 Laptop GPU", 4.0, 16, "1080p"),
    ("Lenovo LOQ 15 (Ryzen 7 7840HS • RTX 4050 • 16GB)", "AMD Ryzen 7 7840HS (8C/16T)", "NVIDIA GeForce RTX 4050 Laptop GPU", 6.0, 16, "1080p"),
    ("Lenovo Legion 5 (i7-13620H • RTX 4060 • 16GB)", "Intel Core i7-13620H (10C/16T)", "NVIDIA GeForce RTX 4060 Laptop GPU", 8.0, 16, "1440p"),
    ("HP Victus 15 (i5-12450H • RTX 3050 • 16GB)", "Intel Core i5-12450H (8C/12T)", "NVIDIA GeForce RTX 3050 Laptop GPU", 4.0, 16, "1080p"),
    ("Acer Nitro 5 (Ryzen 5 5600H • GTX 1650 • 8GB)", "AMD Ryzen 5 5600H (6C/12T)", "NVIDIA GeForce GTX 1650", 4.0, 8, "1080p"),
    ("Acer Nitro V15 (i5-13420H • RTX 4050 • 16GB)", "Intel Core i5-12450H (8C/12T)", "NVIDIA GeForce RTX 4050 Laptop GPU", 6.0, 16, "1080p"),
    ("MSI Katana 15 (i7-13620H • RTX 4060 • 16GB)", "Intel Core i7-13620H (10C/16T)", "NVIDIA GeForce RTX 4060 Laptop GPU", 8.0, 16, "1080p"),
    ("Dell G15 (i7-12700H • RTX 3060 • 16GB)", "Intel Core i7-12700H (14C/20T)", "NVIDIA GeForce RTX 3060 Laptop GPU", 6.0, 16, "1080p"),
    ("ROG Zephyrus G14 (Ryzen 7 7735HS • RTX 4060 • 16GB)", "AMD Ryzen 7 7735HS (8C/16T)", "NVIDIA GeForce RTX 4060 Laptop GPU", 8.0, 16, "1440p"),
    ("Budget Office Laptop (Ryzen 5 5500U • Iris/Vega • 8GB)", "AMD Ryzen 5 5500U (6C/12T)", "AMD Radeon Graphics (Integrated)", 2.0, 8, "720p"),
    ("Mid-Range Desktop (Ryzen 5 5600X • RX 6600 • 16GB)", "AMD Ryzen 5 5600X (6C/12T)", "AMD Radeon RX 6600", 8.0, 16, "1080p"),
    ("High-End Desktop (Ryzen 7 7800X3D • RTX 4070 • 32GB)", "AMD Ryzen 7 7800X3D (8C/16T)", "NVIDIA GeForce RTX 4070", 12.0, 32, "1440p"),
    ("Enthusiast Desktop (i9-14900K • RTX 4080 • 32GB)", "Intel Core i9-14900K (24C/32T)", "NVIDIA GeForce RTX 4080", 16.0, 32, "4k"),
]

CPU_CHOICES = [
    ("Auto-detected", None),
    ("AMD Ryzen 7 7435HS (8C/16T)", "AMD Ryzen 7 7435HS (8C/16T)"),
    ("AMD Ryzen 7 7840HS (8C/16T)", "AMD Ryzen 7 7840HS (8C/16T)"),
    ("AMD Ryzen 7 7735HS (8C/16T)", "AMD Ryzen 7 7735HS (8C/16T)"),
    ("AMD Ryzen 7 6800H (8C/16T)", "AMD Ryzen 7 6800H (8C/16T)"),
    ("AMD Ryzen 7 5800H (8C/16T)", "AMD Ryzen 7 5800H (8C/16T)"),
    ("AMD Ryzen 5 5600H (6C/12T)", "AMD Ryzen 5 5600H (6C/12T)"),
    ("AMD Ryzen 5 5500U (6C/12T)", "AMD Ryzen 5 5500U (6C/12T)"),
    ("Intel Core i5-12450H (8C/12T)", "Intel Core i5-12450H (8C/12T)"),
    ("Intel Core i5-12500H (12C/16T)", "Intel Core i5-12500H (12C/16T)"),
    ("Intel Core i7-12700H (14C/20T)", "Intel Core i7-12700H (14C/20T)"),
    ("Intel Core i7-13620H (10C/16T)", "Intel Core i7-13620H (10C/16T)"),
    ("Intel Core i5-11400H (6C/12T)", "Intel Core i5-11400H (6C/12T)"),
    ("Intel Core i3 / Entry Quad-Core", "Intel Core i3-12100"),
    ("AMD Ryzen 5 5600X (Desktop)", "AMD Ryzen 5 5600X (6C/12T)"),
    ("AMD Ryzen 7 7800X3D (Desktop)", "AMD Ryzen 7 7800X3D (8C/16T)"),
    ("AMD Ryzen 7 9800X3D (Desktop)", "AMD Ryzen 7 9800X3D (8C/16T)"),
    ("Intel Core i5-13400F (Desktop)", "Intel Core i5-13400F (10C/16T)"),
    ("Intel Core i7-14700K (Desktop)", "Intel Core i7-14700K (20C/28T)"),
    ("Intel Core i9-14900K (Desktop)", "Intel Core i9-14900K (24C/32T)"),
]

GPU_CHOICES = [
    ("Auto-detected", None, None),
    ("NVIDIA RTX 2050 Mobile (4GB)", "NVIDIA GeForce RTX 2050 Laptop GPU", 4.0),
    ("NVIDIA GTX 1650 Mobile (4GB)", "NVIDIA GeForce GTX 1650", 4.0),
    ("NVIDIA GTX 1660 Ti (6GB)", "NVIDIA GeForce GTX 1660 Ti", 6.0),
    ("NVIDIA RTX 3050 Mobile (4GB)", "NVIDIA GeForce RTX 3050 Laptop GPU", 4.0),
    ("NVIDIA RTX 3050 Ti Mobile (4GB)", "NVIDIA GeForce RTX 3050 Ti Laptop GPU", 4.0),
    ("NVIDIA RTX 3060 Mobile (6GB)", "NVIDIA GeForce RTX 3060 Laptop GPU", 6.0),
    ("NVIDIA RTX 3070 Desktop (8GB)", "NVIDIA GeForce RTX 3070", 8.0),
    ("NVIDIA RTX 4050 Mobile (6GB)", "NVIDIA GeForce RTX 4050 Laptop GPU", 6.0),
    ("NVIDIA RTX 4060 Mobile (8GB)", "NVIDIA GeForce RTX 4060 Laptop GPU", 8.0),
    ("NVIDIA RTX 4060 Ti Desktop (8GB)", "NVIDIA GeForce RTX 4060 Ti", 8.0),
    ("NVIDIA RTX 4070 Desktop (12GB)", "NVIDIA GeForce RTX 4070", 12.0),
    ("NVIDIA RTX 4080 Desktop (16GB)", "NVIDIA GeForce RTX 4080", 16.0),
    ("NVIDIA RTX 4090 Desktop (24GB)", "NVIDIA GeForce RTX 4090", 24.0),
    ("AMD Radeon RX 6600 (8GB)", "AMD Radeon RX 6600", 8.0),
    ("AMD Radeon RX 6700 XT (12GB)", "AMD Radeon RX 6700 XT", 12.0),
    ("AMD Radeon RX 7600 (8GB)", "AMD Radeon RX 7600", 8.0),
    ("AMD Radeon RX 7800 XT (16GB)", "AMD Radeon RX 7800 XT", 16.0),
    ("Intel Arc A750 (8GB)", "Intel Arc A750", 8.0),
    ("AMD Radeon 780M (iGPU)", "AMD Radeon 780M", 2.0),
    ("Intel Iris Xe (Integrated)", "Intel Iris Xe Graphics", 2.0),
    ("AMD Radeon Graphics (Integrated)", "AMD Radeon Graphics (Integrated)", 2.0),
]

CHECKLIST_ITEMS = [
    ("ac", "Plug in your laptop charger (AC power)", "Gaming on battery drops laptop GPU clocks by 40–60%."),
    ("mode", "Switch Armoury Crate / G-Helper / Control Center to Performance or Turbo", "Raises GPU/CPU wattage limits and fan curves."),
    ("apps", "Close heavy background apps", "Close extra browser tabs, Wallpaper Engine, and unused launchers."),
    ("gamemode", "Confirm Windows Game Mode & HAGS are ON", "Settings → Gaming → Game Mode & Graphics default settings."),
    ("nvcp", "NVIDIA / AMD Power Management: Prefer maximum performance", "Set in NVIDIA Control Panel or AMD Adrenalin."),
    ("disk", "Keep at least 20 GB free on your SSD", "Helps shader compilation and Windows pagefile stability."),
    ("airflow", "Elevate the back of your laptop for airflow", "Prevents thermal throttling during long sessions."),
]

# Dark slate theme palette
BG = "#0f1117"
CARD = "#171a23"
CARD_ALT = "#1f2430"
BORDER = "#2a3040"
FG = "#e8ecf4"
MUTED = "#94a0b8"
ACCENT = "#4f8cff"
ACCENT_HOVER = "#6aa0ff"
GREEN = "#34d399"
AMBER = "#fbbf24"
RED = "#f87171"


def get_top_ram_processes(limit=12):
    """Returns list of (name, ram_mb) tuples sorted by memory usage."""
    system = platform.system()
    results = []
    if system == "Windows":
        ps = (
            "Get-Process | Sort-Object WorkingSet64 -Descending | "
            f"Select-Object -First {limit} Name, @{{N='MB';E={{[math]::Round($_.WorkingSet64/1MB,0)}}}} | "
            "ConvertTo-Json -Compress"
        )
        try:
            out = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command", ps],
                stderr=subprocess.DEVNULL, text=True, timeout=5,
            ).strip()
            if out:
                data = json.loads(out)
                if isinstance(data, dict):
                    data = [data]
                for item in data:
                    results.append((str(item.get("Name", "?")), int(item.get("MB", 0))))
        except Exception:
            pass
    else:
        try:
            out = subprocess.check_output(
                ["ps", "-eo", "comm,rss", "--sort=-rss"],
                stderr=subprocess.DEVNULL, text=True, timeout=4,
            )
            for line in out.splitlines()[1 : limit + 1]:
                parts = line.split()
                if len(parts) == 2 and parts[1].isdigit():
                    results.append((parts[0], round(int(parts[1]) / 1024)))
        except Exception:
            pass
    return results


class RigTuneApp(tk.Tk):
    def __init__(self, demo_tuf=False):
        super().__init__()
        self.title("RigTune — Pre-Launch Game Optimizer")
        self.geometry("1080x740")
        self.minsize(880, 620)
        self.configure(bg=BG)
        ico_path = get_resource_path("assets/rigtune.ico")
        if ico_path.exists():
            try:
                self.iconbitmap(default=str(ico_path))
            except Exception:
                pass

        self.detected_specs = detect_specs()
        if demo_tuf:
            self.detected_specs.update({
                "cpu": "AMD Ryzen 7 7435HS (8C/16T)",
                "gpu": "NVIDIA GeForce RTX 2050 Laptop GPU",
                "vram_gb": 4.0,
                "ram_gb": 16,
                "on_ac": True,
            })

        self.specs = dict(self.detected_specs)
        self.installed_games = scan_all_installed_games()
        self.user_cfg = load_user_config()
        for ck, cv in self.user_cfg.get("custom_games", {}).items():
            if isinstance(cv, dict) and "name" in cv:
                GAMES[ck] = cv
        self.calibration_factor = float(self.user_cfg.get("fps_calibration", 1.0))
        self.favorites = set(self.user_cfg.get("favorites", []))
        self.prev_power_guid = None
        self.boost_active = False
        self.telemetry_running = False
        self.telemetry_job = None

        saved_game = self.user_cfg.get("last_game", "cyberpunk")
        if saved_game not in GAMES:
            saved_game = next(iter(GAMES.keys()), "cyberpunk")
        saved_mode = self.user_cfg.get("last_mode", "balanced")
        saved_res = self.user_cfg.get("last_res", "1080p")

        self.game_var = tk.StringVar(value=saved_game)
        self.search_var = tk.StringVar(value="")
        self.installed_only_var = tk.BooleanVar(value=False)
        self.favorites_only_var = tk.BooleanVar(value=False)
        self.mode_var = tk.StringVar(value=saved_mode if saved_mode in ("competitive", "balanced", "quality") else "balanced")
        self.res_var = tk.StringVar(value=saved_res if saved_res in ("720p", "900p", "1080p", "1440p", "4k") else "1080p")
        self.ac_var = tk.BooleanVar(value=bool(self.specs.get("on_ac", True)))
        self.cal_fps_var = tk.StringVar(value="")

        saved_rig = self.user_cfg.get("saved_rig", {})
        self.model_preset_var = tk.StringVar(value=saved_rig.get("model_preset", "Auto-detected (This PC)"))
        self.cpu_override_var = tk.StringVar(value=saved_rig.get("cpu_override", "Auto-detected"))
        self.gpu_override_var = tk.StringVar(value=saved_rig.get("gpu_override", "Auto-detected"))
        self.ram_override_var = tk.StringVar(value=saved_rig.get("ram_override", f"{int(self.specs.get('ram_gb', 16))} GB"))
        if saved_rig.get("cpu_override", "Auto-detected") != "Auto-detected" or saved_rig.get("gpu_override", "Auto-detected") != "Auto-detected":
            for label, cname in CPU_CHOICES:
                if label == self.cpu_override_var.get() and cname is not None:
                    self.specs["cpu"] = cname
            for label, gname, gvram in GPU_CHOICES:
                if label == self.gpu_override_var.get() and gname is not None:
                    self.specs["gpu"] = gname
                    self.specs["vram_gb"] = gvram
            r_sel = self.ram_override_var.get().replace(" GB", "").strip()
            if r_sel.isdigit():
                self.specs["ram_gb"] = int(r_sel)

        self.check_vars = {cid: tk.BooleanVar(value=False) for cid, _, _ in CHECKLIST_ITEMS}
        self.filtered_game_keys = []

        self._setup_styles()
        self._build_header()
        self._build_tabs()
        self._populate_game_list()
        self.refresh_recommendation()
        self.refresh_checklist()

    def _setup_styles(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass

        style.configure("TFrame", background=BG)
        style.configure("Card.TFrame", background=CARD)
        style.configure("TLabel", background=BG, foreground=FG, font=("Segoe UI", 10))
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", background=CARD, foreground=MUTED, padding=(14, 8), font=("Segoe UI", 10, "bold"), borderwidth=0)
        style.map("TNotebook.Tab", background=[("selected", ACCENT)], foreground=[("selected", "#ffffff")])

        style.configure("Treeview", background=CARD, foreground=FG, fieldbackground=CARD, rowheight=25, borderwidth=0, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background=CARD_ALT, foreground=MUTED, font=("Segoe UI", 9, "bold"), borderwidth=0)
        style.map("Treeview", background=[("selected", "#28354f")], foreground=[("selected", FG)])

        style.configure("TCombobox", fieldbackground=CARD_ALT, background=CARD_ALT, foreground=FG, arrowcolor=FG)
        style.map("TCombobox", fieldbackground=[("readonly", CARD_ALT)], foreground=[("readonly", FG)])

        style.configure("TCheckbutton", background=CARD_ALT, foreground=FG, font=("Segoe UI", 9))
        style.map("TCheckbutton", background=[("active", CARD_ALT)])
        style.configure("CardCheck.TCheckbutton", background=CARD, foreground=MUTED, font=("Segoe UI", 8))
        style.map("CardCheck.TCheckbutton", background=[("active", CARD)])

        style.configure("Accent.TButton", background=ACCENT, foreground="#ffffff", font=("Segoe UI", 9, "bold"), padding=(11, 5), borderwidth=0)
        style.map("Accent.TButton", background=[("active", ACCENT_HOVER)])

        style.configure("Success.TButton", background="#10b981", foreground="#071a12", font=("Segoe UI", 9, "bold"), padding=(11, 5), borderwidth=0)
        style.map("Success.TButton", background=[("active", "#34d399")])

        style.configure("Ghost.TButton", background=CARD_ALT, foreground=FG, font=("Segoe UI", 9), padding=(9, 5), borderwidth=0)
        style.map("Ghost.TButton", background=[("active", BORDER)])

    def _build_header(self):
        hdr = tk.Frame(self, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        hdr.pack(fill="x", padx=14, pady=(12, 8))

        left = tk.Frame(hdr, bg=CARD)
        left.pack(side="left", padx=14, pady=9)

        title_row = tk.Frame(left, bg=CARD)
        title_row.pack(anchor="w")
        tk.Label(title_row, text="RigTune", bg=CARD, fg=FG, font=("Segoe UI", 15, "bold")).pack(side="left")
        tk.Label(title_row, text=f"  AUTO-OPTIMIZER  •  {len(GAMES)} GAMES", bg=CARD, fg=ACCENT, font=("Segoe UI", 8, "bold")).pack(side="left", pady=(4, 0))

        self.hdr_rig_lbl = tk.Label(left, text="", bg=CARD, fg=MUTED, font=("Segoe UI", 9))
        self.hdr_rig_lbl.pack(anchor="w", pady=(2, 0))

        right = tk.Frame(hdr, bg=CARD)
        right.pack(side="right", padx=14, pady=9)

        self.ac_btn = tk.Button(
            right, text="● Plugged In (AC)", command=self._toggle_ac,
            bg=CARD_ALT, fg=GREEN, activebackground=BORDER, activeforeground=GREEN,
            relief="flat", font=("Segoe UI", 9, "bold"), padx=10, pady=5, cursor="hand2"
        )
        self.ac_btn.pack(side="left", padx=(0, 8))

        ttk.Button(right, text="Sync DB", style="Ghost.TButton", command=self._sync_games_db).pack(side="left", padx=(0, 6))
        ttk.Button(right, text="Re-scan PC", style="Ghost.TButton", command=self._rescan_hardware).pack(side="left")

    def _build_tabs(self):
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=14, pady=(0, 12))

        self.tab_opt = tk.Frame(nb, bg=BG)
        self.tab_specs = tk.Frame(nb, bg=BG)
        self.tab_tel = tk.Frame(nb, bg=BG)
        self.tab_check = tk.Frame(nb, bg=BG)
        self.tab_procs = tk.Frame(nb, bg=BG)

        nb.add(self.tab_opt, text="Graphics Optimizer")
        nb.add(self.tab_specs, text="My PC Specs & Laptops")
        nb.add(self.tab_tel, text="Live Telemetry")
        nb.add(self.tab_check, text="Pre-Launch Check")
        nb.add(self.tab_procs, text="RAM & Boost Session")

        self._build_optimizer_tab()
        self._build_specs_tab()
        self._build_telemetry_tab()
        self._build_checklist_tab()
        self._build_procs_tab()

    def _build_optimizer_tab(self):
        # Quick spec selector strip
        quick = tk.Frame(self.tab_opt, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        quick.pack(fill="x", pady=(8, 8))
        qi = tk.Frame(quick, bg=CARD)
        qi.pack(fill="x", padx=12, pady=8)

        tk.Label(qi, text="PC / Laptop Model:", bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(side="left")
        self.quick_model_cb = ttk.Combobox(
            qi, textvariable=self.model_preset_var,
            values=[p[0] for p in MODEL_PRESETS], state="readonly", width=44
        )
        self.quick_model_cb.pack(side="left", padx=(8, 16))
        self.quick_model_cb.bind("<<ComboboxSelected>>", lambda _e: self._apply_model_preset())

        tk.Label(qi, text="Profile:", bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(side="left")
        mode_cb = ttk.Combobox(qi, textvariable=self.mode_var, values=["competitive", "balanced", "quality"], state="readonly", width=13)
        mode_cb.pack(side="left", padx=(6, 14))
        mode_cb.bind("<<ComboboxSelected>>", lambda _e: self.refresh_recommendation())

        tk.Label(qi, text="Res:", bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(side="left")
        res_cb = ttk.Combobox(qi, textvariable=self.res_var, values=["720p", "900p", "1080p", "1440p", "4k"], state="readonly", width=8)
        res_cb.pack(side="left", padx=(6, 0))
        res_cb.bind("<<ComboboxSelected>>", lambda _e: self.refresh_recommendation())

        # Main split: Left = searchable games list | Right = KPIs + auto-optimize + settings
        body = tk.Frame(self.tab_opt, bg=BG)
        body.pack(fill="both", expand=True)

        left = tk.Frame(body, bg=CARD, highlightbackground=BORDER, highlightthickness=1, width=275)
        left.pack(side="left", fill="y", padx=(0, 10))
        left.pack_propagate(False)

        lhdr = tk.Frame(left, bg=CARD)
        lhdr.pack(fill="x", padx=10, pady=(10, 4))
        tk.Label(lhdr, text=f"Games ({len(GAMES)})", bg=CARD, fg=FG, font=("Segoe UI", 10, "bold")).pack(side="left")
        ttk.Button(lhdr, text="Scan", style="Ghost.TButton", command=self._rescan_games).pack(side="right")
        ttk.Button(lhdr, text="+ Custom", style="Ghost.TButton", command=self._open_add_custom_game_dialog).pack(side="right", padx=(0, 4))

        search_entry = tk.Entry(
            left, textvariable=self.search_var, bg=CARD_ALT, fg=FG, insertbackground=FG,
            relief="flat", font=("Segoe UI", 9), highlightbackground=BORDER, highlightthickness=1
        )
        search_entry.pack(fill="x", padx=10, pady=(0, 4), ipady=4)
        self.search_var.trace_add("write", lambda *_: self._populate_game_list())

        filter_row = tk.Frame(left, bg=CARD)
        filter_row.pack(fill="x", padx=10, pady=(0, 4))
        ttk.Checkbutton(
            filter_row, text="Installed", variable=self.installed_only_var,
            style="CardCheck.TCheckbutton", command=self._populate_game_list
        ).pack(side="left")
        ttk.Checkbutton(
            filter_row, text="★ Favs", variable=self.favorites_only_var,
            style="CardCheck.TCheckbutton", command=self._populate_game_list
        ).pack(side="left", padx=(6, 0))
        self.match_count_lbl = tk.Label(filter_row, text="", bg=CARD, fg=MUTED, font=("Segoe UI", 8))
        self.match_count_lbl.pack(side="right")

        list_wrap = tk.Frame(left, bg=CARD)
        list_wrap.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        scrollbar = tk.Scrollbar(list_wrap, orient="vertical")
        self.game_listbox = tk.Listbox(
            list_wrap, bg=CARD_ALT, fg=FG, selectbackground=ACCENT, selectforeground="#ffffff",
            relief="flat", borderwidth=0, highlightthickness=0, font=("Segoe UI", 9),
            yscrollcommand=scrollbar.set, activestyle="none"
        )
        scrollbar.config(command=self.game_listbox.yview)
        scrollbar.pack(side="right", fill="y")
        self.game_listbox.pack(side="left", fill="both", expand=True)
        self.game_listbox.bind("<<ListboxSelect>>", self._on_listbox_select)

        # Right panel
        right = tk.Frame(body, bg=BG)
        right.pack(side="left", fill="both", expand=True)

        # KPI Cards
        kpi_row = tk.Frame(right, bg=BG)
        kpi_row.pack(fill="x", pady=(0, 8))
        for i in range(4):
            kpi_row.columnconfigure(i, weight=1, uniform="kpi")

        self.kpi_fps_val, self.kpi_fps_sub = self._make_kpi(kpi_row, 0, "ESTIMATED FPS")
        self.kpi_vram_val, self.kpi_vram_sub = self._make_kpi(kpi_row, 1, "EST. VRAM")
        self.kpi_up_val, self.kpi_up_sub = self._make_kpi(kpi_row, 2, "UPSCALING")
        self.kpi_bot_val, self.kpi_bot_sub = self._make_kpi(kpi_row, 3, "STATUS")

        # Advisory + VRAM bar
        bar_wrap = tk.Frame(right, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        bar_wrap.pack(fill="x", pady=(0, 8))
        self.advisory_lbl = tk.Label(bar_wrap, text="", bg=CARD, fg=FG, font=("Segoe UI", 9), anchor="w", justify="left", wraplength=700)
        self.advisory_lbl.pack(fill="x", padx=12, pady=(8, 4))
        self.vram_canvas = tk.Canvas(bar_wrap, height=8, bg=CARD_ALT, highlightthickness=0)
        self.vram_canvas.pack(fill="x", padx=12, pady=(0, 8))

        # Phase 1: Auto-Optimize & Launch Action Bar
        auto_card = tk.Frame(right, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        auto_card.pack(fill="x", pady=(0, 8))
        ac_top = tk.Frame(auto_card, bg=CARD)
        ac_top.pack(fill="x", padx=12, pady=(8, 4))

        ttk.Button(ac_top, text="⚡ Auto-Apply Config", style="Accent.TButton", command=self._auto_apply_config).pack(side="left")
        ttk.Button(ac_top, text="↩ Restore Backup", style="Ghost.TButton", command=self._restore_backup).pack(side="left", padx=(6, 0))
        ttk.Button(ac_top, text="History", style="Ghost.TButton", command=self._open_backup_history_dialog).pack(side="left", padx=(6, 0))
        ttk.Button(ac_top, text="Link .exe", style="Ghost.TButton", command=self._link_game_exe).pack(side="left", padx=(6, 0))
        ttk.Button(ac_top, text="▶ Launch & Boost", style="Success.TButton", command=self._launch_and_boost).pack(side="right")

        self.auto_status_lbl = tk.Label(auto_card, text="", bg=CARD, fg=MUTED, font=("Segoe UI", 8), anchor="w")
        self.auto_status_lbl.pack(fill="x", padx=12, pady=(0, 7))

        # Phase 2: Bottleneck Breakdown + FPS Calibration Strip
        intel_card = tk.Frame(right, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        intel_card.pack(fill="x", pady=(0, 8))
        ic_row = tk.Frame(intel_card, bg=CARD)
        ic_row.pack(fill="x", padx=12, pady=(7, 4))

        self.bot_bars = {}
        for idx, (bkey, blabel) in enumerate([("gpu", "GPU"), ("cpu", "CPU"), ("vram", "VRAM"), ("ram", "RAM")]):
            cell = tk.Frame(ic_row, bg=CARD)
            cell.grid(row=0, column=idx, sticky="ew", padx=(0, 10) if idx < 3 else (0, 0))
            ic_row.columnconfigure(idx, weight=1, uniform="bbar")
            top_l = tk.Frame(cell, bg=CARD)
            top_l.pack(fill="x")
            tk.Label(top_l, text=blabel, bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(side="left")
            pct_lbl = tk.Label(top_l, text="--%", bg=CARD, fg=FG, font=("Segoe UI", 8, "bold"))
            pct_lbl.pack(side="right")
            cv = tk.Canvas(cell, height=6, bg=CARD_ALT, highlightthickness=0)
            cv.pack(fill="x", pady=(2, 0))
            self.bot_bars[bkey] = (cv, pct_lbl)

        self.lower_first_lbl = tk.Label(intel_card, text="", bg=CARD, fg=MUTED, font=("Segoe UI", 8), anchor="w", justify="left", wraplength=700)
        self.lower_first_lbl.pack(fill="x", padx=12, pady=(2, 4))

        cal_row = tk.Frame(intel_card, bg=CARD)
        cal_row.pack(fill="x", padx=12, pady=(0, 7))
        tk.Label(cal_row, text="Calibrate FPS (actual in-game avg):", bg=CARD, fg=MUTED, font=("Segoe UI", 8)).pack(side="left")
        tk.Entry(
            cal_row, textvariable=self.cal_fps_var, width=7, bg=CARD_ALT, fg=FG, insertbackground=FG,
            relief="flat", font=("Segoe UI", 8), highlightbackground=BORDER, highlightthickness=1
        ).pack(side="left", padx=(6, 6), ipady=2)
        ttk.Button(cal_row, text="Save", style="Ghost.TButton", command=self._save_calibration).pack(side="left")
        ttk.Button(cal_row, text="Reset", style="Ghost.TButton", command=self._reset_calibration).pack(side="left", padx=(4, 8))
        self.cal_status_lbl = tk.Label(cal_row, text="", bg=CARD, fg=MUTED, font=("Segoe UI", 8))
        self.cal_status_lbl.pack(side="left")

        # Settings Table
        tbl_card = tk.Frame(right, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        tbl_card.pack(fill="both", expand=True)

        tbl_hdr = tk.Frame(tbl_card, bg=CARD)
        tbl_hdr.pack(fill="x", padx=12, pady=(9, 4))
        self.tbl_title_lbl = tk.Label(tbl_hdr, text="Recommended Settings", bg=CARD, fg=FG, font=("Segoe UI", 10, "bold"))
        self.tbl_title_lbl.pack(side="left")
        ttk.Button(tbl_hdr, text="Export .ps1", style="Ghost.TButton", command=self._export_ps1).pack(side="right")
        ttk.Button(tbl_hdr, text="Copy Summary", style="Ghost.TButton", command=self._copy_summary).pack(side="right", padx=(0, 6))
        self.fav_btn = ttk.Button(tbl_hdr, text="☆ Favorite", style="Ghost.TButton", command=self._toggle_favorite)
        self.fav_btn.pack(side="right", padx=(0, 6))

        cols = ("setting", "value", "impact")
        self.tree = ttk.Treeview(tbl_card, columns=cols, show="headings", selectmode="browse")
        self.tree.heading("setting", text="Graphics Setting")
        self.tree.heading("value", text="Recommended")
        self.tree.heading("impact", text="Notes")
        self.tree.column("setting", width=180, anchor="w")
        self.tree.column("value", width=180, anchor="w")
        self.tree.column("impact", width=330, anchor="w")
        self.tree.pack(fill="both", expand=True, padx=12, pady=(0, 10))

    def _make_kpi(self, parent, col, title):
        card = tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        padx = (0, 6) if col < 3 else (0, 0)
        card.grid(row=0, column=col, sticky="nsew", padx=padx)
        tk.Label(card, text=title, bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=10, pady=(8, 1))
        val = tk.Label(card, text="--", bg=CARD, fg=FG, font=("Segoe UI", 12, "bold"))
        val.pack(anchor="w", padx=10)
        sub = tk.Label(card, text="--", bg=CARD, fg=MUTED, font=("Segoe UI", 8))
        sub.pack(anchor="w", padx=10, pady=(1, 8))
        return val, sub

    def _build_specs_tab(self):
        card = tk.Frame(self.tab_specs, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill="x", pady=10)

        tk.Label(card, text="Choose a PC / Laptop Model or Customize Specs", bg=CARD, fg=FG, font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=14, pady=(12, 2))
        tk.Label(card, text="Pick a laptop/desktop preset below, or mix and match CPU, GPU, and Total RAM using the dropdowns.", bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", padx=14, pady=(0, 10))

        grid = tk.Frame(card, bg=CARD)
        grid.pack(fill="x", padx=14, pady=(0, 14))

        tk.Label(grid, text="Laptop / PC Model:", bg=CARD, fg=MUTED, font=("Segoe UI", 9)).grid(row=0, column=0, sticky="w", pady=6)
        model_cb = ttk.Combobox(grid, textvariable=self.model_preset_var, values=[p[0] for p in MODEL_PRESETS], state="readonly", width=52)
        model_cb.grid(row=0, column=1, sticky="w", padx=(12, 0), pady=6)
        model_cb.bind("<<ComboboxSelected>>", lambda _e: self._apply_model_preset())

        tk.Label(grid, text="CPU (Processor):", bg=CARD, fg=MUTED, font=("Segoe UI", 9)).grid(row=1, column=0, sticky="w", pady=6)
        cpu_cb = ttk.Combobox(grid, textvariable=self.cpu_override_var, values=[c[0] for c in CPU_CHOICES], state="readonly", width=44)
        cpu_cb.grid(row=1, column=1, sticky="w", padx=(12, 0), pady=6)
        cpu_cb.bind("<<ComboboxSelected>>", lambda _e: self._apply_spec_overrides())

        tk.Label(grid, text="GPU (Graphics Card):", bg=CARD, fg=MUTED, font=("Segoe UI", 9)).grid(row=2, column=0, sticky="w", pady=6)
        gpu_cb = ttk.Combobox(grid, textvariable=self.gpu_override_var, values=[g[0] for g in GPU_CHOICES], state="readonly", width=44)
        gpu_cb.grid(row=2, column=1, sticky="w", padx=(12, 0), pady=6)
        gpu_cb.bind("<<ComboboxSelected>>", lambda _e: self._apply_spec_overrides())

        tk.Label(grid, text="Total System RAM:", bg=CARD, fg=MUTED, font=("Segoe UI", 9)).grid(row=3, column=0, sticky="w", pady=6)
        ram_cb = ttk.Combobox(grid, textvariable=self.ram_override_var, values=["8 GB", "16 GB", "24 GB", "32 GB", "64 GB"], state="readonly", width=16)
        ram_cb.grid(row=3, column=1, sticky="w", padx=(12, 0), pady=6)
        ram_cb.bind("<<ComboboxSelected>>", lambda _e: self._apply_spec_overrides())

        tk.Label(grid, text="Display Resolution:", bg=CARD, fg=MUTED, font=("Segoe UI", 9)).grid(row=4, column=0, sticky="w", pady=6)
        res_cb = ttk.Combobox(grid, textvariable=self.res_var, values=["720p", "900p", "1080p", "1440p", "4k"], state="readonly", width=16)
        res_cb.grid(row=4, column=1, sticky="w", padx=(12, 0), pady=6)
        res_cb.bind("<<ComboboxSelected>>", lambda _e: self.refresh_recommendation())

        btn_row = tk.Frame(card, bg=CARD)
        btn_row.pack(fill="x", padx=14, pady=(0, 14))
        ttk.Button(btn_row, text="Reset to Auto-Detected PC", style="Ghost.TButton", command=self._reset_detected).pack(side="left")

        self.spec_details_lbl = tk.Label(
            self.tab_specs, text="", bg=CARD, fg=FG, font=("Consolas", 10),
            justify="left", anchor="nw", highlightbackground=BORDER, highlightthickness=1, padx=14, pady=12
        )
        self.spec_details_lbl.pack(fill="both", expand=True)

    def _build_telemetry_tab(self):
        top = tk.Frame(self.tab_tel, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        top.pack(fill="x", pady=10)
        ti = tk.Frame(top, bg=CARD)
        ti.pack(fill="x", padx=14, pady=12)

        hdr = tk.Frame(ti, bg=CARD)
        hdr.pack(fill="x")
        tk.Label(hdr, text="Live Hardware & Thermal Monitor", bg=CARD, fg=FG, font=("Segoe UI", 11, "bold")).pack(side="left")
        self.tel_toggle_btn = ttk.Button(hdr, text="▶ Start Live Monitor (2s)", style="Accent.TButton", command=self._toggle_telemetry)
        self.tel_toggle_btn.pack(side="right")
        ttk.Button(hdr, text="Snapshot Now", style="Ghost.TButton", command=self._refresh_telemetry_once).pack(side="right", padx=(0, 8))

        self.tel_banner_lbl = tk.Label(ti, text="Click 'Snapshot Now' or 'Start Live Monitor' to read live GPU temperature, VRAM, clocks, and RAM.", bg=CARD, fg=MUTED, font=("Segoe UI", 9), anchor="w")
        self.tel_banner_lbl.pack(fill="x", pady=(6, 0))

        cards = tk.Frame(self.tab_tel, bg=BG)
        cards.pack(fill="x", pady=(0, 8))
        for i in range(4):
            cards.columnconfigure(i, weight=1, uniform="tcard")

        self.tel_temp_val, self.tel_temp_sub = self._make_kpi(cards, 0, "GPU TEMP")
        self.tel_util_val, self.tel_util_sub = self._make_kpi(cards, 1, "GPU LOAD")
        self.tel_vram_val, self.tel_vram_sub = self._make_kpi(cards, 2, "LIVE VRAM")
        self.tel_pwr_val, self.tel_pwr_sub = self._make_kpi(cards, 3, "POWER / CLOCKS")

        ram_card = tk.Frame(self.tab_tel, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        ram_card.pack(fill="x", pady=(0, 8))
        rh = tk.Frame(ram_card, bg=CARD)
        rh.pack(fill="x", padx=14, pady=(10, 4))
        tk.Label(rh, text="System RAM Usage", bg=CARD, fg=FG, font=("Segoe UI", 10, "bold")).pack(side="left")
        self.tel_ram_lbl = tk.Label(rh, text="-- / -- GB", bg=CARD, fg=MUTED, font=("Segoe UI", 9, "bold"))
        self.tel_ram_lbl.pack(side="right")
        self.tel_ram_canvas = tk.Canvas(ram_card, height=10, bg=CARD_ALT, highlightthickness=0)
        self.tel_ram_canvas.pack(fill="x", padx=14, pady=(0, 12))

        self.tel_tweaks_card = tk.Frame(self.tab_tel, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        self.tel_tweaks_card.pack(fill="both", expand=True)
        tk.Label(self.tel_tweaks_card, text="Recommended Driver / Control Panel Tweaks (Active Game)", bg=CARD, fg=FG, font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14, pady=(12, 4))
        self.driver_tweaks_lbl = tk.Label(self.tel_tweaks_card, text="", bg=CARD, fg=MUTED, font=("Segoe UI", 9), justify="left", anchor="nw")
        self.driver_tweaks_lbl.pack(fill="both", expand=True, padx=14, pady=(0, 12))

        self._refresh_telemetry_once()

    def _build_checklist_tab(self):
        card = tk.Frame(self.tab_check, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill="both", expand=True, pady=10)

        top = tk.Frame(card, bg=CARD)
        top.pack(fill="x", padx=14, pady=(12, 8))
        tk.Label(top, text="Pre-Launch Readiness Checklist", bg=CARD, fg=FG, font=("Segoe UI", 11, "bold")).pack(side="left")
        self.chk_score_lbl = tk.Label(top, text="0 / 7 done", bg=CARD, fg=ACCENT, font=("Segoe UI", 10, "bold"))
        self.chk_score_lbl.pack(side="right", padx=(12, 0))
        ttk.Button(top, text="Reset", style="Ghost.TButton", command=self._reset_checklist).pack(side="right")

        for cid, title, desc in CHECKLIST_ITEMS:
            row = tk.Frame(card, bg=CARD_ALT, highlightbackground=BORDER, highlightthickness=1)
            row.pack(fill="x", padx=14, pady=4)
            ttk.Checkbutton(row, text=title, variable=self.check_vars[cid], command=self.refresh_checklist).pack(anchor="w", padx=10, pady=(7, 1))
            tk.Label(row, text=desc, bg=CARD_ALT, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w", padx=32, pady=(0, 7))

    def _build_procs_tab(self):
        top = tk.Frame(self.tab_procs, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        top.pack(fill="x", pady=10)
        inner = tk.Frame(top, bg=CARD)
        inner.pack(fill="x", padx=14, pady=12)

        tk.Label(inner, text="RAM & Power Boost Session", bg=CARD, fg=FG, font=("Segoe UI", 11, "bold")).pack(anchor="w")
        tk.Label(inner, text="Switch to High Performance power plan before gaming and restore your previous plan cleanly when finished.", bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 10))

        btns = tk.Frame(inner, bg=CARD)
        btns.pack(anchor="w")
        ttk.Button(btns, text="Refresh Top RAM Apps", style="Accent.TButton", command=self._refresh_procs).pack(side="left")
        ttk.Button(btns, text="Activate High Performance", style="Success.TButton", command=self._activate_power_plan).pack(side="left", padx=(8, 0))
        ttk.Button(btns, text="Restore Previous Plan", style="Ghost.TButton", command=self._restore_power_plan).pack(side="left", padx=(8, 0))
        ttk.Button(btns, text="Close Selected App", style="Ghost.TButton", command=self._close_selected_proc).pack(side="left", padx=(8, 0))

        self.power_status_lbl = tk.Label(inner, text="Boost Session: Idle", bg=CARD, fg=MUTED, font=("Segoe UI", 9))
        self.power_status_lbl.pack(anchor="w", pady=(8, 0))

        tbl = tk.Frame(self.tab_procs, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        tbl.pack(fill="both", expand=True)
        tk.Label(tbl, text="Top Memory-Consuming Processes (select a row to close it before gaming)", bg=CARD, fg=FG, font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14, pady=(10, 4))

        self.proc_tree = ttk.Treeview(tbl, columns=("name", "mb"), show="headings", selectmode="browse")
        self.proc_tree.heading("name", text="Process Name")
        self.proc_tree.heading("mb", text="RAM Usage (MB)")
        self.proc_tree.column("name", width=520, anchor="w")
        self.proc_tree.column("mb", width=180, anchor="e")
        self.proc_tree.pack(fill="both", expand=True, padx=14, pady=(0, 14))
        self._refresh_procs()

    # ---------- Game Search & Installed Scan ----------

    def _rescan_games(self):
        self.installed_games = scan_all_installed_games()
        self._populate_game_list()
        self.refresh_recommendation()
        messagebox.showinfo("Game Scan Complete", f"Detected {len(self.installed_games)} installed game(s) across Steam, Epic, Riot, and custom links.")

    def _save_preferences(self):
        self.user_cfg["last_game"] = self.game_var.get()
        self.user_cfg["last_mode"] = self.mode_var.get()
        self.user_cfg["last_res"] = self.res_var.get()
        self.user_cfg["favorites"] = sorted(self.favorites)
        self.user_cfg["saved_rig"] = {
            "model_preset": self.model_preset_var.get(),
            "cpu_override": self.cpu_override_var.get(),
            "gpu_override": self.gpu_override_var.get(),
            "ram_override": self.ram_override_var.get(),
        }
        save_user_config(self.user_cfg)

    def _toggle_favorite(self):
        key = self.game_var.get()
        if key in self.favorites:
            self.favorites.remove(key)
        else:
            self.favorites.add(key)
        self._save_preferences()
        self._populate_game_list()
        self.refresh_recommendation()

    def _sync_games_db(self):
        ok, msg, count = sync_games_from_github()
        if ok:
            self._populate_game_list()
            self.refresh_recommendation()
            messagebox.showinfo("Games DB Synced", msg)
        else:
            messagebox.showwarning("Sync Failed", msg)

    def _populate_game_list(self):
        query = self.search_var.get().strip().lower()
        only_inst = self.installed_only_var.get()
        only_fav = self.favorites_only_var.get()
        self.game_listbox.delete(0, "end")
        self.filtered_game_keys = []
        current_idx = None

        sorted_items = sorted(
            GAMES.items(),
            key=lambda kv: (
                kv[0] not in self.favorites,
                kv[0] not in self.installed_games,
                kv[1]["name"].lower(),
            ),
        )
        for key, info in sorted_items:
            is_inst = key in self.installed_games
            is_fav = key in self.favorites
            if only_inst and not is_inst:
                continue
            if only_fav and not is_fav:
                continue
            haystack = f"{key} {info['name']} {info.get('genre', '')}".lower()
            if not query or query in haystack:
                self.filtered_game_keys.append(key)
                badge = ("★ " if is_fav else "") + ("✓ " if is_inst else "")
                self.game_listbox.insert("end", f"{badge}{info['name']}  ({info.get('genre', '')})")
                if key == self.game_var.get():
                    current_idx = len(self.filtered_game_keys) - 1

        self.match_count_lbl.config(text=f"{len(self.filtered_game_keys)}/{len(GAMES)}")
        if current_idx is not None:
            self.game_listbox.selection_set(current_idx)
            self.game_listbox.see(current_idx)

    def _on_listbox_select(self, _e=None):
        sel = self.game_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        if 0 <= idx < len(self.filtered_game_keys):
            self.game_var.set(self.filtered_game_keys[idx])
            self.refresh_recommendation()

    # ---------- Phase 1: Auto-Apply, Restore, Link EXE, Launch & Boost ----------

    def _auto_apply_config(self):
        game_key = self.game_var.get()
        game_name = GAMES[game_key]["name"]
        if game_key not in SUPPORTED_AUTO_CONFIG:
            messagebox.showinfo(
                "Manual Settings Only",
                f"Automatic config file writing for {game_name} isn't added yet.\n\n"
                f"Currently auto-supported: Valorant, Fortnite, GTA V, RDR2, Cyberpunk 2077, and Counter-Strike 2.\n"
                f"Use 'Copy Summary' to apply settings in-game."
            )
            return

        info = self.installed_games.get(game_key)
        cfg_path = find_game_config_path(game_key, installed_info=info)
        if not cfg_path:
            chosen = filedialog.askopenfilename(
                title=f"Locate config file for {game_name}",
                filetypes=[("Config files", "*.ini *.xml *.json *.cfg"), ("All files", "*.*")]
            )
            if not chosen:
                return
            cfg_path = Path(chosen)
            user_cfg = load_user_config()
            user_cfg.setdefault("custom_configs", {})[game_key] = str(cfg_path)
            save_user_config(user_cfg)

        ok, msg, changes = apply_auto_optimization(game_key, self.last_rec, cfg_path)
        if ok:
            self.auto_status_lbl.config(text=f"✓ {msg}", fg=GREEN)
            messagebox.showinfo("Settings Applied", f"{msg}\n\nUpdated:\n" + "\n".join(f"• {c}" for c in changes))
        else:
            self.auto_status_lbl.config(text=f"✗ {msg}", fg=RED)
            messagebox.showerror("Auto-Apply Failed", msg)

    def _restore_backup(self):
        game_key = self.game_var.get()
        ok, msg = restore_latest_backup(game_key)
        self.auto_status_lbl.config(text=("✓ " if ok else "ℹ ") + msg.splitlines()[0], fg=GREEN if ok else AMBER)
        if ok:
            messagebox.showinfo("Backup Restored", msg)
        else:
            messagebox.showinfo("No Backup", msg)

    def _open_add_custom_game_dialog(self):
        dlg = tk.Toplevel(self)
        dlg.title("Add Custom Game")
        dlg.geometry("420x340")
        dlg.configure(bg=CARD)
        dlg.transient(self)
        dlg.grab_set()

        tk.Label(dlg, text="Add a Custom Game", bg=CARD, fg=FG, font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=16, pady=(14, 2))
        tk.Label(dlg, text="Saved locally in %APPDATA%\\RigTune\\config.json", bg=CARD, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w", padx=16, pady=(0, 10))

        form = tk.Frame(dlg, bg=CARD)
        form.pack(fill="x", padx=16)

        fields = [
            ("Game Name:", "My New Game"),
            ("Genre:", "Action / Indie"),
            ("Est. Base FPS (1080p RTX 2050):", "60"),
            ("Est. VRAM Usage (GB):", "3.5"),
            ("Recommended RAM (GB):", "12"),
        ]
        vars_ = []
        for r, (lbl, default) in enumerate(fields):
            tk.Label(form, text=lbl, bg=CARD, fg=MUTED, font=("Segoe UI", 9)).grid(row=r, column=0, sticky="w", pady=5)
            v = tk.StringVar(value=default)
            tk.Entry(form, textvariable=v, bg=CARD_ALT, fg=FG, insertbackground=FG, relief="flat", highlightbackground=BORDER, highlightthickness=1, width=20).grid(row=r, column=1, sticky="w", padx=(10, 0), pady=5, ipady=2)
            vars_.append(v)

        dlss_v = tk.BooleanVar(value=False)
        fsr_v = tk.BooleanVar(value=True)
        chk_row = tk.Frame(dlg, bg=CARD)
        chk_row.pack(fill="x", padx=16, pady=(8, 12))
        ttk.Checkbutton(chk_row, text="Supports DLSS", variable=dlss_v, style="CardCheck.TCheckbutton").pack(side="left", padx=(0, 12))
        ttk.Checkbutton(chk_row, text="Supports FSR", variable=fsr_v, style="CardCheck.TCheckbutton").pack(side="left")

        def _save():
            name = vars_[0].get().strip()
            genre = vars_[1].get().strip() or "Custom"
            if not name:
                messagebox.showwarning("Missing Name", "Please enter a game name.", parent=dlg)
                return
            try:
                base_fps = max(15, min(300, int(float(vars_[2].get()))))
                vram = max(1.0, min(24.0, float(vars_[3].get())))
                ram = max(4, min(64, int(float(vars_[4].get()))))
            except ValueError:
                messagebox.showwarning("Invalid Number", "FPS, VRAM, and RAM must be numeric.", parent=dlg)
                return

            key = "custom_" + "".join(ch for ch in name.lower() if ch.isalnum())[:24]
            entry = {
                "name": name,
                "genre": genre,
                "base_fps": base_fps,
                "vram": vram,
                "ram": ram,
                "cpu_w": 0.40,
                "dlss": bool(dlss_v.get()),
                "fsr": bool(fsr_v.get()),
            }
            GAMES[key] = entry
            self.user_cfg.setdefault("custom_games", {})[key] = entry
            save_user_config(self.user_cfg)
            self.game_var.set(key)
            self._populate_game_list()
            self.refresh_recommendation()
            dlg.destroy()

        btns = tk.Frame(dlg, bg=CARD)
        btns.pack(fill="x", padx=16, pady=(4, 14))
        ttk.Button(btns, text="Save Game", style="Accent.TButton", command=_save).pack(side="right")
        ttk.Button(btns, text="Cancel", style="Ghost.TButton", command=dlg.destroy).pack(side="right", padx=(0, 8))

    def _open_backup_history_dialog(self):
        game_key = self.game_var.get()
        game_name = GAMES[game_key]["name"]
        items = list_backups(game_key)

        dlg = tk.Toplevel(self)
        dlg.title(f"Backup History — {game_name}")
        dlg.geometry("560x360")
        dlg.configure(bg=CARD)
        dlg.transient(self)
        dlg.grab_set()

        tk.Label(dlg, text=f"Rollback History: {game_name}", bg=CARD, fg=FG, font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=14, pady=(12, 2))
        tk.Label(dlg, text=f"Select any snapshot below to restore it safely. ({len(items)} backup(s) found)", bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", padx=14, pady=(0, 8))

        tv = ttk.Treeview(dlg, columns=("ts", "file", "size"), show="headings", selectmode="browse")
        tv.heading("ts", text="Timestamp")
        tv.heading("file", text="Config File")
        tv.heading("size", text="Size")
        tv.column("ts", width=160, anchor="w")
        tv.column("file", width=260, anchor="w")
        tv.column("size", width=90, anchor="e")
        tv.pack(fill="both", expand=True, padx=14, pady=(0, 10))

        path_map = {}
        for it in items:
            iid = tv.insert("", "end", values=(it["timestamp"], it["filename"], f"{it['size_kb']} KB"))
            path_map[iid] = it["backup_path"]

        def _restore_sel():
            sel = tv.selection()
            if not sel:
                messagebox.showinfo("Select Backup", "Click a backup row first.", parent=dlg)
                return
            ok, msg = restore_backup_by_path(game_key, path_map[sel[0]])
            self.auto_status_lbl.config(text=("✓ " if ok else "✗ ") + msg.splitlines()[0], fg=GREEN if ok else RED)
            messagebox.showinfo("Restore Result", msg, parent=dlg)
            if ok:
                dlg.destroy()

        btns = tk.Frame(dlg, bg=CARD)
        btns.pack(fill="x", padx=14, pady=(0, 12))
        ttk.Button(btns, text="↩ Restore Selected", style="Accent.TButton", command=_restore_sel).pack(side="right")
        ttk.Button(btns, text="Close", style="Ghost.TButton", command=dlg.destroy).pack(side="right", padx=(0, 8))

    def _link_game_exe(self):
        game_key = self.game_var.get()
        game_name = GAMES[game_key]["name"]
        exe = filedialog.askopenfilename(
            title=f"Select {game_name} executable",
            filetypes=[("Executables", "*.exe"), ("All files", "*.*")]
        )
        if not exe:
            return
        cfg = load_user_config()
        cfg.setdefault("custom_exes", {})[game_key] = exe
        save_user_config(cfg)
        self.installed_games = scan_all_installed_games()
        self._populate_game_list()
        self.refresh_recommendation()
        messagebox.showinfo("Linked", f"Saved launcher path for {game_name}:\n{exe}")

    def _launch_and_boost(self):
        game_key = self.game_var.get()
        game_name = GAMES[game_key]["name"]
        info = self.installed_games.get(game_key, {})
        exe_path = info.get("exe_path")
        launch_uri = info.get("launch_uri")

        if not exe_path and not launch_uri:
            messagebox.showinfo(
                "Game Not Linked",
                f"RigTune didn't find {game_name} installed via Steam/Epic/Riot yet.\n"
                f"Click 'Link .exe' first to point RigTune to its executable."
            )
            return

        if not self.specs.get("on_ac", True):
            proceed = messagebox.askyesno("On Battery", "Your laptop appears to be on battery. Continue launching anyway?")
            if not proceed:
                return

        ok, prev_guid, msg = activate_high_performance_plan()
        if prev_guid:
            self.prev_power_guid = prev_guid
        self.boost_active = ok
        self.power_status_lbl.config(text=f"Boost Session: {msg}", fg=GREEN if ok else AMBER)

        try:
            if exe_path and Path(exe_path).exists():
                proc = subprocess.Popen([exe_path], cwd=str(Path(exe_path).parent))
                self.auto_status_lbl.config(text=f"▶ Launched {game_name} (Boost active — will restore power plan when closed)", fg=GREEN)

                def _watch():
                    proc.wait()
                    if self.prev_power_guid:
                        set_power_plan_guid(self.prev_power_guid)
                    self.boost_active = False
                    self.after(0, lambda: self.power_status_lbl.config(text="Boost Session: Game exited — previous power plan restored.", fg=GREEN))

                threading.Thread(target=_watch, daemon=True).start()
            elif launch_uri:
                webbrowser.open(launch_uri)
                self.auto_status_lbl.config(text=f"▶ Launched {game_name} via {info.get('source', 'Steam')} — restore power plan in RAM & Boost tab when done.", fg=GREEN)
        except Exception as exc:
            messagebox.showerror("Launch Failed", f"Could not launch {game_name}:\n{exc}")

    # ---------- Hardware Presets & Overrides ----------

    def _toggle_ac(self):
        self.ac_var.set(not self.ac_var.get())
        self.specs["on_ac"] = self.ac_var.get()
        self.refresh_recommendation()

    def _rescan_hardware(self):
        self.detected_specs = detect_specs()
        self._reset_detected()

    def _apply_model_preset(self):
        sel = self.model_preset_var.get()
        for label, cpu_name, gpu_name, vram_gb, ram_gb, res in MODEL_PRESETS:
            if label == sel:
                if cpu_name is None:
                    self._reset_detected()
                    return
                self.specs["cpu"] = cpu_name
                self.specs["gpu"] = gpu_name
                self.specs["vram_gb"] = vram_gb
                self.specs["ram_gb"] = ram_gb
                self.res_var.set(res)

                self.cpu_override_var.set(cpu_name if any(c[0] == cpu_name for c in CPU_CHOICES) else "Auto-detected")
                gpu_match = next((g[0] for g in GPU_CHOICES if g[1] == gpu_name), "Auto-detected")
                self.gpu_override_var.set(gpu_match)
                self.ram_override_var.set(f"{ram_gb} GB")
                self.refresh_recommendation()
                return

    def _apply_spec_overrides(self):
        c_sel = self.cpu_override_var.get()
        for label, cname in CPU_CHOICES:
            if label == c_sel:
                self.specs["cpu"] = self.detected_specs["cpu"] if cname is None else cname
                break

        g_sel = self.gpu_override_var.get()
        for label, gname, gvram in GPU_CHOICES:
            if label == g_sel:
                if gname is None:
                    self.specs["gpu"] = self.detected_specs["gpu"]
                    self.specs["vram_gb"] = self.detected_specs["vram_gb"]
                else:
                    self.specs["gpu"] = gname
                    self.specs["vram_gb"] = gvram
                break

        r_sel = self.ram_override_var.get().replace(" GB", "").strip()
        if r_sel.isdigit():
            self.specs["ram_gb"] = int(r_sel)

        self.specs["on_ac"] = self.ac_var.get()
        self.refresh_recommendation()

    def _reset_detected(self):
        self.model_preset_var.set("Auto-detected (This PC)")
        self.cpu_override_var.set("Auto-detected")
        self.gpu_override_var.set("Auto-detected")
        self.ram_override_var.set(f"{int(self.detected_specs.get('ram_gb', 16))} GB")
        self.specs = dict(self.detected_specs)
        self.ac_var.set(bool(self.specs.get("on_ac", True)))
        self.refresh_recommendation()

    # ---------- Refresh UI ----------

    def refresh_recommendation(self):
        self.specs["on_ac"] = self.ac_var.get()
        on_ac = self.specs["on_ac"]
        self.ac_btn.config(
            text="● Plugged In (AC)" if on_ac else "● On Battery (Throttled)",
            fg=GREEN if on_ac else AMBER,
            activeforeground=GREEN if on_ac else AMBER,
        )

        self.hdr_rig_lbl.config(
            text=f"{self.specs['cpu']}  •  {self.specs['gpu']} ({self.specs['vram_gb']} GB)  •  {self.specs['ram_gb']} GB RAM  •  {self.specs['disk_free_gb']} GB Free"
        )

        game_key = self.game_var.get()
        rec = recommend(
            self.specs,
            game_key,
            mode=self.mode_var.get(),
            res=self.res_var.get(),
            calibration_factor=self.calibration_factor,
        )
        self.last_rec = rec

        self.tbl_title_lbl.config(text=f"{rec['game']} ({rec['genre']}) — {rec['mode'].title()} @ {rec['resolution']}")
        if hasattr(self, "fav_btn"):
            self.fav_btn.config(text="★ Favorited" if game_key in self.favorites else "☆ Favorite")
        self._save_preferences()
        self.kpi_fps_val.config(text=rec["estimated_fps"])
        cal_tag = f" • cal {self.calibration_factor:.2f}x" if abs(self.calibration_factor - 1.0) >= 0.02 else ""
        self.kpi_fps_sub.config(text=f"{rec['mode'].title()} @ {rec['resolution']}{cal_tag}")

        self.kpi_vram_val.config(text=rec["estimated_vram"].split(" (")[0])
        vram_pct = int(rec["estimated_vram"].split("(")[1].rstrip("%)")) if "(" in rec["estimated_vram"] else 50
        self.kpi_vram_sub.config(
            text=f"{vram_pct}% of {self.specs['vram_gb']} GB",
            fg=RED if vram_pct >= 95 else (AMBER if vram_pct >= 80 else GREEN),
        )

        self.kpi_up_val.config(text=rec["settings"]["Upscaling"])
        dlss_tag = {"dlss3": "RTX 40 DLSS 3 FG", "dlss2": "RTX 20/30 DLSS 2", "none": "FSR / Native"}.get(rec.get("dlss_generation", "none"), "")
        self.kpi_up_sub.config(text=dlss_tag)

        # Phase 2: Bottleneck Breakdown bars
        bd = rec.get("bottleneck", {})
        for bkey in ("gpu", "cpu", "vram", "ram"):
            cv, pct_lbl = self.bot_bars[bkey]
            pct = int(bd.get(f"{bkey}_pct", 0))
            pct_lbl.config(text=f"{pct}%", fg=RED if pct >= 95 else (AMBER if pct >= 80 else FG))
            cv.update_idletasks()
            bw = max(cv.winfo_width(), 90)
            cv.delete("all")
            color = RED if pct >= 95 else (AMBER if pct >= 80 else ACCENT)
            cv.create_rectangle(0, 0, min(bw, int(bw * (pct / 100.0))), 6, fill=color, width=0)

        self.lower_first_lbl.config(
            text=f"Bottleneck: {bd.get('primary', '--')}  •  Lower first: {bd.get('lower_first', '--')}",
            fg=AMBER if ("Limit" in bd.get("primary", "") or "Battery" in bd.get("primary", "")) else MUTED,
        )
        self.cal_status_lbl.config(
            text=f"Active multiplier: {self.calibration_factor:.2f}x" if abs(self.calibration_factor - 1.0) >= 0.02 else "Default (uncalibrated)",
            fg=GREEN if abs(self.calibration_factor - 1.0) >= 0.02 else MUTED,
        )
        if hasattr(self, "driver_tweaks_lbl"):
            tweaks = rec.get("driver_tweaks", [])
            self.driver_tweaks_lbl.config(
                text="\n".join(f"•  {t}" for t in tweaks) + f"\n\nUpscaling note: {rec.get('upscale_note', '')}",
                fg=FG,
            )

        if rec["warnings"]:
            self.kpi_bot_val.config(text=f"{len(rec['warnings'])} Warn", fg=AMBER)
            self.kpi_bot_sub.config(text="See banner below")
            self.advisory_lbl.config(text="⚠  " + "  |  ".join(rec["warnings"]), fg=AMBER)
        else:
            self.kpi_bot_val.config(text="Ready", fg=GREEN)
            self.kpi_bot_sub.config(text="Balanced for your rig")
            self.advisory_lbl.config(
                text=f"✓  {rec['game']} looks ready to run smoothly at {rec['resolution']} with {rec['settings']['Upscaling']}.",
                fg=GREEN,
            )

        # Auto-config status line
        inst = self.installed_games.get(game_key)
        backup = get_latest_backup(game_key)
        parts = []
        parts.append(f"Installed ({inst.get('source', 'Custom')})" if inst else "Not detected on PC")
        parts.append("Auto-config supported" if game_key in SUPPORTED_AUTO_CONFIG else "Manual config")
        if backup:
            parts.append(f"Backup: {backup['timestamp']}")
        self.auto_status_lbl.config(text="  •  ".join(parts), fg=GREEN if (inst or backup) else MUTED)

        self.vram_canvas.update_idletasks()
        w = max(self.vram_canvas.winfo_width(), 200)
        self.vram_canvas.delete("all")
        fill_w = min(w, int(w * (vram_pct / 100.0)))
        bar_color = RED if vram_pct >= 95 else (AMBER if vram_pct >= 80 else GREEN)
        self.vram_canvas.create_rectangle(0, 0, fill_w, 8, fill=bar_color, width=0)

        notes = {
            "Textures": "Biggest VRAM factor — keep moderate on 4GB GPUs.",
            "Upscaling": "Free FPS gain on RTX/modern GPUs without heavy blur.",
            "Shadows": "High shadows cost 15–25% FPS in most engines.",
            "Volumetric Fog / Clouds": "Heavy GPU effect; drop first if FPS dips.",
            "Ray Tracing": "Very expensive on entry/mid laptop GPUs.",
            "Anisotropic Filtering": "Sharpens textures at almost 0 FPS cost.",
            "Motion Blur": "Off improves visual clarity while panning.",
            "Frame Rate Cap": "Steadies thermals and laptop fan noise.",
        }
        for row in self.tree.get_children():
            self.tree.delete(row)
        for k, v in rec["settings"].items():
            self.tree.insert("", "end", values=(k, v, notes.get(k, "")))

        g_score, vram, has_dlss = match_gpu(self.specs["gpu"], self.specs["vram_gb"])
        c_score = match_cpu(self.specs["cpu"])
        self.spec_details_lbl.config(
            text=(
                f"OS:           {self.specs['os']}\n"
                f"CPU:          {self.specs['cpu']}  (score: {c_score})\n"
                f"GPU:          {self.specs['gpu']}  (score: {g_score})\n"
                f"VRAM:         {vram} GB\n"
                f"DLSS Support: {'Yes' if has_dlss else 'No (use FSR or resolution scale)'}\n"
                f"RAM:          {self.specs['ram_gb']} GB\n"
                f"Power State:  {'AC Plugged In' if self.specs['on_ac'] else 'Battery (throttled)'}\n"
                f"Free Disk:    {self.specs['disk_free_gb']} GB\n"
            )
        )

    # ---------- Phase 2: FPS Calibration & Live Telemetry ----------

    def _save_calibration(self):
        raw = self.cal_fps_var.get().strip()
        try:
            actual = float(raw)
            if actual < 5 or actual > 600:
                raise ValueError("Out of range")
        except Exception:
            messagebox.showwarning("Invalid FPS", "Enter a realistic average FPS number (e.g. 52).")
            return

        base_rec = recommend(self.specs, self.game_var.get(), mode=self.mode_var.get(), res=self.res_var.get(), calibration_factor=1.0)
        est_mid = max(float(base_rec.get("estimated_mid_fps", 60)), 1.0)
        new_factor = max(0.5, min(2.0, actual / est_mid))
        self.calibration_factor = round(new_factor, 2)
        self.user_cfg["fps_calibration"] = self.calibration_factor
        save_user_config(self.user_cfg)
        self.refresh_recommendation()
        messagebox.showinfo(
            "Calibration Saved",
            f"Calibrated RigTune to {self.calibration_factor:.2f}x based on your {actual:.0f} FPS result in {base_rec['game']}.\n"
            f"Future estimates across all games now reflect your PC's real cooling and wattage."
        )

    def _reset_calibration(self):
        self.calibration_factor = 1.0
        self.cal_fps_var.set("")
        self.user_cfg["fps_calibration"] = 1.0
        save_user_config(self.user_cfg)
        self.refresh_recommendation()

    def _toggle_telemetry(self):
        if self.telemetry_running:
            self.telemetry_running = False
            if self.telemetry_job:
                try:
                    self.after_cancel(self.telemetry_job)
                except Exception:
                    pass
                self.telemetry_job = None
            self.tel_toggle_btn.config(text="▶ Start Live Monitor (2s)")
        else:
            self.telemetry_running = True
            self.tel_toggle_btn.config(text="■ Stop Live Monitor")
            self._poll_telemetry()

    def _poll_telemetry(self):
        if not self.telemetry_running:
            return
        self._refresh_telemetry_once()
        self.telemetry_job = self.after(2000, self._poll_telemetry)

    def _refresh_telemetry_once(self):
        snap = get_telemetry_snapshot()
        gpu = snap["gpu"]
        ram = snap["ram"]

        if gpu.get("available"):
            t_color = RED if gpu["thermal_level"] == "hot" else (AMBER if gpu["thermal_level"] == "warm" else GREEN)
            self.tel_temp_val.config(text=f"{gpu['temp_c']} °C", fg=t_color)
            self.tel_temp_sub.config(text=gpu["thermal_status"], fg=t_color)
            self.tel_util_val.config(text=f"{gpu['util_pct']}%")
            self.tel_util_sub.config(text=gpu["name"][:24])
            self.tel_vram_val.config(text=f"{gpu['vram_used_mb']}/{gpu['vram_total_mb']} MB")
            self.tel_vram_sub.config(text=f"{gpu['vram_pct']}% used", fg=RED if gpu["vram_pct"] >= 90 else (AMBER if gpu["vram_pct"] >= 75 else GREEN))
            self.tel_pwr_val.config(text=f"{gpu['power_w']} W")
            self.tel_pwr_sub.config(text=f"{gpu['core_mhz']} / {gpu['mem_mhz']} MHz")
            self.tel_banner_lbl.config(
                text=f"Live NVIDIA telemetry active — {gpu['name']} ({gpu['thermal_status']}).",
                fg=t_color,
            )
        else:
            self.tel_temp_val.config(text="N/A", fg=MUTED)
            self.tel_temp_sub.config(text="No NVIDIA GPU found", fg=MUTED)
            self.tel_util_val.config(text="N/A", fg=MUTED)
            self.tel_util_sub.config(text="nvidia-smi unavailable")
            self.tel_vram_val.config(text="N/A", fg=MUTED)
            self.tel_vram_sub.config(text="Use Specs tab override")
            self.tel_pwr_val.config(text="N/A", fg=MUTED)
            self.tel_pwr_sub.config(text="NVIDIA-only readout")
            self.tel_banner_lbl.config(
                text="No NVIDIA GPU / nvidia-smi detected on this system — showing live System RAM telemetry.",
                fg=AMBER,
            )

        self.tel_ram_lbl.config(text=f"{ram['used_gb']} / {ram['total_gb']} GB ({ram['pct']}%)")
        self.tel_ram_canvas.update_idletasks()
        rw = max(self.tel_ram_canvas.winfo_width(), 200)
        self.tel_ram_canvas.delete("all")
        rc = RED if ram["pct"] >= 90 else (AMBER if ram["pct"] >= 75 else ACCENT)
        self.tel_ram_canvas.create_rectangle(0, 0, min(rw, int(rw * (ram["pct"] / 100.0))), 10, fill=rc, width=0)

    def refresh_checklist(self):
        done = sum(1 for v in self.check_vars.values() if v.get())
        self.chk_score_lbl.config(text=f"{done} / {len(CHECKLIST_ITEMS)} done")

    def _reset_checklist(self):
        for v in self.check_vars.values():
            v.set(False)
        self.refresh_checklist()

    def _refresh_procs(self):
        for row in self.proc_tree.get_children():
            self.proc_tree.delete(row)
        for name, mb in get_top_ram_processes(12):
            self.proc_tree.insert("", "end", values=(name, f"{mb:,} MB"))

    def _close_selected_proc(self):
        sel = self.proc_tree.selection()
        if not sel:
            return
        name = str(self.proc_tree.item(sel[0], "values")[0])
        if platform.system() != "Windows":
            messagebox.showinfo("Windows Only", f"Closing '{name}' automatically is enabled on Windows.")
            return
        if not messagebox.askyesno("Close Process", f"Close all '{name}.exe' processes to free RAM before gaming?\n(Unsaved work in that app may be lost.)"):
            return
        try:
            subprocess.check_call(["taskkill", "/IM", f"{name}.exe", "/F"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.power_status_lbl.config(text=f"Closed {name}.exe to free RAM.", fg=GREEN)
            self._refresh_procs()
        except Exception as exc:
            messagebox.showerror("Could Not Close", f"Failed to close {name}.exe:\n{exc}")

    def _activate_power_plan(self):
        ok, prev_guid, msg = activate_high_performance_plan()
        if prev_guid:
            self.prev_power_guid = prev_guid
        self.boost_active = ok
        self.power_status_lbl.config(text=f"Boost Session: {msg}", fg=GREEN if ok else AMBER)

    def _restore_power_plan(self):
        if not self.prev_power_guid:
            self.power_status_lbl.config(text="Boost Session: No saved previous power plan to restore.", fg=AMBER)
            return
        ok, msg = set_power_plan_guid(self.prev_power_guid)
        if ok:
            self.boost_active = False
        self.power_status_lbl.config(text=f"Boost Session: {msg}", fg=GREEN if ok else AMBER)

    def _copy_summary(self):
        rec = self.last_rec
        lines = [
            f"{rec['game']} — Recommended Settings ({rec['mode']}, {rec['resolution']})",
            f"Rig: {self.specs['cpu']} | {self.specs['gpu']} ({self.specs['vram_gb']}GB) | {self.specs['ram_gb']}GB RAM",
            f"Est. FPS: {rec['estimated_fps']} | Est. VRAM: {rec['estimated_vram']}",
            "",
        ]
        for k, v in rec["settings"].items():
            lines.append(f"- {k}: {v}")
        self.clipboard_clear()
        self.clipboard_append("\n".join(lines))
        messagebox.showinfo("Copied", "Graphics settings summary copied to clipboard!")

    def _export_ps1(self):
        rec = self.last_rec
        default_name = f"prelaunch_{self.game_var.get()}.ps1"
        path = filedialog.asksaveasfilename(defaultextension=".ps1", initialfile=default_name, filetypes=[("PowerShell Script", "*.ps1")])
        if not path:
            return
        script = f"""# RigTune Pre-Launch Script — {rec['game']} ({rec['mode']}, {rec['resolution']})
Write-Host "=== RigTune Pre-Launch Check ===" -ForegroundColor Cyan

$battery = Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue
if ($battery) {{
  if ($battery.BatteryStatus -eq 2) {{ Write-Host "[OK] Plugged into AC power." -ForegroundColor Green }}
  else {{ Write-Host "[WARN] Running on BATTERY! Plug in AC charger." -ForegroundColor Yellow }}
}}

$highPerf = powercfg -list | Select-String -Pattern "High performance"
if ($highPerf) {{
  $guid = ($highPerf -split "\\s+")[3]
  powercfg -setactive $guid
  Write-Host "[OK] High Performance power plan enabled." -ForegroundColor Green
}}

Write-Host "Recommended Settings for {rec['game']}:" -ForegroundColor Cyan
Write-Host "  Est. FPS: {rec['estimated_fps']} | VRAM: {rec['estimated_vram']}"
Write-Host "  Textures: {rec['settings']['Textures']} | Upscaling: {rec['settings']['Upscaling']}"
Write-Host "  Shadows:  {rec['settings']['Shadows']} | Volumetrics: {rec['settings']['Volumetric Fog / Clouds']}"
"""
        with open(path, "w", encoding="utf-8") as f:
            f.write(script)
        messagebox.showinfo("Exported", f"Saved pre-launch script to:\n{path}")


def main():
    demo = "--demo-tuf" in sys.argv
    app = RigTuneApp(demo_tuf=demo)
    app.mainloop()


if __name__ == "__main__":
    main()
