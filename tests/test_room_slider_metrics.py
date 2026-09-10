import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5 import QtCore, QtWidgets

from launcher_lib.ui.multiplayer_window import MultiPlayerWindow
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale


def test_room_slider_values_scale_equally_and_reflow_without_losing_state():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    class Room(MultiPlayerWindow):
        def __init__(self):
            QtWidgets.QWidget.__init__(self)

        def _rescale_room_preview(self):
            pass

    room = Room()
    row = QtWidgets.QWidget()
    room._room_sliders_widget = row
    layout = QtWidgets.QHBoxLayout(row)
    room._room_sliders_layout = layout
    values = []
    sliders = []
    for name, value in (('speed', 5), ('funds', 50000), ('troops', 20)):
        item = QtWidgets.QWidget()
        item_layout = QtWidgets.QHBoxLayout(item)
        item_layout.setSpacing(0)
        box = QtWidgets.QWidget()
        box_layout = QtWidgets.QHBoxLayout(box)
        slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        slider.setValue(5)
        box_layout.addWidget(slider)
        label = QtWidgets.QLabel(str(value))
        item_layout.addWidget(box, 1)
        item_layout.addWidget(label)
        layout.addWidget(item)
        setattr(room, '_%s_slider' % name, slider)
        setattr(room, '_%s_label' % name, label)
        values.append(label)
        sliders.append(slider)
    for factor in (1, 1.5, 0.75, 1):
        metrics = ThemeMetrics(VisualScale(1600 / 1.5 * factor))
        room._apply_player_grid_metrics(metrics)
        assert [v.width() for v in values] == [metrics.scaled_size(60)] * 3
        for width, direction in ((1400, QtWidgets.QBoxLayout.LeftToRight),
                                 (180, QtWidgets.QBoxLayout.TopToBottom),
                                 (1400, QtWidgets.QBoxLayout.LeftToRight)):
            row.resize(width, 300)
            room.relayout_for_size(row.size())
            app.processEvents()
            assert layout.direction() == direction
            assert [s.value() for s in sliders] == [5, 5, 5]
    row.close()
    room.close()
