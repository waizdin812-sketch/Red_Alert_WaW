# -*- coding: utf-8 -*-
"""Measure map-filter combo arrows vs country-config combo arrows."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import re

from PyQt5 import QtWidgets

from launcher_lib.ui.multiplayer_window import MultiPlayerWindow
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale


def down_arrow_height(combo):
    sheet = combo.styleSheet()
    m = re.search(r'QComboBox::down-arrow\s*{\s*width:\s*(\d+)px;\s*height:\s*(\d+)px', sheet)
    if m:
        return int(m.group(2))
    return None


def report(name, combo):
    icon = combo.iconSize()
    print('%s: height=%d icon=%dx%d sizeHint=%dx%d arrow=%s' % (
        name, combo.height(), icon.width(), icon.height(),
        combo.sizeHint().width(), combo.sizeHint().height(),
        down_arrow_height(combo)))


app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
page = MultiPlayerWindow()
page._net_check_timer.stop()
page._start_room_discovery = lambda: None
page._stacked.setCurrentWidget(page._room_page)
page._is_host = True
page._is_in_room = True

for size in ((1000, 600), (1400, 900), (1920, 1080)):
    page.resize(*size)
    metrics = ThemeMetrics(VisualScale(900, page.logicalDpiY()))
    page.apply_visual_metrics(metrics)
    for _ in range(4):
        page.relayout_for_size(page.size())
        app.processEvents()
    print('=== window %s ===' % (size,))
    report('mode_combo   ', page._room_mode_combo)
    report('player_filter', page._room_player_filter)
    report('country_combo', page._slot_rows[0]['country_combo'])

# Grab focused screenshots of the map-filter combos for visual inspection.
page.resize(1400, 900)
metrics = ThemeMetrics(VisualScale(900, page.logicalDpiY()))
page.apply_visual_metrics(metrics)
for _ in range(4):
    page.relayout_for_size(page.size())
    app.processEvents()
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'combo_arrows.png')
shot = QtWidgets.QWidget.grab(page._room_page)
shot.save(out)
print('saved %s (%dx%d)' % (out, shot.width(), shot.height()))

page.hide()
page.deleteLater()