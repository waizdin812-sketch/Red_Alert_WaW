"""Responsive contract for the Designer-built launcher settings page."""

from PyQt5 import QtWidgets
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QTextLayout, QTextOption

from launcher_lib.core import config
from launcher_lib.ui.metrics_widgets import (
    append_metric_stylesheet,
    apply_control_metrics,
    apply_page_layout_metrics,
)


import re


def _is_numbered_title(text):
    """Numbered section headings like '2.轮核设置'; bare text is a subtitle."""
    plain = re.sub(r'<[^>]+>', '', text or '').strip()
    return re.match(r'^[0-9]+[.、．]', plain) is not None


class SettingsPageController:
    LABEL_SPECS = {
        16: (
            'label_84', 'label_80', 'label_82', 'label_window_resolution',
            'label_renderer', 'label_shader', 'label_83', 'label_12',
            'label_86', 'label_87', 'label_91', 'label_13', 'label_11',
            'label_kbn_mode', 'label_15', 'label_23', 'label_25',
            'label_kbn_style', 'label_legacy_import',
            'label_window_style', 'label_frameless',
        ),
        10: ('label_94',),
    }
    # Unnumbered sub-headings (e.g. 游戏内分辨率, 渲染器) render smaller and indented one level.
    SUBTITLE_FONT_DELTA = 1
    SUBTITLE_INDENT = 16
    STATIC_SUBTITLES = ('label_82', 'label_window_resolution', 'label_renderer', 'label_shader',
                        'label_12', 'label_kbn_style')
    BUTTONS = (
        'pushButton_55', 'pushButton_57',
        'pushButton_52', 'pushButton_11', 'pushButton_51', 'pushButton_53',
        'pushButton_49', 'pushButton_60', 'pushButton_61', 'pushButton_62',
        'pushButton_58', 'pushButton_kbn_style', 'pushButton_legacy_import',
    )

    WIDE_BUTTONS = ('pushButton_49', 'pushButton_62', 'pushButton_58', 'pushButton_legacy_import')
    COMBOS = ('comboBox_display_mode', 'comboBox', 'comboBox_window_resolution',
              'comboBox_renderer', 'comboBox_shader', 'comboBox_window_style')
    CHECKBOXES = ('checkBox_2', 'checkBox', 'checkBox_3')
    ROW_LABELS = (
        'label_80', 'label_82', 'label_window_resolution', 'label_renderer', 'label_shader',
        'label_83', 'label_12', 'label_87',
        'label_91', 'label_13', 'label_11', 'label_kbn_mode', 'label_15',
        'label_23', 'label_window_style', 'label_frameless',
        'label_kbn_style', 'label_legacy_import',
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
        self.ui.checkBox.setMinimumHeight(self.ui.checkBox.sizeHint().height())
        self._window_checkbox_text = self.ui.checkBox.text()
        self._install_kanbanniang_controls()
        self._install_legacy_import()
        self._install_display_mode()
        self._install_window_resolution()
        self._install_graphics_options()

    def _install_legacy_import(self):
        ui = self.ui
        row = QtWidgets.QHBoxLayout()
        label = QtWidgets.QLabel('7.用户信息导入', ui.frame_4)
        label.setObjectName('label_legacy_import')
        label.setStyleSheet(ui.label_15.styleSheet())
        button = QtWidgets.QPushButton('选择旧启动器', ui.frame_4)
        button.setObjectName('pushButton_legacy_import')
        button.setStyleSheet(ui.pushButton_58.styleSheet().replace(
            'pushButton_58', 'pushButton_legacy_import'))
        button.setToolTip('从旧启动器导入个人资料、设置、游戏文件和存档')
        button.clicked.connect(self._import_from_old_launcher)
        row.addWidget(label)
        row.addItem(QtWidgets.QSpacerItem(
            20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding))
        row.addWidget(button)
        ui.label_legacy_import = label
        ui.pushButton_legacy_import = button
        ui.horizontalLayout_legacy_import = row
        ui.verticalLayout_17.insertLayout(
            ui.verticalLayout_17.indexOf(ui.horizontalLayout_38) + 1, row)

    def _import_from_old_launcher(self):
        from launcher_lib.ui.legacy_import import import_from_old_launcher
        import_from_old_launcher(self.host)

    def _install_display_mode(self):
        import configparser
        from launcher_lib.core.display_mode import is_windowed_mode
        path = self._ddraw_path()
        full, window = self.ui.radioButton_fullscreen, self.ui.radioButton_windowed
        group = QtWidgets.QButtonGroup(full)
        group.setExclusive(True)
        group.addButton(full)
        group.addButton(window)

        def sync():
            try:
                windowed = is_windowed_mode(path)
            except (configparser.Error, OSError, ValueError):
                windowed = False
            (window if windowed else full).setChecked(True)
            self.ui.comboBox_window_resolution.setEnabled(windowed)

        def change(button):
            if button is window:
                self.host.set_windowed(False)
            else:
                self.host.button13()
            sync()

        sync()
        for button in group.buttons():
            button.setEnabled(path.is_file())
        group.buttonClicked.connect(change)

    def _install_window_resolution(self):
        from launcher_lib.core.display_mode import WINDOW_RESOLUTION_PRESETS, resolution_presets
        combo = self.ui.comboBox_window_resolution
        combo.setToolTip('窗口化模式下游戏窗口的大小，下次启动游戏时生效。')
        width, height = self._desktop_resolution()
        combo.addItem(f'{width}x{height}（默认分辨率）', '')
        for value in resolution_presets((width, height), WINDOW_RESOLUTION_PRESETS):
            combo.addItem(value, value)
        combo.addItem('自定义分辨率', 'custom')
        self._window_resolution_dialog = None
        self._select_window_resolution()
        combo.activated.connect(self._window_resolution_activated)

    def _ddraw_path(self):
        from pathlib import Path
        return Path(getattr(self.host, 'realpath', '') or '.') / 'ddraw.ini'

    def _desktop_resolution(self):
        screen = self.host.screen() or QtWidgets.QApplication.primaryScreen()
        size, dpr = screen.geometry().size(), screen.devicePixelRatio()
        return round(size.width() * dpr), round(size.height() * dpr)

    def _select_window_resolution(self):
        from launcher_lib.core.display_mode import parse_window_resolution
        combo = self.ui.comboBox_window_resolution
        desktop = self._desktop_resolution()
        size = parse_window_resolution(
            self.host.user_config.get('window_resolution', ''), desktop)
        value = '' if size in (None, desktop) else '%dx%d' % size
        if combo.findData(value) < 0:
            combo.insertItem(combo.count() - 1, value, value)
        combo.setCurrentIndex(combo.findData(value))

    def _save_window_resolution(self, value):
        self.host.user_config.set('window_resolution', value)
        self.host.user_config.save_if_dirty()
        self._select_window_resolution()

    def _window_resolution_activated(self, _index):
        value = self.ui.comboBox_window_resolution.currentData()
        if value != 'custom':
            self._save_window_resolution(value)
            return
        self._select_window_resolution()  # 取消自定义时保留原选择
        if self._window_resolution_dialog is None:
            from launcher_lib.ui.dialog import ResolutionSetting
            dialog = ResolutionSetting()
            dialog.setParent(self.host, Qt.Dialog)
            dialog.setWindowTitle('自定义窗口分辨率')
            dialog.ui.pushButton.clicked.connect(self._apply_custom_window_resolution)
            self._window_resolution_dialog = dialog
        self._window_resolution_dialog.ui.label_2.clear()
        self._window_resolution_dialog.show()

    def _apply_custom_window_resolution(self):
        from launcher_lib.core.display_mode import parse_window_resolution
        dialog = self._window_resolution_dialog
        desktop = self._desktop_resolution()
        size = parse_window_resolution(
            f'{dialog.ui.lineEdit.text().strip()}x{dialog.ui.lineEdit_2.text().strip()}', desktop)
        if size is None:
            dialog.ui.label_2.setText('分辨率无效：请输入 640x480 ~ %dx%d' % desktop)
            return
        self._save_window_resolution('' if size == desktop else '%dx%d' % size)
        dialog.close()

    def _install_graphics_options(self):
        import configparser
        from launcher_lib.core.display_mode import graphics_options, set_graphics_option
        ui = self.ui
        path = self._ddraw_path()
        try:
            renderer, shader, shaders = graphics_options(path)
        except (configparser.Error, OSError, ValueError):
            return
        renderers = ['auto', 'opengl', 'direct3d9', 'gdi']
        if renderer not in renderers:
            renderers.append(renderer)

        def save(combo, key):
            try:
                set_graphics_option(path, key, combo.currentData())
                combo.setProperty('savedIndex', combo.currentIndex())
            except (OSError, ValueError) as exc:
                combo.setCurrentIndex(combo.property('savedIndex'))
                QtWidgets.QMessageBox.warning(self.host, '画面设置', str(exc))

        index = ui.verticalLayout_17.indexOf(ui.horizontalLayout_18)
        for key, title, selected, choices in (
                ('renderer', '渲染器', renderer, renderers), ('shader', '着色器', shader, [''] + shaders)):
            row = QtWidgets.QHBoxLayout()
            label = QtWidgets.QLabel(title, ui.frame_4)
            label.setObjectName('label_' + key)
            label.setStyleSheet(ui.label_12.styleSheet())
            setattr(ui, 'label_' + key, label)
            combo = QtWidgets.QComboBox(ui.frame_4)
            combo.setObjectName('comboBox_' + key)
            combo.setStyleSheet(ui.comboBox.styleSheet().replace('#comboBox', '#' + combo.objectName()))
            setattr(ui, combo.objectName(), combo)
            for option in choices:
                combo.addItem(option or '关闭', option)
            combo.setCurrentIndex(combo.findData(selected))
            combo.setProperty('savedIndex', combo.currentIndex())
            combo.activated.connect(lambda _, c=combo, k=key: save(c, k))
            combo.setEnabled(path.is_file())
            row.addWidget(label)
            row.addStretch()
            row.addWidget(combo)
            setattr(ui, 'horizontalLayout_' + key, row)
            ui.verticalLayout_17.insertLayout(index, row)
            index += 1
        ui.comboBox_shader.setToolTip('着色器需要 OpenGL。可将 .glsl 文件放入 Shaders 目录。')

    def _install_kanbanniang_controls(self):
        """Replace the legacy mode button and expose character style settings."""
        ui = self.ui
        ui.pushButton_62.hide()
        ui.label_kbn_mode.setText('窗口内模式')
        checkbox = QtWidgets.QCheckBox(
            '窗口内/桌面模式\n（按住鼠标滚轮拖动看板娘，滑动滚轮缩放）',
            ui.frame_4)
        checkbox.setObjectName('checkBox_kbn_desktop_mode')
        checkbox.setFont(ui.checkBox_2.font())
        checkbox.setStyleSheet(ui.checkBox_2.styleSheet())
        checkbox.setMinimumHeight(checkbox.sizeHint().height())
        # Stored value 1 is embedded/window mode, 0 is desktop mode.
        checkbox.setChecked(bool(getattr(
            self.host, 'kbn_windowset', self.host.user_config.get('kbn_windowset', 1))))
        checkbox.clicked.connect(self.host.button62)
        ui.horizontalLayout_28.addWidget(checkbox)
        self.host._kbn_mode_checkbox = checkbox
        self._kbn_mode_checkbox_text = checkbox.text()

        style_row = QtWidgets.QHBoxLayout()
        style_row.setContentsMargins(ui.horizontalLayout_28.contentsMargins())
        style_row.setSpacing(ui.horizontalLayout_28.spacing())
        style_label = QtWidgets.QLabel('看板娘风格', ui.frame_4)
        style_label.setObjectName('label_kbn_style')
        ui.label_kbn_style = style_label
        style_label.setFont(ui.label_kbn_mode.font())
        style_label.setStyleSheet(ui.label_kbn_mode.styleSheet())
        style_button = QtWidgets.QPushButton('更换风格', ui.frame_4)
        style_button.setObjectName('pushButton_kbn_style')
        ui.pushButton_kbn_style = style_button
        style_button.setFont(ui.pushButton_60.font())
        style_button.setStyleSheet(ui.pushButton_60.styleSheet().replace(
            'pushButton_60', 'pushButton_kbn_style'))
        style_button.clicked.connect(self.host._open_character_select)
        style_row.addWidget(style_label)
        style_row.addStretch()
        style_row.addWidget(style_button)
        ui.horizontalLayout_kbn_style = style_row
        # Keep this row immediately before the mode row, matching the
        # designer's existing settings-row spacing and alignment.
        ui.verticalLayout_17.insertLayout(
            ui.verticalLayout_17.indexOf(ui.horizontalLayout_28), style_row)
        self.host._kbn_style_button = style_button
        self.host._kbn_style_label = style_label

    def _install_non_waw_cleanup_option(self):
        """Add the inner-test-only startup cleanup option before item 6."""
        if hasattr(self.ui, 'checkBox_auto_clean_non_waw'):
            return
        source_row = self.ui.horizontalLayout_38

        row = QtWidgets.QHBoxLayout()
        row.setContentsMargins(source_row.contentsMargins())
        row.setSpacing(source_row.spacing())
        label = QtWidgets.QLabel('3.打开实时计分', self.ui.frame_4)
        label.setObjectName('label_score_breakdown_overlay')
        checkbox = QtWidgets.QCheckBox(self.ui.frame_4)
        checkbox.setObjectName('checkBox_score_breakdown_overlay')
        checkbox.setText("在游戏运行中显示玩家实时分数")
        label.setFont(self.ui.label_23.font())
        label.setStyleSheet(self.ui.label_23.styleSheet())
        checkbox.setFont(self.ui.checkBox_2.font())
        checkbox.setStyleSheet(self.ui.checkBox_2.styleSheet())
        user_config = getattr(self.host, 'user_config', None)
        checkbox.setChecked(bool(user_config.get('score_breakdown_overlay', 0))
                            if user_config is not None else False)
        row.addWidget(label)
        row.addItem(QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding))
        row.addWidget(checkbox)
        self.ui.verticalLayout_17.insertLayout(self.ui.verticalLayout_17.indexOf(self.ui.label_86), row)
        self.ui.label_score_breakdown_overlay = label
        self.ui.checkBox_score_breakdown_overlay = checkbox
        set_overlay = getattr(self.host, '_set_score_overlay_enabled', None)
        if callable(set_overlay):
            checkbox.stateChanged.connect(lambda state: set_overlay(state != 0))
        if checkbox.isChecked() and callable(getattr(self.host, '_start_score_breakdown_overlay', None)):
            self.host._start_score_breakdown_overlay()

        row = QtWidgets.QHBoxLayout()
        row.setContentsMargins(source_row.contentsMargins())
        row.setSpacing(source_row.spacing())
        label = QtWidgets.QLabel('4.自动清理非WAW文件', self.ui.frame_4)
        label.setObjectName('label_auto_clean_non_waw')
        checkbox = QtWidgets.QCheckBox(self.ui.frame_4)
        checkbox.setObjectName('checkBox_auto_clean_non_waw')
        checkbox.setText("删除根目录未知的ini、csf文件")
        
        # Reuse the designer controls' exact visual metrics.
        label.setFont(self.ui.label_23.font())
        label.setStyleSheet(self.ui.label_23.styleSheet())
        checkbox.setFont(self.ui.checkBox_2.font())
        checkbox.setStyleSheet(self.ui.checkBox_2.styleSheet())
        checkbox.setChecked(bool(user_config.get('auto_clean_non_waw_files', 1))
                            if user_config is not None else True)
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
        if user_config is not None and hasattr(user_config, 'set'):
            checkbox.stateChanged.connect(
                lambda state: user_config.set(
                    'auto_clean_non_waw_files', int(state != 0))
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
                pt = metrics.scaled_font(base_font)
                if name in self.STATIC_SUBTITLES or not _is_numbered_title(label.text()):
                    pt -= metrics.scaled_size(self.SUBTITLE_FONT_DELTA)
                font.setPointSizeF(pt)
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

        style_label = getattr(self.host, '_kbn_style_label', None)
        style_button = getattr(self.host, '_kbn_style_button', None)
        if style_label is not None:
            font = style_label.font()
            font.setPointSizeF(metrics.scaled_font(16 - self.SUBTITLE_FONT_DELTA))
            style_label.setFont(font)
            style_label.setMinimumHeight(style_label.sizeHint().height())
        if style_button is not None:
            apply_control_metrics(style_button, metrics, base_height=40,
                                  base_font=13, min_width=90)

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

        for button in (self.ui.radioButton_fullscreen, self.ui.radioButton_windowed):
            font = button.font()
            font.setPointSizeF(metrics.scaled_font(14))
            button.setFont(font)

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

        kbn_mode_checkbox = getattr(self.host, '_kbn_mode_checkbox', None)
        if kbn_mode_checkbox is not None:
            font = kbn_mode_checkbox.font()
            font.setPointSizeF(metrics.scaled_font(11))
            kbn_mode_checkbox.setFont(font)
            self._wrap_kbn_mode_checkbox(kbn_mode_checkbox.width())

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
        self.ui.label_25.setMinimumHeight(metrics.scaled_size(100))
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
            window_checkbox.setFixedWidth(wide_control_width)
            window_checkbox.setSizePolicy(QtWidgets.QSizePolicy.Fixed,
                                          QtWidgets.QSizePolicy.Preferred)
            self._wrap_window_checkbox(wide_control_width)
        kbn_mode_checkbox = getattr(self.host, '_kbn_mode_checkbox', None)
        if kbn_mode_checkbox is not None:
            kbn_mode_checkbox.setFixedWidth(wide_control_width)
            kbn_mode_checkbox.setSizePolicy(QtWidgets.QSizePolicy.Fixed,
                                            QtWidgets.QSizePolicy.Preferred)
            self._wrap_kbn_mode_checkbox(wide_control_width)
        for names in self.LABEL_SPECS.values():
            for name in names:
                label = getattr(self.ui, name, None)
                if label is not None:
                    pad = label_padding
                    if name in self.STATIC_SUBTITLES or not _is_numbered_title(label.text()):
                        pad += metrics.scaled_size(self.SUBTITLE_INDENT)
                    append_metric_stylesheet(
                        label, 'task-a-settings-width',
                        '#%s { padding-left: %dpx; }' % (
                            label.objectName(), pad))
        for cleanup_label in (getattr(self.ui, 'label_auto_clean_non_waw', None), getattr(self.ui, 'label_score_breakdown_overlay', None)):
          if cleanup_label is not None:
            cleanup_label.setFixedWidth(label_width)
            cleanup_label.setSizePolicy(QtWidgets.QSizePolicy.Fixed,
                                        QtWidgets.QSizePolicy.Preferred)
            append_metric_stylesheet(
                cleanup_label, 'task-a-settings-width',
                '#%s { padding-left: %dpx; }' % (
                    cleanup_label.objectName(), label_padding))
        style_label = getattr(self.host, '_kbn_style_label', None)
        style_button = getattr(self.host, '_kbn_style_button', None)
        if style_label is not None:
            style_label.setFixedWidth(label_width)
            style_label.setSizePolicy(QtWidgets.QSizePolicy.Fixed,
                                      QtWidgets.QSizePolicy.Preferred)
            append_metric_stylesheet(
                style_label, 'task-a-settings-width',
                '#%s { padding-left: %dpx; }' % (
                    style_label.objectName(),
                    label_padding + metrics.scaled_size(self.SUBTITLE_INDENT)))
        if style_button is not None:
            style_button.setFixedWidth(button_width)
            style_button.setSizePolicy(QtWidgets.QSizePolicy.Fixed,
                                       QtWidgets.QSizePolicy.Fixed)
            append_metric_stylesheet(
                style_button, 'task-a-settings-width',
                '#%s { min-width: %dpx; max-width: %dpx; }' % (
                    style_button.objectName(), button_width, button_width))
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

    def _wrap_window_checkbox(self, width):
        checkbox = self.ui.checkBox
        option = QtWidgets.QStyleOptionButton()
        option.initFrom(checkbox)
        indicator_width = checkbox.style().pixelMetric(
            QtWidgets.QStyle.PM_IndicatorWidth, option, checkbox)
        text_width = max(1, width - indicator_width - 12)
        lines = []
        for paragraph in self._window_checkbox_text.split('\n'):
            text_layout = QTextLayout(paragraph, checkbox.font())
            text_option = QTextOption()
            text_option.setWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
            text_layout.setTextOption(text_option)
            text_layout.beginLayout()
            while True:
                line = text_layout.createLine()
                if not line.isValid():
                    break
                line.setLineWidth(text_width)
                lines.append(paragraph[line.textStart():line.textStart() + line.textLength()])
            text_layout.endLayout()
        checkbox.setText('\n'.join(lines))
        checkbox.setMinimumHeight(checkbox.sizeHint().height())

    def _wrap_kbn_mode_checkbox(self, width):
        checkbox = getattr(self.host, '_kbn_mode_checkbox', None)
        if checkbox is None or width <= 0:
            return
        option = QtWidgets.QStyleOptionButton()
        option.initFrom(checkbox)
        indicator_width = checkbox.style().pixelMetric(
            QtWidgets.QStyle.PM_IndicatorWidth, option, checkbox)
        text_width = max(1, width - indicator_width - 12)
        lines = []
        for paragraph in self._kbn_mode_checkbox_text.split('\n'):
            text_layout = QTextLayout(paragraph, checkbox.font())
            text_option = QTextOption()
            text_option.setWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
            text_layout.setTextOption(text_option)
            text_layout.beginLayout()
            while True:
                line = text_layout.createLine()
                if not line.isValid():
                    break
                line.setLineWidth(text_width)
                lines.append(paragraph[line.textStart():line.textStart() + line.textLength()])
            text_layout.endLayout()
        checkbox.setText('\n'.join(lines))
        checkbox.setMinimumHeight(checkbox.sizeHint().height())

    def _containing_layout(self, widget):
        for layout in self.ui.frame_4.findChildren(QtWidgets.QHBoxLayout):
            if layout.indexOf(widget) >= 0:
                return layout
        return None

    def relayout_for_size(self, size):
        self.set_embedded_mode(True)
        # Content width is an output of the layout, so it cannot be its input.
        # Otherwise row margins grow the scroll widget on every refresh.
        if self.ui.scrollArea_3.widget() is self.root:
            viewport_size = self.ui.scrollArea_3.viewport().size()
            if viewport_size.width() > 200:
                self.root.setMinimumWidth(0)
                self.root.setMaximumWidth(16777215)
                self.root.setFixedWidth(viewport_size.width())
                size = viewport_size
        self._available_size = size
        self._apply_width_metrics(size)
        for layout_name in ('horizontalLayout_23', 'horizontalLayout_24',
                            'horizontalLayout_window_resolution',
                            'horizontalLayout_renderer', 'horizontalLayout_shader',
                            'horizontalLayout_25', 'horizontalLayout_18',
                            'horizontalLayout_26', 'horizontalLayout_27',
                            'horizontalLayout_19', 'horizontalLayout_20',
                            'horizontalLayout_kbn_style',
                            'horizontalLayout_38', 'horizontalLayout_legacy_import',
                            'horizontalLayout_window_style',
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
