from pathlib import Path
import pytest
from launcher_lib.core.game_preferences import read_section, write_setting, hotkey_name, command_name


def test_edit_preserves_unrelated_ini_bytes(tmp_path):
    path = tmp_path / 'RA2MD.INI'
    raw = b'; keep\r\n[Video]\r\nScreenWidth=1280\r\n[Audio]\r\nSoundVolume=0.5 ; note\r\nVoiceVolume=0.8\r\n'
    path.write_bytes(raw)
    write_setting(path, 'Audio', 'SoundVolume', '0.250000')
    assert path.read_bytes() == raw.replace(b'0.5 ; note', b'0.250000 ; note')
    assert read_section(path, 'Audio')['SoundVolume'] == '0.250000'


def test_missing_ini_and_sections(tmp_path):
    path = tmp_path / 'RA2MD.INI'
    assert read_section(path, 'Audio') == {}
    write_setting(path, 'Audio', 'ScoreVolume', '0.000000')
    assert read_section(path, 'Audio') == {'ScoreVolume': '0.000000'}


@pytest.mark.parametrize('code,name', [(65, 'A'), (305, 'Shift+1'), (561, 'Ctrl+1'), (1073, 'Alt+1'), (97, '小键盘 1'), (116, 'F5'), (0, '未设置')])
def test_game_key_labels(code, name):
    assert hotkey_name(code) == name


def test_all_current_commands_have_chinese_names():
    for key in read_section(Path('KeyboardMD.ini'), 'Hotkey'):
        assert command_name(key) != key
