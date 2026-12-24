"""Edit cnc-ddraw display settings by section and key, preserving comments."""
from pathlib import Path
import re


def graphics_options(path):
    import configparser
    path = Path(path)
    config = configparser.ConfigParser(strict=False, interpolation=None, inline_comment_prefixes=(';',))
    try:
        config.read(path, encoding='utf-8-sig')
    except UnicodeDecodeError:
        config.read(path, encoding='gbk')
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
    """Match the renderer dimensions to the full primary desktop."""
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
        values.update(posx='0', posy='0', border='false', savesettings='0')
    _update_ddraw(path, values)
