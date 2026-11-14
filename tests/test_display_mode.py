from launcher_lib.core.display_mode import set_windowed_mode
from launcher_lib.core.display_mode import prepare_windowed_placement
import configparser


def test_window_matches_work_area_without_desktop_centering(tmp_path):
    path = tmp_path / 'ddraw.ini'
    path.write_text('[ddraw]\nwindowed=true\nfullscreen=false\nposX=-32000\nposY=-32000\nwidth=0\nheight=0\n')
    (tmp_path / 'ra2md.ini').write_text('[Video]\nScreenWidth=2560\nScreenHeight=1520\n')
    prepare_windowed_placement(tmp_path, (0, 0, 2560, 1520))
    config = configparser.ConfigParser()
    config.read(path)
    assert config['ddraw']['posy'] == '0'
    assert config['ddraw']['height'] == '1520'
    assert config['ddraw']['width'] == '2560'
    prepare_windowed_placement(tmp_path, (0, 60, 2560, 1600))
    config.read(path)
    assert config['ddraw']['posy'] == '60'


def test_exclusive_fullscreen_placement_is_unchanged(tmp_path):
    path = tmp_path / 'ddraw.ini'
    original = '[ddraw]\nwindowed=false\nfullscreen=false\nposY=-32000\n'
    path.write_text(original)
    prepare_windowed_placement(tmp_path, (0, 0, 2560, 1520))
    assert path.read_text() == original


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
