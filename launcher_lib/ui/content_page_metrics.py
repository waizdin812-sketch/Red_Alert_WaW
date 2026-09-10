"""Shared window-relative metrics for help and update pages."""
from PyQt5 import QtWidgets

from launcher_lib.core import config
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale, BASE_LOGICAL_HEIGHT


def content_metrics(size, widget):
    factor = max(0.35, min(size.width() / 1000.0, size.height() / 700.0))
    return ThemeMetrics(VisualScale(BASE_LOGICAL_HEIGHT * factor, widget.logicalDpiY()))


def tab_rule(metrics, width):
    height = metrics.scaled_size(config.GAME_HELP_TAB_BASE_HEIGHT)
    return (
        'QTabBar::tab { min-width: %dpx; height: %dpx; min-height: %dpx; '
        'max-height: %dpx; padding: 0px; border-width: 2px; '
        'font: %.6fpt "Microsoft YaHei"; } '
        'QTabBar::tab:selected { font: %.6fpt "Microsoft YaHei"; }'
        % (metrics.scaled_size(width), height, height, height,
           metrics.scaled_font(12), metrics.scaled_font(14)))


def apply_tab_bar_height(tab_widget, metrics):
    """Keep the visible tab bar height independent of its page-specific border."""
    tab_widget.tabBar().setFixedHeight(
        metrics.scaled_size(config.GAME_HELP_TAB_BASE_HEIGHT))


def apply_layout_metrics(root, metrics, baselines):
    """Scale every layout below ``root`` from its original rhythm."""
    layouts = []
    if root.layout() is not None:
        layouts.append(root.layout())
    layouts.extend(root.findChildren(QtWidgets.QLayout))

    seen = set()
    for layout in layouts:
        key = id(layout)
        if key in seen:
            continue
        seen.add(key)
        baseline = baselines.get(key)
        if baseline is None:
            margins = layout.contentsMargins()
            baseline = (
                margins.left(), margins.top(), margins.right(), margins.bottom(),
                layout.spacing(),
            )
            baselines[key] = baseline
        left, top, right, bottom, spacing = baseline
        layout.setContentsMargins(
            metrics.scaled_spacing(left), metrics.scaled_spacing(top),
            metrics.scaled_spacing(right), metrics.scaled_spacing(bottom),
        )
        if spacing >= 0:
            layout.setSpacing(metrics.scaled_spacing(spacing))
