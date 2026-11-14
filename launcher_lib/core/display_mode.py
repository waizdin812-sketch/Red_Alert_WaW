"""Edit cnc-ddraw display settings by section and key, preserving comments."""
from pathlib import Path
import re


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
            lines[i] = key + '=' + values[key] + newline
            found.add(key)
    missing = [key + '=' + value + newline for key, value in values.items() if key not in found]
    if missing and end and not lines[end - 1].endswith(('\r', '\n')):
        lines[end - 1] += newline
    lines[end:end] = missing
    path.write_bytes(''.join(lines).encode(encoding))


def prepare_windowed_placement(root, work_area=None):
    """Keep borderless game windows inside the primary monitor work area."""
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
    if option('windowed', 'false').lower() != 'true' or option('fullscreen', 'false').lower() == 'true':
        return
    if work_area is None:
        if os.name != 'nt':
            return
        import ctypes
        from ctypes import wintypes
        rect = wintypes.RECT()
        user32 = ctypes.windll.user32
        set_context = getattr(user32, 'SetThreadDpiAwarenessContext', None)
        previous = None
        if set_context:
            set_context.argtypes = [ctypes.c_void_p]
            set_context.restype = ctypes.c_void_p
            previous = set_context(ctypes.c_void_p(-4))
        try:
            if not user32.SystemParametersInfoW(0x30, 0, ctypes.byref(rect), 0):
                raise OSError('Cannot read desktop work area')
        finally:
            if previous:
                set_context(previous)
        work_area = rect.left, rect.top, rect.right, rect.bottom
    left, top, right, bottom = work_area
    video = configparser.ConfigParser(strict=False, interpolation=None, inline_comment_prefixes=(';',))
    video.read(Path(root) / 'ra2md.ini', encoding='utf-8-sig')
    width = video.getint('Video', 'ScreenWidth', fallback=right-left)
    height = video.getint('Video', 'ScreenHeight', fallback=bottom-top)
    values = {'width': str(min(width, right-left)), 'height': str(min(height, bottom-top)),
              'posx': str(left + max(0, (right-left-width)//2)), 'posy': str(top),
              'border': 'false', 'savesettings': '0'}
    _update_ddraw(path, values)
