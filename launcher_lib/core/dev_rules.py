"""Single-player rules override, inside the per-installation launch guard."""
import hashlib
import logging
import os
import re
from pathlib import Path
import struct
import sys
import tempfile

from .mix_access import replace_mix


def _with_rules(data, rules, filename='rulesmd.ini'):
    from launcher_lib.utils.basereader import MixReader

    flags, count, size = struct.unpack_from('<IHI', data)
    start = 10 + count * 12
    if flags or start + size != len(data):
        raise ValueError('无法使用散装规则，expandmd99.mix 格式不支持或长度异常')
    key = MixReader(data).filename_to_key(filename)
    for pos in range(10, start, 12):
        entry, offset, length = struct.unpack_from('<III', data, pos)
        if entry != key:
            continue
        if offset + length > size:
            raise ValueError('expandmd99.mix 中的规则索引无效')
        if data[start + offset:start + offset + length] == rules:
            return None
        result = bytearray(data)
        struct.pack_into('<II', result, pos + 4, size, len(rules))
        struct.pack_into('<I', result, 6, size + len(rules))
        result.extend(rules)
        return result
    return None


def restore_rules(root):
    mix = Path(root) / 'expandmd99.mix'
    for backup in mix.parent.glob('.waw-rules-*.original'):
        digest = backup.stem[len('.waw-rules-'):]
        if len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
            continue
        if mix.exists() and mix.samefile(backup):
            backup.unlink()  # Interrupted before the atomic swap.
        elif not mix.exists() or hashlib.sha256(mix.read_bytes()).hexdigest() == digest:
            replace_mix(backup, mix)
        else:
            raise RuntimeError(f'游戏期间 expandmd99.mix 已被其他程序修改，原包保留在 {backup}')


def prepare_rules(root, singleplayer):
    # Recover an interrupted source run before any subsequent launch.
    restore_rules(root)
    if not singleplayer or getattr(sys, 'frozen', False):
        return False
    mix = Path(root) / 'expandmd99.mix'
    ini = mix.with_name('rulesmd.ini')
    if not ini.is_file() or not mix.is_file():
        return False
    rules = ini.read_bytes()
    if not rules.strip():
        raise ValueError('根目录 rulesmd.ini 为空')
    replacement = _with_rules(mix.read_bytes(), rules)
    # Animation ownership belongs to artmd.ini. Only opt in for explicit
    # attribution keys, leaving ordinary loose-art installations unchanged.
    art = mix.with_name('artmd.ini')
    if art.is_file():
        content = art.read_bytes()
        if re.search(rb'(?im)^[ \t]*(?:AnimeFromWarhead|InfantryFromWarhead|DebrisFromWarhead)[ \t]*=', content):
            combined = _with_rules(replacement or mix.read_bytes(), content, art.name)
            if combined is not None:
                replacement = combined
                logging.info('[GameLaunch] 单人游戏使用根目录动画规则 %s', art)
    if replacement is None:
        return False
    digest = hashlib.sha256(replacement).hexdigest()
    backup = mix.with_name(f'.waw-rules-{digest}.original')
    tmp = tempfile.NamedTemporaryFile(dir=root, delete=False)
    path = Path(tmp.name)
    try:
        with tmp:
            tmp.write(replacement)
        # Keep the original file intact, including its timestamps and attributes.
        os.link(mix, backup)
        try:
            replace_mix(path, mix)
        except OSError:
            backup.unlink()
            raise
    finally:
        path.unlink(missing_ok=True)
    logging.info('[GameLaunch] 单人游戏使用根目录规则 %s', ini)
    return True
