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
