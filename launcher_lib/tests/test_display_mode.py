from launcher_lib.core.display_mode import set_windowed_mode
from launcher_lib.core.display_mode import prepare_game_display
import configparser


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
