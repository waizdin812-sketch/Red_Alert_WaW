# -*- coding: utf-8 -*-
"""Westwood MIX 文件名解析工具。

原 mix_name_database.py 的真实实现已迁移至此处。
mix_name_database.py 保留为向后兼容的 re-export 入口。
"""

from __future__ import annotations

import os
import struct
import threading
import urllib.request
from pathlib import Path
from typing import Dict, Iterable, Optional


_XCC_ID = b"XCC by Olaf van der Spek\x1a\x04\x17\x27\x10\x19\x80\x00"
_XCC_HEADER_SIZE = 44
_XCC_LMD_HEADER_SIZE = 8
_XCC_FT_LMD = 0
# XCC local mix databases use the originating game's numeric ID.  The
# launcher accepts both the original Red Alert database (2) and RA2/YR (5),
# since expandmd93.mix files in the wild contain either variant.
_SUPPORTED_GAME_IDS = {2, 5}

_download_lock = threading.Lock()
_download_started = set()


def filename_to_key(name: str) -> int:
    return filename_bytes_to_key(name.encode("gbk"))


def filename_bytes_to_key(name: bytes) -> int:
    import zlib

    name = name.upper().replace(b"/", b"\\")
    length = len(name)
    aligned = length & ~3
    if length & 3:
        name += bytes([length - aligned])
        name += name[aligned:aligned + 1] * (3 - (length & 3))
    return zlib.crc32(name) & 0xFFFFFFFF


def parse_local_mix_database(data: bytes, encoding: str = "gbk") -> Dict[int, str]:
    if len(data) < _XCC_HEADER_SIZE + _XCC_LMD_HEADER_SIZE:
        raise ValueError("local mix database is truncated")
    if data[:32] != _XCC_ID:
        raise ValueError("invalid XCC header")
    total_size, file_type, version = struct.unpack_from("<III", data, 32)
    if total_size != len(data):
        raise ValueError("invalid XCC size")
    if file_type != _XCC_FT_LMD or version != 0:
        raise ValueError("unsupported XCC LMD header")
    game, count = struct.unpack_from("<II", data, _XCC_HEADER_SIZE)
    if game not in _SUPPORTED_GAME_IDS:
        raise ValueError(f"unsupported game id: {game}")

    names: Dict[int, str] = {}
    pos = _XCC_HEADER_SIZE + _XCC_LMD_HEADER_SIZE
    for _ in range(count):
        end = data.find(b"\0", pos)
        if end == -1:
            raise ValueError("unterminated filename in local mix database")
        raw_name = data[pos:end]
        name = raw_name.decode(encoding)
        names[filename_bytes_to_key(raw_name)] = name
        pos = end + 1
    return names


def parse_global_mix_database(data: bytes, encoding: str = "gbk") -> Dict[int, str]:
    pos = 0
    all_names: Dict[int, str] = {}
    for _game_index in range(4):
        if pos + 4 > len(data):
            raise ValueError("global mix database is truncated")
        count = struct.unpack_from("<I", data, pos)[0]
        pos += 4
        for _ in range(count):
            name_end = data.find(b"\0", pos)
            if name_end == -1:
                raise ValueError("unterminated name in global mix database")
            raw_name = data[pos:name_end]
            name = raw_name.decode(encoding)
            pos = name_end + 1
            desc_end = data.find(b"\0", pos)
            if desc_end == -1:
                raise ValueError("unterminated description in global mix database")
            pos = desc_end + 1
            all_names.setdefault(filename_bytes_to_key(raw_name), name)
    return all_names


def ensure_global_mix_database(path: str, url: str, logger=None, timeout: int = 30) -> None:
    if os.path.isfile(path):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temp_path = path + ".download"
    request = urllib.request.Request(url, headers={"User-Agent": "WAWLauncher/1.0"})
    with urllib.request.urlopen(request, timeout=timeout) as response, open(temp_path, "wb") as output:
        while True:
            block = response.read(1024 * 256)
            if not block:
                break
            output.write(block)
    if os.path.getsize(temp_path) < 16:
        raise ValueError("downloaded global mix database is too small")
    os.replace(temp_path, path)
    if logger is not None:
        logger(f"global mix database downloaded: {path}")


def ensure_global_mix_database_in_background(path: str, url: str, log_info=None, log_warning=None) -> None:
    with _download_lock:
        if os.path.isfile(path) or path in _download_started:
            return
        _download_started.add(path)

    def _worker():
        try:
            ensure_global_mix_database(path, url, logger=log_info)
        except Exception as exc:
            if log_warning is not None:
                log_warning(f'[mix/names.py] global mix database download failed: {exc}')

    threading.Thread(target=_worker, name='GlobalMixDatabaseDownload', daemon=True).start()


def load_name_map(paths: Iterable[Path], parser) -> Dict[int, str]:
    names: Dict[int, str] = {}
    for path in paths:
        if not path.is_file():
            continue
        try:
            names.update(parser(path.read_bytes()))
        except Exception:
            continue
    return names


def resolve_mix_names(reader, global_db_path: Optional[Path] = None) -> Dict[int, str]:
    names: Dict[int, str] = {}
    entry = reader.hash_map.get(filename_to_key('local mix database.dat'))
    if entry is not None:
        names.update(parse_local_mix_database(bytes(reader.read(entry))))
    if global_db_path is not None and global_db_path.is_file():
        for key, value in parse_global_mix_database(global_db_path.read_bytes()).items():
            names.setdefault(key, value)
    return names


__all__ = [
    'filename_to_key',
    'filename_bytes_to_key',
    'parse_local_mix_database',
    'parse_global_mix_database',
    'ensure_global_mix_database',
    'ensure_global_mix_database_in_background',
    'load_name_map',
    'resolve_mix_names',
]
