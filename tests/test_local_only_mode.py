"""Regression checks for the 141 local-only personal-data mode."""

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _method_body(path, class_name, method_name):
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            for method in node.body:
                if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)) and method.name == method_name:
                    body = list(method.body)
                    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                        body.pop(0)
                    return body
    raise AssertionError(f"missing {class_name}.{method_name}")


def test_personal_cloud_hooks_are_disabled():
    path = ROOT / "launcher_lib/ui/kanbanniang_mixin.py"
    names = (
        "kanbanniang_signin",
        "_upload_progress_to_cloud",
        "_sync_progress_from_cloud_on_open",
        "_sync_progress_from_cloud_async",
        "_sync_avatar_from_cloud_async",
        "_ensure_user_code",
        "_show_user_code_dialog",
    )
    for name in names:
        body = _method_body(path, "KanbanniangMixin", name)
        assert isinstance(body[0], ast.Return), name


def test_sign_in_reward_conditions_are_open():
    path = ROOT / "launcher_lib/ui/playerinfo_system.py"
    body = _method_body(path, "PlayinfoSystem", "_is_kbn_reward_unlocked")
    source = ast.unparse(ast.Module(body=body, type_ignores=[]))
    assert "ctype == 'sign_days'" in source
    assert "continue" in source


def test_bulletin_legacy_callback_is_disabled():
    path = ROOT / "WAWlauncher.py"
    body = _method_body(path, "Window", "_show_bulletin_in_commander")
    assert isinstance(body[0], ast.Return)
