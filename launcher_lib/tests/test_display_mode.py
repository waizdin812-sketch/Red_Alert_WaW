from launcher_lib.core.display_mode import set_windowed_mode
from launcher_lib.core.display_mode import prepare_game_display
import configparser
import json
import os
from types import SimpleNamespace

import pytest


def test_window_matches_desktop_independent_of_game_resolution(tmp_path):
    path = tmp_path / 'ddraw.ini'
    path.write_text('[ddraw]\nwindowed=true\nfullscreen=false\nposX=-32000\nposY=-32000\nwidth=0\nheight=0\n')
    game_ini = tmp_path / 'ra2md.ini'
    game_resolution = '[Video]\nScreenWidth=1920\nScreenHeight=1080\n'
    game_ini.write_text(game_resolution)
    prepare_game_display(tmp_path, (2560, 1600))
    config = configparser.ConfigParser()
    config.read(path)
    assert config['ddraw']['posy'] == '0'
    assert config['ddraw']['height'] == '1600'
    assert config['ddraw']['width'] == '2560'
    assert config['ddraw']['posx'] == '0'
    assert game_ini.read_text() == game_resolution
    saved_at = path.stat().st_mtime_ns
    prepare_game_display(tmp_path, (2560, 1600))
    assert path.stat().st_mtime_ns == saved_at


def test_exclusive_fullscreen_placement_is_unchanged(tmp_path):
    path = tmp_path / 'ddraw.ini'
    original = '[ddraw]\nwindowed=false\nfullscreen=false\nposY=-32000\n'
    path.write_text(original)
    prepare_game_display(tmp_path, (2560, 1600))
    assert path.read_text() == original + 'width=2560\nheight=1600\n'


def test_settings_follow_keys_not_line_numbers(tmp_path):
    path = tmp_path / 'ddraw.ini'
    path.write_bytes(b'; comments changed\r\n[ddraw]\r\nrenderer=opengl\r\nwindowed=true\r\n; note\r\nfullscreen=true\r\n[other]\r\nwindowed=true\r\n')
    set_windowed_mode(path, False)
    data = path.read_bytes()
    assert b'windowed=false\r\n' in data
    assert b'fullscreen=false\r\n' in data
    assert b'[other]\r\nwindowed=true' in data
    assert b'renderer=opengl' in data


def test_missing_keys_inserted_in_correct_section(tmp_path):
    path = tmp_path / 'ddraw.ini'
    path.write_text('[ddraw]\nrenderer=auto\n[game]\nvalue=1')
    set_windowed_mode(path, True)
    data = path.read_text()
    assert 'fullscreen=false\nwindowed=true\n[game]' in data


def test_game_defaults_to_borderless_until_manually_selected(tmp_path):
    from launcher_lib.core.display_mode import apply_game_display_default
    path = tmp_path / 'ddraw.ini'
    path.write_text('[ddraw]\nfullscreen=false\nwindowed=true\nborder=true\n[gamemd]\nmaxfps=60\n')
    apply_game_display_default(path, False)
    prepare_game_display(tmp_path, (1920, 1080))
    config = configparser.ConfigParser()
    config.read(path)
    assert config.getboolean('ddraw', 'fullscreen')
    assert config.getboolean('ddraw', 'windowed')
    assert not config.getboolean('ddraw', 'border')
    assert config['gamemd']['maxfps'] == '60'
    for windowed in (True, False):
        set_windowed_mode(path, windowed)
        manual = path.read_bytes()
        apply_game_display_default(path, True)
        assert path.read_bytes() == manual


@pytest.mark.parametrize('saved,size,position', [
    ('1280x720', ('1280', '720'), '-32000'),
    ('', ('1920', '1080'), '0'),
    ('1920x1080', ('1920', '1080'), '0'),
    ('2560x1440', ('1920', '1080'), '0'),
    ('bad', ('1920', '1080'), '0'),
])
def test_window_resolution_applies_to_windowed_mode(tmp_path, saved, size, position):
    path = tmp_path / 'ddraw.ini'
    path.write_text('[ddraw]\nwindowed=true\nfullscreen=false\n')
    (tmp_path / 'src').mkdir()
    (tmp_path / 'src/user_config.json').write_text(json.dumps({'window_resolution': saved}))
    prepare_game_display(tmp_path, (1920, 1080))
    config = configparser.ConfigParser()
    config.read(path)
    assert (config['ddraw']['width'], config['ddraw']['height']) == size
    assert config['ddraw']['posx'] == config['ddraw']['posy'] == position


@pytest.mark.parametrize('windowed,fullscreen', [('false', 'false'), ('true', 'true')])
def test_window_resolution_ignored_when_fullscreen(tmp_path, windowed, fullscreen):
    path = tmp_path / 'ddraw.ini'
    path.write_text(f'[ddraw]\nwindowed={windowed}\nfullscreen={fullscreen}\n')
    (tmp_path / 'src').mkdir()
    (tmp_path / 'src/user_config.json').write_text('{"window_resolution": "1280x720"}')
    prepare_game_display(tmp_path, (1920, 1080))
    assert 'width=1920\nheight=1080' in path.read_text()


def test_settings_page_display_controls(tmp_path):
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    from PyQt5 import QtWidgets
    from launcher_lib.ui.settings_page import SettingsPageController
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    path = tmp_path / 'ddraw.ini'
    path.write_text('[ddraw]\nwindowed=true\nfullscreen=true\n')
    saved = {'window_resolution': '1280x720'}
    controller = SettingsPageController.__new__(SettingsPageController)
    full, window = QtWidgets.QRadioButton(), QtWidgets.QRadioButton()
    size = QtWidgets.QComboBox()
    controller.ui = SimpleNamespace(radioButton_fullscreen=full, radioButton_windowed=window,
                                    comboBox_window_resolution=size)
    controller.host = SimpleNamespace(
        realpath=tmp_path, button13=lambda: set_windowed_mode(path, False),
        set_windowed=lambda _auto: set_windowed_mode(path, True),
        user_config=SimpleNamespace(get=saved.get, set=saved.__setitem__, save_if_dirty=lambda: None))
    controller._desktop_resolution = lambda: (1920, 1080)
    controller._install_display_mode()
    controller._install_window_resolution()

    assert full.isChecked() and not window.isChecked() and not size.isEnabled()
    for button in (full, window, full, window):
        button.click()
        windowed = button is window
        assert f'windowed={str(windowed).lower()}' in path.read_text()
        assert 'fullscreen=false' in path.read_text()
        assert full.isChecked() != window.isChecked()
        assert button.isChecked() and size.isEnabled() == windowed

    assert size.currentText() == '1280x720'
    size.setCurrentIndex(0)
    size.activated.emit(0)
    assert saved['window_resolution'] == '' and '默认分辨率' in size.currentText()
    values = [size.itemText(i) for i in range(size.count())]
    assert values == ['1920x1080（默认分辨率）', '1600x900', '1366x768', '1280x720',
                      '1024x768', '800x600', '自定义分辨率']

    text = {'w': '1000', 'h': '700'}
    controller._window_resolution_dialog = SimpleNamespace(
        close=lambda: None, ui=SimpleNamespace(
            lineEdit=SimpleNamespace(text=lambda: text['w']),
            lineEdit_2=SimpleNamespace(text=lambda: text['h']), label_2=QtWidgets.QLabel()))
    controller._apply_custom_window_resolution()
    assert saved['window_resolution'] == size.currentText() == '1000x700'
    text['w'] = '5000'
    controller._apply_custom_window_resolution()
    assert saved['window_resolution'] == '1000x700'
    assert '分辨率无效' in controller._window_resolution_dialog.ui.label_2.text()
    app.processEvents()


def test_resolution_presets_filter_to_desktop():
    from launcher_lib.core.display_mode import resolution_presets, WINDOW_RESOLUTION_PRESETS, GAME_RESOLUTION_PRESETS
    assert resolution_presets((1366, 768), WINDOW_RESOLUTION_PRESETS) == ['1280x720', '1024x768', '800x600']
    assert resolution_presets((3840, 2130), GAME_RESOLUTION_PRESETS) == [
        '2560x1440', '1920x1080', '1600x900', '1366x768', '1280x720', '1024x768', '800x600']
    assert resolution_presets((1920, 1080), GAME_RESOLUTION_PRESETS) == [
        '1600x900', '1366x768', '1280x720', '1024x768', '800x600']
