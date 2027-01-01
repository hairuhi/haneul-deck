"""Static sanity checks for HaneulDeckGUI, web_client DOM refs, and updater."""

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "windows"))

import updater  # noqa: E402
import web_client  # noqa: E402


def test_gui_command_methods_exist() -> None:
    gui_path = ROOT / "windows" / "gui.py"
    tree = ast.parse(gui_path.read_text(encoding="utf-8"))

    cls = next(
        node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "HaneulDeckGUI"
    )
    methods = {node.name for node in cls.body if isinstance(node, ast.FunctionDef)}

    for expected in ("show_qr_modal", "show_scr01_modal", "show_update_modal", "quit_app", "_build_ui"):
        assert expected in methods, f"Missing HaneulDeckGUI.{expected}"


def test_gui_ctkfont_sizes_are_integers() -> None:
    gui_src = (ROOT / "windows" / "gui.py").read_text(encoding="utf-8")
    tree = ast.parse(gui_src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "CTkFont":
            for kw in node.keywords:
                if kw.arg == "size" and isinstance(kw.value, ast.Constant):
                    assert isinstance(kw.value.value, int), (
                        f"CTkFont size must be int, got {kw.value.value!r} on line {node.lineno}"
                    )


def test_web_client_dom_ids_exist() -> None:
    html = web_client.render_pwa_html()
    defined_ids = set(re.findall(r'\bid="([^"]+)"', html))
    queried_ids = set(re.findall(r'document\.getElementById\("([^"]+)"\)', html))
    missing = queried_ids - defined_ids
    assert not missing, f"JS queries missing DOM IDs: {sorted(missing)}"


def test_updater_version_comparison() -> None:
    assert updater.is_newer_version("1.2.8", "1.2.7") is True
    assert updater.is_newer_version("v1.3.0", "1.2.9") is True
    assert updater.is_newer_version("1.2.7", "1.2.7") is False
    assert updater.is_newer_version("1.2.1", "1.2.7") is False


def test_presets_symbols_and_system_actions() -> None:
    import engine as eng_mod
    import presets

    assert len(presets.SF_SYMBOLS) >= 50
    for sym in presets.SF_SYMBOLS:
        glyph, kor = presets.SF_SYMBOL_META[sym]
        assert glyph and kor

    deck_engine = eng_mod.DeckEngine()
    for _, payload in presets.ACTION_PAYLOAD_PRESETS["system"]:
        ok, _, msg = deck_engine.execute_button(
            {"id": f"sys_{payload}", "label": payload, "actionType": "system", "payload": payload}
        )
        assert ok, f"System action {payload!r} failed: {msg}"

    for _, payload in presets.ACTION_PAYLOAD_PRESETS["hotkey"]:
        ok, _, msg = deck_engine.execute_button(
            {"id": f"hk_{payload}", "label": payload, "actionType": "hotkey", "payload": payload}
        )
        assert ok, f"Hotkey preset {payload!r} failed: {msg}"

    gui_src = (ROOT / "windows" / "gui.py").read_text(encoding="utf-8")
    assert "symbol_menu" not in gui_src, "Stale symbol_menu reference found in windows/gui.py"


def test_gui_init_attributes_defined() -> None:
    gui_path = ROOT / "windows" / "gui.py"
    tree = ast.parse(gui_path.read_text(encoding="utf-8"))
    cls = next(
        node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "HaneulDeckGUI"
    )
    init_fn = next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == "__init__")
    assigned_in_init = set()
    for node in ast.walk(init_fn):
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name) and t.value.id == "self":
                    assigned_in_init.add(t.attr)
        elif isinstance(node, ast.AnnAssign):
            t = node.target
            if isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name) and t.value.id == "self":
                assigned_in_init.add(t.attr)

    for required in (
        "_grid_resize_after",
        "_recording_hotkey",
        "_hotkey_bind_id",
        "_symbol_buttons",
        "_current_preset_map",
        "_custom_icon",
        "_tile_images",
    ):
        assert required in assigned_in_init, f"HaneulDeckGUI.__init__ missing self.{required}"


def test_v160_colors_and_config_sanitization() -> None:
    import config_store
    import presets

    assert len(presets.NEON_COLORS) >= 16
    raw = {
        "theme": "haneul",
        "haneulSky": "auto",
        "uiAppearance": "dark",
        "gridCols": 5,
        "gridRows": 2,
        "pages": [
            {
                "id": "p1",
                "title": "테스트",
                "buttons": [
                    {
                        "id": "b1",
                        "slot": 0,
                        "label": "커스텀",
                        "sfSymbol": "sparkles",
                        "customIcon": "🚀",
                        "neonColor": "#123456",
                        "actionType": "system",
                        "payload": "lock",
                    }
                ],
            }
        ],
    }
    clean = config_store._sanitize_config(raw)
    assert clean["uiAppearance"] == "dark"
    assert clean["pages"][0]["buttons"][0]["customIcon"] == "🚀"



