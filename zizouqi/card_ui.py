"""Animated unit cards and original temperate terrain for the desktop client."""
import math
import struct

from PyQt5.QtCore import Qt, QRectF, QVariantAnimation, QEasingCurve, QTimer
from PyQt5.QtGui import QColor, QFont, QPainter, QPen, QLinearGradient, QImage, qRgb
from PyQt5.QtWidgets import QToolButton


class UnitCard(QToolButton):
    def __init__(self, info, image, caption, parent=None):
        super().__init__(parent)
        self.info, self.image, self.caption = info, image, caption
        self.setText(info['name'].split('\n')[0]+'\n'+caption)
        self.setAccessibleName(self.text())
        self.progress = 1.
        self.hover = 0.
        self.setFixedSize(92, 122)
        self.setCursor(Qt.PointingHandCursor)
        self.animation = QVariantAnimation(self)
        self.animation.setDuration(680)
        self.animation.setStartValue(0.)
        self.animation.setEndValue(1.)
        self.animation.setEasingCurve(QEasingCurve.OutCubic)
        self.animation.valueChanged.connect(self._advance)

    def _advance(self, value):
        self.progress = value
        self.update()

    def reveal(self, delay):
        self.progress = 0.
        self.update()
        QTimer.singleShot(delay, self.animation.start)

    def enterEvent(self, event):
        self.hover = 1.
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.hover = 0.
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        progress = self.progress
        p.setOpacity(min(1., progress*4))
        p.translate(self.width()/2, self.height()/2+(1-progress)*30-self.hover*2)
        p.scale(max(.025, abs(math.cos(progress*math.pi))), 1)
        rect = QRectF(-43, -57, 86, 114)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 65))
        p.drawRoundedRect(rect.translated(1, 3), 5, 5)
        gradient = QLinearGradient(0, -57, 0, 57)
        gradient.setColorAt(0, QColor('#384548'))
        gradient.setColorAt(1, QColor('#141b1d'))
        p.setBrush(gradient)
        p.setPen(QPen(QColor('#eac777' if self.isChecked() or self.hover else '#71817b'),
                      2 if self.isChecked() else 1))
        p.drawRoundedRect(rect, 5, 5)
        p.setPen(QColor('#e8ce8e'))
        if progress < .5:
            p.setFont(QFont('Arial', 15, QFont.Bold))
            p.drawText(rect, Qt.AlignCenter, 'WAW')
            p.setPen(QPen(QColor('#71817b'), 1))
            p.drawRect(QRectF(-34, -48, 68, 96))
        else:
            if self.image is not None:
                target = self.image.size().scaled(76, 51, Qt.KeepAspectRatio)
                p.drawImage(QRectF(-target.width()/2, -45, target.width(), target.height()), self.image)
            p.setFont(QFont('Microsoft YaHei UI', 8, QFont.Bold))
            name = self.info['name'].split('\n')[0]
            name = p.fontMetrics().elidedText(name, Qt.ElideRight, 76)
            p.setPen(QColor('#f0f2e9'))
            p.drawText(QRectF(-38, 9, 76, 20), Qt.AlignCenter, name)
            p.setFont(QFont('Microsoft YaHei UI', 8))
            p.setPen(QColor('#d9bd76'))
            p.drawText(QRectF(-38, 31, 76, 20), Qt.AlignCenter, self.caption)
        if not self.isEnabled():
            p.setBrush(QColor(10, 15, 17, 105))
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(rect, 5, 5)
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            host = self.parent()
            while host is not None and not hasattr(host, '_begin_drag'):
                host = host.parent()
            if host is not None:
                host._begin_drag(self.info.get('ID'), self.mapToGlobal(self.rect().center()))
        elif event.button() == Qt.RightButton:
            host = self.parent()
            while host is not None and not hasattr(host, '_sell_card'):
                host = host.parent()
            if host is not None:
                host._sell_card(self.info.get('ID'))
                event.accept()
                return
        super().mousePressEvent(event)


    def _drag_host(self):
        host = self.parent()
        while host is not None and not hasattr(host, '_end_drag'):
            host = host.parent()
        return host

    def mouseMoveEvent(self, event):
        host = self._drag_host()
        if host is not None and host._drag_uid and event.buttons() & Qt.LeftButton:
            point = host.view.viewport().mapFromGlobal(event.globalPos())
            host._drag_move(host.view.mapToScene(point))
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        host = self._drag_host()
        if event.button() == Qt.LeftButton and host is not None and host._drag_uid:
            point = host.view.viewport().mapFromGlobal(event.globalPos())
            host._end_drag(host.view.mapToScene(point))
            self.setDown(False)
            event.accept()
            return
        super().mouseReleaseEvent(event)


def grass_background(store, width, height):
    """Decode the base 60x30 TMP diamond; extra imagery/Z planes are unused."""
    raw, palette = store.read('clear01.tem'), store.read('isotem.pal')
    if not raw or len(raw) < 72 or not palette or len(palette) < 768:
        return None
    blocks_x, blocks_y, tile_w, tile_h = struct.unpack_from('<4I', raw)
    if (blocks_x, blocks_y, tile_w, tile_h) != (1, 1, 60, 30):
        return None
    offset = struct.unpack_from('<I', raw, 16)[0]+52
    if len(raw) < offset+900:
        return None
    tile = QImage(60, 30, QImage.Format_ARGB32)
    tile.fill(0)
    cursor = offset
    for y in range(30):
        span = 4*min(y+1, 29-y)
        for x in range((60-span)//2, (60+span)//2):
            color = raw[cursor]*3
            tile.setPixel(x, y, qRgb(*[(v & 63)*4 for v in palette[color:color+3]]))
            cursor += 1
    result = QImage(width, height, QImage.Format_RGB32)
    result.fill(QColor('#58713b'))
    painter = QPainter(result)
    for row in range(-2, height//15+2):
        for col in range(-1, width//60+2):
            painter.drawImage(col*60+(row % 2)*30, row*15, tile)
    painter.end()
    return result
