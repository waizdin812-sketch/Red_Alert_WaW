"""Edit cnc-ddraw display settings by section and key, preserving comments."""
from pathlib import Path
import re


def set_windowed_mode(path, windowed):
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
    values = {'fullscreen': 'false', 'windowed': 'true' if windowed else 'false'}
    start = next((i for i, line in enumerate(lines)
                  if line.strip().lower() == '[ddraw]'), None)
    if start is None:
        raise ValueError('ddraw.ini 缺少 [ddraw] 配置段')
    end = next((i for i in range(start + 1, len(lines))
                if lines[i].lstrip().startswith('[')), len(lines))
    found = set()
    for i in range(start + 1, end):
        match = re.match(r'\s*(fullscreen|windowed)\s*=', lines[i], re.I)
        if match:
            key = match.group(1).lower()
            lines[i] = key + '=' + values[key] + newline
            found.add(key)
    missing = [key + '=' + value + newline for key, value in values.items() if key not in found]
    if missing and end and not lines[end - 1].endswith(('\r', '\n')):
        lines[end - 1] += newline
    lines[end:end] = missing
    path.write_bytes(''.join(lines).encode(encoding))
