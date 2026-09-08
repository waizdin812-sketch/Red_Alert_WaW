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


class UnitMediaPanel(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.context = None
        self.shp = None
        self.frames = []
        self.frame_cache = {}
        self.actions = {}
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
        from launcher_lib.ui.vxl_model_view import VxlModelView
        self.vxl_view = VxlModelView()
        layout.addWidget(self.vxl_view)
        self.preview = QtWidgets.QLabel()
        self.preview.setAlignment(QtCore.Qt.AlignCenter)
        self.preview.setFixedHeight(220)
        self.preview.setStyleSheet('background:#202326; border:1px solid #535a63;')
        layout.addWidget(self.preview)
        self.animation_controls = QtWidgets.QWidget()
        row = QtWidgets.QHBoxLayout(self.animation_controls)
        row.setContentsMargins(0, 0, 0, 0)
        self.action = QtWidgets.QComboBox()
        self.action.setMinimumContentsLength(12)
        self.direction = QtWidgets.QComboBox()
        self.direction.addItems(['北', '西北', '西', '西南', '南', '东南', '东', '东北'])
        self.action.currentIndexChanged.connect(self.select_action)
        self.direction.currentIndexChanged.connect(self.select_action)
        row.addWidget(self.action, 1)
        row.addWidget(self.direction)
        self.play = self.button(QtWidgets.QStyle.SP_MediaPlay, '播放 / 暂停动画', self.toggle)
        row.addWidget(self.play)
        row.addWidget(self.button(QtWidgets.QStyle.SP_MediaSkipBackward, '上一帧', lambda: self.step(-1)))
        row.addWidget(self.button(QtWidgets.QStyle.SP_MediaSkipForward, '下一帧', lambda: self.step(1)))
        self.rate = QtWidgets.QSpinBox()
        self.rate.setRange(1, 60)
        self.rate.setValue(10)
        self.rate.setSuffix(' FPS')
        self.rate.valueChanged.connect(lambda value: self.timer.setInterval(round(1000 / value)))
        row.addWidget(self.rate)
        layout.addWidget(self.animation_controls)
        self.position = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.position.valueChanged.connect(self.render_frame)
        layout.addWidget(self.position)
        self.audio_controls = QtWidgets.QWidget()
        audio = QtWidgets.QHBoxLayout(self.audio_controls)
        audio.setContentsMargins(0, 0, 0, 0)
        self.sounds = QtWidgets.QComboBox()
        audio.addWidget(self.sounds, 1)
        self.audio_play = self.button(QtWidgets.QStyle.SP_MediaPlay, '播放语音', self.play_sound)
        audio.addWidget(self.audio_play)
        audio.addWidget(self.button(QtWidgets.QStyle.SP_MediaPause, '暂停语音', self.player.pause))
        audio.addWidget(self.button(QtWidgets.QStyle.SP_MediaStop, '停止语音', self.player.stop))
        volume = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        volume.setRange(0, 100)
        volume.setValue(60)
        volume.setMaximumWidth(100)
        volume.setToolTip('语音音量')
        volume.valueChanged.connect(self.player.setVolume)
        audio.addWidget(volume)
        layout.addWidget(self.audio_controls)
        self.status = QtWidgets.QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

    def button(self, icon, tooltip, callback):
        button = QtWidgets.QToolButton()
        button.setIcon(self.style().standardIcon(icon))
        button.setToolTip(tooltip)
        button.clicked.connect(callback)
        return button

    def set_unit(self, uid, context):
        self.stop()
        self.context = context
        self.shp, self.frames, self.actions, self.frame_cache = None, [], {}, {}
        self.preview.clear()
        self.status.clear()
        self.action.clear()
        self.sounds.clear()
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
                    if sequence_frames(value, 0, len(self.shp['frames'])):
                        self.actions[action] = value
                self.action.addItems(list(self.actions))
            for label, name in unit_sounds(info, getattr(context, 'sound_rules', {}),
                                           getattr(context, 'audio_library', None)):
                self.sounds.addItem(label + ' · ' + name, name)
        self.preview.setVisible(bool(self.actions))
        self.animation_controls.setVisible(bool(self.actions))
        self.position.setVisible(bool(self.actions))
        self.has_vxl = self.vxl_view.set_unit(uid, context if not self.actions else None)
        self.vxl_view.setVisible(self.has_vxl)
        self.action.setEnabled(bool(self.actions))
        self.direction.setEnabled(bool(self.actions))
        self.play.setEnabled(bool(self.actions))
        self.position.setEnabled(bool(self.actions))
        self.audio_play.setEnabled(self.sounds.count() > 0)
        self.audio_controls.setVisible(self.sounds.count() > 0)
        if not self.sounds.count():
            self.sounds.addItem('无可用语音')
        self.select_action()

    def select_action(self, *_):
        self.timer.stop()
        self.play.setIcon(self.style().standardIcon(QtWidgets.QStyle.SP_MediaPlay))
        value = self.actions.get(self.action.currentText())
        self.frames = sequence_frames(value, self.direction.currentIndex(), len(self.shp['frames'])) if value else []
        self.position.setRange(0, max(0, len(self.frames) - 1))
        self.position.setValue(0)
        self.render_frame()

    def toggle(self):
        if self.timer.isActive():
            self.timer.stop()
        elif self.frames:
            self.timer.start()
        self.play.setIcon(self.style().standardIcon(
            QtWidgets.QStyle.SP_MediaPause if self.timer.isActive() else QtWidgets.QStyle.SP_MediaPlay))

    def step(self, offset):
        self.timer.stop()
        self.play.setIcon(self.style().standardIcon(QtWidgets.QStyle.SP_MediaPlay))
        if self.frames:
            self.position.setValue((self.position.value() + offset) % len(self.frames))

    def advance(self):
        if self.frames:
            self.position.setValue((self.position.value() + 1) % len(self.frames))

    def render_frame(self, *_):
        if not self.frames:
            return
        index = self.frames[self.position.value()]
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
        self.preview.setPixmap(self.frame_cache[index].scaled(
            self.preview.size(), QtCore.Qt.KeepAspectRatio, QtCore.Qt.FastTransformation))
        self.preview.setToolTip('%s: %d / %d' % (self.action.currentText(), self.position.value() + 1, len(self.frames)))

    def play_sound(self):
        name = self.sounds.currentData()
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
