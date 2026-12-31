"""Static sanity checks for HaneulDeckGUI method bindings and updater version comparison."""

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "windows"))

import updater  # noqa: E402


def test_gui_command_methods_exist() -> None:
    gui_path = ROOT / "windows" / "gui.py"
    tree = ast.parse(gui_path.read_text(encoding="utf-8"))

    cls = next(
        node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "HaneulDeckGUI"
    )
    methods = {node.name for node in cls.body if isinstance(node, ast.FunctionDef)}

    for expected in ("show_qr_modal", "show_scr01_modal", "show_update_modal", "quit_app", "_build_ui"):
        assert expected in methods, f"Missing HaneulDeckGUI.{expected}"


def test_updater_version_comparison() -> None:
    assert updater.is_newer_version("1.2.3", "1.2.2") is True
    assert updater.is_newer_version("v1.3.0", "1.2.9") is True
    assert updater.is_newer_version("1.2.2", "1.2.2") is False
    assert updater.is_newer_version("1.2.1", "1.2.2") is False
