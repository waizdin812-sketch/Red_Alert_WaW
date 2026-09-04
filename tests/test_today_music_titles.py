import sys
import types
import unittest


def _install_pyqt5_stub():
    pyqt5 = types.ModuleType('PyQt5')
    qtcore = types.ModuleType('PyQt5.QtCore')
    qtgui = types.ModuleType('PyQt5.QtGui')
    qtwidgets = types.ModuleType('PyQt5.QtWidgets')
    qtmultimedia = types.ModuleType('PyQt5.QtMultimedia')

    class _DummyQCoreApplication:
        @staticmethod
        def translate(_context, text):
            return text

    class _DummyObject:
        pass

    qtcore.QCoreApplication = _DummyQCoreApplication
    qtcore.QObject = _DummyObject
    qtcore.QTimer = _DummyObject
    qtcore.QUrl = _DummyObject
    qtgui.QImage = _DummyObject
    qtgui.QPixmap = _DummyObject
    qtwidgets.QMessageBox = _DummyObject
    qtwidgets.QLabel = _DummyObject

    pyqt5.QtCore = qtcore
    pyqt5.QtGui = qtgui
    pyqt5.QtWidgets = qtwidgets
    pyqt5.QtMultimedia = qtmultimedia

    sys.modules.setdefault('PyQt5', pyqt5)
    sys.modules.setdefault('PyQt5.QtCore', qtcore)
    sys.modules.setdefault('PyQt5.QtGui', qtgui)
    sys.modules.setdefault('PyQt5.QtWidgets', qtwidgets)
    sys.modules.setdefault('PyQt5.QtMultimedia', qtmultimedia)


_install_pyqt5_stub()

from launcher_lib.core.music_mixin import MusicMixin


class TodayMusicTitleTests(unittest.TestCase):
    def test_track_title_uses_chinese_name_without_extension(self):
        self.assertEqual(
            MusicMixin._music_track_title_from_name('诺曼诺夫国际.mp3'),
            '诺曼诺夫国际',
        )

    def test_today_country_track_index_matches_country_name(self):
        tracks = [
            {'name': '联合王国.mp3'},
            {'name': '诺曼诺夫国际.mp3'},
            {'name': '加拿大.mp3'},
        ]
        self.assertEqual(
            MusicMixin._find_today_country_track_index(tracks, '诺曼诺夫国际'),
            1,
        )


if __name__ == '__main__':
    unittest.main()
