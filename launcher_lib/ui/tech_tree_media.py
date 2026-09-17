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
    """A positive facing stride describes eight directions; zero shares one."""
    try:
        stride = int((value or '').split(',')[2].strip())
    except (ValueError, IndexError, AttributeError):
        return 1
    return 8 if stride > 0 else 1


def unit_sound_references(info, sound_rules, rules=None):
    labels = {'voiceselect': '选中', 'voicemove': '移动', 'voiceattack': '攻击',
              'voicefeedback': '受伤', 'voicespecialattack': '特殊攻击',
              'voicedeploy': '部署', 'voiceundeploy': '收起',
              'diesound': '死亡', 'createsound': '建造', 'movesound': '移动音效',
              'selectsound': '选择音效', 'deploysound': '部署音效',
              'undeploysound': '收起音效', 'crushsound': '被碾压',
              'voicespecialweaponattack': '特殊武器', 'voiceenter': '进入',
              'voicecapture': '占领', 'voiceharvest': '采集', 'voiceunload': '卸载',
              'enteringsound': '进入音效', 'leavingsound': '离开音效',
              'impactsound': '撞击', 'damagesound': '受损', 'sinksound': '沉没'}
    result = []
    events = [(labels.get(field, field), value) for field, value in info.items()
              if field in labels or field.startswith('voice')
              or field.endswith(('sound', 'sounds'))]
    for field, value in info.items():
        if rules and (field in ('primary', 'secondary', 'eliteprimary', 'elitesecondary',
                               'deathweapon', 'elitedeathweapon')
                      or re.fullmatch(r'(elite)?weapon\d+', field)):
            weapon = rules.get(value.lower(), {})
            if weapon.get('report'):
                label = {'primary': '主武器', 'secondary': '副武器',
                         'eliteprimary': '精英主武器', 'elitesecondary': '精英副武器',
                         'deathweapon': '死亡武器', 'elitedeathweapon': '精英死亡武器'}.get(field, field)
                events.append((label, weapon['report']))
    for label, value in events:
        for event in re.split(r'[,\s]+', value):
            if not event:
                continue
            definition = sound_rules.get(event.lower(), {})
            for sample in re.split(r'[,\s]+', definition.get('sounds', event)):
                name = sample.lstrip('$#').lower().removesuffix('.wav')
                if name and name not in ('none', '<none>') and (label, name) not in result:
                    result.append((label, name))
    return result


def has_sound(library, name):
    if library is None:
        return False
    if hasattr(library, '__contains__'):
        return name in library
    return name in library.entries


def unit_sounds(info, sound_rules, library, rules=None):
    return [(label, name) for label, name in unit_sound_references(info, sound_rules, rules)
            if has_sound(library, name)]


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


class SquarePreviewFrame(QtWidgets.QWidget):
    """Keep the blue preview itself square, with transparent space beside it."""

    def __init__(self, preview):
        super().__init__()
        self.preview = preview
        preview.setParent(self)
        preview.setMinimumSize(0, 0)

    def resizeEvent(self, event):
        side = min(self.width(), self.height())
        self.preview.setGeometry((self.width() - side) // 2,
                                 (self.height() - side) // 2, side, side)
        super().resizeEvent(event)


class UnitMediaPanel(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.context = None
        self.shp = None
        self.frames = []
        self.facings = 0
        self.frame_cache = {}
        self._animation_bounds = None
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
        display = QtWidgets.QVBoxLayout(self.display_row)
        display.setContentsMargins(0, 0, 0, 0)
        display.setSpacing(12)
        self.top_row = QtWidgets.QWidget()
        self.top_layout = QtWidgets.QHBoxLayout(self.top_row)
        self.top_layout.setContentsMargins(0, 0, 0, 0)
        self.bottom_row = QtWidgets.QWidget()
        self.bottom_layout = QtWidgets.QHBoxLayout(self.bottom_row)
        self.bottom_layout.setContentsMargins(0, 0, 0, 0)
        self.bottom_layout.setSpacing(12)
        display.addWidget(self.top_row, 1)
        display.addWidget(self.bottom_row, 1)
        self.static_preview = FitImageLabel()
        self.static_preview.setStyleSheet('background:#0000ff;')
        self.static_frame = SquarePreviewFrame(self.static_preview)
        self.top_layout.addWidget(self.static_frame)
        self.animation_controls = QtWidgets.QWidget()
        animation = QtWidgets.QHBoxLayout(self.animation_controls)
        animation.setContentsMargins(0, 0, 0, 0)
        self.preview = FitImageLabel()
        self.preview.setMinimumWidth(0)
        self.preview.setStyleSheet('background:#202326;')
        animation.addWidget(self.preview, 1)
        self.action_scroll, self.action_layout = self.make_scroll(False)
        self.action_scroll.setFixedWidth(112)
        animation.addWidget(self.action_scroll)
        self.animation_controls.setMinimumWidth(0)
        self.animation_controls.setSizePolicy(QtWidgets.QSizePolicy.Ignored,
                                             QtWidgets.QSizePolicy.Expanding)
        self.bottom_layout.addWidget(self.animation_controls, 1)
        from launcher_lib.ui.vxl_model_view import VxlModelView
        self.vxl_view = VxlModelView()
        self.vxl_view.setMinimumHeight(0)
        self.vxl_view.setMinimumWidth(0)
        self.vxl_view.setSizePolicy(QtWidgets.QSizePolicy.Ignored,
                                    QtWidgets.QSizePolicy.Expanding)
        self.bottom_layout.addWidget(self.vxl_view, 1)
        self.audio_controls, self.audio_layout = self.make_scroll(True)
        self.audio_controls.setMinimumWidth(0)
        self.audio_controls.setSizePolicy(QtWidgets.QSizePolicy.Ignored,
                                         QtWidgets.QSizePolicy.Expanding)
        self.bottom_layout.addWidget(self.audio_controls, 1)
        for column in range(3):
            self.audio_layout.setColumnStretch(column, 1)
        layout.addWidget(self.display_row)
        self.status = QtWidgets.QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.setStyleSheet("""
            QToolButton#MediaButton {
                color:#e7edf5; background:#243448; border:1px solid #405874;
                border-radius:8px; padding:5px 8px; font:10pt "Microsoft YaHei";
            }
            QToolButton#MediaButton:hover { background:#324e6b; border-color:#74afd6; }
            QToolButton#MediaButton:pressed { background:#172b40; }
            QToolButton#MediaButton:checked {
                color:#fff2d5; border-color:#e2b66e; background:#59442c;
            }
            QToolButton#MediaButton:disabled {
                color:#84909d; background:#252b32; border-color:#343d48;
            }
        """)
        self._media_breakpoint = 760

    def _apply_media_orientation(self):
        """根据面板实际宽度调整两行媒体区域的高度。"""
        if self.width() >= self._media_breakpoint:
            self.display_row.setMinimumHeight(450)
            self.static_frame.setMinimumHeight(0)
            self.static_preview.setSizePolicy(
                QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Expanding)
            self.animation_controls.setMinimumHeight(0)
            self.vxl_view.setMinimumHeight(0)
            self.audio_controls.setMinimumHeight(0)
        else:
            self.display_row.setMinimumHeight(0)
            self.static_frame.setMinimumHeight(240)
            self.static_preview.setSizePolicy(
                QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Preferred)
            self.animation_controls.setMinimumHeight(300)
            self.vxl_view.setMinimumHeight(360)
            self.audio_controls.setMinimumHeight(180)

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
        self._animation_bounds = None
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
                button.setObjectName('MediaButton')
                label = {'ready': '待命', 'walk': '行走', 'fireup': '站立攻击',
                         'idle1': '待机 1', 'idle2': '待机 2', 'die1': '死亡 1',
                         'die2': '死亡 2', 'deploy': '部署', 'undeploy': '收起',
                         'cheer': '欢呼', 'paradrop': '空降', 'tread': '踩水',
                         'swim': '游泳', 'wetattack': '水中攻击',
                         'wetidle1': '水中待机 1', 'wetidle2': '水中待机 2',
                         'wetdie1': '水中死亡 1', 'wetdie2': '水中死亡 2'}.get(action, action)
                button.setText(label)
                button.setToolTip(action)
                button.setCheckable(True)
                button.setFixedHeight(36)
                button.setCursor(QtCore.Qt.PointingHandCursor)
                button.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Fixed)
                button.clicked.connect(lambda checked=False, name=action: self.select_action(name))
                self.action_layout.addWidget(button)
                self.action_buttons[action] = button
            counts = {}
            library = getattr(context, 'audio_library', None)
            for label, name in unit_sound_references(
                    info, getattr(context, 'sound_rules', {}), context.rulesmd_value):
                counts[label] = counts.get(label, 0) + 1
                button = QtWidgets.QToolButton()
                button.setObjectName('MediaButton')
                button.setText('%s %02d' % (label, counts[label]))
                available = has_sound(library, name)
                button.setEnabled(available)
                button.setToolTip(label + ' · ' + name + ('' if available else '（未找到声音素材）'))
                button.setIcon(self.style().standardIcon(QtWidgets.QStyle.SP_MediaPlay))
                button.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
                button.setCursor(QtCore.Qt.PointingHandCursor)
                button.setFixedHeight(40)
                button.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Fixed)
                button.clicked.connect(lambda checked=False, sample=name: self.play_sound(sample))
                index = len(self.sound_buttons)
                self.audio_layout.addWidget(button, index // 3, index % 3)
                self.sound_buttons.append((name, button))
        self.animation_controls.setVisible(bool(self.actions))
        self.has_vxl = self.vxl_view.set_unit(uid, context if self.shp is None else None)
        if self.has_vxl:
            from launcher_lib.ui.waw_database import WAWDatabaseWindow
            self.static_preview.set_image(
                WAWDatabaseWindow._get_unit_model(context, uid, 'vehicletypes'))
        has_static_preview = not self.static_preview.source.isNull()
        self.static_preview.setVisible(has_static_preview)
        self.static_frame.setVisible(has_static_preview)
        self.top_row.setVisible(has_static_preview)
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
        # Share one crop across actions so switching to a single facing cannot
        # enlarge the unit. Cache it until the selected unit changes.
        if self.shp and self._animation_bounds is None:
            bounds = QtCore.QRect()
            indices = {index for value in self.actions.values()
                       for direction in range(sequence_facings(value))
                       for index in sequence_frames(value, direction, len(self.shp['frames']))}
            for index in indices:
                frame = self.shp['frames'][index]
                if frame and frame['width'] and frame['height']:
                    bounds = bounds.united(QtCore.QRect(
                        frame['x'], frame['y'], frame['width'], frame['height']))
            canvas_bounds = QtCore.QRect(0, 0, self.shp['canvas_width'], self.shp['canvas_height'])
            bounds = bounds.intersected(canvas_bounds)
            self._animation_bounds = canvas_bounds if bounds.isEmpty() else bounds
        self.frame_bounds = self._animation_bounds or QtCore.QRect()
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
        # Keep the same 3x3 canvas for single-facing actions, centered in one cell.
        if self.facings == 1:
            frames = self.frames[0]
            if not frames:
                return
            sheet = QtGui.QPixmap(w * 3, h * 3)
            sheet.fill(QtCore.Qt.transparent)
            painter = QtGui.QPainter(sheet)
            painter.drawPixmap(w, h,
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
