"""Play the MIX intro before constructing the launcher window."""
import hashlib
import logging
import os
from pathlib import Path
import subprocess
import tempfile

from PyQt5.QtCore import Qt, QThread, QTimer, QEvent, QEventLoop, pyqtSignal
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import QDialog, QLabel, QStackedLayout, QApplication


def prepare_assets(mix_path):
    from launcher_lib.utils.basereader import MixReader
    from PIL import Image
    reader = MixReader(Path(mix_path).read_bytes())
    def read(name):
        return bytes(reader.read(reader.hash_map[reader.filename_to_key(name)]))
    shp = reader.find_shplist('glslmd.shp')
    palette = read('glsmd.pal')
    frame = shp['frames'][0]
    artwork = Image.new('P', (shp['canvas_width'], shp['canvas_height']))
    artwork.paste(Image.frombytes('P', (frame['width'], frame['height']),
                                 bytes(frame['pixels'])), (frame['x'], frame['y']))
    artwork.putpalette(bytes(min(255, v * 4) for v in palette[:768]))
    rgb = artwork.convert('RGB')
    image = QImage(rgb.tobytes(), rgb.width, rgb.height, rgb.width * 3,
                   QImage.Format_RGB888).copy()
    try:
        import imageio_ffmpeg
        movie = read('ea_wwlogo.bik')
        cache = Path(os.environ.get('LOCALAPPDATA', tempfile.gettempdir())) / 'WAWLauncher' / 'startup'
        cache.mkdir(parents=True, exist_ok=True)
        target = cache / (hashlib.sha256(movie).hexdigest() + '-v2.mp4')
        if not target.is_file() or target.stat().st_size == 0:
            # Windows Qt does not decode Bink. Cache a viewing copy once.
            with tempfile.TemporaryDirectory(prefix='prepare-', dir=str(cache)) as tmp:
                source = Path(tmp) / 'intro.bik'
                converted = Path(tmp) / 'intro.mp4'
                source.write_bytes(movie)
                result = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-v', 'error',
                    '-y', '-i', str(source), '-c:v', 'libx264', '-crf', '18',
                    '-pix_fmt', 'yuv420p', '-profile:v', 'baseline',
                    '-video_track_timescale', '15000',
                    '-c:a', 'aac', '-movflags', '+faststart',
                    str(converted)], capture_output=True, timeout=90,
                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                if result.returncode:
                    raise RuntimeError(result.stderr[-1000:])
                os.replace(str(converted), str(target))
        return str(target), image
    except Exception:
        logging.exception('[StartupIntro] Video unavailable; showing loading image')
        return None, image


class IntroAssetWorker(QThread):
    ready = pyqtSignal(object, object)

    def __init__(self, mix_path, parent=None):
        super().__init__(parent)
        self.mix_path = mix_path

    def run(self):
        try:
            movie, artwork = prepare_assets(self.mix_path)
            self.ready.emit(movie, artwork)
        except Exception:
            logging.exception('[StartupIntro] Startup assets unavailable')
            self.ready.emit(None, None)


class StartupIntro(QDialog):
    ready_to_launch = pyqtSignal()

    def __init__(self, mix_path='langmd.mix', parent=None, worker_factory=IntroAssetWorker,
                 hold_for_launcher=False):
        super().__init__(parent, Qt.FramelessWindowHint)
        self.hold_for_launcher = hold_for_launcher
        self.setWindowTitle('World At War')
        self.setStyleSheet('background: black; color: white;')
        self.phase = 'preparing'
        self.skip_movie = False
        self.artwork = None
        self.capture = None
        self.frame_timer = QTimer(self)
        self.frame_timer.timeout.connect(self._next_frame)
        self.label = QLabel(self)
        self.label.setAlignment(Qt.AlignCenter)
        self.stack = QStackedLayout(self)
        self.stack.setContentsMargins(0, 0, 0, 0)
        self.stack.addWidget(self.label)
        self.image_timer = QTimer(self)
        self.image_timer.setSingleShot(True)
        self.image_timer.timeout.connect(self._finish)
        self.watchdog = QTimer(self)
        self.watchdog.setSingleShot(True)
        self.watchdog.timeout.connect(self._show_artwork)
        screen = QApplication.primaryScreen().availableGeometry()
        height = min(600, int(screen.height() * .85), int(screen.width() * .85 * .75))
        self.resize(int(height * 4 / 3), height)
        self.move(screen.center() - self.rect().center())
        self.worker = worker_factory(mix_path, self)
        self.worker.ready.connect(self._assets_ready)
        self.worker.finished.connect(self._worker_finished)
        QApplication.instance().installEventFilter(self)
        QTimer.singleShot(0, self.worker.start)

    def _assets_ready(self, movie, artwork):
        self.artwork = artwork
        if movie and not self.skip_movie:
            import cv2
            self.phase = 'movie'
            self.stack.setCurrentWidget(self.label)
            self.watchdog.start(120000)
            self.capture = cv2.VideoCapture(movie)
            if not self.capture.isOpened():
                self._show_artwork()
                return
            fps = self.capture.get(cv2.CAP_PROP_FPS) or 15
            self.frame_timer.setTimerType(Qt.PreciseTimer)
            self.frame_timer.start(max(1, round(1000 / fps)))
            self._next_frame()
        else:
            self._show_artwork()

    def _next_frame(self):
        import cv2
        if self.phase != 'movie' or self.capture is None:
            return
        ok, frame = self.capture.read()
        if not ok:
            self._show_artwork()
            return
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        height, width = rgb.shape[:2]
        image = QImage(rgb.data, width, height, rgb.strides[0], QImage.Format_RGB888).copy()
        self.label.setPixmap(QPixmap.fromImage(image).scaled(
            self.label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        if not self.isVisible():
            self.show()

    def _stop_frames(self):
        self.frame_timer.stop()
        if self.capture is not None:
            self.capture.release()
            self.capture = None

    def _show_artwork(self):
        if self.phase in ('artwork', 'ready', 'done'):
            return
        self.phase = 'artwork'
        self._stop_frames()
        self.watchdog.stop()
        self.stack.setCurrentWidget(self.label)
        if self.artwork is None or self.artwork.isNull():
            self._finish()
            return
        self._scale_artwork()
        self.show()
        self.image_timer.start(2000)

    def _scale_artwork(self):
        if self.artwork is not None and not self.artwork.isNull():
            self.label.setPixmap(QPixmap.fromImage(self.artwork).scaled(
                self.label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.phase == 'artwork':
            self._scale_artwork()

    def eventFilter(self, watched, event):
        if event.type() == QEvent.KeyPress and event.key() == Qt.Key_Escape:
            self.reject()
            return True
        return super().eventFilter(watched, event)

    def reject(self):
        self.skip_movie = True
        if self.phase == 'movie':
            self._show_artwork()

    def closeEvent(self, event):
        self.reject()
        event.ignore()

    def _finish(self):
        if self.hold_for_launcher:
            self.phase = 'ready'
            self._stop_frames()
            self.watchdog.stop()
            self.image_timer.stop()
            self._worker_finished()
            return
        self.dismiss()

    def handoff_to(self, window):
        """Put the painted launcher in front before retiring the artwork."""
        window.raise_()
        window.activateWindow()
        self.lower()
        QTimer.singleShot(150, self.dismiss)

    def dismiss(self):
        self.hold_for_launcher = False
        self.phase = 'done'
        self._stop_frames()
        self.watchdog.stop()
        self.image_timer.stop()
        if not self.worker.isRunning():
            self._worker_finished()

    def _worker_finished(self):
        if self.phase == 'ready' and not self.worker.isRunning():
            QApplication.instance().removeEventFilter(self)
            self.ready_to_launch.emit()
        if self.phase == 'done':
            QApplication.instance().removeEventFilter(self)
            self.accept()


def play_startup_intro(mix_path='langmd.mix'):
    # Stay hidden during extraction/conversion. Show only a decoded video
    # frame or the actual artwork, never a preparation placeholder.
    intro = StartupIntro(mix_path, hold_for_launcher=True)
    loop = QEventLoop()
    intro.ready_to_launch.connect(loop.quit)
    loop.exec_()
    return intro
