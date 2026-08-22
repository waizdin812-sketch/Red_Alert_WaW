"""Persistence for the last launcher-generated spawn.ini per game mode."""

import configparser
import logging
import os
import tempfile


_CACHE_NAMES = {
    'singleplayer': 'singleplayer_spawn.ini',
    'multiplayer': 'multiplayer_spawn.ini',
}


def _cache_path(mode):
    filename = _CACHE_NAMES.get(mode)
    if not filename:
        raise ValueError('unknown spawn history mode: %r' % (mode,))
    return os.path.join(os.getcwd(), 'src', filename)


def save_spawn_cache(mode, content):
    """Atomically replace the mode-specific cached spawn.ini."""
    if not content:
        return False
    try:
        path = _cache_path(mode)
        directory = os.path.dirname(path)
        os.makedirs(directory, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(prefix='.spawn_', suffix='.tmp', dir=directory)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8', newline='') as handle:
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_path, path)
        finally:
            if os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
        return True
    except Exception:
        logging.exception('[spawn_history] failed to save %s cache', mode)
        return False


def load_spawn_cache(mode):
    """Return cached text, or None when no usable cache exists."""
    try:
        with open(_cache_path(mode), 'r', encoding='utf-8-sig') as handle:
            content = handle.read()
        return content if content.strip() else None
    except (FileNotFoundError, OSError, UnicodeError):
        return None


def parse_spawn_cache(content):
    """Parse launcher spawn text without treating ``;`` comments as values."""
    if not content:
        return None
    parser = configparser.ConfigParser(
        interpolation=None,
        inline_comment_prefixes=(';', '#'),
        strict=False,
    )
    parser.optionxform = str
    try:
        # The launcher historically writes comments after section headers
        # (``[HouseColors]; ...``).  ConfigParser does not apply inline
        # comment handling to section names, so normalize those headers first.
        normalized_lines = []
        for line in content.splitlines():
            stripped = line.lstrip()
            if stripped.startswith('[') and ']' in stripped:
                close = stripped.find(']')
                line = line[:len(line) - len(stripped)] + stripped[:close + 1]
            normalized_lines.append(line)
        parser.read_string('\n'.join(normalized_lines))
    except (configparser.Error, ValueError):
        return None
    return parser


def get_spawn_value(parser, section, key, default=None):
    if parser is None or not parser.has_section(section):
        return default
    return parser.get(section, key, fallback=default)
