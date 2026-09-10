"""Exercise production lobby construction without starting network services."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtWidgets
from launcher_lib.ui.multiplayer_window import MultiPlayerWindow


@pytest.fixture(scope='module')
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.mark.parametrize('width,height', [(480, 480), (640, 600), (900, 700)])
def test_lobby_fits_content_viewport(app, width, height):
    class LobbyHarness(MultiPlayerWindow):
        def __init__(self):
            QtWidgets.QWidget.__init__(self)
            self.display_name = 'Test'
            self.player_name = 'Player'
            self._my_n2n_ip = None

    owner = LobbyHarness()
    page = owner._create_lobby_page()
    page.resize(width, height)
    page.show()
    for _ in range(3):
        app.processEvents()
    assert page.width() == width
    assert page.height() == height
    for button in (owner._btn_create_room, owner._btn_refresh,
                   owner._btn_join_room, owner._btn_lobby_send):
        rect = button.rect()
        rect.moveTopLeft(button.mapTo(page, rect.topLeft()))
        assert page.rect().contains(rect), (button.text(), rect, page.rect())
    action_widths = (owner._btn_join_room.width(), owner._btn_lobby_send.width())
    input_width = owner._lobby_chat_input.width()
    page.resize(1800, 1000)
    app.processEvents()
    assert (owner._btn_join_room.width(), owner._btn_lobby_send.width()) == action_widths
    assert owner._lobby_chat_input.width() > input_width
    page.hide()
    page.deleteLater()
    owner.deleteLater()
