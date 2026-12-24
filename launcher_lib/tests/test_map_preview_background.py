from pathlib import Path
import ast
from concurrent.futures import ThreadPoolExecutor
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5.QtCore import QEventLoop, QThread, QTimer
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QColor, QImage, QPixmap

from launcher_lib.ui import multiplayer_window


def test_background_preview_builds_isolated_mix_readers(monkeypatch, tmp_path):
    created = []
    maps = []

    class Reader:
        def __init__(self, data):
            created.append(data)
            self.hash_map = {}

        def filename_to_key(self, name):
            return name

        def read(self, entry):
            return b''

    monkeypatch.chdir(tmp_path)
    (tmp_path / 'expandmd96.mix').write_bytes(b'first archive')
    (tmp_path / 'expandmd94.mix').write_bytes(b'second archive')
    monkeypatch.setattr('launcher_lib.utils.basereader.MixReader', Reader)
    monkeypatch.setattr(multiplayer_window, 'get_map_preview_with_positions',
                        lambda reader, section, as_image: maps.append((reader, section, as_image)) or 'image')

    assert multiplayer_window._load_map_preview_from_mix('map-section') is None
    monkeypatch.setattr(multiplayer_window, '_read_map_data_from_mix',
                        lambda reader, section: (b'[Map]\nSize=0,0,20,20', '.map'))
    assert multiplayer_window._load_map_preview_from_mix('map-section')[0] == 'image'
    assert created == [b'first archive', b'second archive'] * 2
    reader, section, as_image = maps[0]
    assert as_image is True
    assert section == 'map-section'
    assert reader._readers


def test_preview_completion_updates_only_current_selection(monkeypatch):
    # Exercise the production method without constructing the full multiplayer UI.
    source = Path(multiplayer_window.__file__).read_text(encoding='utf-8-sig')
    tree = ast.parse(source)
    cls = next(node for node in tree.body
               if isinstance(node, ast.ClassDef) and node.name == 'MultiPlayerWindow')
    method = next(node for node in cls.body
                  if isinstance(node, ast.FunctionDef) and node.name == '_finish_map_preview')
    namespace = {'logging': __import__('logging'), 'QPixmap': QPixmap}
    exec(compile(ast.Module(body=[method], type_ignores=[]), source, 'exec'), namespace)
    instance = type('Harness', (), {})()
    instance._pending_preview_sections = {'map-a'}
    instance._preview_cache = {}
    instance._filtered_room_maps = [{'section': 'map-b'}]
    instance._room_map_list = type('List', (), {'currentRow': lambda _self: 0})()
    instance._update_room_map_preview = lambda _row: (_ for _ in ()).throw(
        AssertionError('stale preview should not update another map'))
    app = QApplication.instance() or QApplication([])
    image = QImage(80, 40, QImage.Format_RGB32)
    image.fill(QColor('red'))
    future = type('Future', (), {'result': lambda _self: (image, {})})()

    namespace['_finish_map_preview'](instance, 'map-a', future)

    assert instance._pending_preview_sections == set()
    pixmap = instance._preview_cache['map-a']
    assert isinstance(pixmap, QPixmap)
    assert pixmap.toImage().pixelColor(40, 20) == QColor('red')

    # Render the actual widget, including scaling and spawn markers.
    from launcher_lib.utils.map_preview import MapPreviewWidget
    widget = MapPreviewWidget()
    widget.resize(160, 100)
    widget.set_preview(pixmap, {'map_width': 20, 'map_height': 20,
                              'waypoints_section': {0: 20020}})
    rendered = widget.grab().toImage()
    assert rendered.pixelColor(20, 20) == QColor('red')
    assert rendered.pixelColor(80, 48) != QColor('red')
    widget.set_preview(None)
    widget.setText('No preview')
    assert not widget.grab().isNull()
    widget.close()


def test_preview_completion_signal_is_dispatched_to_gui_thread():
    app = QApplication.instance() or QApplication([])
    notifier = multiplayer_window._MapPreviewNotifier()
    completed = []

    class Receiver(multiplayer_window.QObject):
        def on_completed(self, section, future):
            completed.append((section, QThread.currentThread()))
            loop.quit()

    receiver = Receiver()
    loop = QEventLoop()
    notifier.completed.connect(receiver.on_completed)
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(lambda: 'pixmap')
        future.add_done_callback(
            lambda result: notifier.completed.emit('map-a', result))
        QTimer.singleShot(2000, loop.quit)
        loop.exec_()

    assert completed
    assert completed[0][0] == 'map-a'
    assert completed[0][1] == app.thread()
