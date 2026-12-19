import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PyQt5 import QtCore, QtWidgets, QtTest
from launcher_lib.ui.game_preferences import GamePreferences
from launcher_lib.core.game_preferences import read_section
from launcher_lib.ui.singleplayer_settings import SinglePlayerSettings


def test_shared_settings_save_reload_and_cancel_key_capture(tmp_path):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    keyboard = tmp_path / 'KeyboardMD.ini'
    keyboard.write_text(
        '[Hotkey]\nStopObject=83\nTeamSelect_1=49\nSetView1=624\nCenterView=65\nOptions=66\n'
        'TeamCreate_1=561\nTeamCenter_10=1072\nTeamAddSelect_1=305\ntaunt_1=116\nView1=97\n'
    )
    page = SinglePlayerSettings({}, {}, {}, 0, game_root=tmp_path)
    ui = page.game_preferences
    assert isinstance(ui, GamePreferences)
    assert len(page.findChildren(QtWidgets.QScrollArea)) == 1
    assert [ui.keyboard_grid.getItemPosition(i)[:2] for i in range(5)] == [
        (0, 0), (0, 1), (0, 2), (0, 3), (1, 0),
    ]
    headings = {label.text(): label for label in page.findChildren(QtWidgets.QLabel)}
    for title in ('键盘设置', '声音设置'):
        assert headings[title].font() == headings['国家随机设置'].font()
        assert headings[title].styleSheet() == headings['国家随机设置'].styleSheet()
    assert list(ui.editors) == ['StopObject', 'TeamSelect_1', 'SetView1', 'CenterView', 'Options']
    assert not (tmp_path / 'RA2MD.INI').exists()
    button = ui.editors['StopObject']
    button.capture()
    QtTest.QTest.keyClick(button, QtCore.Qt.Key_A, QtCore.Qt.ControlModifier)
    assert read_section(keyboard,'Hotkey')['StopObject'] == '577'
    assert read_section(keyboard, 'Hotkey')['TeamCreate_1'] == '561'
    button.capture()
    QtTest.QTest.keyClick(button, QtCore.Qt.Key_Tab)
    assert read_section(keyboard,'Hotkey')['StopObject'] == '9'
    button.capture()
    QtTest.QTest.keyClick(button, QtCore.Qt.Key_A, QtCore.Qt.ControlModifier)
    button.capture()
    QtTest.QTest.keyClick(button, QtCore.Qt.Key_Escape)
    assert read_section(keyboard,'Hotkey')['StopObject'] == '577'
    ui.sliders['VoiceVolume'].setValue(25)
    assert read_section(tmp_path/'RA2MD.INI','Audio')['VoiceVolume'] == '0.250000'
    assert ui.save_error.isHidden()
    ui.reload()
    assert ui.keyboard_grid.count() == 5
    assert ui.sliders['VoiceVolume'].value() == 25
    assert ui.editors['StopObject'].text() == 'Ctrl+A'
    page.close()


def test_lowercase_ini_and_write_failure_are_handled(tmp_path, monkeypatch):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    path = tmp_path / 'ra2md.ini'
    path.write_text('[Audio]\nSoundVolume=0.4\n')
    ui = GamePreferences(tmp_path)
    assert ui.sliders['SoundVolume'].value() == 40
    ui.sliders['SoundVolume'].setValue(30)
    assert list(tmp_path.iterdir()) == [path]
    assert read_section(path,'Audio')['SoundVolume'] == '0.300000'
    def fail(*args):
        raise PermissionError('read only')
    monkeypatch.setattr('launcher_lib.ui.game_preferences.write_setting', fail)
    ui.sliders['SoundVolume'].setValue(20)
    assert not ui.save_error.isHidden()
    assert '保存失败' in ui.save_error.text()
    assert read_section(path,'Audio')['SoundVolume'] == '0.300000'
    assert ui.sliders['SoundVolume'].value() == 30
    ui.close()


def test_unreadable_ini_reports_error_without_enabling_overwrite(tmp_path, monkeypatch):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    def fail(*args):
        raise PermissionError('read denied')
    monkeypatch.setattr('launcher_lib.ui.game_preferences.read_section', fail)
    ui = GamePreferences(tmp_path)
    assert '读取失败' in ui.status.text()
    assert not ui.editors and not ui.sliders
    ui.close()


def test_keyboard_punctuation_and_keypad_capture(tmp_path):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    path = tmp_path / 'KeyboardMD.ini'
    path.write_text('[Hotkey]\nStopObject=83\n')
    ui = GamePreferences(tmp_path)
    button = ui.editors['StopObject']
    for key, modifiers, expected in [
        (QtCore.Qt.Key_Semicolon, QtCore.Qt.NoModifier, '186'),
        (QtCore.Qt.Key_Plus, QtCore.Qt.KeypadModifier, '107'),
        (QtCore.Qt.Key_1, QtCore.Qt.KeypadModifier, '97'),
    ]:
        button.capture()
        event = QtCore.QEvent.KeyPress
        from PyQt5.QtGui import QKeyEvent
        app.sendEvent(button, QKeyEvent(event, key, modifiers))
        assert read_section(path, 'Hotkey')['StopObject'] == expected
    ui.close()


def test_singleplayer_entry_reloads_external_ini_changes(tmp_path):
    from launcher_lib.ui.singleplayer_window import SinglePlayerWindow
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    window = SinglePlayerWindow.__new__(SinglePlayerWindow)
    QtWidgets.QWidget.__init__(window)
    window.realpath = str(tmp_path)
    window.country_mapping = {}
    window._country_side_map = {}
    window._country_id_to_name = {}
    window._max_country_id = 0
    window._user_config = None
    window._random_settings = None
    window._root_stack = QtWidgets.QStackedWidget(window)
    window._root_stack.addWidget(QtWidgets.QWidget())
    window._random_settings_placeholder = QtWidgets.QWidget()
    window._root_stack.addWidget(window._random_settings_placeholder)
    path = tmp_path / 'KeyboardMD.ini'
    path.write_text('[Hotkey]\nStopObject=83\n')
    window._open_random_settings()
    assert window._root_stack.currentWidget() is window._random_settings
    assert window._random_settings.game_preferences.editors['StopObject'].text() == 'S'
    path.write_text('[Hotkey]\nStopObject=65\n')
    window._root_stack.setCurrentIndex(0)
    window._open_random_settings()
    assert window._random_settings.game_preferences.editors['StopObject'].text() == 'A'
    window.deleteLater()
