"""SHP action playback and unit sound events for the technology browser."""

import re

import numpy as np
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtMultimedia import QMediaContent, QMediaPlayer


def sequence_frames(value, direction, frame_count):
    fields = value.split(',')
    try:
        start, count, stride = (int(part.strip()) for part in fields[:3])
    except (ValueError, TypeError):
        return []
    if min(start, count, stride) < 0 or count == 0:
        return []
    start += direction * stride
    if start + count > frame_count:
        return []
    return list(range(start, start + count))


def sequence_facings(value):
    """返回序列值中编码的朝向数量（第三个字段，通常 8 或 1）。"""
    try:
        facings = int((value or '').split(',')[2].strip())
    except (ValueError, IndexError, AttributeError):
        return 1
    return max(1, min(8, facings))


def unit_sounds(info, sound_rules, library):
    labels = {'voiceselect': '选中', 'voicemove': '移动', 'voiceattack': '攻击',
              'voicefeedback': '受伤', 'voicespecialattack': '特殊攻击',
              'voicedeploy': '部署', 'voiceundeploy': '收起',
              'diesound': '死亡', 'createsound': '建造', 'movesound': '移动音效',
              'selectsound': '选择音效', 'deploysound': '部署音效'}
    result = []
    if library is None:
        return result
    for field, label in labels.items():
        for event in re.split(r'[,\s]+', info.get(field, '')):
            if not event:
                continue
            definition = sound_rules.get(event.lower(), {})
            for sample in re.split(r'[,\s]+', definition.get('sounds', event)):
                name = sample.lstrip('$#').lower().removesuffix('.wav')
                if name in library.entries and (label, name) not in result:
                    result.append((label, name))
    return result


EXCLUDED_ACTIONS = {
    'guard', 'prone', 'down', 'crawl', 'up', 'fireprone',
    'die3', 'die4', 'die5', 'panic',
}


class FitImageLabel(QtWidgets.QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.source = QtGui.QPixmap()
        self.setMinimumWidth(180)
        self.setAlignment(QtCore.Qt.AlignCenter)
        self.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Expanding)

    def set_image(self, pixmap):
        self.source = pixmap or QtGui.QPixmap()
        self.refresh()

    def refresh(self):
        if self.source.isNull():
            self.clear()
        else:
            self.setPixmap(self.source.scaled(self.size(), QtCore.Qt.KeepAspectRatio,
                                              QtCore.Qt.FastTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.refresh()


class UnitMediaPanel(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.context = None
        self.shp = None
        self.frames = []
        self.facings = 0
        self.frame_cache = {}
        self.actions = {}
        self.action_buttons = {}
        self.sound_buttons = []
        self.frame_number = 0
        self.buffer = None
        self.audio_directory = QtCore.QTemporaryDir()
        self.audio_serial = 0
        self.timer = QtCore.QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self.advance)
        self.player = QMediaPlayer(self)
        self.player.setVolume(60)
        self.player.error.connect(lambda: self.status.setText(self.player.errorString()))
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 8)
        self.display_row = QtWidgets.QWidget()
        self.display_row.setMinimumHeight(300)
        self.columns = QtWidgets.QBoxLayout(
            QtWidgets.QBoxLayout.LeftToRight, self.display_row)
        self.columns.setContentsMargins(0, 0, 0, 0)
        self.columns.setSpacing(12)
        self.static_preview = FitImageLabel()
        self.static_preview.setStyleSheet('background:#0000ff;')
        self.columns.addWidget(self.static_preview, 3)
        self.animation_controls = QtWidgets.QWidget()
        animation = QtWidgets.QHBoxLayout(self.animation_controls)
        animation.setContentsMargins(0, 0, 0, 0)
        self.preview = FitImageLabel()
        self.preview.setStyleSheet('background:#202326;')
        animation.addWidget(self.preview, 1)
        self.action_scroll, self.action_layout = self.make_scroll(False)
        self.action_scroll.setFixedWidth(112)
        animation.addWidget(self.action_scroll)
        self.columns.addWidget(self.animation_controls, 5)
        from launcher_lib.ui.vxl_model_view import VxlModelView
        self.vxl_view = VxlModelView()
        self.vxl_view.setMinimumHeight(0)
        self.columns.addWidget(self.vxl_view, 8)
        self.audio_controls, self.audio_layout = self.make_scroll(True)
        self.audio_controls.setMinimumWidth(240)
        for column in range(3):
            self.audio_layout.setColumnStretch(column, 1)
        self.columns.addWidget(self.audio_controls, 3)
        layout.addWidget(self.display_row)
        self.status = QtWidgets.QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.setStyleSheet("""
            QToolButton { color:#eceff3; background:#30353a; border:1px solid #59616b;
                          border-radius:4px; padding:4px; }
            QToolButton:hover { background:#414951; }
            QToolButton:checked { border-color:#edb36a; background:#62472c; }
        """)
        self._media_breakpoint = 760

    def _apply_media_orientation(self):
        """根据面板实际宽度在横排四列与竖排堆叠之间切换，避免水平溢出。"""
        wide = self.width() >= self._media_breakpoint
        horizontal = self.columns.direction() == QtWidgets.QBoxLayout.LeftToRight
        if wide == horizontal:
            return
        if wide:
            self.columns.setDirection(QtWidgets.QBoxLayout.LeftToRight)
            self.columns.setStretch(0, 3)
            self.columns.setStretch(1, 5)
            self.columns.setStretch(2, 8)
            self.columns.setStretch(3, 3)
            self.display_row.setMinimumHeight(300)
            self.static_preview.setMinimumHeight(0)
            self.static_preview.setSizePolicy(
                QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Expanding)
            self.animation_controls.setMinimumHeight(0)
            self.vxl_view.setMinimumHeight(0)
            self.audio_controls.setMinimumHeight(0)
        else:
            self.columns.setDirection(QtWidgets.QBoxLayout.TopToBottom)
            for index in range(4):
                self.columns.setStretch(index, 0)
            self.display_row.setMinimumHeight(0)
            self.static_preview.setMinimumHeight(160)
            self.static_preview.setSizePolicy(
                QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Preferred)
            self.animation_controls.setMinimumHeight(200)
            self.vxl_view.setMinimumHeight(240)
            self.audio_controls.setMinimumHeight(120)

    def resizeEvent(self, event):
        self._apply_media_orientation()
        super().resizeEvent(event)

    def make_scroll(self, grid):
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        content = QtWidgets.QWidget()
        layout = QtWidgets.QGridLayout(content) if grid else QtWidgets.QVBoxLayout(content)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(6)
        layout.setAlignment(QtCore.Qt.AlignTop)
        scroll.setWidget(content)
        return scroll, layout

    @staticmethod
    def clear_buttons(layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def set_unit(self, uid, context):
        self.stop()
        self.context = context
        self.shp, self.frames, self.actions, self.frame_cache = None, [], {}, {}
        self.action_buttons, self.sound_buttons = {}, []
        self.preview.set_image(None)
        self.static_preview.set_image(None)
        self.status.clear()
        self.clear_buttons(self.action_layout)
        self.clear_buttons(self.audio_layout)
        if context:
            info = context.rulesmd_value[uid]
            image = info.get('image', uid)
            art = context.artmd_value.get(image, {})
            sequence = context.artmd_value.get(art.get('sequence', ''), {})
            if sequence:
                for reader in context.mix_sequence_list:
                    if reader:
                        self.shp = reader.find_shplist(image + '.shp')
                        if self.shp:
                            break
            if self.shp:
                for action, value in sequence.items():
                    if action not in EXCLUDED_ACTIONS and sequence_frames(value, 0, len(self.shp['frames'])):
                        self.actions[action] = value
                from launcher_lib.ui.waw_database import WAWDatabaseWindow
                self.static_preview.set_image(WAWDatabaseWindow._get_unit_model(context, uid, 'infantrytypes'))
            for action in self.actions:
                button = QtWidgets.QToolButton()
                button.setText(action)
                button.setToolTip(action)
                button.setCheckable(True)
                button.setFixedHeight(32)
                button.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
                button.clicked.connect(lambda checked=False, name=action: self.select_action(name))
                self.action_layout.addWidget(button)
                self.action_buttons[action] = button
            counts = {}
            for label, name in unit_sounds(info, getattr(context, 'sound_rules', {}),
                                           getattr(context, 'audio_library', None)):
                counts[label] = counts.get(label, 0) + 1
                button = QtWidgets.QToolButton()
                button.setText('%s\n%d' % (label, counts[label]))
                button.setToolTip(label + ' · ' + name)
                button.setFixedHeight(54)
                button.setStyleSheet('font-size:10pt;')
                button.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
                button.clicked.connect(lambda checked=False, sample=name: self.play_sound(sample))
                index = len(self.sound_buttons)
                self.audio_layout.addWidget(button, index // 3, index % 3)
                self.sound_buttons.append((name, button))
        self.static_preview.setVisible(self.shp is not None)
        self.animation_controls.setVisible(bool(self.actions))
        self.has_vxl = self.vxl_view.set_unit(uid, context if self.shp is None else None)
        self.vxl_view.setVisible(self.has_vxl)
        self.audio_controls.setVisible(bool(self.sound_buttons))
        self.display_row.setVisible(bool(self.shp or self.has_vxl or self.sound_buttons))
        self._apply_media_orientation()
        self.action_scroll.verticalScrollBar().setValue(0)
        self.audio_controls.verticalScrollBar().setValue(0)
        if self.actions:
            self.select_action('walk' if 'walk' in self.actions else next(iter(self.actions)))

    def select_action(self, action):
        self.timer.stop()
        value = self.actions.get(action)
        if value:
            self.facings = sequence_facings(value)
            self.frames = [sequence_frames(value, direction, len(self.shp['frames']))
                           for direction in range(self.facings)]
        else:
            self.facings = 0
            self.frames = []
        self.frame_bounds = QtCore.QRect()
        # Use one crop for the complete action so animation frames never jump
        # in size or alignment, while removing unused SHP canvas margins.
        for index in {index for frames in self.frames for index in frames}:
            frame = self.shp['frames'][index]
            if frame and frame['width'] and frame['height']:
                self.frame_bounds = self.frame_bounds.united(QtCore.QRect(
                    frame['x'], frame['y'], frame['width'], frame['height']))
        if self.shp:
            canvas_bounds = QtCore.QRect(0, 0, self.shp['canvas_width'], self.shp['canvas_height'])
            self.frame_bounds = self.frame_bounds.intersected(canvas_bounds)
            if self.frame_bounds.isEmpty():
                self.frame_bounds = canvas_bounds
        self.frame_number = 0
        for name, button in self.action_buttons.items():
            button.setChecked(name == action)
        self.render_frame()
        if self.frames:
            self.timer.start()

    def advance(self):
        if self.frames:
            count = max((len(frames) for frames in self.frames), default=1)
            self.frame_number = (self.frame_number + 1) % count
            self.render_frame()

    def frame_pixmap(self, index):
        if index not in self.frame_cache:
            frame = self.shp['frames'][index]
            w, h = self.shp['canvas_width'], self.shp['canvas_height']
            canvas = np.zeros((h, w, 4), dtype=np.uint8)
            if frame and frame['width'] and frame['height']:
                fw, fh, x, y = (frame[key] for key in ('width', 'height', 'x', 'y'))
                pixels = np.frombuffer(frame['pixels'], dtype=np.uint8, count=fw * fh).reshape(fh, fw)
                palette = np.asarray(self.context.unittem_pal, dtype=np.uint8).reshape(256, 3)
                x0, y0, x1, y1 = max(0, x), max(0, y), min(w, x + fw), min(h, y + fh)
                if x1 > x0 and y1 > y0:
                    indices = pixels[y0-y:y1-y, x0-x:x1-x]
                    canvas[y0:y1, x0:x1, :3] = palette[indices]
                    canvas[y0:y1, x0:x1, 3] = np.where(indices == 0, 0, 255)
            self.frame_cache[index] = QtGui.QPixmap.fromImage(QtGui.QImage(
                canvas.data, w, h, canvas.strides[0], QtGui.QImage.Format_RGBA8888).copy())
        return self.frame_cache[index]

    def render_frame(self):
        if not self.frames:
            return
        w, h = self.frame_bounds.width(), self.frame_bounds.height()
        # 单朝向动画（如 idle）只播放一个，不铺 3×3 八方向。
        if self.facings == 1:
            frames = self.frames[0]
            if not frames:
                return
            sheet = QtGui.QPixmap(w, h)
            sheet.fill(QtCore.Qt.transparent)
            painter = QtGui.QPainter(sheet)
            painter.drawPixmap(0, 0,
                               self.frame_pixmap(frames[self.frame_number % len(frames)]).copy(self.frame_bounds))
            painter.end()
            self.preview.set_image(sheet)
            return
        sheet = QtGui.QPixmap(w * 3, h * 3)
        sheet.fill(QtCore.Qt.transparent)
        painter = QtGui.QPainter(sheet)
        positions = ((0, 1), (0, 0), (1, 0), (2, 0),
                     (2, 1), (2, 2), (1, 2), (0, 2))
        for direction, frames in enumerate(self.frames):
            if frames:
                row, column = positions[direction]
                painter.drawPixmap(column * w, row * h,
                                   self.frame_pixmap(frames[self.frame_number % len(frames)]).copy(self.frame_bounds))
        painter.end()
        self.preview.set_image(sheet)

    def play_sound(self, name):
        if not name or not self.context:
            return
        if (self.player.state() == QMediaPlayer.PausedState
                and getattr(self, '_playing_name', None) == name):
            self.player.play()
            return
        self.player.stop()
        self.player.setMedia(QMediaContent())
        if self.buffer:
            self.buffer.close()
            self.buffer.deleteLater()
        try:
            data = self.context.audio_library.wav_bytes(name)
            # QTemporaryFile retains its Windows handle after close(). A normal
            # QFile in a temporary directory releases it for DirectShow.
            self.audio_serial += 1
            filename = self.audio_directory.path() + '/%d.wav' % self.audio_serial
            self.buffer = QtCore.QFile(filename, self)
            if not self.buffer.open(QtCore.QIODevice.WriteOnly):
                raise OSError(self.buffer.errorString())
            self.buffer.write(data)
            self.buffer.flush()
            filename = self.buffer.fileName()
            self.buffer.close()
            self.player.setMedia(QMediaContent(QtCore.QUrl.fromLocalFile(filename)))
            self._playing_name = name
            self.status.clear()
            self.player.play()
        except Exception as error:
            self.status.setText(str(error))

    def stop(self):
        if hasattr(self, 'timer'):
            self.timer.stop()
        if hasattr(self, 'player'):
            self.player.stop()

    def hideEvent(self, event):
        self.stop()
        super().hideEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        if self.frames:
            self.timer.start()
