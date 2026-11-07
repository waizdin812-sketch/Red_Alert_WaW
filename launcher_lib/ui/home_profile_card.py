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
        self.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.profile_menu_requested)
        self.setToolTip('右键更换头像或修改昵称')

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
        side = max(1., min(w * .30, h * .54))
        inset = max(2., side * .12)
        portrait = QtCore.QRectF(3, 3, side, side)
        body = QtCore.QRectF(inset, inset, max(1., w-inset-3), max(1., h-inset-3))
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
        shade = QtGui.QLinearGradient(body.topLeft(), body.bottomRight())
        shade.setColorAt(0, QtGui.QColor(6, 12, 22, 175))
        shade.setColorAt(1, QtGui.QColor(6, 12, 22, 75))
        p.fillRect(body, shade)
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
