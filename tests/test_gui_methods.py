"""Static sanity checks for HaneulDeckGUI method bindings."""

import ast
from pathlib import Path


def test_gui_command_methods_exist() -> None:
    gui_path = Path(__file__).resolve().parent.parent / "windows" / "gui.py"
    tree = ast.parse(gui_path.read_text(encoding="utf-8"))

    cls = next(
        node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "HaneulDeckGUI"
    )
    methods = {node.name for node in cls.body if isinstance(node, ast.FunctionDef)}

    for expected in ("show_qr_modal", "show_scr01_modal", "quit_app", "_build_ui"):
        assert expected in methods, f"Missing HaneulDeckGUI.{expected}"
