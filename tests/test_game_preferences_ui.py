import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PyQt5 import QtCore, QtWidgets, QtTest
from launcher_lib.ui.game_preferences import GamePreferences
from launcher_lib.core.game_preferences import read_section
from launcher_lib.ui.singleplayer_settings import SinglePlayerSettings


def test_shared_settings_save_reload_and_cancel_key_capture(tmp_path):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    keyboard = tmp_path / 'KeyboardMD.ini'
    keyboard.write_text('[Hotkey]\nStopObject=83\nTeamCreate_1=561\n')
    page = SinglePlayerSettings({}, {}, {}, 0, game_root=tmp_path)
    ui = page.game_preferences
    assert isinstance(ui, GamePreferences)
    assert ui.editors['TeamCreate_1'].text() == 'Ctrl+1'
    assert not (tmp_path / 'RA2MD.INI').exists()
    button = ui.editors['StopObject']
    button.capture()
    QtTest.QTest.keyClick(button, QtCore.Qt.Key_A, QtCore.Qt.ControlModifier)
    assert read_section(keyboard,'Hotkey')['StopObject'] == '577'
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
    ui.reload()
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
    assert not (tmp_path / 'RA2MD.INI').exists()
    assert read_section(path,'Audio')['SoundVolume'] == '0.300000'
    def fail(*args):
        raise PermissionError('read only')
    monkeypatch.setattr('launcher_lib.ui.game_preferences.write_setting', fail)
    ui.sliders['SoundVolume'].setValue(20)
    assert '保存失败' in ui.status.text()
    assert read_section(path,'Audio')['SoundVolume'] == '0.300000'
    ui.close()
