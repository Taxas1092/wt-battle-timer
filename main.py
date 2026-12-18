"""WT Battle Timer — учёт времени в боях War Thunder по пяти профилям."""
from __future__ import annotations
import json, os, sys, threading, time
import ctypes
from pathlib import Path
from typing import Any
import tkinter as tk
import requests, pystray
from PIL import Image, ImageDraw

POLL_SECONDS = 1.5
API_URL = "http://localhost:8111/mission.json"
MAP_INFO_URL = "http://localhost:8111/map_info.json"
PROFILE_COUNT = 5
DEFAULT_SETTINGS = {
    "auto_reset_enabled": True,
    "auto_reset_hours": 24,
    "reset_today_on_start": False,
}


def set_windows_app_id() -> None:
    """Keep the taskbar from grouping the Tk window under a generic icon."""
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("WTBattleTimer.Desktop.1")
        except (AttributeError, OSError):
            pass

def application_dir() -> Path:
    return Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent

def user_data_path() -> Path:
    """Store mutable profile data outside the application installation folder."""
    appdata = os.environ.get("APPDATA")
    base_dir = Path(appdata) if appdata else application_dir()
    return base_dir / "WT Battle Timer" / "wt_timer_data.json"

def resource_path(name: str) -> Path:
    return Path(getattr(sys, "_MEIPASS", application_dir())) / name


def autostart_file() -> Path:
    """The per-user Startup folder entry; no administrator rights are needed."""
    appdata = Path(os.environ.get("APPDATA", ""))
    return appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "WT Battle Timer.vbs"

class Tooltip:
    def __init__(self, widget: tk.Widget, getter: Any) -> None:
        self.widget, self.getter, self.window = widget, getter, None
        widget.bind("<Enter>", self.show, add=True); widget.bind("<Leave>", self.hide, add=True)
    def show(self, _event: Any = None) -> None:
        text = self.getter()
        if not text: return
        self.window = tk.Toplevel(self.widget); self.window.wm_overrideredirect(True)
        self.window.wm_geometry(f"+{self.widget.winfo_rootx()+self.widget.winfo_width()+8}+{self.widget.winfo_rooty()+4}")
        tk.Label(self.window, text=text, bg="#303642", fg="white", padx=8, pady=4, font=("Segoe UI", 9)).pack()
    def hide(self, _event: Any = None) -> None:
        if self.window: self.window.destroy(); self.window = None

class BattleTimer:
    def __init__(self) -> None:
        set_windows_app_id()
        self.start_minimized_to_tray = "--minimized-to-tray" in sys.argv
        self.data_path = user_data_path()
        self.legacy_data_path = application_dir() / "wt_timer_data.json"
        self._migrate_legacy_data = False
        self.lock = threading.Lock(); self.running = self.paused = self.closing = False
        self.show_requested = threading.Event(); self.last_tick = time.monotonic(); self.active_profile = 0
        self.settings: dict[str, Any] = self._new_settings()
        self._data_needs_save = False
        self.profiles = self._load_data()
        if self._apply_today_reset_rules_on_start() or self._migrate_legacy_data or self._data_needs_save:
            self._save_data()
        self.root = tk.Tk(); self.root.title("WT Battle Timer"); self.root.geometry("430x285"); self.root.resizable(False, False); self.root.configure(bg="#181a1f")
        icon = resource_path("icon.ico")
        if icon.exists(): self.root.iconbitmap(default=str(icon))
        self.root.protocol("WM_DELETE_WINDOW", self.hide_window)
        if self.start_minimized_to_tray: self.root.withdraw()
        self.status_var, self.profile_var = tk.StringVar(value="Ожидание боя…"), tk.StringVar()
        self.total_var, self.today_var, self.pause_var = tk.StringVar(value="00:00:00"), tk.StringVar(), tk.StringVar(value="Пауза")
        self.profile_popup: tk.Toplevel | None = None; self.settings_popup: tk.Toplevel | None = None; self._build_ui()
        self.tray_icon = self._create_tray_icon()
        self._refresh_autostart_entry()
        threading.Thread(target=self.tray_icon.run, daemon=True).start(); threading.Thread(target=self._poll_api, daemon=True).start()
        self.root.after(150, self._refresh_ui)

    @staticmethod
    def _new_profiles() -> list[dict[str, Any]]:
        return [{"name": f"Профиль {i}", "total_seconds": 0.0, "today_seconds": 0.0} for i in range(1, 6)]
    @staticmethod
    def _new_settings() -> dict[str, Any]:
        return {**DEFAULT_SETTINGS, "last_today_reset": time.time()}
    @staticmethod
    def _normalize_settings(saved: Any) -> dict[str, Any]:
        result = BattleTimer._new_settings()
        if not isinstance(saved, dict):
            return result
        result["auto_reset_enabled"] = bool(saved.get("auto_reset_enabled", result["auto_reset_enabled"]))
        result["reset_today_on_start"] = bool(saved.get("reset_today_on_start", result["reset_today_on_start"]))
        try: result["auto_reset_hours"] = min(8760, max(1, int(saved.get("auto_reset_hours", result["auto_reset_hours"]))))
        except (TypeError, ValueError): pass
        try: result["last_today_reset"] = max(0.0, float(saved.get("last_today_reset", result["last_today_reset"])))
        except (TypeError, ValueError): pass
        return result
    def _load_data(self) -> list[dict[str, Any]]:
        result = self._new_profiles()
        source_path = self.data_path
        if not source_path.is_file() and self.legacy_data_path.is_file():
            source_path = self.legacy_data_path
            self._migrate_legacy_data = True
        try:
            with source_path.open(encoding="utf-8") as file: data = json.load(file)
            if isinstance(data.get("profiles"), list):
                for i, saved in enumerate(data["profiles"][:5]):
                    if isinstance(saved, dict):
                        result[i] = {"name": str(saved.get("name", result[i]["name"])).strip() or result[i]["name"], "total_seconds": max(0, float(saved.get("total_seconds", 0))), "today_seconds": max(0, float(saved.get("today_seconds", 0)))}
                self.active_profile = min(max(int(data.get("active_profile", 0)), 0), 4)
                self.settings = self._normalize_settings(data.get("settings"))
                self._data_needs_save = not isinstance(data.get("settings"), dict)
            else:
                # Version 1.0 only had one counter. It represents already
                # accumulated battle time, so preserve it in both new views.
                old_seconds = max(0, float(data.get("today_seconds", 0)))
                result[0]["today_seconds"] = old_seconds
                result[0]["total_seconds"] = old_seconds
                self._data_needs_save = True
        except (OSError, ValueError, TypeError, json.JSONDecodeError): pass
        return result
    def _save_data(self) -> None:
        with self.lock: payload = {"version": 3, "profiles": self.profiles, "active_profile": self.active_profile, "settings": self.settings}
        tmp = self.data_path.with_suffix(".tmp")
        try:
            self.data_path.parent.mkdir(parents=True, exist_ok=True)
            with tmp.open("w", encoding="utf-8") as file: json.dump(payload, file, ensure_ascii=False, indent=2)
            os.replace(tmp, self.data_path)
        except OSError:
            try: tmp.unlink(missing_ok=True)
            except OSError: pass
    def _build_ui(self) -> None:
        outer = tk.Frame(self.root, bg="#181a1f", padx=16, pady=13); outer.pack(expand=True, fill="both")
        header = tk.Frame(outer, bg="#181a1f"); header.pack(fill="x")
        self.settings_button = tk.Button(header, text="⚙", command=self.show_settings, font=("Segoe UI Symbol", 13, "bold"),
                                         fg="#d7deea", bg="#2b3340", activeforeground="white", activebackground="#3d4b60",
                                         relief="flat", bd=0, cursor="hand2", padx=8, pady=2)
        self.settings_button.pack(side="left")
        Tooltip(self.settings_button, lambda: "Настройки")
        tk.Button(header, text="☰  Профили", command=self.show_profiles, font=("Segoe UI", 9, "bold"),
                  fg="#cdd5e1", bg="#242a34", activeforeground="white", activebackground="#394150",
                  bd=0, cursor="hand2", padx=9, pady=5).pack(side="left", padx=(6,0))
        tk.Label(header, text="WT BATTLE TIMER", font=("Segoe UI", 10, "bold"), fg="#9aa4b2", bg="#181a1f").pack(side="right", pady=5)
        content = tk.Frame(outer, bg="#181a1f"); content.pack(expand=True, fill="both")
        self.profile_label = tk.Label(content, textvariable=self.profile_var, font=("Segoe UI", 14, "bold"), fg="#65d6a6", bg="#181a1f", cursor="hand2")
        self.profile_label.pack(pady=(6,0)); self.profile_label.bind("<Double-Button-1>", self.begin_rename)
        self.profile_edit_var = tk.StringVar()
        self.name_editor = tk.Entry(content, textvariable=self.profile_edit_var, font=("Segoe UI", 13, "bold"), justify="center", width=22, bd=0, fg="#65d6a6", bg="#242a34", insertbackground="white")
        self.name_editor.bind("<Return>", self.finish_rename); self.name_editor.bind("<FocusOut>", self.finish_rename)
        tk.Label(content, text="ОБЩЕЕ ВРЕМЯ", font=("Segoe UI",8,"bold"), fg="#9aa4b2", bg="#181a1f").pack(pady=(2,0))
        tk.Label(content, textvariable=self.total_var, font=("Consolas", 39, "bold"), fg="#f5f7fa", bg="#181a1f").pack(pady=(0,0))
        tk.Label(content, textvariable=self.status_var, font=("Segoe UI",10), fg="#65d6a6", bg="#181a1f").pack(pady=(0,0))
        tk.Label(content, textvariable=self.today_var, font=("Segoe UI",15,"bold"), fg="#c6ceda", bg="#181a1f").pack(pady=(4,5))
        style={"font":("Segoe UI",8,"bold"),"fg":"white","bd":0,"activeforeground":"white","cursor":"hand2","pady":6,"padx":7}; buttons=tk.Frame(content,bg="#181a1f"); buttons.pack()
        tk.Button(buttons,text="↻  Сброс общего",command=self.reset_total,bg="#3b4352",activebackground="#556177",**style).pack(side="left",padx=(0,4))
        tk.Button(buttons,text="☼  Сброс сегодня",command=self.reset_today,bg="#3b4352",activebackground="#556177",**style).pack(side="left",padx=4)
        tk.Button(buttons,textvariable=self.pause_var,command=self.toggle_pause,bg="#2563a9",activebackground="#3177c5",**style).pack(side="left",padx=(4,0))
    def show_settings(self) -> None:
        if self.settings_popup and self.settings_popup.winfo_exists():
            self.close_settings(); return
        popup = self.settings_popup = tk.Toplevel(self.root)
        popup.title("Настройки — WT Battle Timer"); popup.configure(bg="#181a1f"); popup.resizable(False, False)
        popup.transient(self.root); popup.protocol("WM_DELETE_WINDOW", self.close_settings)
        popup.geometry(f"380x365+{self.root.winfo_rootx()+12}+{self.root.winfo_rooty()+38}")
        body = tk.Frame(popup, bg="#181a1f", padx=14, pady=13); body.pack(fill="both", expand=True)
        heading = tk.Frame(body, bg="#242a34", padx=12, pady=9); heading.pack(fill="x", pady=(0,9))
        tk.Label(heading, text="⚙  НАСТРОЙКИ", font=("Segoe UI", 11, "bold"), fg="#e7ecf4", bg="#242a34").pack(anchor="w")
        tk.Label(heading, text="Запуск и правила для счётчика «Сегодня»", font=("Segoe UI", 8), fg="#aeb8c7", bg="#242a34").pack(anchor="w", pady=(2,0))
        self.autostart_var = tk.BooleanVar(value=self.is_autostart_enabled())
        self.reset_on_start_var = tk.BooleanVar(value=bool(self.settings["reset_today_on_start"]))
        self.auto_reset_var = tk.BooleanVar(value=bool(self.settings["auto_reset_enabled"]))
        self.auto_reset_hours_var = tk.StringVar(value=str(self.settings["auto_reset_hours"]))
        self.setting_toggle_buttons: list[tuple[tk.Button, tk.BooleanVar]] = []
        def setting_row(parent: tk.Widget, title: str, description: str, variable: tk.BooleanVar, command: Any = None) -> None:
            row = tk.Frame(parent, bg="#20242c", padx=11, pady=7); row.pack(fill="x", pady=(0,5))
            text = tk.Frame(row, bg="#20242c"); text.pack(side="left", fill="x", expand=True)
            tk.Label(text, text=title, font=("Segoe UI", 9, "bold"), fg="#edf1f7", bg="#20242c").pack(anchor="w")
            tk.Label(text, text=description, font=("Segoe UI", 8), fg="#aeb8c7", bg="#20242c").pack(anchor="w", pady=(1,0))
            def toggle() -> None:
                variable.set(not variable.get())
                if command: command()
                else: self._refresh_setting_toggle_buttons()
            button = tk.Button(row, command=toggle, font=("Segoe UI", 8, "bold"), fg="white", activeforeground="white",
                               relief="flat", bd=0, cursor="hand2", padx=8, pady=4)
            button.pack(side="right", padx=(8,0))
            self.setting_toggle_buttons.append((button, variable))
        setting_row(body, "Автозагрузка Windows", "Запускать программу скрыто в трее", self.autostart_var)
        setting_row(body, "Автосброс «Сегодня»", "Сбрасывать все профили по заданному интервалу", self.auto_reset_var, self._update_auto_reset_controls)
        interval = tk.Frame(body, bg="#20242c", padx=11, pady=7); interval.pack(fill="x", pady=(0,5))
        tk.Label(interval, text="Интервал автосброса", font=("Segoe UI", 9, "bold"), fg="#edf1f7", bg="#20242c").pack(side="left")
        self.auto_reset_spinbox = tk.Spinbox(interval, from_=1, to=8760, width=6, textvariable=self.auto_reset_hours_var,
                                             font=("Segoe UI", 9), justify="center", bd=0, bg="#303846", fg="white",
                                             buttonbackground="#303846", insertbackground="white")
        self.auto_reset_spinbox.pack(side="right", padx=(4,0))
        tk.Label(interval, text="часов", font=("Segoe UI", 8), fg="#aeb8c7", bg="#20242c").pack(side="right")
        setting_row(body, "Сбрасывать при запуске", "Обнулять «Сегодня» при каждом запуске", self.reset_on_start_var)
        footer = tk.Frame(body, bg="#181a1f"); footer.pack(fill="x", pady=(3,0))
        tk.Button(footer, text="Отмена", command=self.close_settings, font=("Segoe UI", 9), fg="#d7deea", bg="#303846",
                  activeforeground="white", activebackground="#414c5e", bd=0, cursor="hand2", padx=13, pady=5).pack(side="right")
        tk.Button(footer, text="Сохранить", command=self.save_settings, font=("Segoe UI", 9, "bold"), fg="white", bg="#2563a9",
                  activeforeground="white", activebackground="#3177c5", bd=0, cursor="hand2", padx=13, pady=5).pack(side="right", padx=(0,6))
        self._update_auto_reset_controls()
        popup.focus_set()
    def close_settings(self) -> None:
        if self.settings_popup and self.settings_popup.winfo_exists(): self.settings_popup.destroy()
        self.settings_popup = None
    def _update_auto_reset_controls(self) -> None:
        if hasattr(self, "auto_reset_spinbox"):
            self.auto_reset_spinbox.configure(state="normal" if self.auto_reset_var.get() else "disabled")
        self._refresh_setting_toggle_buttons()
    def _refresh_setting_toggle_buttons(self) -> None:
        for button, variable in getattr(self, "setting_toggle_buttons", []):
            enabled = variable.get()
            button.configure(text="●  ВКЛ" if enabled else "○  ВЫКЛ", bg="#237b59" if enabled else "#3b4352", activebackground="#2d9a70" if enabled else "#556177")
    def save_settings(self) -> None:
        try: hours = min(8760, max(1, int(self.auto_reset_hours_var.get())))
        except (TypeError, ValueError):
            hours = int(DEFAULT_SETTINGS["auto_reset_hours"])
        with self.lock:
            was_enabled = bool(self.settings["auto_reset_enabled"])
            self.settings["auto_reset_enabled"] = self.auto_reset_var.get()
            self.settings["auto_reset_hours"] = hours
            self.settings["reset_today_on_start"] = self.reset_on_start_var.get()
            if self.settings["auto_reset_enabled"] and not was_enabled:
                self.settings["last_today_reset"] = time.time()
        self._set_autostart_enabled(self.autostart_var.get())
        self._save_data(); self.close_settings()
    def _reset_all_today_locked(self, now: float) -> None:
        for profile in self.profiles: profile["today_seconds"] = 0.0
        self.settings["last_today_reset"] = now
    def _apply_today_reset_rules_on_start(self) -> bool:
        now = time.time()
        if self.settings["reset_today_on_start"]:
            self._reset_all_today_locked(now); return True
        if self.settings["auto_reset_enabled"] and now - self.settings["last_today_reset"] >= self.settings["auto_reset_hours"] * 3600:
            self._reset_all_today_locked(now); return True
        return False
    def _apply_scheduled_today_reset_locked(self, now: float) -> bool:
        if self.settings["auto_reset_enabled"] and now - self.settings["last_today_reset"] >= self.settings["auto_reset_hours"] * 3600:
            self._reset_all_today_locked(now); return True
        return False
    def show_profiles(self) -> None:
        if self.profile_popup and self.profile_popup.winfo_exists(): self.profile_popup.destroy(); self.profile_popup = None; return
        popup = self.profile_popup = tk.Toplevel(self.root); popup.overrideredirect(True); popup.configure(bg="#242a34"); popup.attributes("-topmost", True)
        popup.geometry(f"260x{PROFILE_COUNT * 38 + 12}+{self.root.winfo_rootx()+16}+{self.root.winfo_rooty()+47}")
        for index, profile in enumerate(self.profiles):
            name = profile["name"][:28]
            tk.Button(popup, text=f"{index + 1}   {name}", anchor="w", command=lambda i=index: self.select_profile(i),
                      font=("Segoe UI", 10, "bold" if index == self.active_profile else "normal"), fg="white", bg="#2563a9" if index == self.active_profile else "#303846",
                      activeforeground="white", activebackground="#3c82c8", bd=0, cursor="hand2", padx=13, pady=7).pack(fill="x", padx=6, pady=(6 if index == 0 else 0, 0))
        # Do not close on FocusOut: clicking the toggle button first moves the
        # focus away, otherwise the same click immediately reopens the menu.
        popup.focus_force()
    def close_profiles(self) -> None:
        if self.profile_popup and self.profile_popup.winfo_exists(): self.profile_popup.destroy()
        self.profile_popup = None
    def begin_rename(self, _event: Any = None) -> None:
        self.profile_edit_var.set(self.profiles[self.active_profile]["name"]); self.profile_label.pack_forget(); self.name_editor.pack(pady=(8,0)); self.name_editor.focus_set(); self.name_editor.select_range(0, "end")
    def finish_rename(self, _event: Any = None) -> None:
        if not self.name_editor.winfo_ismapped(): return
        name = self.profile_edit_var.get().strip()
        if name:
            with self.lock: self.profiles[self.active_profile]["name"] = name[:40]
            self._save_data()
        self.name_editor.pack_forget(); self.profile_label.pack(pady=(8,0))
    @staticmethod
    def _format_time(value: float) -> str:
        h, rest = divmod(max(0,int(value)),3600); m,s=divmod(rest,60); return f"{h:02d}:{m:02d}:{s:02d}"
    def _poll_api(self) -> None:
        while not self.closing:
            active=False
            try:
                mission=requests.get(API_URL,timeout=1)
                if mission.ok and mission.json().get("status")=="running":
                    mapinfo=requests.get(MAP_INFO_URL,timeout=1); active=mapinfo.ok and mapinfo.json().get("valid") is True
            except (requests.RequestException,ValueError): pass
            with self.lock: self.running=active
            for _ in range(15):
                if self.closing:return
                time.sleep(.1)
    def _refresh_ui(self) -> None:
        if self.show_requested.is_set(): self.show_requested.clear(); self._show_window()
        if self.closing: self.root.destroy(); return
        now=time.monotonic(); save=False
        with self.lock:
            if self._apply_scheduled_today_reset_locked(time.time()): save=True
            elapsed=now-self.last_tick; self.last_tick=now; p=self.profiles[self.active_profile]
            if self.running and not self.paused: p["total_seconds"]+=elapsed; p["today_seconds"]+=elapsed; save=True
            i=self.active_profile; name,total,today=p["name"],p["total_seconds"],p["today_seconds"]; running,paused=self.running,self.paused
        if save:self._save_data()
        if not self.name_editor.winfo_ismapped(): self.profile_var.set(name)
        self.total_var.set(self._format_time(total)); self.today_var.set(f"Сегодня: {self._format_time(today)}"); self.pause_var.set("▶  Продолжить" if paused else "⏸  Пауза")
        self.status_var.set("На паузе" if paused else "В бою" if running else "Ожидание боя…")
        self.root.after(150,self._refresh_ui)
    def select_profile(self,index:int)->None:
        with self.lock:self.active_profile=index;self.last_tick=time.monotonic()
        self.close_profiles()
        self._save_data()
    def reset_total(self)->None:
        with self.lock:
            self.profiles[self.active_profile]["total_seconds"]=0.0
            self.last_tick=time.monotonic()
        self._save_data()
    def reset_today(self)->None:
        with self.lock:
            self.profiles[self.active_profile]["today_seconds"]=0.0
            self.last_tick=time.monotonic()
        self._save_data()
    def toggle_pause(self)->None:
        with self.lock:self.paused=not self.paused
    def _create_tray_icon(self)->pystray.Icon:
        icon=resource_path("icon.ico")
        if icon.exists():
            with Image.open(icon) as source:image=source.convert("RGBA")
        else:
            image=Image.new("RGB",(64,64),"#181a1f");d=ImageDraw.Draw(image);d.ellipse((7,7,57,57),outline="#65d6a6",width=5);d.line((32,15,32,33),fill="#f5f7fa",width=4);d.line((32,33,44,40),fill="#f5f7fa",width=4)
        return pystray.Icon("WTBattleTimer", image, "WT Battle Timer", pystray.Menu(
            pystray.MenuItem("Показать", self.show_window, default=True),
            pystray.MenuItem("Автозагрузка", self.toggle_autostart,
                             checked=lambda _item: self.is_autostart_enabled()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Выход", self.quit_application),
        ))
    @staticmethod
    def is_autostart_enabled() -> bool:
        return autostart_file().is_file()
    @staticmethod
    def _autostart_script() -> str:
        executable = Path(sys.executable if getattr(sys, "frozen", False)
                          else application_dir() / "WT Battle Timer.exe")
        command = str(executable).replace('"', '""')
        return (
            'Set shell = CreateObject("WScript.Shell")\r\n'
            f'shell.Run Chr(34) & "{command}" & Chr(34) & " --minimized-to-tray", 0, False\r\n'
        )
    def _write_autostart_entry(self) -> None:
        entry = autostart_file()
        entry.parent.mkdir(parents=True, exist_ok=True)
        entry.write_text(self._autostart_script(), encoding="utf-8")
    def _refresh_autostart_entry(self) -> None:
        """Update an enabled entry so upgrades gain the tray-only flag."""
        entry = autostart_file()
        if not entry.is_file(): return
        try: self._write_autostart_entry()
        except OSError: pass
    def toggle_autostart(self, _icon: Any = None, _item: Any = None) -> None:
        self._set_autostart_enabled(not self.is_autostart_enabled())
    def _set_autostart_enabled(self, enabled: bool) -> None:
        entry = autostart_file()
        try:
            if enabled:
                # The VBS launcher keeps the app out of view until the user
                # chooses “Показать” from the tray menu.
                self._write_autostart_entry()
            elif entry.exists(): entry.unlink()
        except OSError:
            return
        if hasattr(self, "autostart_var"): self.autostart_var.set(self.is_autostart_enabled())
        if hasattr(self, "tray_icon"): self.tray_icon.update_menu()
    def hide_window(self)->None:self.root.withdraw()
    def show_window(self,_icon:Any=None,_item:Any=None)->None:self.show_requested.set()
    def _show_window(self)->None:self.root.deiconify();self.root.lift();self.root.focus_force()
    def quit_application(self,_icon:Any=None,_item:Any=None)->None:
        if not self.closing:self.closing=True;self._save_data();self.tray_icon.stop()
    def run(self)->None:self.root.mainloop()

if __name__=="__main__": BattleTimer().run()
