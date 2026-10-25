from launcher_lib.core.display_mode import set_windowed_mode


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
