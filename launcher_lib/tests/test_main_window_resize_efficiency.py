import ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock


SOURCE = Path(__file__).resolve().parents[1] / 'WAWlauncher.py'


def _resize_method():
    tree = ast.parse(SOURCE.read_text(encoding='utf-8-sig'))
    window = next(
        node for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == 'Window'
    )
    method = next(
        node for node in window.body
        if isinstance(node, ast.FunctionDef) and node.name == 'resizeEvent'
    )
    # The decorator only measures elapsed time; omit it to test resize behavior
    # without importing and constructing the full launcher window.
    method.decorator_list = []
    namespace = {
        'super': lambda: SimpleNamespace(resizeEvent=lambda _event: None),
        'QApplication': SimpleNamespace(primaryScreen=lambda: None),
        'get_logging_level': lambda: 'simple',
    }
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(SOURCE), 'exec'), namespace)
    return namespace['resizeEvent']


def test_resize_skips_reapplying_splitter_sizes_at_same_width():
    resize = _resize_method()
    splitter = SimpleNamespace(width=Mock(return_value=800), setSizes=Mock())
    window = SimpleNamespace(
        ui=SimpleNamespace(splitter=splitter),
        screen=lambda: None,
        _apply_sidebar_button_dpi_compensation=lambda: 1.0,
        _sidebar_button_dpi_logged=True,
    )

    resize(window, None)
    resize(window, None)

    splitter.setSizes.assert_called_once_with([600, 200])


def test_resize_updates_splitter_sizes_when_width_changes():
    resize = _resize_method()
    widths = iter((800, 1000))
    splitter = SimpleNamespace(width=lambda: next(widths), setSizes=Mock())
    window = SimpleNamespace(
        ui=SimpleNamespace(splitter=splitter),
        screen=lambda: None,
        _apply_sidebar_button_dpi_compensation=lambda: 1.0,
        _sidebar_button_dpi_logged=True,
    )

    resize(window, None)
    resize(window, None)

    assert splitter.setSizes.call_args_list[0].args[0] == [600, 200]
    assert splitter.setSizes.call_args_list[1].args[0] == [750, 250]
