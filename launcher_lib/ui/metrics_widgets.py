"""Small helpers that apply ThemeMetrics without owning page layout."""

from PyQt5 import QtCore, QtWidgets


def append_metric_stylesheet(widget, marker, rule):
    """Append an idempotent metrics rule to the latest business/theme style."""
    current = widget.styleSheet() or ''
    base_property = 'visualMetricsBaseStyle_' + marker.replace('-', '_')
    base = widget.property(base_property)
    marker_comment = '/* %s */' % marker
    if base is None or marker_comment not in current:
        base = current
        widget.setProperty(base_property, base)
    # Qt accepts bare declarations only when they are the entire stylesheet.
    # Preserve their implicit universal selector before adding qualified rules.
    if base.strip() and '{' not in base:
        base = '* {\n' + base + '\n}'
    updated = base + '\n' + marker_comment + '\n' + rule
    if updated != current:
        widget.setStyleSheet(updated)
    widget.setProperty('visualMetricsManaged', True)


def apply_control_metrics(widget, metrics, *, base_height=36,
                          base_font=10.0, min_width=0, style_factory=None):
    """Apply a control's baseline and lower bound, leaving width to layouts."""
    height = metrics.scaled_size(base_height)
    if style_factory is not None:
        style = style_factory(metrics)
        # setStyleSheet re-polishes the widget subtree; skip it when the
        # computed metrics stylesheet is unchanged (e.g. resize with the same
        # screen metrics).
        if style != (widget.styleSheet() or ''):
            widget.setStyleSheet(style)
    widget.setMaximumWidth(16777215)
    widget.setSizePolicy(QtWidgets.QSizePolicy.MinimumExpanding,
                         QtWidgets.QSizePolicy.Fixed)
    widget.setMinimumWidth(metrics.scaled_size(min_width) if min_width else 0)
    font = widget.font()
    font.setPointSizeF(metrics.scaled_font(base_font))
    widget.setFont(font)
    widget.ensurePolished()
    # Measure styled contents before locking the row height. The previous
    # fixed height must not dictate the next font's available space.
    target_height = max(height, widget.minimumSizeHint().height())
    if (widget.minimumHeight() != target_height
            or widget.maximumHeight() != target_height):
        widget.setFixedHeight(target_height)
    widget.setProperty('visualMetricsManaged', style_factory is not None)


def apply_page_layout_metrics(layout, metrics, *, margin=12, spacing=6):
    """Scale layout rhythm from design values; margins remain layout-owned."""
    value = metrics.scaled_spacing
    layout.setContentsMargins(value(margin), value(margin), value(margin), value(margin))
    layout.setSpacing(value(spacing))
