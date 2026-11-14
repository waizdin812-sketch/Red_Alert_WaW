import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5.QtCore import QObject, QTimer, pyqtSignal, Qt
from PyQt5.QtGui import QImage
from PyQt5.QtWidgets import QApplication
from PyQt5.QtWidgets import QWidget
from PyQt5.QtTest import QTest
from launcher_lib.ui.startup_intro import StartupIntro, prepare_assets


def test_bundled_intro_assets_load_without_game_mix_files(tmp_path):
    from PyQt5.QtGui import QImage

    artwork = QImage(8, 6, QImage.Format_RGB32)
    artwork.fill(Qt.red)
    assert artwork.save(str(tmp_path / 'startup_intro.png'))
    (tmp_path / 'startup_intro.mp4').write_bytes(b'movie')
    movie, loaded = prepare_assets(tmp_path)
    assert movie == str(tmp_path / 'startup_intro.mp4')
    assert loaded.size().width() == 8
    assert loaded.size().height() == 6


def test_bundled_intro_works_when_movie_is_missing(tmp_path):
    from PyQt5.QtGui import QImage

    artwork = QImage(8, 6, QImage.Format_RGB32)
    artwork.fill(Qt.red)
    assert artwork.save(str(tmp_path / 'startup_intro.png'))
    movie, loaded = prepare_assets(tmp_path)
    assert movie is None
    assert not loaded.isNull()


def test_default_assets_use_image_beside_executable(tmp_path, monkeypatch):
    import sys
    image_dir = tmp_path / 'image'
    image_dir.mkdir()
    artwork = QImage(8, 6, QImage.Format_RGB32)
    artwork.fill(Qt.red)
    assert artwork.save(str(image_dir / 'startup_intro.png'))
    (image_dir / 'startup_intro.mp4').write_bytes(b'movie')
    monkeypatch.setattr(sys, 'frozen', True, raising=False)
    monkeypatch.setattr(sys, 'executable', str(tmp_path / 'WAWlauncher.exe'))
    movie, loaded = prepare_assets()
    assert movie == str(image_dir / 'startup_intro.mp4')
    assert not loaded.isNull()


class FakeWorker(QObject):
    ready = pyqtSignal(object, object)
    finished = pyqtSignal()

    def __init__(self, path, parent):
        super().__init__(parent)

    def start(self):
        pass

    def isRunning(self):
        return False


def make_intro():
    app = QApplication.instance() or QApplication([])
    intro = StartupIntro(worker_factory=FakeWorker)
    intro.show()
    app.processEvents()
    image = QImage(800, 600, QImage.Format_RGB888)
    image.fill(Qt.red)
    intro.artwork = image
    return app, intro


def test_escape_skips_video_but_preserves_two_second_artwork():
    app, intro = make_intro()
    intro.phase = 'movie'
    QTest.keyClick(intro.label, Qt.Key_Escape)
    assert intro.phase == 'artwork'
    assert intro.image_timer.interval() == 2000
    QTest.keyClick(intro.label, Qt.Key_Escape)
    assert intro.phase == 'artwork'
    QTest.qWait(2150)
    assert intro.phase == 'done'
    assert not intro.isVisible()


def test_end_of_movie_continues_to_artwork():
    app, intro = make_intro()
    class EndedCapture:
        def read(self):
            return False, None
        def release(self):
            pass
    intro.phase = 'movie'
    intro.capture = EndedCapture()
    intro._next_frame()
    assert intro.phase == 'artwork'
    assert intro.capture is None
    intro._finish()


def test_escape_during_preparation_and_missing_assets():
    app, intro = make_intro()
    QTest.keyClick(intro, Qt.Key_Escape)
    intro._assets_ready('unused.mp4', intro.artwork)
    assert intro.phase == 'artwork'
    intro._finish()
    app, intro = make_intro()
    intro._assets_ready(None, None)
    assert intro.phase == 'done'
    assert not intro.isVisible()


def test_preparation_is_hidden_and_artwork_waits_for_launcher():
    app = QApplication.instance() or QApplication([])
    intro = StartupIntro(worker_factory=FakeWorker, hold_for_launcher=True)
    app.processEvents()
    assert not intro.isVisible()


    assert not intro.label.text()
    image = QImage(800, 600, QImage.Format_RGB888)
    image.fill(Qt.red)
    intro._assets_ready(None, image)
    assert intro.isVisible()
    ready = []
    intro.ready_to_launch.connect(lambda: ready.append(True))
    QTest.qWait(2150)
    assert ready
    assert intro.phase == 'ready'
    assert intro.isVisible()
    QTest.qWait(200)
    assert intro.isVisible()
    intro.dismiss()
    assert intro.phase == 'done'
    assert not intro.isVisible()


def test_artwork_fades_to_black_before_launcher_is_revealed():
    app, intro = make_intro()
    assert not intro.windowFlags() & Qt.WindowStaysOnTopHint
    launcher = QWidget()
    launcher.show()
    app.processEvents()
    intro.handoff_to(launcher)
    assert not launcher.isVisible()
    assert intro.isVisible()
    QTest.qWait(400)
    assert intro.isVisible()
    assert not launcher.isVisible()
    assert 0 < intro._artwork_opacity.opacity() < 1
    QTest.qWait(450)
    assert intro._artwork_opacity.opacity() == 0
    assert not launcher.isVisible()
    QTest.qWait(150)
    assert launcher.isVisible()
    assert not intro.isVisible()
    launcher.close()
