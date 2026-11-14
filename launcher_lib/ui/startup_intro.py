"""Play the MIX intro before constructing the launcher window."""
import logging
import os
from pathlib import Path
from launcher_lib.utils.bundled_assets import artwork_path

from PyQt5.QtCore import Qt, QThread, QTimer, QEvent, QEventLoop, pyqtSignal, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import QImage, QPixmap, QPainter, QFont, QColor
from PyQt5.QtWidgets import QDialog, QLabel, QStackedLayout, QApplication, QGraphicsOpacityEffect


def prepare_assets(asset_dir=None):
    """Load the bundled intro movie and artwork without requiring game files."""
    asset_dir = Path(asset_dir) if asset_dir else artwork_path()
    movie_path = asset_dir / 'startup_intro.mp4'
    artwork_path = asset_dir / 'startup_intro.png'
    image = QImage(str(artwork_path))
    if image.isNull():
        raise FileNotFoundError(f'Startup artwork not found: {artwork_path}')
    movie = str(movie_path) if movie_path.is_file() else None
    if movie is None:
        logging.warning('[StartupIntro] Intro movie not found: %s', movie_path)
    return movie, image


def _startup_credits():
    """Load the SHP loading-screen credits from the bundled src directory."""
    root = Path(__file__).resolve().parents[2]
    bundle_root = Path(getattr(__import__('sys'), '_MEIPASS', root))
    for path in (root / 'src' / 'startup_credits.txt',
                 bundle_root / 'src' / 'startup_credits.txt'):
        if path.is_file():
            try:
                return path.read_text(encoding='utf-8').splitlines()
            except Exception:
                logging.exception('[StartupIntro] Could not read startup credits: %s', path)
    return []


def _paint_credits(pixmap):
    lines = [line.strip() for line in _startup_credits() if line.strip()]
    painter = QPainter(pixmap)
    try:
        painter.setRenderHint(QPainter.TextAntialiasing, True)
        painter.setPen(QColor(255, 255, 255))
        font = QFont('Microsoft YaHei', max(10, round(pixmap.height() / 55)))
        font.setBold(True)
        painter.setFont(font)
        margin = max(10, round(pixmap.height() / 40))
        painter.drawText(margin, margin, pixmap.width() - margin * 2,
                         max(24, round(pixmap.height() / 25)),
                         Qt.AlignLeft | Qt.AlignTop, '载入中...')
        line_height = max(18, round(pixmap.height() / 30))
        first_y = pixmap.height() - line_height * len(lines) - 8
        for index, line in enumerate(lines):
            painter.drawText(10, first_y + index * line_height,
                             pixmap.width() - 20, line_height,
                             Qt.AlignLeft | Qt.AlignVCenter, line)
    finally:
        painter.end()


class IntroAssetWorker(QThread):
    ready = pyqtSignal(object, object)

    def __init__(self, asset_dir=None, parent=None):
        super().__init__(parent)
        self.asset_dir = asset_dir

    def run(self):
        try:
            movie, artwork = prepare_assets(self.asset_dir)
            self.ready.emit(movie, artwork)
        except Exception:
            logging.exception('[StartupIntro] Startup assets unavailable')
            self.ready.emit(None, None)


class StartupIntro(QDialog):
    ready_to_launch = pyqtSignal()

    def __init__(self, asset_dir=None, parent=None, worker_factory=IntroAssetWorker,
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
        self._artwork_opacity = QGraphicsOpacityEffect(self.label)
        self._artwork_opacity.setOpacity(1.0)
        self.label.setGraphicsEffect(self._artwork_opacity)
        self._fade_animation = QPropertyAnimation(self._artwork_opacity, b'opacity', self)
        self._fade_animation.setDuration(800)
        self._fade_animation.setStartValue(1.0)
        self._fade_animation.setEndValue(0.0)
        self._fade_animation.setEasingCurve(QEasingCurve.InOutQuad)
        self._fade_animation.finished.connect(self._finish_handoff)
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
        self.worker = worker_factory(asset_dir, self)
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
            pixmap = QPixmap.fromImage(self.artwork).scaled(
                self.label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            _paint_credits(pixmap)
            self.label.setPixmap(pixmap)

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
        """Fade the artwork to solid black before revealing the ready launcher."""
        if self.phase in ('fading', 'done'):
            return
        self._handoff_window = window
        window.hide()
        self.phase = 'fading'
        self.raise_()
        self._fade_animation.start()

    def _finish_handoff(self):
        # Keep one fully black frame visible before retiring the intro.
        QTimer.singleShot(80, self._reveal_launcher)

    def _reveal_launcher(self):
        self.dismiss()
        self._handoff_window.show()
        self._handoff_window.raise_()
        self._handoff_window.activateWindow()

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


def play_startup_intro(asset_dir=None):
    # Stay hidden during extraction/conversion. Show only a decoded video
    # frame or the actual artwork, never a preparation placeholder.
    intro = StartupIntro(asset_dir, hold_for_launcher=True)
    loop = QEventLoop()
    intro.ready_to_launch.connect(loop.quit)
    loop.exec_()
    return intro
