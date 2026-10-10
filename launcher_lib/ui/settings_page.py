"""Responsive contract for the Designer-built launcher settings page."""

from PyQt5 import QtWidgets
from PyQt5.QtCore import Qt

from launcher_lib.core import config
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
        10: ('label_94',),
    }
    BUTTONS = (
        'pushButton_13', 'pushButton_2', 'pushButton_55', 'pushButton_57',
        'pushButton_52', 'pushButton_11', 'pushButton_51', 'pushButton_53',
        'pushButton_49', 'pushButton_60', 'pushButton_61', 'pushButton_62',
        'pushButton_58',
    )
    WIDE_BUTTONS = ('pushButton_49', 'pushButton_62', 'pushButton_58')
    COMBOS = ('comboBox', 'comboBox_window_style')
    CHECKBOXES = ('checkBox_2', 'checkBox', 'checkBox_3')
    ROW_LABELS = (
        'label_80', 'label_82', 'label_83', 'label_12', 'label_87',
        'label_91', 'label_13', 'label_11', 'label_kbn_mode', 'label_15',
        'label_23', 'label_window_style', 'label_frameless',
    )

    def __init__(self, host):
        self.host = host
        self.ui = host.ui
        ui = self.ui
        self.root = ui.scrollAreaWidgetContents_3
        self._available_size = ui.tab_7.size()
        self.root.setProperty('responsivePageManaged', True)
        ui.tab_7.setProperty('responsivePageManaged', True)
        self._install_non_waw_cleanup_option()
        self.ui.checkBox.setText(
            '强制窗口化运行游戏（黑屏时可尝试）\n'
            '需将 gamemd.exe 兼容性设为 16 位色；关闭时必须关闭该兼容性设置'
        )
        self.ui.checkBox.setFont(self.ui.checkBox_2.font())
        self.ui.checkBox.setStyleSheet(self.ui.checkBox_2.styleSheet())
        self.ui.label_25.hide()
        self.ui.checkBox.setWordWrap(True)
        self.ui.checkBox.setMinimumHeight(self.ui.checkBox.sizeHint().height())

    def _install_non_waw_cleanup_option(self):
        """Add the inner-test-only startup cleanup option before item 6."""
        if hasattr(self.ui, 'checkBox_auto_clean_non_waw'):
            return
        source_row = self.ui.horizontalLayout_38

        row = QtWidgets.QHBoxLayout()
        row.setContentsMargins(source_row.contentsMargins())
        row.setSpacing(source_row.spacing())
        label = QtWidgets.QLabel('5.打开实时计分', self.ui.frame_4)
        label.setObjectName('label_score_breakdown_overlay')
        checkbox = QtWidgets.QCheckBox(self.ui.frame_4)
        checkbox.setObjectName('checkBox_score_breakdown_overlay')
        checkbox.setText("在游戏运行中显示玩家实时分数")
        label.setFont(self.ui.label_23.font())
        label.setStyleSheet(self.ui.label_23.styleSheet())
        checkbox.setFont(self.ui.checkBox_2.font())
        checkbox.setStyleSheet(self.ui.checkBox_2.styleSheet())
        checkbox.setChecked(bool(self.host.user_config.get('score_breakdown_overlay', 0)))
        row.addWidget(label)
        row.addItem(QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding))
        row.addWidget(checkbox)
        self.ui.verticalLayout_17.insertLayout(self.ui.verticalLayout_17.indexOf(self.ui.label_86), row)
        self.ui.label_score_breakdown_overlay = label
        self.ui.checkBox_score_breakdown_overlay = checkbox
        checkbox.stateChanged.connect(lambda state: self.host._set_score_overlay_enabled(state != 0))
        if checkbox.isChecked():
            self.host._start_score_breakdown_overlay()

        row = QtWidgets.QHBoxLayout()
        row.setContentsMargins(source_row.contentsMargins())
        row.setSpacing(source_row.spacing())
        label = QtWidgets.QLabel('6.自动清理非WAW文件', self.ui.frame_4)
        label.setObjectName('label_auto_clean_non_waw')
        checkbox = QtWidgets.QCheckBox(self.ui.frame_4)
        checkbox.setObjectName('checkBox_auto_clean_non_waw')
        checkbox.setText("删除根目录未知的ini、csf文件")
        
        # Reuse the designer controls' exact visual metrics.
        label.setFont(self.ui.label_23.font())
        label.setStyleSheet(self.ui.label_23.styleSheet())
        checkbox.setFont(self.ui.checkBox_2.font())
        checkbox.setStyleSheet(self.ui.checkBox_2.styleSheet())
        checkbox.setChecked(bool(self.host.user_config.get('auto_clean_non_waw_files', 1)))
        row.addWidget(label)
        row.addItem(QtWidgets.QSpacerItem(
            20, 40, QtWidgets.QSizePolicy.Minimum,
            QtWidgets.QSizePolicy.Expanding))
        row.addWidget(checkbox)
        self.ui.verticalLayout_17.insertLayout(
            self.ui.verticalLayout_17.indexOf(self.ui.label_86), row)
        self.ui.label_auto_clean_non_waw = label
        self.ui.checkBox_auto_clean_non_waw = checkbox
        label.setVisible(bool(getattr(self.host, 'is_inner', False)))
        checkbox.setVisible(bool(getattr(self.host, 'is_inner', False)))
        checkbox.stateChanged.connect(
            lambda state: self.host.user_config.set('auto_clean_non_waw_files', int(state != 0))
        )

    def refresh_non_waw_cleanup_visibility(self):
        visible = bool(getattr(self.host, 'is_inner', False))
        for name in ('label_auto_clean_non_waw', 'checkBox_auto_clean_non_waw'):
            widget = getattr(self.ui, name, None)
            if widget is not None:
                widget.setVisible(visible)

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
        self.root.setMinimumWidth(0)

        outer = self.ui.horizontalLayout_30
        for index in range(outer.count()):
            item = outer.itemAt(index)
            if item.widget() is self.ui.frame_4:
                outer.setStretch(index, 1)
            elif item.spacerItem() is not None:
                item.spacerItem().changeSize(
                    0, 0, QtWidgets.QSizePolicy.Fixed,
                    QtWidgets.QSizePolicy.Minimum)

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
                label.setMinimumWidth(0)
                label.setMaximumWidth(16777215)
                label.setSizePolicy(QtWidgets.QSizePolicy.Expanding,
                                    QtWidgets.QSizePolicy.Preferred)
                label.setWordWrap(True)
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

        checkbox_names = self.CHECKBOXES + ('checkBox_auto_clean_non_waw', 'checkBox_score_breakdown_overlay')
        for name in checkbox_names:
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

        for cleanup_label in (getattr(self.ui, 'label_auto_clean_non_waw', None), getattr(self.ui, 'label_score_breakdown_overlay', None)):
          if cleanup_label is not None:
            font = cleanup_label.font()
            font.setPointSizeF(metrics.scaled_font(16))
            cleanup_label.setFont(font)
            cleanup_label.setMinimumWidth(0)
            cleanup_label.setSizePolicy(QtWidgets.QSizePolicy.Expanding,
                                        QtWidgets.QSizePolicy.Preferred)
            append_metric_stylesheet(
                cleanup_label, 'task-a-settings-metrics',
                '#%s { font-size: %.6fpt; }' % (
                    cleanup_label.objectName(), metrics.scaled_font(16)))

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

        self.ui.label_25.hide()
        self._apply_width_metrics(self._available_size)
        self.root.updateGeometry()

    def _apply_width_metrics(self, size):
        metrics = getattr(self, '_theme_metrics', None)
        if metrics is None:
            return
        available = max(
            1, size.width() - metrics.scaled_spacing(
                config.SETTINGS_CONTENT_HORIZONTAL_RESERVE))
        button_width = max(
            metrics.scaled_size(config.SETTINGS_BUTTON_BASE_WIDTH),
            round(available * config.SETTINGS_BUTTON_WIDTH_FACTOR),
            max(button.minimumSizeHint().width()
                for button in (getattr(self.ui, name) for name in self.BUTTONS)
                if button is not None),
        )
        for name in self.BUTTONS:
            button = getattr(self.ui, name, None)
            if button is None:
                continue
            button.setFixedWidth(button_width)
            button.setSizePolicy(QtWidgets.QSizePolicy.Fixed,
                                 QtWidgets.QSizePolicy.Fixed)

        control_gap = metrics.scaled_spacing(config.SETTINGS_CONTROL_COLUMN_GAP)
        self._control_gap = control_gap
        wide_control_width = button_width * 2 + control_gap
        for name in self.WIDE_BUTTONS:
            button = getattr(self.ui, name, None)
            if button is not None:
                button.setFixedWidth(wide_control_width)

        combo_width = max(
            metrics.scaled_size(config.SETTINGS_COMBO_BASE_WIDTH),
            round(available * config.SETTINGS_COMBO_WIDTH_FACTOR))
        for name in self.COMBOS:
            combo = getattr(self.ui, name, None)
            if combo is None:
                continue
            combo.setFixedWidth(wide_control_width)
            combo.setSizePolicy(QtWidgets.QSizePolicy.Fixed,
                                QtWidgets.QSizePolicy.Fixed)

        music_combo = getattr(self.host, '_music_pack_combo', None)
        if music_combo is not None:
            music_combo.setFixedWidth(combo_width)
        music_button = getattr(self.host, '_music_pack_dl_btn', None)
        if music_button is not None:
            music_button.setFixedWidth(button_width)

        label_width = max(
            1, round(available * config.SETTINGS_LABEL_COLUMN_WIDTH_FACTOR))
        label_padding = max(
            0, round(available * config.SETTINGS_LABEL_LEFT_PADDING_FACTOR))
        window_checkbox = getattr(self.ui, 'checkBox', None)
        if window_checkbox is not None:
            window_checkbox.setWordWrap(True)
            window_checkbox.setFixedWidth(max(180, available - label_width - control_gap))
            window_checkbox.setSizePolicy(QtWidgets.QSizePolicy.Fixed,
                                          QtWidgets.QSizePolicy.Preferred)
        for names in self.LABEL_SPECS.values():
            for name in names:
                label = getattr(self.ui, name, None)
                if label is not None:
                    append_metric_stylesheet(
                        label, 'task-a-settings-width',
                        '#%s { padding-left: %dpx; }' % (
                            label.objectName(), label_padding))
        for cleanup_label in (getattr(self.ui, 'label_auto_clean_non_waw', None), getattr(self.ui, 'label_score_breakdown_overlay', None)):
          if cleanup_label is not None:
            cleanup_label.setFixedWidth(label_width)
            cleanup_label.setSizePolicy(QtWidgets.QSizePolicy.Fixed,
                                        QtWidgets.QSizePolicy.Preferred)
            append_metric_stylesheet(
                cleanup_label, 'task-a-settings-width',
                '#%s { padding-left: %dpx; }' % (
                    cleanup_label.objectName(), label_padding))
        gap = control_gap
        row_labels = self.ROW_LABELS + ('label_auto_clean_non_waw', 'label_score_breakdown_overlay')
        for name in row_labels:
            label = getattr(self.ui, name, None)
            if label is None:
                continue
            label.setFixedWidth(label_width)
            label.setSizePolicy(QtWidgets.QSizePolicy.Fixed,
                                QtWidgets.QSizePolicy.Preferred)
            parent_layout = self._containing_layout(label)
            if parent_layout is None:
                continue
            for index in range(parent_layout.count()):
                spacer = parent_layout.itemAt(index).spacerItem()
                if spacer is not None:
                    spacer.changeSize(
                        gap, 0, QtWidgets.QSizePolicy.Fixed,
                        QtWidgets.QSizePolicy.Minimum)
            parent_layout.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)

    def _containing_layout(self, widget):
        for layout in self.ui.frame_4.findChildren(QtWidgets.QHBoxLayout):
            if layout.indexOf(widget) >= 0:
                return layout
        return None

    def relayout_for_size(self, size):
        self.set_embedded_mode(True)
        self._available_size = size
        self._apply_width_metrics(size)
        for layout_name in ('horizontalLayout_23', 'horizontalLayout_24',
                            'horizontalLayout_25', 'horizontalLayout_18',
                            'horizontalLayout_26', 'horizontalLayout_27',
                            'horizontalLayout_19', 'horizontalLayout_20',
                            'horizontalLayout_38', 'horizontalLayout_window_style',
                            'horizontalLayout_frameless'):
            layout = getattr(self.ui, layout_name, None)
            if layout is not None:
                # Normalize row margins and spacing so a two-button row has
                # exactly the same right-column width as a full-width button.
                layout.setContentsMargins(0, layout.contentsMargins().top(),
                                           0, layout.contentsMargins().bottom())
                layout.setSpacing(getattr(self, '_control_gap', 8))
                layout.invalidate()
                layout.activate()
