import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5.QtWidgets import QApplication, QWidget, QStackedWidget, QHBoxLayout, QPushButton
from launcher_lib.ui.multiplayer_window import MultiPlayerWindow


def test_settings_button_on_reparented_room(tmp_path):
    app = QApplication.instance() or QApplication([])
    controller = MultiPlayerWindow.__new__(MultiPlayerWindow)
    QWidget.__init__(controller)
    controller.realpath = str(tmp_path)
    controller._is_host = True
    controller._room_game_status = 'waiting'
    controller.country_mapping = {'A': {'id': 0}, 'S': {'id': 5}}
    controller._stacked = QStackedWidget(controller)
    room = controller._room_page = QWidget()
    controller._stacked.addWidget(room)
    layout = QHBoxLayout(room)
    button = QPushButton('设置')
    layout.addWidget(button)
    button.clicked.connect(controller._open_room_random_settings)
    controller._play_sound = lambda _: None
    host = QWidget()
    QHBoxLayout(host).addWidget(room)
    room.show()  # The launcher explicitly restores visibility after reparenting.
    host.resize(1000, 700)
    host.show()
    app.processEvents()
    assert controller._stacked.indexOf(room) == -1
    for _ in range(2):
        button.click()
        app.processEvents()
        page = controller._room_random_settings
        assert page.isVisible()
        assert page.parentWidget() is room
        assert not button.isVisible()
        page._confirm_btn.click()
        app.processEvents()
        assert not page.isVisible()
        assert button.isVisible()
    host.close()
    controller.close()
