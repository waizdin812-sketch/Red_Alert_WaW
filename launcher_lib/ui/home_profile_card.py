"""Responsive profile card with an overlapping portrait and a real cutout."""
import re
from PyQt5 import QtCore, QtGui, QtWidgets


class HomeProfileCard(QtWidgets.QFrame):
    profile_menu_requested = QtCore.pyqtSignal(QtCore.QPoint)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._art = QtGui.QPixmap()
        self._avatar = QtGui.QPixmap()
        self._name = '指挥官'
        self.home_button = None
        self._art_style = ''
        self._layout_slot = None
        self._overhang = 0
        self.setMouseTracking(True)

    def mouseReleaseEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self._profile_context_menu(event.pos())
        super().mouseReleaseEvent(event)

    def mouseMoveEvent(self, event):
        portrait, _ = self.card_geometry()
        hit = QtGui.QPainterPath()
        hit.addEllipse(portrait)
        if hit.contains(QtCore.QPointF(event.pos())):
            self.setCursor(QtCore.Qt.PointingHandCursor)
        else:
            self.unsetCursor()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        self.unsetCursor()
        super().leaveEvent(event)

    def _profile_context_menu(self, pos):
        portrait, _ = self.card_geometry()
        hit = QtGui.QPainterPath()
        hit.addEllipse(portrait)
        if hit.contains(QtCore.QPointF(pos)):
            self.profile_menu_requested.emit(pos)

    def attach_layout_slot(self, slot):
        # A sibling canvas may extend into the sidebar's left margin without
        # reducing the image width or being clipped by the layout slot.
        self._layout_slot = slot
        slot.installEventFilter(self)
        self._sync_slot_geometry()

    def eventFilter(self, obj, event):
        if obj is self._layout_slot:
            if event.type() in (QtCore.QEvent.Move, QtCore.QEvent.Resize, QtCore.QEvent.Show):
                self._sync_slot_geometry()
            elif event.type() == QtCore.QEvent.Hide:
                self.hide()
        return super().eventFilter(obj, event)

    def _sync_slot_geometry(self):
        slot = self._layout_slot
        if slot is None:
            return
        side = min(slot.width() * .30, slot.height() * .54)
        self._overhang = max(0, min(round(side * .12), slot.x() - 2))
        self.setGeometry(slot.x()-self._overhang, slot.y(),
                         slot.width()+self._overhang, slot.height())
        self.setVisible(not slot.isHidden())
        self.raise_()

    def setStyleSheet(self, style):
        # Theme code still supplies the original artwork. Paint it ourselves
        # so QSS cannot fill the transparent corner behind the portrait.
        self._art_style = style
        match = re.search(r'border-image:\s*url\([\"\']?(.*?)[\"\']?\)', style)
        if match:
            self._art = QtGui.QPixmap(match.group(1))
        self.update()

    def styleSheet(self):
        return self._art_style

    def set_profile(self, name, avatar):
        self._name = name or '指挥官'
        self._avatar = avatar
        self.update()

    def card_geometry(self):
        w, h = self.width(), self.height()
        side = max(1., min((w-self._overhang) * .30, h * .54))
        inset = max(2., side * .12)
        portrait = QtCore.QRectF(3, 3, side, side)
        body = QtCore.QRectF(self._overhang + .6, inset,
                             max(1., w-self._overhang-1.2), max(1., h-inset-3))
        return portrait, body

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.home_button is not None:
            _, body = self.card_geometry()
            height = min(self.home_button.sizeHint().height(), max(20, self.height()//4))
            width = min(self.home_button.sizeHint().width()+12, int(body.width())-12)
            self.home_button.setGeometry(int(body.right()-width-9),
                                         int(body.bottom()-height-8), width, height)

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHints(QtGui.QPainter.Antialiasing | QtGui.QPainter.SmoothPixmapTransform)
        portrait, body = self.card_geometry()
        outline = QtGui.QPainterPath()
        outline.addRoundedRect(body, 7, 7)
        hole = QtGui.QPainterPath()
        hole.addEllipse(portrait.adjusted(-4, -4, 4, 4))
        card = outline.subtracted(hole)
        p.save()
        p.setClipPath(card)
        p.fillRect(body, QtGui.QColor('#16202c'))
        if not self._art.isNull():
            p.drawPixmap(body, self._art, QtCore.QRectF(self._art.rect()))
        p.restore()
        p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 160), 1.2))
        p.drawPath(card)
        clip = QtGui.QPainterPath()
        clip.addEllipse(portrait)
        p.save()
        p.setClipPath(clip)
        p.fillRect(portrait, QtGui.QColor('#16213e'))
        if not self._avatar.isNull():
            size = min(self._avatar.width(), self._avatar.height())
            source = QtCore.QRectF((self._avatar.width()-size)/2,
                                  (self._avatar.height()-size)/2, size, size)
            p.drawPixmap(portrait, self._avatar, source)
        p.restore()
        p.setPen(QtGui.QPen(QtGui.QColor('white'), 3))
        p.drawEllipse(portrait)
        font = QtGui.QFont('Microsoft YaHei')
        font.setBold(True)
        font.setPixelSize(max(11, round(portrait.height()*.23)))
        p.setFont(font)
        name_rect = QtCore.QRectF(portrait.right()+12, portrait.top(),
                                 max(0, body.right()-portrait.right()-20), portrait.height())
        text = p.fontMetrics().elidedText(self._name, QtCore.Qt.ElideRight, int(name_rect.width()))
        p.setPen(QtGui.QColor('white'))
        p.drawText(name_rect, QtCore.Qt.AlignVCenter | QtCore.Qt.AlignLeft, text)
        p.end()
