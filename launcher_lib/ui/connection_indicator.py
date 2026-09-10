"""Painted server status light, independent of stylesheet corner radii."""

from PyQt5.QtCore import QRectF
from PyQt5.QtGui import QColor, QPainter, QPen
from PyQt5.QtWidgets import QSizePolicy, QWidget


class ConnectionIndicator(QWidget):
    COLORS = {
        'busy': '#ff0000',
        'connected': '#00ff00',
        'disconnected': '#000000',
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.state = 'disconnected'
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.setFixedSize(20, 20)

    def set_state(self, state):
        if state not in self.COLORS:
            raise ValueError('Unknown connection indicator state: %s' % state)
        self.state = state
        self.update()

    def apply_visual_metrics(self, metrics):
        side = max(1, metrics.scaled_size(20))
        self.setFixedSize(side, side)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        side = min(self.width(), self.height())
        border = side * 3.0 / 20.0
        circle = QRectF((self.width() - side + border) / 2.0,
                        (self.height() - side + border) / 2.0,
                        side - border, side - border)
        painter.setPen(QPen(QColor('gray'), border))
        painter.setBrush(QColor(self.COLORS[self.state]))
        painter.drawEllipse(circle)
