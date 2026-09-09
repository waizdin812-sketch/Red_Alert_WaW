"""Mouse-driven VXL model viewport using the shared voxel renderer."""

from PyQt5 import QtCore, QtGui, QtWidgets

from launcher_lib.utils.basereader import MixReader


class VxlModelView(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(320)
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Preferred)
        self.setCursor(QtCore.Qt.OpenHandCursor)
        self.setToolTip('左键旋转 · 右键平移 · 滚轮缩放 · 双击复位')
        self.body = None
        self.pixmap = QtGui.QPixmap()
        self.yaw = self.pitch = 0.0
        self.zoom = 1.0
        self.pan = QtCore.QPointF()
        self.drag_position = None
        self.reference_extent = None
        self.error = ''
        self.render_timer = QtCore.QTimer(self)
        self.render_timer.setSingleShot(True)
        self.render_timer.setInterval(25)
        self.render_timer.timeout.connect(self.render_model)
        # 默认缓慢自动旋转；用户拖动时暂停，松手后短暂延时再恢复。
        self.auto_rotate_timer = QtCore.QTimer(self)
        self.auto_rotate_timer.setInterval(33)
        self.auto_rotate_timer.timeout.connect(self._auto_rotate)
        self.resume_timer = QtCore.QTimer(self)
        self.resume_timer.setSingleShot(True)
        self.resume_timer.setInterval(1500)
        self.resume_timer.timeout.connect(self._resume_auto_rotate)

    def _auto_rotate(self):
        # 与拖拽方向一致：yaw 递减 = 模型向右转，缓慢环绕。
        self.yaw = (self.yaw - 0.4) % 360
        self.render_model()

    def _pause_auto_rotate(self):
        self.auto_rotate_timer.stop()
        self.resume_timer.stop()

    def _resume_auto_rotate(self):
        if self.body is not None:
            self.auto_rotate_timer.start()

    def set_unit(self, uid, context):
        self.render_timer.stop()
        self._pause_auto_rotate()
        self.body = None
        self.pixmap = QtGui.QPixmap()
        self.error = ''
        self.reference_extent = None
        self.context = context
        self.yaw = self.pitch = 0.0
        self.zoom = 1.0
        self.pan = QtCore.QPointF()
        self.drag_position = None
        if context is None:
            self.update()
            return False
        name = context.rulesmd_value[uid].get('image', uid)

        def find(method, filename):
            for reader in context.mix_sequence_list:
                if reader:
                    result = getattr(reader, method)(filename)
                    if result is not None:
                        return result
            return None

        self.body = find('findvxl', name + '.vxl')
        if self.body is None:
            self.update()
            return False
        self.hva = find('findhva', name + '.hva')
        self.parts = []
        for suffix in ('tur', 'barl'):
            part = find('findvxl', name + suffix + '.vxl')
            if part is not None:
                self.parts.append((part, find('findhva', name + suffix + '.hva')))
        self.render_model()
        self.auto_rotate_timer.start()
        return True

    def render_model(self):
        if self.body is None:
            return
        try:
            image = MixReader.render_vxl(self.body, canvas_size=192,
                rotation_deg=self.yaw, elevation=self.pitch, hva_result=self.hva,
                extra_vxls=self.parts, external_palette=self.context.unittem_pal,
                external_vpl=self.context.voxels_vpl)
            if image is None:
                raise ValueError('模型没有可显示的体素')
            image = image.convert('RGBA')
            raw = image.tobytes()
            self.pixmap = QtGui.QPixmap.fromImage(QtGui.QImage(
                raw, image.width, image.height, image.width * 4,
                QtGui.QImage.Format_RGBA8888).copy())
            if self.reference_extent is None:
                self.reference_extent = max(image.width, image.height)
            self.error = ''
        except Exception as error:
            self.error = str(error)
        self.update()

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.fillRect(self.rect(), QtGui.QColor('#202326'))
        if not self.pixmap.isNull():
            # Keep a stable camera scale across orientations, rather than
            # fitting each cropped frame independently and making it pulse.
            factor = min(self.width(), self.height()) * 0.66 * self.zoom / self.reference_extent
            size = QtCore.QSizeF(self.pixmap.size()) * factor
            center = QtCore.QPointF(self.rect().center()) + self.pan
            rect = QtCore.QRectF(center.x() - size.width() / 2,
                                center.y() - size.height() / 2,
                                size.width(), size.height())
            painter.setRenderHint(QtGui.QPainter.SmoothPixmapTransform)
            painter.drawPixmap(rect, self.pixmap, QtCore.QRectF(self.pixmap.rect()))
        if self.error:
            painter.setPen(QtGui.QColor('#f0c4b8'))
            painter.drawText(self.rect().adjusted(12, 12, -12, -12),
                             QtCore.Qt.AlignBottom | QtCore.Qt.TextWordWrap, self.error)

    def mousePressEvent(self, event):
        if event.button() in (QtCore.Qt.LeftButton, QtCore.Qt.RightButton):
            self.drag_position = event.pos()
            self.setCursor(QtCore.Qt.ClosedHandCursor)
            self._pause_auto_rotate()
            event.accept()

    def mouseMoveEvent(self, event):
        if self.drag_position is None:
            return
        delta = event.pos() - self.drag_position
        self.drag_position = event.pos()
        if event.buttons() & QtCore.Qt.LeftButton:
            # 拖拽方向与模型转向一致（抓住模型的手感）：
            #   向右拖 → 模型向右转；向上拖 → 模型顶面向后仰（看到底部）。
            # 俯仰角不设上限，连续拖拽可环绕整周。
            self.yaw = (self.yaw - delta.x() * 0.7) % 360
            self.pitch = (self.pitch - delta.y() * 0.5) % 360
            if self.pitch > 180.0:
                self.pitch -= 360.0
            if not self.render_timer.isActive():
                self.render_timer.start()
        elif event.buttons() & QtCore.Qt.RightButton:
            self.pan += QtCore.QPointF(delta)
            self.update()

    def mouseReleaseEvent(self, event):
        self.drag_position = None
        self.setCursor(QtCore.Qt.OpenHandCursor)
        self.resume_timer.start()

    def wheelEvent(self, event):
        self.zoom = max(0.25, min(4.0, self.zoom * 1.15 ** (event.angleDelta().y() / 120)))
        self.update()
        event.accept()

    def mouseDoubleClickEvent(self, event):
        self.yaw = self.pitch = 0.0
        self.zoom = 1.0
        self.pan = QtCore.QPointF()
        self.render_timer.start()
        self.auto_rotate_timer.start()

    def hideEvent(self, event):
        self.render_timer.stop()
        self._pause_auto_rotate()
        self.drag_position = None
        super().hideEvent(event)
