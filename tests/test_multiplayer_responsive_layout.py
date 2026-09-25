"""Exercise production lobby construction without starting network services."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtTest, QtWidgets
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
    status_text = '未连接联机服务器，连接后显示在线玩家和房间'
    owner._lobby_status.setText(status_text)
    page.resize(width, height)
    page.show()
    for _ in range(3):
        app.processEvents()
    assert page.width() == width
    assert page.height() == height
    for panel in (owner._lobby_player_list, owner._room_list_widget,
                  owner._lobby_chat_display):
        assert 'background-color: #1a1a2e' in panel.styleSheet()
        assert 'border: 2px solid #ffffff' in panel.styleSheet()
    assert not owner._lobby_status.wordWrap()
    assert (owner._lobby_status.fontMetrics().horizontalAdvance(status_text)
            <= owner._lobby_status.contentsRect().width())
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


def test_room_password_is_editable_before_room_creation(app):
    class LobbyHarness(MultiPlayerWindow):
        def __init__(self):
            QtWidgets.QWidget.__init__(self)
            self.display_name = 'Test'
            self.player_name = 'Player'
            self._my_n2n_ip = '10.0.0.2'

    owner = LobbyHarness()
    page = owner._create_lobby_page()
    page.resize(900, 700)
    page.show()
    app.processEvents()

    password_input = owner._room_password_input
    assert password_input.isVisible()
    assert password_input.isEnabled()
    assert not password_input.isReadOnly()
    assert password_input.echoMode() == QtWidgets.QLineEdit.Normal
    assert password_input.styleSheet() == owner._room_name_input.styleSheet()
    assert owner._lobby_title.geometry().bottom() < owner._room_name_input.geometry().top()
    name_rect = owner._room_name_input.rect()
    name_rect.moveTopLeft(owner._room_name_input.mapTo(page, name_rect.topLeft()))
    create_rect = owner._btn_create_room.rect()
    create_rect.moveTopLeft(owner._btn_create_room.mapTo(page, create_rect.topLeft()))
    password_rect = password_input.rect()
    password_rect.moveTopLeft(password_input.mapTo(page, password_rect.topLeft()))
    assert create_rect.right() < password_rect.left()
    assert password_rect.right() < name_rect.left()
    assert name_rect.right() >= page.width() - 13
    assert owner._btn_refresh.geometry().right() < owner._btn_join_room.geometry().left()
    assert owner._btn_refresh.geometry().top() == owner._btn_join_room.geometry().top()

    password_input.setFocus()
    QtTest.QTest.keyClicks(password_input, '12ab-!34')
    assert password_input.text() == '1234'

    status_text = '未连接联机服务器，连接后显示在线玩家和房间'
    owner._lobby_status.setText(status_text)
    app.processEvents()
    assert not owner._lobby_status.wordWrap()
    assert (owner._lobby_status.fontMetrics().horizontalAdvance(status_text)
            <= owner._lobby_status.contentsRect().width())

    page.hide()
    page.deleteLater()
    owner.deleteLater()
