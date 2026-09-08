"""Responsive contract for the Designer-built launcher settings page."""

from PyQt5 import QtWidgets
from PyQt5.QtCore import Qt

from launcher_lib.ui.metrics_widgets import (
    append_metric_stylesheet,
    apply_control_metrics,
    apply_page_layout_metrics,
)


class SettingsPageController:
    LABEL_SPECS = {
        16: (
            'label_84', 'label_80', 'label_82', 'label_83', 'label_12',
            'label_86', 'label_87', 'label_91', 'label_13', 'label_11',
            'label_kbn_mode', 'label_15', 'label_23', 'label_25',
            'label_window_style', 'label_frameless',
        ),
    }
    BUTTONS = (
        'pushButton_13', 'pushButton_2', 'pushButton_55', 'pushButton_57',
        'pushButton_52', 'pushButton_11', 'pushButton_51', 'pushButton_53',
        'pushButton_49', 'pushButton_60', 'pushButton_61', 'pushButton_62',
        'pushButton_58',
    )
    COMBOS = ('comboBox', 'comboBox_window_style')
    CHECKBOXES = ('checkBox_2', 'checkBox', 'checkBox_3')

    def __init__(self, host):
        self.host = host
        self.ui = host.ui
        ui = self.ui
        self.root = ui.scrollAreaWidgetContents_3
        self.root.setProperty('responsivePageManaged', True)
        ui.tab_7.setProperty('responsivePageManaged', True)

    def set_embedded_mode(self, enabled=True):
        if not enabled:
            return
        for widget in (self.root, self.ui.tab_7, self.ui.groupBox_2,
                       self.ui.frame_4):
            widget.setMinimumSize(0, 0)
            widget.setMaximumSize(16777215, 16777215)
            widget.setSizePolicy(
                QtWidgets.QSizePolicy.Expanding,
                QtWidgets.QSizePolicy.Preferred)
        self.ui.scrollArea_3.setWidgetResizable(True)
        self.ui.scrollArea_3.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff)

    def apply_visual_metrics(self, metrics):
        self._theme_metrics = metrics
        self.set_embedded_mode(True)
        for layout_name in ('verticalLayout_30', 'horizontalLayout_21',
                            'horizontalLayout_31', 'verticalLayout_17'):
            layout = getattr(self.ui, layout_name, None)
            if layout is not None:
                apply_page_layout_metrics(layout, metrics, margin=8, spacing=8)

        for base_font, names in self.LABEL_SPECS.items():
            for name in names:
                label = getattr(self.ui, name, None)
                if label is None:
                    continue
                font = label.font()
                font.setPointSizeF(metrics.scaled_font(base_font))
                label.setFont(font)
                append_metric_stylesheet(
                    label, 'task-a-settings-metrics',
                    '#%s { font-size: %.6fpt; }' % (
                        label.objectName(), metrics.scaled_font(base_font)))

        for name in self.BUTTONS:
            button = getattr(self.ui, name, None)
            if button is None:
                continue
            apply_control_metrics(button, metrics, base_height=40,
                                  base_font=13, min_width=90)
            append_metric_stylesheet(
                button, 'task-a-settings-metrics',
                '#%s { font-size: %.6fpt; padding: %dpx; '
                'border-radius: %dpx; }' % (
                    button.objectName(), metrics.scaled_font(13),
                    metrics.scaled_spacing(5), metrics.scaled_spacing(15)))

        for name in self.COMBOS:
            combo = getattr(self.ui, name, None)
            if combo is None:
                continue
            apply_control_metrics(combo, metrics, base_height=40,
                                  base_font=14, min_width=100)
            append_metric_stylesheet(
                combo, 'task-a-settings-metrics',
                '#%s { font-size: %.6fpt; border-radius: %dpx; }' % (
                    combo.objectName(), metrics.scaled_font(14),
                    metrics.scaled_spacing(12)))

        for name in self.CHECKBOXES:
            checkbox = getattr(self.ui, name, None)
            if checkbox is None:
                continue
            font = checkbox.font()
            font.setPointSizeF(metrics.scaled_font(11))
            checkbox.setFont(font)
            checkbox.setMinimumHeight(checkbox.minimumSizeHint().height())
            append_metric_stylesheet(
                checkbox, 'task-a-settings-metrics',
                '#%s { font-size: %.6fpt; }' % (
                    checkbox.objectName(), metrics.scaled_font(11)))

        title = getattr(self.host, '_music_pack_title_lbl', None)
        if title is not None:
            append_metric_stylesheet(
                title, 'task-a-settings-metrics',
                'QLabel { font-size: %.6fpt; }' % metrics.scaled_font(16))
        combo = getattr(self.host, '_music_pack_combo', None)
        if combo is not None:
            apply_control_metrics(combo, metrics, base_height=36,
                                  base_font=13, min_width=140)
            append_metric_stylesheet(
                combo, 'task-a-settings-metrics',
                'QComboBox { font-size: %.6fpt; }' % metrics.scaled_font(13))
        download = getattr(self.host, '_music_pack_dl_btn', None)
        if download is not None:
            apply_control_metrics(download, metrics, base_height=36,
                                  base_font=13, min_width=90)
            append_metric_stylesheet(
                download, 'task-a-settings-metrics',
                'QPushButton { font-size: %.6fpt; border-radius: %dpx; }' % (
                    metrics.scaled_font(13), metrics.scaled_spacing(15)))
        progress = getattr(self.host, '_music_pack_progress', None)
        if progress is not None:
            apply_control_metrics(progress, metrics, base_height=16,
                                  base_font=9)
            progress.setMinimumWidth(metrics.scaled_size(100))
        current = getattr(self.host, '_music_pack_current_lbl', None)
        if current is not None:
            append_metric_stylesheet(
                current, 'task-a-settings-metrics',
                'QLabel { font-size: %.6fpt; }' % metrics.scaled_font(11))

        self.root.updateGeometry()

    def relayout_for_size(self, size):
        self.set_embedded_mode(True)
        for layout_name in ('horizontalLayout_23', 'horizontalLayout_24',
                            'horizontalLayout_25', 'horizontalLayout_18',
                            'horizontalLayout_26', 'horizontalLayout_27',
                            'horizontalLayout_19', 'horizontalLayout_20',
                            'horizontalLayout_38', 'horizontalLayout_window_style',
                            'horizontalLayout_frameless'):
            layout = getattr(self.ui, layout_name, None)
            if layout is not None:
                layout.invalidate()
                layout.activate()
