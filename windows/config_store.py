"""Thread-safe JSON configuration persistence for Haneul Deck."""

from __future__ import annotations

import copy
import json
import os
import sys
import threading
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from presets import VALID_SKY_MODES, VALID_THEMES, VALID_UI_APPEARANCES, get_default_config


def get_config_path() -> Path:
    """Return the platform-appropriate configuration file path."""
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
        return base / "HaneulDeck" / "config.json"
    return Path.home() / ".config" / "haneul-deck" / "config.json"


def _sanitize_config(data: Any) -> Dict[str, Any]:
    default = get_default_config()
    if not isinstance(data, dict):
        return default

    theme = data.get("theme", default["theme"])
    if theme not in VALID_THEMES:
        theme = default["theme"]

    haneul_sky = data.get("haneulSky", default["haneulSky"])
    if haneul_sky not in VALID_SKY_MODES:
        haneul_sky = default["haneulSky"]

    ui_appearance = data.get("uiAppearance", default.get("uiAppearance", "system"))
    if ui_appearance not in VALID_UI_APPEARANCES:
        ui_appearance = "system"

    grid_cols = data.get("gridCols", default["gridCols"])
    grid_rows = data.get("gridRows", default["gridRows"])
    try:
        grid_cols = max(2, min(6, int(grid_cols)))
    except (TypeError, ValueError):
        grid_cols = 5
    try:
        grid_rows = max(2, min(4, int(grid_rows)))
    except (TypeError, ValueError):
        grid_rows = 3

    pages = data.get("pages")
    if not isinstance(pages, list) or not pages:
        pages = default["pages"]
    else:
        valid_pages = []
        for idx, page in enumerate(pages):
            if not isinstance(page, dict):
                continue
            buttons = []
            raw_buttons = page.get("buttons", [])
            if isinstance(raw_buttons, list):
                for b_idx, btn in enumerate(raw_buttons):
                    if not isinstance(btn, dict):
                        continue
                    entry = {
                        "id": str(btn.get("id") or f"btn_{idx}_{b_idx}"),
                        "slot": int(btn.get("slot", b_idx)),
                        "label": str(btn.get("label", "")),
                        "subtitle": str(btn.get("subtitle", "")),
                        "sfSymbol": str(btn.get("sfSymbol") or "sparkles"),
                        "neonColor": str(btn.get("neonColor") or "#4C9BEA"),
                        "actionType": str(btn.get("actionType") or "hotkey"),
                        "payload": str(btn.get("payload", "")),
                        "isToggle": bool(btn.get("isToggle", False)),
                    }
                    custom_icon = btn.get("customIcon")
                    if isinstance(custom_icon, str) and custom_icon.strip():
                        entry["customIcon"] = custom_icon.strip()
                    buttons.append(entry)
            valid_pages.append(
                {
                    "id": str(page.get("id") or f"page_{idx}"),
                    "title": str(page.get("title") or f"페이지 {idx + 1}"),
                    "icon": str(page.get("icon") or "sparkles"),
                    "accentColor": str(page.get("accentColor") or "#4C9BEA"),
                    "buttons": buttons,
                }
            )
        pages = valid_pages if valid_pages else default["pages"]

    return {
        "version": str(data.get("version") or default["version"]),
        "theme": theme,
        "haneulSky": haneul_sky,
        "uiAppearance": ui_appearance,
        "gridCols": grid_cols,
        "gridRows": grid_rows,
        "pages": pages,
    }


class ConfigStore:
    """Thread-safe JSON config store."""

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = path or get_config_path()
        self._lock = threading.RLock()
        self._data: Dict[str, Any] = self._load_from_disk()

    def _load_from_disk(self) -> Dict[str, Any]:
        if not self.path.exists():
            cfg = get_default_config()
            self._write_file(cfg)
            return cfg
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            return _sanitize_config(raw)
        except Exception:
            return get_default_config()

    def _write_file(self, data: Dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.path.with_suffix(".tmp")
        tmp_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp_path.replace(self.path)

    def get(self) -> Dict[str, Any]:
        with self._lock:
            return copy.deepcopy(self._data)

    def save(self, data: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock:
            sanitized = _sanitize_config(data)
            self._data = sanitized
            self._write_file(sanitized)
            return copy.deepcopy(sanitized)

    def update_theme(self, theme: Optional[str] = None, haneul_sky: Optional[str] = None) -> Tuple[str, str]:
        with self._lock:
            if theme in VALID_THEMES:
                self._data["theme"] = theme
            if haneul_sky in VALID_SKY_MODES:
                self._data["haneulSky"] = haneul_sky
            self._write_file(self._data)
            return self._data["theme"], self._data["haneulSky"]

    def update_grid(self, cols: int, rows: int) -> Tuple[int, int]:
        with self._lock:
            c = max(2, min(6, int(cols)))
            r = max(2, min(4, int(rows)))
            self._data["gridCols"] = c
            self._data["gridRows"] = r
            self._write_file(self._data)
            return c, r

    def reset_to_defaults(self) -> Dict[str, Any]:
        with self._lock:
            self._data = get_default_config()
            self._write_file(self._data)
            return copy.deepcopy(self._data)

    def find_button(self, button_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            for page in self._data.get("pages", []):
                for btn in page.get("buttons", []):
                    if btn.get("id") == button_id:
                        return copy.deepcopy(btn)
        return None
