"""Edit cnc-ddraw display settings by section and key, preserving comments."""
from pathlib import Path
import re


def _read_ddraw(path):
    import configparser
    config = configparser.ConfigParser(strict=False, interpolation=None, inline_comment_prefixes=(';',))
    try:
        config.read(path, encoding='utf-8-sig')
    except UnicodeDecodeError:
        config.read(path, encoding='gbk')
    return config


def is_windowed_mode(path):
    """无边框全屏（windowed 与 fullscreen 同时为 true）按全屏处理。"""
    config = _read_ddraw(path)
    return (config.get('ddraw', 'windowed', fallback='false').lower() == 'true'
            and config.get('ddraw', 'fullscreen', fallback='false').lower() != 'true')


WINDOW_RESOLUTION_PRESETS = ((1920, 1080), (1600, 900), (1366, 768), (1280, 720),
                             (1024, 768), (800, 600))
GAME_RESOLUTION_PRESETS = ((2560, 1440), (1920, 1080), (1600, 900), (1366, 768),
                           (1280, 720), (1024, 768), (800, 600))


def resolution_presets(limit, presets):
    """Preset sizes that fit within the limit; the limit itself is the default entry."""
    width, height = limit
    return ['%dx%d' % size for size in presets
            if size[0] <= width and size[1] <= height and tuple(size) != (width, height)]


def parse_window_resolution(value, desktop_size):
    """Return (width, height), or None when the size is invalid for this desktop."""
    match = re.fullmatch(r'([0-9]+)[xX]([0-9]+)', str(value))
    if not match:
        return None
    width, height = map(int, match.groups())
    if 640 <= width <= desktop_size[0] and 480 <= height <= desktop_size[1]:
        return width, height
    return None


def _saved_window_resolution(root, desktop_size):
    import json
    try:
        data = json.loads((Path(root) / 'src' / 'user_config.json').read_text(encoding='utf-8'))
        return parse_window_resolution(data.get('window_resolution', ''), desktop_size)
    except (OSError, ValueError, AttributeError):
        return None


def graphics_options(path):
    path = Path(path)
    config = _read_ddraw(path)
    renderer = config.get('ddraw', 'renderer', fallback='auto').lower()
    current = config.get('ddraw', 'shader', fallback='')
    choices = {str(p.relative_to(path.parent)).replace('/', '\\')
               for p in (path.parent / 'Shaders').rglob('*.glsl') if p.is_file()}
    if current:
        choices.add(current)
    return renderer, current, sorted(choices, key=str.casefold)


def set_graphics_option(path, key, value):
    if key not in ('renderer', 'shader') or any(c in value for c in '\r\n;'):
        raise ValueError('画面选项无效')
    _update_ddraw(path, {key: value})


def apply_game_display_default(path, screen_set):
    if not screen_set and Path(path).is_file():
        _update_ddraw(path, {'fullscreen': 'true', 'windowed': 'true', 'border': 'false'})


def set_windowed_mode(path, windowed):
    _update_ddraw(path, {'fullscreen': 'false', 'windowed': 'true' if windowed else 'false'})


def _update_ddraw(path, values):
    path = Path(path)
    raw = path.read_bytes()
    encoding = 'utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else 'utf-8'
    try:
        text = raw.decode(encoding)
    except UnicodeDecodeError:
        encoding = 'gbk'
        text = raw.decode(encoding)
    newline = '\r\n' if '\r\n' in text else '\n'
    lines = text.splitlines(keepends=True)
    start = next((i for i, line in enumerate(lines)
                  if line.strip().lower() == '[ddraw]'), None)
    if start is None:
        raise ValueError('ddraw.ini 缺少 [ddraw] 配置段')
    end = next((i for i in range(start + 1, len(lines))
                if lines[i].lstrip().startswith('[')), len(lines))
    found = set()
    for i in range(start + 1, end):
        match = re.match(r'\s*([^=;]+?)\s*=', lines[i])
        if match and match.group(1).lower() in values:
            key = match.group(1).lower()
            current = lines[i][match.end():].split(';', 1)[0].strip()
            if current != values[key]:
                lines[i] = key + '=' + values[key] + newline
            found.add(key)
    missing = [key + '=' + value + newline for key, value in values.items() if key not in found]
    if missing and end and not lines[end - 1].endswith(('\r', '\n')):
        lines[end - 1] += newline
    lines[end:end] = missing
    updated = ''.join(lines).encode(encoding)
    if updated != raw:
        path.write_bytes(updated)


def prepare_game_display(root, desktop_size=None):
    """Match the renderer to the primary desktop, or to the chosen window size."""
    import configparser
    import os
    path = Path(root) / 'ddraw.ini'
    if not path.is_file():
        return
    config = configparser.ConfigParser(strict=False, interpolation=None)
    config.read(path, encoding='utf-8-sig')
    section = 'gamemd' if config.has_section('gamemd') else 'ddraw'
    def option(key, default):
        return config.get(section, key, fallback=config.get('ddraw', key, fallback=default))
    if desktop_size is None:
        if os.name != 'nt':
            return
        import ctypes
        user32 = ctypes.windll.user32
        set_context = getattr(user32, 'SetThreadDpiAwarenessContext', None)
        previous = None
        if set_context:
            set_context.argtypes = [ctypes.c_void_p]
            set_context.restype = ctypes.c_void_p
            previous = set_context(ctypes.c_void_p(-4))
        try:
            desktop_size = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
        finally:
            if previous:
                set_context(previous)
    width, height = desktop_size
    if width <= 0 or height <= 0:
        return
    values = {'width': str(width), 'height': str(height)}
    if option('windowed', 'false').lower() == 'true' and option('fullscreen', 'false').lower() != 'true':
        window = _saved_window_resolution(root, desktop_size) or desktop_size
        # cnc-ddraw centers the window at -32000.
        position = '0' if tuple(window) == tuple(desktop_size) else '-32000'
        values.update(width=str(window[0]), height=str(window[1]),
                      posx=position, posy=position, border='false', savesettings='0')
    _update_ddraw(path, values)
