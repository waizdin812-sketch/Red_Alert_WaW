"""Region-first geometry for the native skirmish controls, in Qt logical pixels."""

import math

from PyQt5 import QtCore, QtWidgets

from launcher_lib.core import config
from launcher_lib.ui.metrics_widgets import append_metric_stylesheet


def _ratio(value, default):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return default
    return value if math.isfinite(value) and 0 < value < 1 else default


def _font(widget, pixels):
    font = widget.font()
    font.setPixelSize(max(1, pixels))
    if font != widget.font():
        widget.setFont(font)
    widget.setProperty('visualMetricsManaged', True)


def _rule(widget, rule):
    append_metric_stylesheet(widget, 'singleplayer-region', rule)


def _combo(combo, height, pixels):
    arrow = max(config.SINGLEPLAYER_COMBO_ARROW_INSET,
                height - config.SINGLEPLAYER_COMBO_ARROW_INSET)
    _font(combo, pixels)
    combo.setSizeAdjustPolicy(QtWidgets.QComboBox.AdjustToMinimumContentsLengthWithIcon)
    combo.setMinimumContentsLength(0)
    combo.setMinimumWidth(0)
    combo.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Fixed)
    combo.setIconSize(QtCore.QSize(
        max(1, int(arrow * config.SINGLEPLAYER_COMBO_ICON_WIDTH_FACTOR)), arrow))
    _rule(combo, f'''
        QComboBox {{ min-height: 0px; padding: 0px; border-width: 1px;
                     font-size: {pixels}px; }}
        QComboBox::drop-down {{ width: {arrow}px; }}
        QComboBox::down-arrow {{ width: {arrow}px; height: {arrow}px; }}
        QComboBox QAbstractItemView {{ font-size: {pixels}px; }}
        QComboBox QAbstractItemView::item {{ min-height: 0px; padding: {config.SINGLEPLAYER_COMBO_ITEM_PADDING}px; }}
    ''')
    combo.setFixedHeight(height)
    _font(combo.view(), pixels)
    delegate = combo.view().itemDelegate()
    if hasattr(delegate, 'icon_size'):
        delegate.icon_size = combo.iconSize()


def layout_singleplayer(page, size):
    if (getattr(page, '_content_loading', False)
            or not hasattr(page, '_configuration_splitter') or getattr(page, '_laying_out', False)):
        return
    page._laying_out = True
    try:
        _layout(page, size)
    finally:
        page._laying_out = False


def _layout(page, size):
    width, height = max(1, size.width()), max(1, size.height())
    map_ratio = _ratio(config.SINGLEPLAYER_MAP_WIDTH_RATIO, .25)
    settings_ratio = _ratio(config.SINGLEPLAYER_SETTINGS_HEIGHT_RATIO, .5)
    margin = max(2, round(min(
        width / config.SINGLEPLAYER_LAYOUT_MARGIN_WIDTH_DIVISOR,
        height / config.SINGLEPLAYER_LAYOUT_MARGIN_HEIGHT_DIVISOR)))
    gap = max(1, margin // config.SINGLEPLAYER_LAYOUT_GAP_DIVISOR)
    action_height = max(
        config.SINGLEPLAYER_ACTION_HEIGHT_MIN,
        config.SINGLEPLAYER_ACTION_BUTTON_HEIGHT_MIN,
        round(min(
            height / config.SINGLEPLAYER_ACTION_HEIGHT_HEIGHT_DIVISOR,
            width / config.SINGLEPLAYER_ACTION_HEIGHT_WIDTH_DIVISOR,
        ) * config.SINGLEPLAYER_ACTION_HEIGHT_FACTOR),
    )
    content_height = max(1, height - 2 * margin)
    region_height = max(1, content_height - action_height - 2 * gap)
    settings_height = max(1, round(region_height * settings_ratio))
    splitter = page._configuration_splitter
    available_width = max(2, width - 2 * margin - splitter.handleWidth())
    left_width = round(available_width * map_ratio)
    right_width = available_width - left_width
    # Reserve title, table spacing, observer and slider rows before sizing text.
    row = max(3, int((settings_height - config.SINGLEPLAYER_ROW_RESERVED_HEIGHT
                      - config.SINGLEPLAYER_ROW_RESERVED_GAPS * gap)
                     / config.SINGLEPLAYER_ROW_COUNT))
    pixels = max(1, int(min(
        row * config.SINGLEPLAYER_FONT_ROW_FACTOR,
        right_width / config.SINGLEPLAYER_FONT_WIDTH_DIVISOR)))
    title = max(1, pixels + config.SINGLEPLAYER_GROUP_TITLE_OFFSET)

    # “选择地图”与“玩家与AI配置”标题字号由 config 控制（pt），
    # 按基准画布 96dpi 换算成逻辑像素，并随窗口高度同比缩放。
    def _title_px(base_pt):
        return max(1, round(float(base_pt) * 4.0 / 3.0
                            * height / config.LAUNCHER_BASE_HEIGHT))
    map_title_px = _title_px(config.MAP_SECTION_TITLE_FONT_SIZE)
    config_title_px = _title_px(config.CONFIG_SECTION_TITLE_FONT_SIZE)

    page._configuration_page.layout().setContentsMargins(margin, margin, margin, margin)
    for layout in page._config_group.findChildren(QtWidgets.QLayout):
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(gap)
        layout.setSizeConstraint(QtWidgets.QLayout.SetNoConstraint)
    page._right_layout.setSpacing(gap)
    # 预览分组标题保持自适应；玩家配置分组标题字号由 config 控制。
    for group in (page._preview_group,):
        _font(group, title)
        _rule(group, f'QGroupBox {{ font-size: {title}px; margin-top: {title + 2}px; padding-top: 0px; }}')
        group.layout().setContentsMargins(gap, gap, gap, gap)
        group.layout().setSizeConstraint(QtWidgets.QLayout.SetNoConstraint)
    _font(page._config_group, config_title_px)
    _rule(page._config_group,
          f'QGroupBox {{ font-size: {config_title_px}px; '
          f'margin-top: {config_title_px + 2}px; padding-top: 0px; }}')
    page._config_group.layout().setContentsMargins(gap, gap, gap, gap)
    page._config_group.layout().setSizeConstraint(QtWidgets.QLayout.SetNoConstraint)
    page._config_group.setFixedHeight(settings_height)
    page._preview_group.setMinimumHeight(0)

    for label in page._config_group.findChildren(QtWidgets.QLabel):
        _font(label, pixels)
        _rule(label, f'QLabel {{ font-size: {pixels}px; padding: 0px; min-width: 0px; }}')
        label.setMinimumWidth(0)
    for combo in page.participant_container.findChildren(QtWidgets.QComboBox):
        _combo(combo, row, pixels)
    _rule(page.player_name_combo, f'QComboBox {{ min-height: 0px; font-size: {pixels}px; border-width: 1px; }} QComboBox::drop-down {{width: 0px;}} QComboBox::down-arrow {{width: 0px; height: 0px;}}')
    page.first_slot_stack.setFixedHeight(row)
    grid = page.participant_grid
    grid.setHorizontalSpacing(gap+config.SINGLEPLAYER_COMBO_HORIZONTAL_SPACING)
    grid.setVerticalSpacing(gap)
    for index in range(2 + page.MAX_AI_COUNT):
        grid.setRowMinimumHeight(index, 0)
        grid.setRowStretch(index, 1)
    for column in range(grid.columnCount()):
        grid.itemAtPosition(0, column).widget().setFixedHeight(row)
    table_height = (2 + page.MAX_AI_COUNT) * row + (1 + page.MAX_AI_COUNT) * gap
    for widget in (page.participant_container, page._participant_scroll):
        widget.setFixedHeight(table_height)
    left_panel = getattr(page, '_participant_left_panel', None)
    if left_panel is not None:
        left_panel.setFixedHeight(table_height + gap + row)
    page._participant_horiz.setFixedHeight(table_height + gap + row)
    page._participant_base_height = table_height
    options_layout = page._participant_options_widget.layout()
    options_layout.setContentsMargins(*config.SINGLEPLAYER_OPTIONS_CONTENT_MARGINS)
    options_layout.setSpacing(gap)
    for checkbox in page.option_checkboxes.values():
        _font(checkbox, pixels)
        indicator = max(1, row - 3)
        _rule(checkbox, f'QCheckBox {{ font-size: {pixels}px; spacing: {gap}px; }} QCheckBox::indicator {{ width: {indicator}px; height: {indicator}px; }}')
    page.observer_name_label.setFixedHeight(row)
    page._observer_row.setFixedHeight(row)
    page._singleplayer_sliders_layout.parentWidget().setFixedHeight(row)
    page._singleplayer_sliders_layout.setContentsMargins(
        *config.SINGLEPLAYER_SLIDERS_CONTENT_MARGINS
    )
    slider_fields = ((page.speed_slider, page.speed_value_label),
                     (page.funds_slider, page.funds_value_label),
                     (page.troops_slider, page.troops_value_label))
    for slider, label in slider_fields:
        # The generic responsive pass applies ``gap`` to every nested layout.
        # A slider item is different: its track frame and value frame must
        # touch so the value frame supplies the shared center border.
        item_layout = label.parentWidget().layout()
        if item_layout is not None:
            item_layout.setSpacing(0)
        _font(slider, pixels)
        _rule(slider, f'QSlider {{min-height: 0px;}} QSlider::groove:horizontal {{height: {row}px;}} QSlider::handle:horizontal {{width: {max(3, row // 2)}px; height: {row}px;}}')
        slider.setFixedHeight(row)
        slider.parentWidget().setFixedHeight(row)
        _rule(slider.parentWidget(), 'QWidget {border-width: 1px; padding: 0px;}')
        label.setFixedHeight(row)
        value_width = max(
            int(config.SINGLEPLAYER_SLIDER_VALUE_LABEL_WIDTH),
            round(row * float(config.SINGLEPLAYER_SLIDER_VALUE_LABEL_WIDTH_FACTOR)),
        )
        label.setSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        label.setAlignment(QtCore.Qt.AlignCenter)
        _rule(label, f'QLabel {{min-width: 0px; padding: 0px; border-width: 1px; font-size: {pixels}px;}}')
        # Apply the fixed width after the stylesheet so QSS content margins
        # cannot turn the configured outer width into a text-sized minimum.
        label.setFixedWidth(value_width)

    # Use the same adaptive font baseline as the participant/country controls
    # so the map labels, filters and random toggle do not appear oversized.
    outer_font = pixels
    map_title = getattr(page, 'map_title_label', None)
    for label in page._map_column.findChildren(QtWidgets.QLabel):
        if label is map_title:
            continue
        _font(label, outer_font)
    # “选择地图”标题字号由 config 控制，跳过上面的统一适配字体。
    if map_title is not None:
        _font(map_title, map_title_px)
        _rule(map_title, f'QLabel {{ font-size: {map_title_px}px; }}')
    for layout in page._map_column.findChildren(QtWidgets.QLayout):
        layout.setSpacing(gap)
    # Match the country configuration combo height and icon scale. Using the
    # larger action-bar height made these two map filters visibly oversized.
    for combo in (page.mode_filter_combo, page.player_filter_combo):
        _combo(combo, row, pixels)
    _font(page._map_random_cb, outer_font)
    _rule(page._map_random_cb, f'QCheckBox {{font-size: {outer_font}px; spacing: {gap}px;}} QCheckBox::indicator {{width: {outer_font}px; height: {outer_font}px;}}')
    _font(page.map_list_widget, pixels)
    _rule(page.map_list_widget, f'QListWidget {{font-size: {pixels}px;}} QListWidget::item {{padding: {gap}px;}}')
    page.map_list_widget.setMinimumSize(0, 0)
    page.map_list_widget.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
    search = getattr(page, 'map_search_input', None)
    if search is not None:
        _font(search, pixels)
        search.setFixedHeight(row)
        _rule(search, f'QLineEdit {{font-size: {pixels}px;}}')
    for button in (page._settings_btn, page._load_save_btn, page.start_btn):
        _font(button, outer_font)
        button_width = max(
            int(config.SINGLEPLAYER_ACTION_BUTTON_WIDTH),
            round(right_width * float(config.SINGLEPLAYER_ACTION_BUTTON_WIDTH_FACTOR)),
        )
        button.setMinimumWidth(button_width)
        button.setMaximumWidth(button_width)
        button.setSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        button.setFixedWidth(button_width)
        button.setFixedHeight(action_height)
        _rule(button, f'QPushButton {{font-size: {outer_font}px; padding: 0px; border-radius: {int(config.SINGLEPLAYER_ACTION_BUTTON_BORDER_RADIUS)}px;}}')
    button_layout = getattr(page, '_singleplayer_button_layout', None)
    if button_layout is not None:
        button_margin = max(
            int(config.SINGLEPLAYER_ACTION_BUTTON_RIGHT_MARGIN),
            round(row * float(config.SINGLEPLAYER_ACTION_BUTTON_RIGHT_MARGIN_FACTOR)),
        )
        button_spacing = max(
            int(config.SINGLEPLAYER_ACTION_BUTTON_SPACING),
            round(row * float(config.SINGLEPLAYER_ACTION_BUTTON_SPACING_FACTOR)),
        )
        button_layout.setContentsMargins(
            0, 0, button_margin, 0
        )
        button_layout.setSpacing(button_spacing)
    _font(page._preview_hint_label, outer_font)
    _rule(page._preview_hint_label, f'QLabel {{font-size: {outer_font}px;}}')
    page._preview_hint_label.adjustSize()
    _rule(page._random_map_label, f'QLabel {{font-size: {max(1, min(right_width // 5, region_height // 6))}px;}}')

    splitter.setOrientation(QtCore.Qt.Horizontal)
    splitter.setSizes([left_width, right_width])
    page._configuration_page.layout().activate()
    page._right_layout.activate()
    page._config_group.layout().activate()
    page._participant_horiz.layout().activate()
    grid.activate()
    # A selected long country/player name must fit its allocated cell, too.
    for combo in page.participant_container.findChildren(QtWidgets.QComboBox):
        option = QtWidgets.QStyleOptionComboBox()
        combo.initStyleOption(option)
        text_rect = combo.style().subControlRect(
            QtWidgets.QStyle.CC_ComboBox, option,
            QtWidgets.QStyle.SC_ComboBoxEditField, combo)
        room = text_rect.width()
        if not combo.itemIcon(combo.currentIndex()).isNull():
            room -= combo.iconSize().width() + 4
        fitted = pixels
        while fitted > 1 and combo.fontMetrics().horizontalAdvance(combo.currentText()) > room:
            fitted -= 1
            _font(combo, fitted)
            # QSS font-size takes precedence over QWidget.font().
            style = combo.styleSheet()
            marker = '/* singleplayer-cell-font */'
            style = style.split(marker)[0]
            combo.setStyleSheet(style + marker + f'QComboBox {{font-size: {fitted}px;}}')
        combo.setToolTip(combo.currentText())
    page._rescale_current_preview()
