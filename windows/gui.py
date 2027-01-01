"""Dual-theme CustomTkinter visual editor & system tray app for Haneul Deck (하늘덱)."""

from __future__ import annotations

import base64
import ctypes
import io
import sys
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import colorchooser, filedialog, messagebox
from typing import Any, Dict, List, Optional, Tuple

import customtkinter as ctk
import qrcode
from PIL import Image, ImageDraw, ImageTk

try:
    import pystray  # type: ignore
except ImportError:
    pystray = None  # type: ignore

from config_store import ConfigStore
from engine import DeckEngine, IS_WINDOWS
from presets import (
    ACTION_PAYLOAD_HINTS,
    ACTION_PAYLOAD_PRESETS,
    ACTION_TYPE_LABELS,
    APP_DISPLAY_NAME,
    APP_VERSION,
    DEFAULT_HTTP_PORT,
    DEFAULT_UDP_PORT,
    NEON_COLORS,
    QUICK_PAYLOAD_PRESETS,
    SF_SYMBOL_META,
    SF_SYMBOLS,
    SKY_LABELS,
    UI_APPEARANCE_LABELS,
    VALID_SKY_MODES,
    resolve_sky_tone,
)
from server import HaneulDeckServer, get_all_lan_ips, get_primary_lan_ip, resource_path
from scr01 import connect_and_launch_scr01, open_scr01_wifi_settings
from updater import check_for_update, download_and_launch_updater

STARTUP_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
STARTUP_REG_NAME = "HaneulDeck"

ACTION_LABEL_TO_KEY = {v: k for k, v in ACTION_TYPE_LABELS.items()}
SKY_LABEL_TO_KEY = {v: k for k, v in SKY_LABELS.items()}
UI_APPEARANCE_LABEL_TO_KEY = {v: k for k, v in UI_APPEARANCE_LABELS.items()}


def _is_windows_dark_mode() -> bool:
    if not IS_WINDOWS:
        return False
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
            0,
            winreg.KEY_READ,
        ) as key:
            val, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return int(val) == 0
    except Exception:
        return False


def _decode_data_uri_image(data_uri: str, size: int = 40) -> Optional[ctk.CTkImage]:
    if not data_uri.startswith("data:image/"):
        return None
    try:
        _, b64 = data_uri.split(",", 1)
        raw = base64.b64decode(b64)
        img = Image.open(io.BytesIO(raw)).convert("RGBA")
        img.thumbnail((size, size), Image.LANCZOS)
        return ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))
    except Exception:
        return None


def _hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _lerp_rgb(c1: Tuple[int, int, int], c2: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
    return (
        int(round(c1[0] + (c2[0] - c1[0]) * t)),
        int(round(c1[1] + (c2[1] - c1[1]) * t)),
        int(round(c1[2] + (c2[2] - c1[2]) * t)),
    )


def _render_sky_banner(sky_mode: str, width: int = 1280, height: int = 160) -> Image.Image:
    """Render a soft horizontal sky gradient strip with subtle glow inspired by Haneul Tabs."""
    tone = resolve_sky_tone(sky_mode)
    top = _hex_to_rgb(tone["top"])
    high = _hex_to_rgb(tone["high"])
    mid = _hex_to_rgb(tone["mid"])
    low = _hex_to_rgb(tone["low"])
    glow = _hex_to_rgb(tone["glow"])
    glow_amt = float(tone["glowAmount"])

    img = Image.new("RGB", (width, height))
    px = img.load()
    for y in range(height):
        v = y / max(1, height - 1)
        if v < 0.36:
            base = _lerp_rgb(top, high, v / 0.36)
        elif v < 0.72:
            base = _lerp_rgb(high, mid, (v - 0.36) / 0.36)
        else:
            base = _lerp_rgb(mid, low, (v - 0.72) / 0.28)
        for x in range(0, width, 4):
            u = x / max(1, width - 1)
            dx = (u - 0.72) * 1.6
            dy = (v - 1.05) * 1.3
            g = glow_amt * (2.71828 ** (-(dx * dx + dy * dy) * 3.2))
            rgb = _lerp_rgb(base, glow, max(0.0, min(1.0, g)))
            for k in range(4):
                if x + k < width:
                    px[x + k, y] = rgb
    return img


def _is_startup_enabled() -> bool:
    if not IS_WINDOWS:
        return False
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STARTUP_REG_PATH, 0, winreg.KEY_READ) as key:
            winreg.QueryValueEx(key, STARTUP_REG_NAME)
            return True
    except Exception:
        return False


def _set_startup_enabled(enable: bool) -> bool:
    if not IS_WINDOWS:
        return False
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STARTUP_REG_PATH, 0, winreg.KEY_SET_VALUE) as key:
            if enable:
                if getattr(sys, "frozen", False):
                    cmd = f'"{sys.executable}"'
                else:
                    script = str(Path(__file__).resolve().parent / "main.py")
                    cmd = f'"{sys.executable}" "{script}"'
                winreg.SetValueEx(key, STARTUP_REG_NAME, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, STARTUP_REG_NAME)
                except FileNotFoundError:
                    pass
        return True
    except Exception:
        return False


def _open_firewall_ports(http_port: int, udp_port: int, parent: Optional[Any] = None) -> None:
    if not IS_WINDOWS:
        messagebox.showinfo("안내", "방화벽 자동 허용은 Windows 11에서만 동작합니다.", parent=parent)
        return
    cmds = (
        f'netsh advfirewall firewall delete rule name="HaneulDeck TCP" >nul 2>&1 & '
        f'netsh advfirewall firewall delete rule name="HaneulDeck UDP" >nul 2>&1 & '
        f'netsh advfirewall firewall add rule name="HaneulDeck TCP" dir=in action=allow protocol=TCP localport={http_port} profile=private,public & '
        f'netsh advfirewall firewall add rule name="HaneulDeck UDP" dir=in action=allow protocol=UDP localport={udp_port} profile=private,public'
    )
    try:
        rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", "cmd.exe", f'/c "{cmds}"', None, 0)
        if rc > 32:
            messagebox.showinfo(
                "방화벽 허용 요청됨",
                f"관리자 권한 승인 창(UAC)에서 [예]를 눌러주세요.\nTCP {http_port}, UDP {udp_port} 포트가 허용됩니다.",
                parent=parent,
            )
        else:
            messagebox.showwarning("취소됨", "방화벽 규칙 추가가 취소되었거나 실패했습니다.", parent=parent)
    except Exception as exc:
        messagebox.showerror("오류", f"방화벽 규칙 추가 실패: {exc}", parent=parent)


def _theme_palette(theme: str, sky_mode: str, ui_appearance: str = "system") -> Dict[str, str]:
    """Return UI surface colors matching Look.cs (Haneul Tabs) or Cyber Neon."""
    if theme == "neon":
        return {
            "mode": "dark",
            "bg": "#080B16",
            "card": "#11172B",
            "card_border": "#223055",
            "bar": "#0E1428",
            "field": "#19223E",
            "hover": "#233058",
            "ink": "#F3F5FC",
            "ink_dim": "#9BA7C7",
            "active": "#00F5D4",
            "active_ink": "#070913",
            "slot_bg": "#141C35",
            "slot_border": "#273761",
            "accent": "#00BBF9",
            "danger": "#FF5C5C",
            "danger_hover": "#E04848",
        }

    tone = resolve_sky_tone(sky_mode)
    if ui_appearance == "dark":
        is_night = True
    elif ui_appearance == "light":
        is_night = False
    else:
        is_night = _is_windows_dark_mode() if IS_WINDOWS else (float(tone["night"]) > 0.5)

    if is_night:
        return {
            "mode": "dark",
            "bg": "#111A33",
            "card": "#1B2547",
            "card_border": "#334273",
            "bar": "#222D54",
            "field": "#26325C",
            "hover": "#314070",
            "ink": "#F3F5FC",
            "ink_dim": "#B5BEDB",
            "active": "#4C9BEA",
            "active_ink": "#FFFFFF",
            "slot_bg": "#232F57",
            "slot_border": "#3D4E85",
            "accent": "#4C9BEA",
            "danger": "#E4574F",
            "danger_hover": "#C94740",
        }
    return {
        "mode": "light",
        "bg": "#D9EAF8",
        "card": "#EEF5FC",
        "card_border": "#FFFFFF",
        "bar": "#F6FAFE",
        "field": "#FFFFFF",
        "hover": "#DCEAF7",
        "ink": "#111A33",
        "ink_dim": "#4A5673",
        "active": "#111A33",
        "active_ink": "#FFFFFF",
        "slot_bg": "#FFFFFF",
        "slot_border": "#D2E1F0",
        "accent": "#4C9BEA",
        "danger": "#D9423F",
        "danger_hover": "#BF3532",
    }


class HaneulDeckGUI:
    """Main CustomTkinter application window with tray icon and live WebSocket sync."""

    def __init__(
        self,
        store: ConfigStore,
        engine: DeckEngine,
        http_port: int = DEFAULT_HTTP_PORT,
        udp_port: int = DEFAULT_UDP_PORT,
    ) -> None:
        self.store = store
        self.engine = engine
        self.config_data: Dict[str, Any] = self.store.get()
        self.current_page_idx: int = 0
        self.selected_slot: int = 0
        self.client_count: int = 0
        self.tray_icon: Any = None
        self._quitting = False
        self._tray_hint_shown = False
        self._qr_window: Optional[ctk.CTkToplevel] = None
        self._scr01_window: Optional[ctk.CTkToplevel] = None
        self._update_window: Optional[ctk.CTkToplevel] = None
        self._sky_bg_image: Optional[ctk.CTkImage] = None
        self._grid_resize_after: Optional[str] = None
        self._recording_hotkey: bool = False
        self._hotkey_bind_id: Optional[str] = None
        self._symbol_buttons: Dict[str, ctk.CTkButton] = {}
        self._current_preset_map: Dict[str, Tuple[str, str]] = {}
        self._custom_icon: str = ""
        self._tile_images: List[ctk.CTkImage] = []

        ctk.set_default_color_theme("blue")
        self.root = ctk.CTk()
        self.root.title(f"{APP_DISPLAY_NAME} — Windows 11 컨트롤러")
        self.root.geometry("1260x790")
        self.root.minsize(1040, 680)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close_window)

        self._apply_window_icon()

        self.server = HaneulDeckServer(
            store=self.store,
            engine=self.engine,
            http_port=http_port,
            udp_port=udp_port,
            on_clients_changed=self._on_clients_changed_threadsafe,
            on_theme_changed=self._on_theme_changed_threadsafe,
            on_action_executed=self._on_action_executed_threadsafe,
            on_grid_changed=self._on_grid_changed_threadsafe,
        )
        self.server.start_background()

        self._build_ui()
        self._apply_theme_visuals()
        self._refresh_page_tabs()
        self._refresh_grid()
        self._load_slot_into_inspector(self.selected_slot)
        self._start_tray_icon()
        self.root.after(3500, self._background_update_check)

    def _apply_window_icon(self) -> None:
        ico_path = resource_path("assets/icon.ico")
        png_path = resource_path("assets/icon.png")
        try:
            if IS_WINDOWS and ico_path.exists():
                self.root.iconbitmap(str(ico_path))
            elif png_path.exists():
                img = Image.open(png_path).resize((64, 64))
                self._tk_icon = ImageTk.PhotoImage(img)
                self.root.iconphoto(True, self._tk_icon)
        except Exception:
            pass

    def _on_clients_changed_threadsafe(self, count: int) -> None:
        self.client_count = count
        if not self._quitting:
            self.root.after(0, self._update_status_badge)

    def _on_theme_changed_threadsafe(self, theme: str, haneul_sky: str) -> None:
        self.config_data["theme"] = theme
        self.config_data["haneulSky"] = haneul_sky
        if not self._quitting:
            self.root.after(0, self._apply_theme_visuals)

    def _on_action_executed_threadsafe(self, message: str, ok: bool) -> None:
        if not self._quitting:
            prefix = "✓ 실행됨:" if ok else "⚠ 실패:"
            self.root.after(0, lambda: self.toast_var.set(f"{prefix} {message}"))

    def _on_grid_changed_threadsafe(self, cols: int, rows: int) -> None:
        self.config_data["gridCols"] = cols
        self.config_data["gridRows"] = rows
        if not self._quitting:
            def _apply() -> None:
                label = f"{cols}×{rows}"
                if label in ("5×2", "5×3", "4×3", "4×2"):
                    self.grid_var.set(label)
                self.selected_slot = 0
                self._refresh_grid()
                self._load_slot_into_inspector(0)
                self.toast_var.set(f"기기에서 버튼 배열을 {label}(으)로 변경했습니다.")
            self.root.after(0, _apply)

    def _build_ui(self) -> None:
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(2, weight=1)

        # ── Header Bar ──
        self.header_frame = ctk.CTkFrame(self.root, corner_radius=20, border_width=1)
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=18, pady=(14, 8))
        self.header_frame.grid_columnconfigure(1, weight=1)

        title_box = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        title_box.grid(row=0, column=0, sticky="w", padx=16, pady=12)

        self.title_label = ctk.CTkLabel(
            title_box,
            text="하늘덱",
            font=ctk.CTkFont(family="Malgun Gothic", size=22, weight="bold"),
        )
        self.title_label.pack(side="left", padx=(0, 8))

        self.status_badge = ctk.CTkLabel(
            title_box,
            text="",
            font=ctk.CTkFont(family="Malgun Gothic", size=12),
            corner_radius=12,
            padx=10,
            pady=4,
        )
        self.status_badge.pack(side="left")

        # Spacer (center)
        ctk.CTkFrame(self.header_frame, fg_color="transparent", height=1).grid(row=0, column=1, sticky="ew")

        # Action buttons (right)
        btn_box = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        btn_box.grid(row=0, column=2, sticky="e", padx=14, pady=10)

        self.qr_btn = ctk.CTkButton(
            btn_box,
            text="📱 iPhone / 웹 QR",
            command=self.show_qr_modal,
            corner_radius=14,
            width=120,
            font=ctk.CTkFont(family="Malgun Gothic", size=12, weight="bold"),
        )
        self.qr_btn.pack(side="left", padx=3)

        self.scr01_btn = ctk.CTkButton(
            btn_box,
            text="📲 Android / SCR01",
            command=self.show_scr01_modal,
            corner_radius=14,
            width=128,
            font=ctk.CTkFont(family="Malgun Gothic", size=12, weight="bold"),
        )
        self.scr01_btn.pack(side="left", padx=3)

        self.update_btn = ctk.CTkButton(
            btn_box,
            text="🔄 업데이트",
            command=self.show_update_modal,
            corner_radius=14,
            width=96,
            font=ctk.CTkFont(family="Malgun Gothic", size=12, weight="bold"),
        )
        self.update_btn.pack(side="left", padx=3)

        self.startup_var = ctk.BooleanVar(value=_is_startup_enabled())
        self.startup_chk = ctk.CTkSwitch(
            btn_box,
            text="자동 시작",
            variable=self.startup_var,
            command=self._on_toggle_startup,
            font=ctk.CTkFont(family="Malgun Gothic", size=12),
            width=96,
            switch_width=38,
            switch_height=20,
        )
        self.startup_chk.pack(side="left", padx=6)

        self.quit_btn = ctk.CTkButton(
            btn_box,
            text="종료",
            command=self.quit_app,
            corner_radius=14,
            width=58,
            font=ctk.CTkFont(family="Malgun Gothic", size=12),
        )
        self.quit_btn.pack(side="left", padx=(2, 0))

        # ── Page Tabs & Grid Selector Bar ──
        self.page_bar_frame = ctk.CTkFrame(self.root, corner_radius=18, border_width=1)
        self.page_bar_frame.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 8))
        self.page_bar_frame.grid_columnconfigure(0, weight=1)

        self.page_tabs_box = ctk.CTkFrame(self.page_bar_frame, fg_color="transparent")
        self.page_tabs_box.grid(row=0, column=0, sticky="w", padx=12, pady=8)

        grid_box = ctk.CTkFrame(self.page_bar_frame, fg_color="transparent")
        grid_box.grid(row=0, column=1, sticky="e", padx=12, pady=8)

        self.appearance_label = ctk.CTkLabel(
            grid_box, text="화면:", font=ctk.CTkFont(family="Malgun Gothic", size=12)
        )
        self.appearance_label.pack(side="left", padx=(0, 4))

        cur_app = self.config_data.get("uiAppearance", "system")
        self.appearance_var = ctk.StringVar(
            value=UI_APPEARANCE_LABELS.get(cur_app, UI_APPEARANCE_LABELS["system"])
        )
        self.appearance_menu = ctk.CTkOptionMenu(
            grid_box,
            values=list(UI_APPEARANCE_LABELS.values()),
            variable=self.appearance_var,
            command=self._on_appearance_changed,
            width=102,
            corner_radius=12,
        )
        self.appearance_menu.pack(side="left", padx=(0, 10))

        self.grid_label = ctk.CTkLabel(
            grid_box, text="배열:", font=ctk.CTkFont(family="Malgun Gothic", size=12)
        )
        self.grid_label.pack(side="left", padx=(0, 6))

        cur_grid = f"{self.config_data.get('gridCols', 5)}×{self.config_data.get('gridRows', 3)}"
        self.grid_var = ctk.StringVar(value=cur_grid if cur_grid in ("5×2", "5×3", "4×3", "4×2") else "5×3")
        self.grid_menu = ctk.CTkOptionMenu(
            grid_box,
            values=["5×2", "5×3", "4×3", "4×2"],
            variable=self.grid_var,
            command=self._on_grid_changed,
            width=82,
            corner_radius=12,
        )
        self.grid_menu.pack(side="left", padx=(0, 8))

        self.reset_btn = ctk.CTkButton(
            grid_box,
            text="기본값 복원",
            command=self._on_reset_defaults,
            width=92,
            corner_radius=12,
            font=ctk.CTkFont(family="Malgun Gothic", size=12),
        )
        self.reset_btn.pack(side="left")

        # ── Main Content (Left: Button Grid, Right: Inspector) ──
        content = ctk.CTkFrame(self.root, fg_color="transparent")
        content.grid(row=2, column=0, sticky="nsew", padx=18, pady=(0, 10))
        content.grid_columnconfigure(0, weight=1)
        content.grid_columnconfigure(1, weight=0, minsize=404)
        content.grid_rowconfigure(0, weight=1)

        self.grid_card = ctk.CTkFrame(content, corner_radius=24, border_width=1)
        self.grid_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.grid_card.grid_rowconfigure(1, weight=1)
        self.grid_card.grid_columnconfigure(0, weight=1)

        self.grid_header_label = ctk.CTkLabel(
            self.grid_card,
            text="편집할 버튼을 누르세요 (저장 즉시 연결된 기기에 반영됩니다)",
            font=ctk.CTkFont(family="Malgun Gothic", size=13, weight="bold"),
        )
        self.grid_header_label.grid(row=0, column=0, sticky="w", padx=20, pady=(16, 6))

        self.grid_matrix = ctk.CTkFrame(self.grid_card, fg_color="transparent")
        self.grid_matrix.grid(row=1, column=0, sticky="nsew", padx=16, pady=(4, 16))
        self.grid_inner = ctk.CTkFrame(self.grid_matrix, fg_color="transparent")
        self.grid_inner.place(relx=0.5, rely=0.5, anchor="center")
        self.grid_matrix.bind("<Configure>", self._on_grid_matrix_configure)
        self.slot_buttons: List[Any] = []

        # Inspector Panel
        self.inspector_card = ctk.CTkScrollableFrame(content, width=384, corner_radius=24, border_width=1)
        self.inspector_card.grid(row=0, column=1, sticky="nsew")
        self.inspector_card.grid_columnconfigure(0, weight=1)

        self.insp_title = ctk.CTkLabel(
            self.inspector_card,
            text="버튼 편집",
            font=ctk.CTkFont(family="Malgun Gothic", size=15, weight="bold"),
        )
        self.insp_title.grid(row=0, column=0, sticky="w", padx=10, pady=(8, 6))

        self.lbl_name_caption = self._add_caption("버튼 이름", 1)
        self.entry_label = ctk.CTkEntry(self.inspector_card, corner_radius=12, height=32)
        self.entry_label.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 6))

        self.lbl_sub_caption = self._add_caption("보조 설명", 3)
        self.entry_subtitle = ctk.CTkEntry(self.inspector_card, corner_radius=12, height=32)
        self.entry_subtitle.grid(row=4, column=0, sticky="ew", padx=10, pady=(0, 6))

        self.lbl_icon_caption = self._add_caption("아이콘 선택", 5)
        self.symbol_var = ctk.StringVar(value=SF_SYMBOLS[0])
        self.symbol_picker_frame = ctk.CTkScrollableFrame(
            self.inspector_card,
            height=154,
            corner_radius=12,
            border_width=1,
        )
        self.symbol_picker_frame.grid(row=6, column=0, sticky="ew", padx=10, pady=(0, 4))
        for _col in range(6):
            self.symbol_picker_frame.grid_columnconfigure(_col, weight=1)
        self._symbol_buttons = {}
        for _idx, _sym in enumerate(SF_SYMBOLS):
            _glyph, _ = SF_SYMBOL_META.get(_sym, ("✨", _sym))
            _r, _c = divmod(_idx, 6)
            _btn = ctk.CTkButton(
                self.symbol_picker_frame,
                text=_glyph,
                width=46,
                height=42,
                corner_radius=10,
                border_width=2,
                font=ctk.CTkFont(family="Segoe UI Emoji", size=20),
                command=lambda s=_sym: self._pick_symbol(s),
            )
            _btn.grid(row=_r, column=_c, padx=3, pady=3)
            self._symbol_buttons[_sym] = _btn

        custom_icon_row = ctk.CTkFrame(self.inspector_card, fg_color="transparent")
        custom_icon_row.grid(row=7, column=0, sticky="ew", padx=10, pady=(0, 6))
        custom_icon_row.grid_columnconfigure(1, weight=1)
        self.custom_img_btn = ctk.CTkButton(
            custom_icon_row,
            text="🖼️ 이미지 추가",
            width=102,
            height=28,
            corner_radius=10,
            font=ctk.CTkFont(family="Malgun Gothic", size=11, weight="bold"),
            command=self._pick_custom_icon_image,
        )
        self.custom_img_btn.grid(row=0, column=0, padx=(0, 4))
        self.entry_custom_emoji = ctk.CTkEntry(
            custom_icon_row,
            placeholder_text="이모지 직접 입력",
            height=28,
            corner_radius=10,
            font=ctk.CTkFont(family="Malgun Gothic", size=11),
        )
        self.entry_custom_emoji.grid(row=0, column=1, sticky="ew", padx=(0, 4))
        self.apply_emoji_btn = ctk.CTkButton(
            custom_icon_row,
            text="적용",
            width=46,
            height=28,
            corner_radius=10,
            font=ctk.CTkFont(family="Malgun Gothic", size=11),
            command=self._apply_custom_emoji,
        )
        self.apply_emoji_btn.grid(row=0, column=2, padx=(0, 4))
        self.clear_icon_btn = ctk.CTkButton(
            custom_icon_row,
            text="기본",
            width=44,
            height=28,
            corner_radius=10,
            font=ctk.CTkFont(family="Malgun Gothic", size=11),
            command=self._clear_custom_icon,
        )
        self.clear_icon_btn.grid(row=0, column=3)

        self.lbl_color_caption = self._add_caption("버튼 강조 색상", 8)
        self.selected_color = NEON_COLORS[0][1]
        self.swatch_frame = ctk.CTkFrame(self.inspector_card, fg_color="transparent")
        self.swatch_frame.grid(row=9, column=0, sticky="ew", padx=10, pady=(0, 6))
        self.swatch_buttons: Dict[str, ctk.CTkButton] = {}
        for _cidx, (_, hex_col) in enumerate(NEON_COLORS):
            _sr, _sc = divmod(_cidx, 8)
            b = ctk.CTkButton(
                self.swatch_frame,
                text="",
                width=28,
                height=28,
                corner_radius=14,
                fg_color=hex_col,
                hover_color=hex_col,
                border_width=2,
                command=lambda c=hex_col: self._pick_color(c),
            )
            b.grid(row=_sr, column=_sc, padx=3, pady=3)
            self.swatch_buttons[hex_col] = b
        self.custom_color_btn = ctk.CTkButton(
            self.swatch_frame,
            text="🎨 직접 색상 선택",
            height=26,
            corner_radius=10,
            font=ctk.CTkFont(family="Malgun Gothic", size=11),
            command=self._pick_custom_color,
        )
        self.custom_color_btn.grid(row=2, column=0, columnspan=8, sticky="ew", padx=3, pady=(4, 0))

        self.lbl_type_caption = self._add_caption("동작 유형", 10)
        self.action_type_var = ctk.StringVar(value=ACTION_TYPE_LABELS["hotkey"])
        self.action_type_menu = ctk.CTkOptionMenu(
            self.inspector_card,
            values=list(ACTION_TYPE_LABELS.values()),
            variable=self.action_type_var,
            command=self._on_action_type_changed,
            corner_radius=12,
            height=32,
        )
        self.action_type_menu.grid(row=11, column=0, sticky="ew", padx=10, pady=(0, 6))

        self.lbl_payload_caption = self._add_caption(ACTION_PAYLOAD_HINTS["hotkey"], 12)
        payload_row = ctk.CTkFrame(self.inspector_card, fg_color="transparent")
        payload_row.grid(row=13, column=0, sticky="ew", padx=10, pady=(0, 6))
        payload_row.grid_columnconfigure(0, weight=1)
        self.entry_payload = ctk.CTkEntry(payload_row, corner_radius=12, height=32)
        self.entry_payload.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.record_key_btn = ctk.CTkButton(
            payload_row,
            text="⌨️ 키 녹화",
            width=86,
            height=32,
            corner_radius=12,
            font=ctk.CTkFont(family="Malgun Gothic", size=12, weight="bold"),
            command=self._toggle_hotkey_recording,
        )
        self.record_key_btn.grid(row=0, column=1)
        self.browse_btn = ctk.CTkButton(
            payload_row, text="파일 찾기", width=72, height=32, corner_radius=12, command=self._browse_payload
        )
        self.browse_btn.grid(row=0, column=2)

        preset_names = ["프리셋에서 선택..."] + [p[0] for p in ACTION_PAYLOAD_PRESETS["hotkey"]]
        self.quick_var = ctk.StringVar(value=preset_names[0])
        self.quick_menu = ctk.CTkOptionMenu(
            self.inspector_card,
            values=preset_names,
            variable=self.quick_var,
            command=self._apply_quick_preset,
            corner_radius=12,
            height=30,
        )
        self.quick_menu.grid(row=14, column=0, sticky="ew", padx=10, pady=(0, 8))

        self.toggle_var = ctk.BooleanVar(value=False)
        self.toggle_switch = ctk.CTkSwitch(
            self.inspector_card,
            text="토글 상태 버튼 (켜짐/꺼짐 표시 유지)",
            variable=self.toggle_var,
            font=ctk.CTkFont(family="Malgun Gothic", size=12),
        )
        self.toggle_switch.grid(row=15, column=0, sticky="w", padx=10, pady=(0, 10))

        self.save_btn = ctk.CTkButton(
            self.inspector_card,
            text="💾 저장 및 기기 즉시 반영",
            command=self._save_selected_button,
            height=38,
            corner_radius=14,
            font=ctk.CTkFont(family="Malgun Gothic", size=13, weight="bold"),
        )
        self.save_btn.grid(row=16, column=0, sticky="ew", padx=10, pady=(0, 6))

        sub_btns = ctk.CTkFrame(self.inspector_card, fg_color="transparent")
        sub_btns.grid(row=17, column=0, sticky="ew", padx=10, pady=(0, 10))
        sub_btns.grid_columnconfigure((0, 1), weight=1)

        self.test_btn = ctk.CTkButton(
            sub_btns, text="▶ PC에서 테스트", command=self._test_selected_button, height=32, corner_radius=12
        )
        self.test_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self.clear_btn = ctk.CTkButton(
            sub_btns, text="🗑 슬롯 비우기", command=self._clear_selected_button, height=32, corner_radius=12
        )
        self.clear_btn.grid(row=0, column=1, sticky="ew", padx=(4, 0))

        # Status Footer Toast
        self.toast_var = ctk.StringVar(value=f"서버 준비 완료 — 연결된 기기에서 하늘덱을 바로 제어할 수 있습니다.")
        self.toast_label = ctk.CTkLabel(
            self.root,
            textvariable=self.toast_var,
            font=ctk.CTkFont(family="Malgun Gothic", size=12),
            anchor="w",
        )
        self.toast_label.grid(row=3, column=0, sticky="ew", padx=24, pady=(0, 10))

    def _add_caption(self, text: str, row: int) -> ctk.CTkLabel:
        lbl = ctk.CTkLabel(
            self.inspector_card, text=text, font=ctk.CTkFont(family="Malgun Gothic", size=12)
        )
        lbl.grid(row=row, column=0, sticky="w", padx=10, pady=(2, 2))
        return lbl

    def _pal(self) -> Dict[str, str]:
        return _theme_palette(
            "haneul",
            self.config_data.get("haneulSky", "auto"),
            self.config_data.get("uiAppearance", "system"),
        )

    def _on_appearance_changed(self, selected_label: str) -> None:
        mode = UI_APPEARANCE_LABEL_TO_KEY.get(selected_label, "system")
        self.config_data["uiAppearance"] = mode
        self.config_data = self.store.save(self.config_data)
        self._apply_theme_visuals()
        self.toast_var.set(f"화면 모드를 '{selected_label}'(으)로 변경했습니다.")

    def _apply_theme_visuals(self) -> None:
        pal = self._pal()

        ctk.set_appearance_mode(pal["mode"])
        self.root.configure(fg_color=pal["bg"])

        for frame in (self.header_frame, self.page_bar_frame, self.grid_card, self.inspector_card):
            frame.configure(fg_color=pal["card"], bg_color=pal["bg"], border_color=pal["card_border"])
        self.symbol_picker_frame.configure(fg_color=pal["field"], border_color=pal["card_border"])

        self.title_label.configure(text_color=pal["ink"])
        self.appearance_label.configure(text_color=pal["ink_dim"])
        self.grid_label.configure(text_color=pal["ink_dim"])
        self.grid_header_label.configure(text_color=pal["ink"])
        self.insp_title.configure(text_color=pal["ink"])
        self.toast_label.configure(text_color=pal["ink_dim"])
        self.startup_chk.configure(text_color=pal["ink"], progress_color=pal["accent"])
        self.toggle_switch.configure(text_color=pal["ink"], progress_color=pal["accent"])

        for cap in (
            self.lbl_name_caption,
            self.lbl_sub_caption,
            self.lbl_icon_caption,
            self.lbl_color_caption,
            self.lbl_type_caption,
            self.lbl_payload_caption,
        ):
            cap.configure(text_color=pal["ink_dim"])

        for entry in (self.entry_label, self.entry_subtitle, self.entry_payload, self.entry_custom_emoji):
            entry.configure(fg_color=pal["field"], text_color=pal["ink"], border_color=pal["card_border"])

        for menu in (self.appearance_menu, self.grid_menu, self.action_type_menu, self.quick_menu):
            menu.configure(
                fg_color=pal["field"],
                button_color=pal["hover"],
                button_hover_color=pal["accent"],
                text_color=pal["ink"],
            )

        for hdr_btn in (self.qr_btn, self.scr01_btn, self.update_btn):
            hdr_btn.configure(
                fg_color=pal["field"],
                text_color=pal["ink"],
                hover_color=pal["hover"],
                border_width=1,
                border_color=pal["slot_border"],
            )
        self.save_btn.configure(fg_color=pal["active"], text_color=pal["active_ink"], hover_color=pal["accent"])
        for sub_btn in (
            self.browse_btn,
            self.record_key_btn,
            self.test_btn,
            self.reset_btn,
            self.custom_img_btn,
            self.apply_emoji_btn,
            self.clear_icon_btn,
            self.custom_color_btn,
        ):
            sub_btn.configure(fg_color=pal["hover"], text_color=pal["ink"], hover_color=pal["accent"])
        self.clear_btn.configure(fg_color=pal["danger"], text_color="#FFFFFF", hover_color=pal["danger_hover"])
        self.quit_btn.configure(fg_color=pal["danger"], text_color="#FFFFFF", hover_color=pal["danger_hover"])

        self._update_status_badge()
        self._refresh_page_tabs()
        self._refresh_grid()
        self._refresh_color_swatches()
        self._refresh_symbol_buttons()

    def _update_status_badge(self) -> None:
        pal = self._pal()
        ip = get_primary_lan_ip()
        summary = self.server.get_client_summary()
        total = summary["total"]
        if total == 0:
            dot = "🔵"
            conn_str = "연결 대기 중"
        else:
            dot = "🟢"
            parts = []
            if summary["iphone"]:
                parts.append(f"iPhone {summary['iphone']}대")
            if summary["android"]:
                parts.append(f"Android {summary['android']}대")
            if summary["web"]:
                parts.append(f"웹 {summary['web']}대")
            conn_str = " · ".join(parts) + " 연결됨" if parts else f"기기 {total}대 연결됨"
        txt = f"{dot} {ip}:{self.server.bound_port}  •  {conn_str}"
        self.status_badge.configure(text=txt, fg_color=pal["hover"], text_color=pal["ink"])

    def _refresh_page_tabs(self) -> None:
        for child in self.page_tabs_box.winfo_children():
            child.destroy()
        pal = self._pal()
        pages = self.config_data.get("pages", [])
        for idx, page in enumerate(pages):
            selected = idx == self.current_page_idx
            btn = ctk.CTkButton(
                self.page_tabs_box,
                text=page.get("title", f"페이지 {idx + 1}"),
                corner_radius=16,
                height=34,
                width=124,
                fg_color=pal["active"] if selected else pal["hover"],
                text_color=pal["active_ink"] if selected else pal["ink"],
                hover_color=pal["active"] if selected else pal["field"],
                font=ctk.CTkFont(family="Malgun Gothic", size=12, weight="bold" if selected else "normal"),
                command=lambda i=idx: self._switch_page(i),
            )
            btn.pack(side="left", padx=4)

    def _switch_page(self, idx: int) -> None:
        self.current_page_idx = idx
        self.selected_slot = 0
        self._refresh_page_tabs()
        self._refresh_grid()
        self._load_slot_into_inspector(self.selected_slot)

    def _get_button_at(self, page: Dict[str, Any], slot: int) -> Optional[Dict[str, Any]]:
        for btn in page.get("buttons", []):
            if int(btn.get("slot", -1)) == slot:
                return btn
        return None

    def _compute_tile_size(self, cols: int, rows: int) -> int:
        w = self.grid_matrix.winfo_width()
        h = self.grid_matrix.winfo_height()
        if w < 100 or h < 100:
            return 126 if rows <= 2 else 112
        gap = 12
        max_w = (w - 16) // max(1, cols) - gap
        max_h = (h - 16) // max(1, rows) - gap
        return max(86, min(148, max_w, max_h))

    def _on_grid_matrix_configure(self, _event: Any = None) -> None:
        if self._grid_resize_after is not None:
            try:
                self.root.after_cancel(self._grid_resize_after)
            except Exception:
                pass
        self._grid_resize_after = self.root.after(40, self._resize_grid_tiles)

    def _resize_grid_tiles(self) -> None:
        self._grid_resize_after = None
        if not self.slot_buttons:
            return
        cols = int(self.config_data.get("gridCols", 5))
        rows = int(self.config_data.get("gridRows", 3))
        sq = self._compute_tile_size(cols, rows)
        for cell in self.slot_buttons:
            try:
                cell.configure(width=sq, height=sq)
            except Exception:
                pass

    def _refresh_grid(self) -> None:
        for child in self.grid_inner.winfo_children():
            child.destroy()
        self.slot_buttons.clear()
        self._tile_images.clear()

        pal = self._pal()
        cols = int(self.config_data.get("gridCols", 5))
        rows = int(self.config_data.get("gridRows", 3))
        sq = self._compute_tile_size(cols, rows)
        icon_font_sz = 32 if sq >= 120 else 28
        img_sz = 44 if sq >= 120 else 36

        pages = self.config_data.get("pages", [])
        if not pages:
            return
        page = pages[min(self.current_page_idx, len(pages) - 1)]

        for slot in range(cols * rows):
            r, c = divmod(slot, cols)
            btn_data = self._get_button_at(page, slot)
            is_sel = slot == self.selected_slot
            if btn_data:
                label = btn_data.get("label", "버튼")
                sub = btn_data.get("subtitle", "")
                sym = btn_data.get("sfSymbol", "sparkles")
                custom_icon = str(btn_data.get("customIcon") or "").strip()
                glyph = SF_SYMBOL_META.get(sym, ("✨", sym))[0]
                neon = btn_data.get("neonColor", "#4C9BEA")
                fg = pal["active"] if is_sel else pal["slot_bg"]
                tc = pal["active_ink"] if is_sel else pal["ink"]
                sub_tc = pal["active_ink"] if is_sel else pal["ink_dim"]
                bc = neon if is_sel else pal["slot_border"]
            else:
                label = f"슬롯 {slot + 1}"
                sub = ""
                custom_icon = ""
                glyph = "+"
                neon = pal["accent"]
                fg = pal["hover"] if is_sel else pal["slot_bg"]
                tc = pal["ink_dim"]
                sub_tc = pal["ink_dim"]
                bc = pal["accent"] if is_sel else pal["slot_border"]

            cell = ctk.CTkFrame(
                self.grid_inner,
                width=sq,
                height=sq,
                corner_radius=20,
                fg_color=fg,
                border_width=2 if is_sel else 1,
                border_color=bc,
                cursor="hand2",
            )
            cell.pack_propagate(False)
            cell.grid_propagate(False)
            cell.grid(row=r, column=c, padx=6, pady=6)

            inner = ctk.CTkFrame(cell, fg_color="transparent", cursor="hand2")
            inner.place(relx=0.5, rely=0.5, anchor="center")

            click_targets: List[Any] = [cell, inner]

            if btn_data and custom_icon.startswith("data:image/"):
                ctk_img = _decode_data_uri_image(custom_icon, size=img_sz)
                if ctk_img is not None:
                    self._tile_images.append(ctk_img)
                    icon_lbl = ctk.CTkLabel(inner, text="", image=ctk_img, cursor="hand2")
                else:
                    icon_lbl = ctk.CTkLabel(
                        inner,
                        text=glyph,
                        text_color=tc if is_sel else neon,
                        font=ctk.CTkFont(family="Segoe UI Emoji", size=icon_font_sz),
                        cursor="hand2",
                    )
            else:
                icon_text = custom_icon if (btn_data and custom_icon) else glyph
                icon_lbl = ctk.CTkLabel(
                    inner,
                    text=icon_text,
                    text_color=tc if (is_sel or not btn_data) else neon,
                    font=ctk.CTkFont(family="Segoe UI Emoji", size=icon_font_sz if btn_data else 24),
                    cursor="hand2",
                )
            icon_lbl.pack(pady=(0, 6))
            click_targets.append(icon_lbl)

            title_lbl = ctk.CTkLabel(
                inner,
                text=label,
                text_color=tc,
                font=ctk.CTkFont(family="Malgun Gothic", size=14 if btn_data else 12, weight="bold" if btn_data else "normal"),
                cursor="hand2",
            )
            title_lbl.pack(pady=(0, 4 if sub else 0))
            click_targets.append(title_lbl)

            if sub:
                sub_lbl = ctk.CTkLabel(
                    inner,
                    text=sub,
                    text_color=sub_tc,
                    font=ctk.CTkFont(family="Malgun Gothic", size=11),
                    cursor="hand2",
                )
                sub_lbl.pack()
                click_targets.append(sub_lbl)

            for w in click_targets:
                w.bind("<Button-1>", lambda _e, s=slot: self._select_slot(s))

            self.slot_buttons.append(cell)

    def _select_slot(self, slot: int) -> None:
        self._stop_hotkey_recording()
        self.selected_slot = slot
        self._refresh_grid()
        self._load_slot_into_inspector(slot)

    def _load_slot_into_inspector(self, slot: int) -> None:
        self._stop_hotkey_recording()
        pages = self.config_data.get("pages", [])
        if not pages:
            return
        page = pages[min(self.current_page_idx, len(pages) - 1)]
        btn = self._get_button_at(page, slot)
        self.insp_title.configure(text=f"슬롯 {slot + 1} 편집 — {page.get('title', '')}")

        self.entry_label.delete(0, tk.END)
        self.entry_subtitle.delete(0, tk.END)
        self.entry_payload.delete(0, tk.END)
        self.entry_custom_emoji.delete(0, tk.END)

        if btn:
            self.entry_label.insert(0, btn.get("label", ""))
            self.entry_subtitle.insert(0, btn.get("subtitle", ""))
            self.entry_payload.insert(0, btn.get("payload", ""))
            sym = btn.get("sfSymbol", "sparkles")
            self.symbol_var.set(sym if sym in SF_SYMBOLS else SF_SYMBOLS[0])
            self._custom_icon = str(btn.get("customIcon") or "").strip()
            if self._custom_icon and not self._custom_icon.startswith("data:image/"):
                self.entry_custom_emoji.insert(0, self._custom_icon)
            self.selected_color = btn.get("neonColor", NEON_COLORS[0][1])
            atype = btn.get("actionType", "hotkey")
            self.action_type_var.set(ACTION_TYPE_LABELS.get(atype, ACTION_TYPE_LABELS["hotkey"]))
            self.toggle_var.set(bool(btn.get("isToggle", False)))
        else:
            atype = "hotkey"
            self.symbol_var.set("sparkles")
            self._custom_icon = ""
            self.selected_color = "#4C9BEA"
            self.action_type_var.set(ACTION_TYPE_LABELS["hotkey"])
            self.toggle_var.set(False)

        self._refresh_action_type_ui(atype)
        self._refresh_color_swatches()
        self._refresh_symbol_buttons()

    def _pick_symbol(self, sym: str) -> None:
        self._custom_icon = ""
        self.entry_custom_emoji.delete(0, tk.END)
        self.symbol_var.set(sym)
        self._refresh_symbol_buttons()

    def _pick_custom_icon_image(self) -> None:
        path = filedialog.askopenfilename(
            title="커스텀 아이콘 이미지 선택 (PNG / JPG / ICO / WEBP)",
            filetypes=[("이미지 파일", "*.png *.jpg *.jpeg *.webp *.ico *.bmp"), ("모든 파일", "*.*")],
        )
        if not path:
            return
        try:
            img = Image.open(path).convert("RGBA")
            img.thumbnail((128, 128), Image.LANCZOS)
            buf = io.BytesIO()
            img.save(buf, format="PNG", optimize=True)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            self._custom_icon = f"data:image/png;base64,{b64}"
            self.entry_custom_emoji.delete(0, tk.END)
            self._refresh_symbol_buttons()
            self.toast_var.set(f"🖼️ 커스텀 아이콘 '{Path(path).name}' 불러옴 — [저장]을 눌러 반영하세요.")
        except Exception as exc:
            messagebox.showerror("이미지 오류", f"이미지를 불러올 수 없습니다: {exc}")

    def _apply_custom_emoji(self) -> None:
        txt = self.entry_custom_emoji.get().strip()
        if not txt:
            self._clear_custom_icon()
            return
        self._custom_icon = txt[:4]
        self._refresh_symbol_buttons()
        self.toast_var.set(f"✨ 커스텀 아이콘 '{self._custom_icon}' 적용됨 — [저장]을 눌러 반영하세요.")

    def _clear_custom_icon(self) -> None:
        self._custom_icon = ""
        self.entry_custom_emoji.delete(0, tk.END)
        self._refresh_symbol_buttons()

    def _refresh_symbol_buttons(self) -> None:
        pal = self._pal()
        cur = self.symbol_var.get()
        if self._custom_icon.startswith("data:image/"):
            self.lbl_icon_caption.configure(text="아이콘 선택: 🖼️ 커스텀 이미지 사용 중")
        elif self._custom_icon:
            self.lbl_icon_caption.configure(text=f"아이콘 선택: {self._custom_icon} (직접 입력)")
        else:
            glyph, kor_name = SF_SYMBOL_META.get(cur, ("✨", cur))
            self.lbl_icon_caption.configure(text=f"아이콘 선택: {glyph} {kor_name}")
        for sym, btn in self._symbol_buttons.items():
            is_sel = (not self._custom_icon) and (sym == cur)
            btn.configure(
                fg_color=pal["active"] if is_sel else pal["slot_bg"],
                text_color=pal["active_ink"] if is_sel else pal["ink"],
                hover_color=pal["active"] if is_sel else pal["hover"],
                border_color=pal["accent"] if is_sel else pal["slot_border"],
                border_width=2 if is_sel else 1,
            )

    def _on_action_type_changed(self, selected_label: str) -> None:
        self._stop_hotkey_recording()
        atype = ACTION_LABEL_TO_KEY.get(selected_label, "hotkey")
        self._refresh_action_type_ui(atype)

    def _refresh_action_type_ui(self, atype: str) -> None:
        hint = ACTION_PAYLOAD_HINTS.get(atype, "실행 값")
        self.lbl_payload_caption.configure(text=hint)

        if atype == "hotkey":
            self.record_key_btn.grid()
        else:
            self.record_key_btn.grid_remove()

        if atype in ("app", "folder"):
            self.browse_btn.grid()
        else:
            self.browse_btn.grid_remove()

        presets = ACTION_PAYLOAD_PRESETS.get(atype, [])
        placeholder_map = {
            "system": "실행할 Windows 시스템 동작 선택...",
            "media": "실행할 미디어 동작 선택...",
            "hotkey": "자주 쓰는 단축키 프리셋 선택...",
            "folder": "자주 쓰는 폴더 선택...",
            "app": "자주 쓰는 프로그램 선택...",
            "url": "자주 쓰는 웹사이트 선택...",
        }
        placeholder = placeholder_map.get(atype, "프리셋에서 선택...")
        self._current_preset_map = {label: (atype, payload) for label, payload in presets}
        values = [placeholder] + [label for label, _ in presets]
        self.quick_menu.configure(values=values)
        self.quick_var.set(placeholder)

    def _toggle_hotkey_recording(self) -> None:
        if self._recording_hotkey:
            self._stop_hotkey_recording()
            return
        self._recording_hotkey = True
        pal = self._pal()
        self.record_key_btn.configure(text="⏺ 키 누르기...", fg_color=pal["danger"], text_color="#FFFFFF")
        self.toast_var.set("⌨️ 원하는 단축키 조합을 지금 키보드로 누르세요 (취소: Esc)")
        self.root.focus_force()
        self._hotkey_bind_id = self.root.bind("<KeyPress>", self._on_hotkey_keypress, add="+")

    def _stop_hotkey_recording(self) -> None:
        if not self._recording_hotkey:
            return
        self._recording_hotkey = False
        if self._hotkey_bind_id is not None:
            try:
                self.root.unbind("<KeyPress>", self._hotkey_bind_id)
            except Exception:
                pass
            self._hotkey_bind_id = None
        pal = self._pal()
        self.record_key_btn.configure(text="⌨️ 키 녹화", fg_color=pal["hover"], text_color=pal["ink"])

    def _on_hotkey_keypress(self, event: Any) -> Optional[str]:
        if not self._recording_hotkey:
            return None
        ks = str(getattr(event, "keysym", ""))
        mod_keys = {
            "Shift_L", "Shift_R", "Control_L", "Control_R",
            "Alt_L", "Alt_R", "Win_L", "Win_R", "Super_L", "Super_R", "Meta_L", "Meta_R",
        }
        if ks in mod_keys:
            return "break"

        state = int(getattr(event, "state", 0))
        mods: List[str] = []
        if state & 0x0004:
            mods.append("ctrl")
        if (state & 0x20000) or (state & 0x0008):
            mods.append("alt")
        if state & 0x0001:
            mods.append("shift")
        if state & 0x0040:
            mods.append("win")

        if ks == "Escape" and not mods:
            self._stop_hotkey_recording()
            self.toast_var.set("단축키 녹화를 취소했습니다.")
            return "break"

        ks_map = {
            "Return": "enter",
            "BackSpace": "backspace",
            "Delete": "delete",
            "Insert": "insert",
            "Home": "home",
            "End": "end",
            "Prior": "pageup",
            "Next": "pagedown",
            "Left": "left",
            "Right": "right",
            "Up": "up",
            "Down": "down",
            "Tab": "tab",
            "space": "space",
            "Escape": "esc",
            "period": ".",
            "comma": ",",
            "minus": "-",
            "equal": "=",
            "slash": "/",
            "semicolon": ";",
            "Print": "printscreen",
        }
        key_token = ks_map.get(ks, "")
        if not key_token:
            low = ks.lower()
            if len(low) == 1 and low.isascii() and low.isalnum():
                key_token = low
            elif low.startswith("f") and low[1:].isdigit() and 1 <= int(low[1:]) <= 12:
                key_token = low
            else:
                # Fallback for Korean IME on Windows (keycode A-Z = 65..90, 0-9 = 48..57)
                kc = int(getattr(event, "keycode", 0))
                if 65 <= kc <= 90:
                    key_token = chr(kc + 32)
                elif 48 <= kc <= 57:
                    key_token = chr(kc)

        if not key_token:
            self.toast_var.set(f"⚠ 지원하지 않는 키입니다 ({ks}). 다른 키를 눌러주세요.")
            return "break"

        combo = "+".join(mods + [key_token])
        self.entry_payload.delete(0, tk.END)
        self.entry_payload.insert(0, combo)
        self._stop_hotkey_recording()
        self.toast_var.set(f"⌨️ 단축키 녹화 완료: {combo}")
        return "break"

    def _pick_color(self, hex_col: str) -> None:
        self.selected_color = hex_col
        self._refresh_color_swatches()

    def _pick_custom_color(self) -> None:
        _, hex_col = colorchooser.askcolor(color=self.selected_color, title="버튼 강조 색상 선택", parent=self.root)
        if hex_col:
            self.selected_color = hex_col.upper()
            self._refresh_color_swatches()
            self.toast_var.set(f"🎨 색상 {self.selected_color} 선택됨 — [저장]을 눌러 반영하세요.")

    def _refresh_color_swatches(self) -> None:
        pal = self._pal()
        self.lbl_color_caption.configure(text=f"버튼 강조 색상 ({self.selected_color})")
        for hex_col, b in self.swatch_buttons.items():
            is_active = hex_col.upper() == self.selected_color.upper()
            b.configure(border_color=pal["ink"] if is_active else pal["card"], border_width=3 if is_active else 1)

    def _browse_payload(self) -> None:
        atype = ACTION_LABEL_TO_KEY.get(self.action_type_var.get(), "app")
        if atype == "folder":
            path = filedialog.askdirectory(title="열 폴더 선택")
        else:
            path = filedialog.askopenfilename(title="실행할 프로그램/파일 선택")
        if path:
            self.entry_payload.delete(0, tk.END)
            self.entry_payload.insert(0, path)
            if not self.entry_label.get().strip():
                self.entry_label.insert(0, Path(path).stem)

    def _apply_quick_preset(self, label: str) -> None:
        item = self._current_preset_map.get(label)
        if item:
            atype, payload = item
            self.action_type_var.set(ACTION_TYPE_LABELS.get(atype, ACTION_TYPE_LABELS["hotkey"]))
            self.entry_payload.delete(0, tk.END)
            self.entry_payload.insert(0, payload)
            # Strip leading emoji and parenthesized hotkey hint for a clean button label
            clean_name = label.split("(", 1)[0].strip()
            parts = clean_name.split(" ", 1)
            if len(parts) == 2 and not parts[0].isalnum():
                clean_name = parts[1].strip()
            if not self.entry_label.get().strip():
                self.entry_label.insert(0, clean_name)
        else:
            for name, atype, payload in QUICK_PAYLOAD_PRESETS:
                if name == label:
                    self.action_type_var.set(ACTION_TYPE_LABELS.get(atype, ACTION_TYPE_LABELS["hotkey"]))
                    self.entry_payload.delete(0, tk.END)
                    self.entry_payload.insert(0, payload)
                    if not self.entry_label.get().strip():
                        self.entry_label.insert(0, name)
                    break

    def _save_selected_button(self) -> None:
        self._stop_hotkey_recording()
        pages = self.config_data.get("pages", [])
        if not pages:
            return
        page = pages[min(self.current_page_idx, len(pages) - 1)]
        label = self.entry_label.get().strip() or "버튼"
        subtitle = self.entry_subtitle.get().strip()
        payload = self.entry_payload.get().strip()
        atype = ACTION_LABEL_TO_KEY.get(self.action_type_var.get(), "hotkey")
        sf_symbol = self.symbol_var.get().strip() or "sparkles"
        is_toggle = bool(self.toggle_var.get())

        existing = self._get_button_at(page, self.selected_slot)
        btn_id = existing["id"] if existing else f"{page['id']}_slot_{self.selected_slot}"
        new_btn: Dict[str, Any] = {
            "id": btn_id,
            "slot": self.selected_slot,
            "label": label,
            "subtitle": subtitle,
            "sfSymbol": sf_symbol,
            "neonColor": self.selected_color,
            "actionType": atype,
            "payload": payload,
            "isToggle": is_toggle,
        }
        if self._custom_icon:
            new_btn["customIcon"] = self._custom_icon
        buttons = [b for b in page.get("buttons", []) if int(b.get("slot", -1)) != self.selected_slot]
        buttons.append(new_btn)
        buttons.sort(key=lambda b: int(b.get("slot", 0)))
        page["buttons"] = buttons

        self.config_data = self.store.save(self.config_data)
        self.server.broadcast_deck_sync()
        self._refresh_grid()
        self.toast_var.set(f"✓ '{label}' 저장 완료 — 연결된 기기에 즉시 반영했습니다.")

    def _test_selected_button(self) -> None:
        payload = self.entry_payload.get().strip()
        if not payload:
            messagebox.showwarning("입력 확인", "실행 값을 먼저 입력해 주세요.")
            return
        btn = {
            "id": f"test_{self.selected_slot}",
            "label": self.entry_label.get().strip() or "테스트",
            "actionType": ACTION_LABEL_TO_KEY.get(self.action_type_var.get(), "hotkey"),
            "payload": payload,
            "isToggle": bool(self.toggle_var.get()),
        }
        ok, _, msg = self.engine.execute_button(btn)
        self.toast_var.set(f"{'✓ 테스트 성공:' if ok else '⚠ 테스트 실패:'} {msg}")

    def _clear_selected_button(self) -> None:
        pages = self.config_data.get("pages", [])
        if not pages:
            return
        page = pages[min(self.current_page_idx, len(pages) - 1)]
        page["buttons"] = [b for b in page.get("buttons", []) if int(b.get("slot", -1)) != self.selected_slot]
        self.config_data = self.store.save(self.config_data)
        self.server.broadcast_deck_sync()
        self._refresh_grid()
        self._load_slot_into_inspector(self.selected_slot)
        self.toast_var.set(f"슬롯 {self.selected_slot + 1}을 비웠습니다.")

    def _on_theme_segment_changed(self, value: str) -> None:
        theme = "haneul" if (value == "haneul" or "하늘" in value) else "neon"
        sky = self.config_data.get("haneulSky", "auto")
        theme, sky = self.store.update_theme(theme=theme, haneul_sky=sky)
        self.config_data["theme"] = theme
        self.config_data["haneulSky"] = sky
        self._apply_theme_visuals()
        self.server.broadcast_theme_sync(theme, sky)
        self.toast_var.set(
            "☁ 하늘탭 디자인으로 전환했습니다." if theme == "haneul" else "⚡ 네온 글로우 디자인으로 전환했습니다."
        )

    def _on_sky_changed(self, label: str) -> None:
        sky = SKY_LABEL_TO_KEY.get(label, "auto")
        theme, sky = self.store.update_theme(theme="haneul", haneul_sky=sky)
        self.config_data["theme"] = theme
        self.config_data["haneulSky"] = sky
        self._apply_theme_visuals()
        self.server.broadcast_theme_sync(theme, sky)
        self.toast_var.set(f"하늘 모드를 '{label}'(으)로 변경했습니다.")

    def _on_grid_changed(self, value: str) -> None:
        parts = value.split("×")
        if len(parts) != 2:
            return
        self.config_data["gridCols"] = int(parts[0])
        self.config_data["gridRows"] = int(parts[1])
        self.selected_slot = 0
        self.config_data = self.store.save(self.config_data)
        self.server.broadcast_deck_sync()
        self._refresh_grid()
        self._load_slot_into_inspector(0)
        self.toast_var.set(f"버튼 배열을 {value}(으)로 변경했습니다.")

    def _on_reset_defaults(self) -> None:
        if not messagebox.askyesno("기본값 복원", "모든 페이지와 버튼을 하늘덱 기본 프리셋으로 되돌릴까요?"):
            return
        self.config_data = self.store.reset_to_defaults()
        self.current_page_idx = 0
        self.selected_slot = 0
        self.server.broadcast_deck_sync()
        self._apply_theme_visuals()
        self._load_slot_into_inspector(0)
        self.toast_var.set("기본 프리셋으로 복원하고 아이폰에 반영했습니다.")

    def _on_toggle_startup(self) -> None:
        want = bool(self.startup_var.get())
        if not IS_WINDOWS:
            self.toast_var.set("자동 시작 설정은 Windows 11에서 동작합니다.")
            return
        ok = _set_startup_enabled(want)
        if ok:
            self.toast_var.set("Windows 시작 시 자동 실행을 켰습니다." if want else "자동 실행을 껐습니다.")
        else:
            self.startup_var.set(not want)
            self.toast_var.set("자동 시작 레지스트리 설정에 실패했습니다.")

    def show_qr_modal(self) -> None:
        self.root.deiconify()
        self.root.lift()
        if self._qr_window and self._qr_window.winfo_exists():
            self._qr_window.focus()
            return

        pal = _theme_palette(self.config_data.get("theme", "haneul"), self.config_data.get("haneulSky", "auto"))
        win = ctk.CTkToplevel(self.root)
        win.title("하늘덱 — iPhone / 웹 연결 QR")
        self.root.update_idletasks()
        mx = max(20, self.root.winfo_x() + (self.root.winfo_width() - 450) // 2)
        my = max(20, self.root.winfo_y() + (self.root.winfo_height() - 625) // 2)
        win.geometry(f"450x625+{mx}+{my}")
        win.resizable(False, False)
        win.configure(fg_color=pal["card"])
        win.attributes("-topmost", True)
        self._qr_window = win

        ips = get_all_lan_ips()
        primary_ip = ips[0]
        uri = self.server.pairing_uri(primary_ip)

        ctk.CTkLabel(
            win,
            text="카메라로 QR을 스캔하세요 (iOS 15+ · 웹)",
            font=ctk.CTkFont(family="Malgun Gothic", size=17, weight="bold"),
            text_color=pal["ink"],
        ).pack(pady=(20, 6))

        ctk.CTkLabel(
            win,
            text=(
                "지원: 모든 iPhone / iPad (iOS 15+) 및 모바일·PC 웹 브라우저\n"
                "Safari [공유 ⬆️ → 홈 화면에 추가]로 7일 만료 없이 영구 설치!\n"
                "(HaneulDeck.ipa 네이티브 앱에서도 같은 QR로 연결됩니다)"
            ),
            font=ctk.CTkFont(family="Malgun Gothic", size=12),
            text_color=pal["ink_dim"],
            justify="center",
        ).pack(pady=(0, 12))

        qr = qrcode.QRCode(border=2, box_size=8)
        qr.add_data(uri)
        qr.make(fit=True)
        qr_img = qr.make_image(fill_color="#111A33", back_color="#FFFFFF").convert("RGB")
        self._qr_ctk_img = ctk.CTkImage(light_image=qr_img, dark_image=qr_img, size=(230, 230))

        qr_holder = ctk.CTkFrame(win, fg_color="#FFFFFF", corner_radius=20)
        qr_holder.pack(pady=4)
        ctk.CTkLabel(qr_holder, text="", image=self._qr_ctk_img).pack(padx=12, pady=12)

        ip_text = "\n".join(f"• http://{ip}:{self.server.bound_port}" for ip in ips)
        ctk.CTkLabel(
            win,
            text=f"직접 접속 주소:\n{ip_text}",
            font=ctk.CTkFont(family="Malgun Gothic", size=12),
            text_color=pal["ink"],
        ).pack(pady=(10, 8))

        ctk.CTkButton(
            win,
            text="🌐 PC 브라우저에서 미리보기",
            command=lambda: webbrowser.open(uri),
            corner_radius=14,
            height=36,
            fg_color=pal["hover"],
            text_color=pal["ink"],
        ).pack(pady=(0, 8), padx=32, fill="x")

        ctk.CTkButton(
            win,
            text=f"🛡 방화벽 포트({self.server.bound_port}/{self.server.udp_port}) 자동 허용",
            command=lambda: _open_firewall_ports(self.server.bound_port, self.server.udp_port, parent=win),
            corner_radius=14,
            height=38,
            fg_color=pal["active"],
            text_color=pal["active_ink"],
        ).pack(pady=(0, 8), padx=32, fill="x")

        ctk.CTkButton(
            win,
            text="닫기",
            command=win.destroy,
            corner_radius=14,
            height=34,
            fg_color=pal["hover"],
            text_color=pal["ink"],
        ).pack(pady=(0, 14), padx=32, fill="x")

    def show_scr01_modal(self) -> None:
        self.root.deiconify()
        self.root.lift()
        if self._scr01_window and self._scr01_window.winfo_exists():
            self._scr01_window.focus()
            return

        pal = _theme_palette(self.config_data.get("theme", "haneul"), self.config_data.get("haneulSky", "auto"))
        win = ctk.CTkToplevel(self.root)
        win.title("하늘덱 — Android / Galaxy SCR01 USB 연결")
        self.root.update_idletasks()
        mx = max(20, self.root.winfo_x() + (self.root.winfo_width() - 500) // 2)
        my = max(20, self.root.winfo_y() + (self.root.winfo_height() - 520) // 2)
        win.geometry(f"500x520+{mx}+{my}")
        win.resizable(False, False)
        win.configure(fg_color=pal["card"])
        win.attributes("-topmost", True)
        self._scr01_window = win

        ctk.CTkLabel(
            win,
            text="📲 Android / SCR01 1클릭 USB 연결",
            font=ctk.CTkFont(family="Malgun Gothic", size=17, weight="bold"),
            text_color=pal["ink"],
        ).pack(pady=(18, 6))

        ctk.CTkLabel(
            win,
            text=(
                "지원: Android 8.0+ 스마트폰·태블릿 및 Galaxy SCR01 (USB 디버깅 켠 기기)\n"
                "USB-C 케이블로 연결한 뒤 아래 버튼을 누르면 APK 설치·실행이 자동 진행됩니다.\n"
                "(기기 화면에 'USB 디버깅 허용' 팝업이 뜨면 허용을 눌러 주세요)"
            ),
            font=ctk.CTkFont(family="Malgun Gothic", size=12),
            text_color=pal["ink_dim"],
            justify="center",
        ).pack(pady=(0, 10), padx=18)

        log_box = ctk.CTkTextbox(
            win,
            height=190,
            corner_radius=14,
            fg_color=pal["bg"],
            text_color=pal["ink"],
            font=ctk.CTkFont(family="Consolas", size=12),
        )
        log_box.pack(fill="both", expand=True, padx=22, pady=(0, 10))
        log_box.insert("end", "준비됨: SCR01이 USB로 연결되어 있는지 확인하세요.\n")
        log_box.configure(state="disabled")

        def append_log(msg: str) -> None:
            def _write() -> None:
                if not win.winfo_exists():
                    return
                log_box.configure(state="normal")
                log_box.insert("end", msg + "\n")
                log_box.see("end")
                log_box.configure(state="disabled")
            self.root.after(0, _write)

        reinstall_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            win,
            text="APK 강제 재설치 / 최신 버전 다시 받기",
            variable=reinstall_var,
            font=ctk.CTkFont(family="Malgun Gothic", size=12),
            text_color=pal["ink"],
        ).pack(pady=(0, 10))

        action_btn = ctk.CTkButton(
            win,
            text="🚀 지금 연결 & 하늘덱 실행",
            corner_radius=14,
            height=40,
            fg_color=pal["active"],
            text_color=pal["active_ink"],
            font=ctk.CTkFont(family="Malgun Gothic", size=13, weight="bold"),
        )
        action_btn.pack(pady=(0, 8), padx=22, fill="x")

        wifi_btn = ctk.CTkButton(
            win,
            text="📶 SCR01 Wi-Fi 설정 열기 (무선 연결용)",
            corner_radius=14,
            height=36,
            fg_color=pal["hover"],
            text_color=pal["ink"],
            font=ctk.CTkFont(family="Malgun Gothic", size=12),
        )
        wifi_btn.pack(pady=(0, 8), padx=22, fill="x")

        def _set_busy(busy: bool) -> None:
            def _upd() -> None:
                if not win.winfo_exists():
                    return
                state = "disabled" if busy else "normal"
                action_btn.configure(state=state)
                wifi_btn.configure(state=state)
            self.root.after(0, _upd)

        def _run_connect() -> None:
            _set_busy(True)
            append_log("──────────────────────────")
            def _worker() -> None:
                try:
                    connect_and_launch_scr01(
                        port=self.server.bound_port,
                        log=append_log,
                        force_reinstall=bool(reinstall_var.get()),
                    )
                except Exception as exc:
                    append_log(f"❌ 오류: {exc}")
                finally:
                    _set_busy(False)
            threading.Thread(target=_worker, daemon=True).start()

        def _run_wifi() -> None:
            _set_busy(True)
            def _worker() -> None:
                try:
                    open_scr01_wifi_settings(log=append_log)
                except Exception as exc:
                    append_log(f"❌ 오류: {exc}")
                finally:
                    _set_busy(False)
            threading.Thread(target=_worker, daemon=True).start()

        action_btn.configure(command=_run_connect)
        wifi_btn.configure(command=_run_wifi)

        ctk.CTkButton(
            win,
            text="닫기",
            command=win.destroy,
            corner_radius=14,
            height=34,
            fg_color=pal["hover"],
            text_color=pal["ink"],
        ).pack(pady=(0, 14), padx=22, fill="x")

    def _background_update_check(self) -> None:
        def _worker() -> None:
            try:
                info = check_for_update(APP_VERSION)
                if info.get("has_update"):
                    latest = info.get("latest", "")
                    def _notify() -> None:
                        if self._quitting:
                            return
                        try:
                            self.update_btn.configure(text=f"🔄 업데이트 v{latest}")
                            self.toast_var.set(f"✨ 새 버전 v{latest}이(가) 출시되었습니다! 상단 [🔄 업데이트]를 눌러 주세요.")
                        except Exception:
                            pass
                    self.root.after(0, _notify)
            except Exception:
                pass
        threading.Thread(target=_worker, daemon=True).start()

    def show_update_modal(self) -> None:
        self.root.deiconify()
        self.root.lift()
        if self._update_window and self._update_window.winfo_exists():
            self._update_window.focus()
            return

        pal = _theme_palette(self.config_data.get("theme", "haneul"), self.config_data.get("haneulSky", "auto"))
        win = ctk.CTkToplevel(self.root)
        win.title("하늘덱 — 업데이트 확인")
        self.root.update_idletasks()
        mx = max(20, self.root.winfo_x() + (self.root.winfo_width() - 480) // 2)
        my = max(20, self.root.winfo_y() + (self.root.winfo_height() - 440) // 2)
        win.geometry(f"480x440+{mx}+{my}")
        win.resizable(False, False)
        win.configure(fg_color=pal["card"])
        win.attributes("-topmost", True)
        self._update_window = win

        ctk.CTkLabel(
            win,
            text=f"🔄 하늘덱 업데이트 (현재 v{APP_VERSION})",
            font=ctk.CTkFont(family="Malgun Gothic", size=17, weight="bold"),
            text_color=pal["ink"],
        ).pack(pady=(18, 6))

        status_var = ctk.StringVar(value="🔍 GitHub에서 최신 버전 확인 중...")
        status_lbl = ctk.CTkLabel(
            win,
            textvariable=status_var,
            font=ctk.CTkFont(family="Malgun Gothic", size=14, weight="bold"),
            text_color=pal["ink"],
            justify="center",
        )
        status_lbl.pack(pady=(0, 10), padx=18)

        log_box = ctk.CTkTextbox(
            win,
            height=155,
            corner_radius=14,
            fg_color=pal["bg"],
            text_color=pal["ink"],
            font=ctk.CTkFont(family="Malgun Gothic", size=12),
        )
        log_box.pack(fill="both", expand=True, padx=22, pady=(0, 12))
        log_box.configure(state="disabled")

        def append_log(msg: str) -> None:
            def _write() -> None:
                if not win.winfo_exists():
                    return
                log_box.configure(state="normal")
                log_box.insert("end", msg + "\n")
                log_box.see("end")
                log_box.configure(state="disabled")
            self.root.after(0, _write)

        state: Dict[str, Any] = {"info": None}

        install_btn = ctk.CTkButton(
            win,
            text="⬇ 지금 업데이트 & 재시작",
            corner_radius=14,
            height=40,
            fg_color=pal["active"],
            text_color=pal["active_ink"],
            font=ctk.CTkFont(family="Malgun Gothic", size=13, weight="bold"),
            state="disabled",
        )
        install_btn.pack(pady=(0, 8), padx=22, fill="x")

        btn_row = ctk.CTkFrame(win, fg_color="transparent")
        btn_row.pack(pady=(0, 8), padx=22, fill="x")

        recheck_btn = ctk.CTkButton(
            btn_row,
            text="🔍 다시 확인",
            corner_radius=14,
            height=34,
            fg_color=pal["hover"],
            text_color=pal["ink"],
            font=ctk.CTkFont(family="Malgun Gothic", size=12),
        )
        recheck_btn.pack(side="left", expand=True, fill="x", padx=(0, 4))

        web_btn = ctk.CTkButton(
            btn_row,
            text="🌐 릴리스 열기",
            command=lambda: webbrowser.open(
                (state.get("info") or {}).get("release_url")
                or "https://github.com/hairuhi/haneul-deck/releases/latest"
            ),
            corner_radius=14,
            height=34,
            fg_color=pal["hover"],
            text_color=pal["ink"],
            font=ctk.CTkFont(family="Malgun Gothic", size=12),
        )
        web_btn.pack(side="left", expand=True, fill="x", padx=(4, 0))

        def _do_check() -> None:
            status_var.set("🔍 GitHub에서 최신 버전 확인 중...")
            append_log(f"🔍 현재 버전 v{APP_VERSION} — 최신 릴리스 확인 중...")
            install_btn.configure(state="disabled")
            recheck_btn.configure(state="disabled")

            def _worker() -> None:
                try:
                    info = check_for_update(APP_VERSION)
                    state["info"] = info
                    def _apply() -> None:
                        if not win.winfo_exists():
                            return
                        recheck_btn.configure(state="normal")
                        if info["has_update"]:
                            status_var.set(f"🎉 새 버전 v{info['latest']}이(가) 있습니다!")
                            if info.get("exe_url"):
                                install_btn.configure(state="normal")
                            notes = info.get("notes") or "새로운 개선 사항이 포함되어 있습니다."
                            append_log(f"✨ v{info['latest']} 업데이트 가능\n{notes}")
                        else:
                            status_var.set(f"✅ 지금이 최신 버전입니다! (v{APP_VERSION})")
                            append_log(f"✅ 확인 완료: 지금이 최신 버전(v{APP_VERSION})입니다.")
                    self.root.after(0, _apply)
                except Exception as exc:
                    def _err() -> None:
                        if not win.winfo_exists():
                            return
                        recheck_btn.configure(state="normal")
                        status_var.set("⚠ 업데이트 확인에 실패했습니다.")
                        append_log(f"❌ 오류: {exc}")
                    self.root.after(0, _err)
            threading.Thread(target=_worker, daemon=True).start()

        def _do_install() -> None:
            info = state.get("info") or {}
            exe_url = info.get("exe_url")
            if not exe_url:
                webbrowser.open(info.get("release_url") or "https://github.com/hairuhi/haneul-deck/releases/latest")
                return
            install_btn.configure(state="disabled")
            recheck_btn.configure(state="disabled")
            status_var.set("업데이트를 다운로드하고 있습니다...")

            def _worker() -> None:
                try:
                    should_quit = download_and_launch_updater(exe_url, append_log)
                    if should_quit:
                        def _finish_exit() -> None:
                            self.quit_app()
                            import os
                            os._exit(0)
                        self.root.after(250, _finish_exit)
                except Exception as exc:
                    def _err() -> None:
                        if not win.winfo_exists():
                            return
                        install_btn.configure(state="normal")
                        recheck_btn.configure(state="normal")
                        status_var.set("업데이트 적용에 실패했습니다.")
                        append_log(f"❌ 오류: {exc}")
                    self.root.after(0, _err)
            threading.Thread(target=_worker, daemon=True).start()

        install_btn.configure(command=_do_install)
        recheck_btn.configure(command=_do_check)

        ctk.CTkButton(
            win,
            text="닫기",
            command=win.destroy,
            corner_radius=14,
            height=34,
            fg_color=pal["hover"],
            text_color=pal["ink"],
        ).pack(pady=(0, 14), padx=22, fill="x")

        _do_check()

    def _create_tray_image(self) -> Image.Image:
        png_path = resource_path("assets/icon.png")
        if png_path.exists():
            return Image.open(png_path).convert("RGBA").resize((64, 64))
        img = Image.new("RGBA", (64, 64), (47, 120, 196, 255))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle((10, 10, 54, 54), radius=14, fill=(255, 255, 255, 220))
        return img

    def _start_tray_icon(self) -> None:
        if pystray is None:
            return
        try:
            menu = pystray.Menu(
                pystray.MenuItem("하늘덱 열기", lambda _i, _m: self.root.after(0, self._restore_window), default=True),
                pystray.MenuItem("연결 QR 코드 보기", lambda _i, _m: self.root.after(0, self.show_qr_modal)),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("완전 종료", lambda _i, _m: self.root.after(0, self.quit_app)),
            )
            self.tray_icon = pystray.Icon("HaneulDeck", self._create_tray_image(), APP_DISPLAY_NAME, menu)
            threading.Thread(target=self.tray_icon.run, daemon=True).start()
        except Exception:
            self.tray_icon = None

    def _restore_window(self) -> None:
        self.root.deiconify()
        self.root.state("normal")
        self.root.lift()
        self.root.focus_force()

    def _on_close_window(self) -> None:
        if self.tray_icon is not None:
            self.root.withdraw()
            if not self._tray_hint_shown:
                self._tray_hint_shown = True
                try:
                    self.tray_icon.notify(
                        "시스템 트레이에서 계속 실행 중입니다. 완전히 끄려면 트레이 아이콘을 우클릭하세요.",
                        APP_DISPLAY_NAME,
                    )
                except Exception:
                    pass
        else:
            self.quit_app()

    def quit_app(self) -> None:
        self._quitting = True
        try:
            self.server.stop()
        except Exception:
            pass
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
        try:
            self.root.destroy()
        except Exception:
            pass

    def run(self) -> None:
        self.root.mainloop()
