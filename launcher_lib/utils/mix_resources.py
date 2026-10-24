# -*- coding: utf-8 -*-
"""Shared access to resources stored in Westwood MIX containers."""

from __future__ import annotations

import io
import hashlib
import logging
import os
import struct
import tempfile
import time
import wave
import weakref
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, Mapping, Optional, Sequence, Tuple

from launcher_lib.core.config import (
    MIX_ACHIEVEMENT_REWARDS_BACKGROUND_PAL,
    MIX_ACHIEVEMENT_REWARDS_BACKGROUND_SHP,
    MIX_CUSTOM_MATCH_LOBBY_BACKGROUND_CROP_TOP,
    MIX_CUSTOM_MATCH_LOBBY_BACKGROUND_PAL,
    MIX_CUSTOM_MATCH_LOBBY_BACKGROUND_SHP,
    MIX_DATABASE_BACKGROUND_PAL,
    MIX_DATABASE_BACKGROUND_SHP,
    MIX_GLOBAL_DATA_BACKGROUND_PAL,
    MIX_GLOBAL_DATA_BACKGROUND_SHP,
    MIX_MULTIPLAYER_ROOM_BACKGROUND_CROP_TOP,
    MIX_MULTIPLAYER_ROOM_BACKGROUND_PAL,
    MIX_MULTIPLAYER_ROOM_BACKGROUND_SHP,
    MIX_RECORD_SYSTEM_BACKGROUND_PAL,
    MIX_RECORD_SYSTEM_BACKGROUND_SHP,
    MIX_RECORD_SYSTEM_COMMANDER_BACKGROUND_PAL,
    MIX_RECORD_SYSTEM_COMMANDER_BACKGROUND_SHP,
    MIX_UI_NTRLMD_CONTAINER,
)
from launcher_lib.utils.basereader import MixReader


_IMA_STEP_TABLE = (
    7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31,
    34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130,
    143, 157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449,
    494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411,
    1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660,
    4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493,
    10442, 11487, 12635, 13899, 15289, 16818, 18500, 20350, 22385,
    24623, 27086, 29794, 32767,
)
_IMA_INDEX_TABLE = (-1, -1, -1, -1, 2, 4, 6, 8) * 2


@dataclass(frozen=True)
class AudioIndexEntry:
    name: str
    offset: int
    size: int
    sample_rate: int
    flags: int
    chunk_size: int


class MixAudioLibrary:
    """Read and decode the audio.idx/audio.bag pair nested in langmd.mix."""

    def __init__(self, mix_reader: MixReader):
        audio_mix = self._open_nested_mix(mix_reader, 'audiomd.mix')
        idx_entry = self._find_entry(audio_mix, 'audio.idx')
        bag_entry = self._find_entry(audio_mix, 'audio.bag')
        idx_data = bytes(audio_mix.data[idx_entry.offset:idx_entry.offset + idx_entry.size])
        self._bag_data = memoryview(audio_mix.data)[
            bag_entry.offset:bag_entry.offset + bag_entry.size]
        self.entries = self._parse_index(idx_data, len(self._bag_data))
        self._wav_cache: Dict[str, bytes] = {}

    @staticmethod
    def _find_entry(reader: MixReader, name: str):
        entry = reader.hash_map.get(reader.filename_to_key(name))
        if entry is None:
            raise KeyError(f'{name} not found in MIX')
        return entry

    @classmethod
    def _open_nested_mix(cls, reader: MixReader, name: str) -> MixReader:
        entry = cls._find_entry(reader, name)
        # A memoryview avoids copying the complete 74 MB audiomd.mix payload.
        data = memoryview(reader.data)[entry.offset:entry.offset + entry.size]
        return MixReader(data)

    @staticmethod
    def _parse_index(data: bytes, bag_size: int) -> Dict[str, AudioIndexEntry]:
        if len(data) < 12:
            raise ValueError('audio.idx header is truncated')
        magic, version, count = struct.unpack_from('<4sII', data, 0)
        if magic != b'GABA' or version not in (1, 2):
            raise ValueError(f'unsupported audio.idx header: {magic!r}, version={version}')
        entry_size = 32 if version == 1 else 36
        expected_size = 12 + count * entry_size
        if expected_size > len(data):
            raise ValueError('audio.idx entries are truncated')

        entries = {}
        for index in range(count):
            offset = 12 + index * entry_size
            raw_name = data[offset:offset + 16].split(b'\0', 1)[0]
            name = raw_name.decode('ascii', errors='ignore').lower()
            sample_offset, size, sample_rate, flags = struct.unpack_from(
                '<IIII', data, offset + 16)
            chunk_size = struct.unpack_from('<I', data, offset + 32)[0] if version == 2 else 0
            if sample_offset < 0 or size < 0 or sample_offset + size > bag_size:
                raise ValueError(f'audio sample {name!r} points outside audio.bag')
            entries[name] = AudioIndexEntry(
                name, sample_offset, size, sample_rate, flags, chunk_size)
        return entries

    def wav_bytes(self, name: str) -> bytes:
        key = name.lower().removesuffix('.wav')
        cached = self._wav_cache.get(key)
        if cached is not None:
            return cached
        entry = self.entries.get(key)
        if entry is None:
            raise KeyError(f'audio sample {name!r} not found')
        encoded = bytes(self._bag_data[entry.offset:entry.offset + entry.size])
        pcm, channels, sample_width = self._decode_sample(entry, encoded)
        wav_data = self._build_wav(pcm, entry.sample_rate, channels, sample_width)
        self._wav_cache[key] = wav_data
        return wav_data

    @staticmethod
    def _decode_sample(entry: AudioIndexEntry, data: bytes) -> Tuple[bytes, int, int]:
        # The game uses flags 2/3 for 8-bit PCM and 6/7 for 16-bit PCM.
        if entry.flags in (2, 3):
            return data, 2 if entry.flags & 1 else 1, 1
        if entry.flags in (6, 7):
            return data, 2 if entry.flags & 1 else 1, 2
        # Flags 12/13 are mono/stereo IMA ADPCM. ChunkSize is the block size and
        # each block starts with a fresh four-byte predictor header.
        if entry.flags in (12, 13):
            block_size = entry.chunk_size or len(data)
            decoder = _decode_ima_adpcm_stereo if entry.flags == 13 else _decode_ima_adpcm_mono
            pcm_blocks = [
                decoder(data[offset:offset + block_size])
                for offset in range(0, len(data), block_size)
            ]
            return b''.join(pcm_blocks), 2 if entry.flags == 13 else 1, 2
        raise ValueError(
            f'unsupported audio encoding flags={entry.flags} for {entry.name!r}')

    @staticmethod
    def _build_wav(pcm: bytes, sample_rate: int, channels: int, sample_width: int) -> bytes:
        output = io.BytesIO()
        with wave.open(output, 'wb') as wav_file:
            wav_file.setnchannels(channels)
            wav_file.setsampwidth(sample_width)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(pcm)
        return output.getvalue()


def _decode_ima_adpcm_stereo(data: bytes) -> bytes:
    if len(data) < 8:
        raise ValueError('IMA ADPCM stereo block is missing its channel headers')
    # WAV IMA stores a header per channel, then alternating four-byte groups.
    # Some BAG samples have trailing padding; decode complete channel pairs only.
    end = len(data) - (len(data) - 8) % 8
    left = data[:4] + b''.join(data[i:i + 4] for i in range(8, end, 8))
    right = data[4:8] + b''.join(data[i + 4:i + 8] for i in range(8, end, 8))
    left_pcm, right_pcm = _decode_ima_adpcm_mono(left), _decode_ima_adpcm_mono(right)
    interleaved = bytearray(len(left_pcm) + len(right_pcm))
    interleaved[0::4], interleaved[1::4] = left_pcm[0::2], left_pcm[1::2]
    interleaved[2::4], interleaved[3::4] = right_pcm[0::2], right_pcm[1::2]
    return bytes(interleaved)


def _decode_ima_adpcm_mono(data: bytes) -> bytes:
    if len(data) < 4:
        raise ValueError('IMA ADPCM sample is missing its block header')
    predictor = struct.unpack_from('<h', data, 0)[0]
    step_index = data[2]
    if step_index > 88:
        raise ValueError(f'invalid IMA ADPCM step index: {step_index}')
    samples = [predictor]
    for value in data[4:]:
        for nibble in (value & 0x0F, value >> 4):
            step = _IMA_STEP_TABLE[step_index]
            delta = step >> 3
            if nibble & 1:
                delta += step >> 2
            if nibble & 2:
                delta += step >> 1
            if nibble & 4:
                delta += step
            predictor += -delta if nibble & 8 else delta
            predictor = max(-32768, min(32767, predictor))
            step_index = max(0, min(88, step_index + _IMA_INDEX_TABLE[nibble]))
            samples.append(predictor)
    return struct.pack(f'<{len(samples)}h', *samples)


_AUDIO_LIBRARY_CACHE = weakref.WeakKeyDictionary()
_IMAGE_PATH_CACHE: Dict[Tuple[int, str], str] = {}
_MIX_FILE_CACHE: Dict[Tuple[str, int, int], MixReader] = {}
_NESTED_SHP_PATH_CACHE: Dict[Tuple[str, str, str, str, str, str, str], str] = {}


def _get_mix_file_reader(path: str) -> MixReader:
    absolute_path = os.path.abspath(path)
    stat = os.stat(absolute_path)
    cache_key = (absolute_path, stat.st_mtime_ns, stat.st_size)
    reader = _MIX_FILE_CACHE.get(cache_key)
    if reader is None:
        reader = MixReader(Path(absolute_path).read_bytes())
        _MIX_FILE_CACHE.clear()
        _MIX_FILE_CACHE[cache_key] = reader
    return reader


def _mix_entry(reader: MixReader, resource_name: str):
    entry = reader.hash_map.get(reader.filename_to_key(resource_name))
    if entry is None:
        raise KeyError(f'{resource_name} not found in MIX')
    return entry


def get_nested_shp_image_path(
        source_mix_path: str,
        nested_mix_name: str,
        resource_name: str,
        palette_mix_path: str,
        palette_nested_mix_name: str,
        palette_name: str,
        crop_top: int = 0) -> Optional[str]:
    """Render a first-frame RA2 SHP from a nested MIX to a cached PNG.

    The game's menu SHP files are indexed-color images.  They require their
    matching palette, which can live in a different nested MIX. ``crop_top``
    removes that many pixels from the top of the rendered image.
    """
    cache_key = (
        os.path.abspath(source_mix_path), nested_mix_name.lower(),
        resource_name.lower(), os.path.abspath(palette_mix_path),
        palette_nested_mix_name.lower(), palette_name.lower(), str(crop_top))
    cached_path = _NESTED_SHP_PATH_CACHE.get(cache_key)
    if cached_path and os.path.isfile(cached_path):
        return cached_path
    try:
        source_root = _get_mix_file_reader(source_mix_path)
        source_mix = MixReader(source_root.read(_mix_entry(source_root, nested_mix_name)))
        shp = source_mix.find_shplist(resource_name)
        if not shp or not shp.get('frames'):
            raise ValueError(f'unsupported or empty SHP: {resource_name}')

        frame = shp['frames'][0]
        width = int(shp['canvas_width'])
        height = int(shp['canvas_height'])
        pixels = frame.get('pixels')
        if width <= 0 or height <= 0 or pixels is None:
            raise ValueError(f'invalid SHP frame: {resource_name}')
        crop_top = max(0, int(crop_top))
        if crop_top >= height:
            raise ValueError(
                f'crop_top {crop_top} must be smaller than image height {height}')

        palette_root = _get_mix_file_reader(palette_mix_path)
        palette_mix = MixReader(
            palette_root.read(_mix_entry(palette_root, palette_nested_mix_name)))
        palette_data = bytes(palette_mix.read(_mix_entry(palette_mix, palette_name)))
        if len(palette_data) < 768:
            raise ValueError(f'invalid palette: {palette_name}')

        # Westwood palettes use six-bit RGB channel values.
        palette = bytes(min(255, value * 4) for value in palette_data[:768])
        content_hash = hashlib.sha256(
            b'atomic-png-v1' + bytes(pixels) + palette_data[:768]
            + str(crop_top).encode('ascii')
        ).hexdigest()[:16]
        output_dir = Path(tempfile.gettempdir()) / 'wawlauncher-mix-resources'
        output_path = output_dir / f'{Path(resource_name).stem}-{content_hash}.png'
        if not output_path.is_file():
            from PIL import Image

            output_dir.mkdir(parents=True, exist_ok=True)
            image = Image.new('P', (width, height), 0)
            frame_image = Image.frombytes(
                'P', (int(frame['width']), int(frame['height'])), bytes(pixels))
            image.paste(frame_image, (int(frame['x']), int(frame['y'])))
            image.putpalette(palette)
            # A preloading window and paintEvent can request this resource at
            # the same time. Publish only a complete PNG to other readers.
            with tempfile.NamedTemporaryFile(
                    dir=output_dir, suffix='.png', delete=False) as temp_file:
                temporary_path = Path(temp_file.name)
            try:
                image.convert('RGB').crop(
                    (0, crop_top, width, height)).save(str(temporary_path), 'PNG')
                os.replace(temporary_path, output_path)
            finally:
                if temporary_path.exists():
                    temporary_path.unlink()
        path = output_path.resolve().as_posix()
        _NESTED_SHP_PATH_CACHE[cache_key] = path
        logging.info('[MixResources] SHP extracted: %s -> %s', resource_name, path)
        return path
    except Exception:
        logging.exception('[MixResources] Unable to load SHP %s from MIX', resource_name)
        return None


def get_custom_match_lobby_background_path() -> Optional[str]:
    """Return the stock custom-match lobby background rendered from MIX."""
    return get_nested_shp_image_path(
        'ra2md.mix', MIX_UI_NTRLMD_CONTAINER,
        MIX_CUSTOM_MATCH_LOBBY_BACKGROUND_SHP,
        'ra2md.mix', MIX_UI_NTRLMD_CONTAINER,
        MIX_CUSTOM_MATCH_LOBBY_BACKGROUND_PAL,
        crop_top=MIX_CUSTOM_MATCH_LOBBY_BACKGROUND_CROP_TOP)


def get_ntrlmd_shp_background_path(
        resource_name: str, palette_name: str, crop_top: int = 0) -> Optional[str]:
    """Render a menu background whose SHP and PAL both live in ntrlmd.mix."""
    return get_nested_shp_image_path(
        'ra2md.mix', MIX_UI_NTRLMD_CONTAINER, resource_name,
        'ra2md.mix', MIX_UI_NTRLMD_CONTAINER, palette_name,
        crop_top=crop_top)


def get_multiplayer_room_background_path() -> Optional[str]:
    """Return the cropped stock background for the multiplayer room."""
    return get_ntrlmd_shp_background_path(
        MIX_MULTIPLAYER_ROOM_BACKGROUND_SHP,
        MIX_MULTIPLAYER_ROOM_BACKGROUND_PAL,
        MIX_MULTIPLAYER_ROOM_BACKGROUND_CROP_TOP)


def get_record_system_background_path() -> Optional[str]:
    """Return the stock background for the record system."""
    return get_ntrlmd_shp_background_path(
        MIX_RECORD_SYSTEM_BACKGROUND_SHP, MIX_RECORD_SYSTEM_BACKGROUND_PAL)


def get_record_system_commander_background_path() -> Optional[str]:
    """Return the command-center background for the record system."""
    return get_ntrlmd_shp_background_path(
        MIX_RECORD_SYSTEM_COMMANDER_BACKGROUND_SHP,
        MIX_RECORD_SYSTEM_COMMANDER_BACKGROUND_PAL)


def get_achievement_rewards_background_path() -> Optional[str]:
    """Return the command-center background for achievement rewards."""
    return get_ntrlmd_shp_background_path(
        MIX_ACHIEVEMENT_REWARDS_BACKGROUND_SHP,
        MIX_ACHIEVEMENT_REWARDS_BACKGROUND_PAL)


def get_database_background_path() -> Optional[str]:
    """Return the stock background for the WAW database."""
    return get_ntrlmd_shp_background_path(
        MIX_DATABASE_BACKGROUND_SHP, MIX_DATABASE_BACKGROUND_PAL)


def get_global_data_background_path() -> Optional[str]:
    """Return the stock background for the global-data window."""
    return get_ntrlmd_shp_background_path(
        MIX_GLOBAL_DATA_BACKGROUND_SHP, MIX_GLOBAL_DATA_BACKGROUND_PAL)


def get_mix_image_path(mix_reader: Optional[MixReader], resource_name: str) -> Optional[str]:
    """Decode an image stored in a MIX and return a cached temporary PNG path.

    Qt style sheets need a filesystem URL for ``border-image``. Keeping the
    converted PNG in the temporary directory lets UI code use the original
    game resource without adding generated assets to the project.
    """
    if mix_reader is None:
        return None
    name = resource_name.lower()
    cache_key = (id(mix_reader), name)
    cached_path = _IMAGE_PATH_CACHE.get(cache_key)
    if cached_path and os.path.isfile(cached_path):
        return cached_path
    try:
        entry = mix_reader.hash_map.get(mix_reader.filename_to_key(name))
        if entry is None:
            raise KeyError(f'{resource_name} not found in MIX')
        source = bytes(mix_reader.read(entry))
        content_hash = hashlib.sha256(source).hexdigest()[:16]
        output_dir = Path(tempfile.gettempdir()) / 'wawlauncher-mix-resources'
        output_path = output_dir / f'{Path(name).stem}-{content_hash}.png'
        if not output_path.is_file():
            from PIL import Image

            output_dir.mkdir(parents=True, exist_ok=True)
            with Image.open(io.BytesIO(source)) as image:
                image.load()
                image.convert('RGBA').save(str(output_path), 'PNG')
        path = output_path.resolve().as_posix()
        _IMAGE_PATH_CACHE[cache_key] = path
        logging.info('[MixResources] Image extracted: %s -> %s', resource_name, path)
        return path
    except Exception:
        logging.exception('[MixResources] Unable to load image %s from MIX', resource_name)
        return None


def get_mix_audio_library(mix_lang: Optional[MixReader] = None) -> MixAudioLibrary:
    """Return a cached audio library backed by langmd.mix."""
    owns_reader = False
    if mix_lang is None:
        path = Path('langmd.mix')
        if not path.exists():
            raise FileNotFoundError(path)
        mix_lang = MixReader(path.read_bytes())
        owns_reader = True
    library = _AUDIO_LIBRARY_CACHE.get(mix_lang)
    if library is None:
        started = time.perf_counter()
        library = MixAudioLibrary(mix_lang)
        _AUDIO_LIBRARY_CACHE[mix_lang] = library
        logging.info(
            '[MixResources] 音频索引加载完成 samples=%d elapsed_ms=%.1f',
            len(library.entries), (time.perf_counter() - started) * 1000)
    # A fallback reader has no caller keeping it alive, so retain it through
    # the library. Normal launcher-owned readers remain weakly cached.
    if owns_reader:
        library._owned_mix_reader = mix_lang
    return library


def load_mix_wav_bytes(mix_lang: MixReader, names: Iterable[str]) -> Dict[str, bytes]:
    library = get_mix_audio_library(mix_lang)
    return {name: library.wav_bytes(name) for name in dict.fromkeys(names)}


def create_qt_sound_pools(
        owner,
        mix_lang: MixReader,
        sound_names: Sequence[str],
        fallback_paths: Optional[Sequence[str]] = None,
        pool_size: int = 4,
        volume: int = 60,
        prepared_wavs=None):
    """Create QMediaPlayer pools backed by in-memory WAV data from MIX.

    Returns ``(pools, buffers)``. The caller must retain the buffers for as
    long as the players exist. Existing loose WAV paths are used only if MIX
    extraction fails, so they can be removed after the new path is verified.
    """
    from PyQt5 import QtCore, QtMultimedia
    from PyQt5.QtCore import QUrl

    fallback_paths = fallback_paths or ()
    pools = []
    buffers = []
    wav_by_name: Mapping[str, bytes] = prepared_wavs if prepared_wavs is not None else {}
    try:
        if prepared_wavs is None:
            wav_by_name = load_mix_wav_bytes(mix_lang, sound_names)
    except Exception:
        logging.exception('[MixResources] 从 MIX 加载界面音效失败，将使用本地 WAV')

    for sound_index, name in enumerate(sound_names):
        pool = []
        wav_data = wav_by_name.get(name)
        fallback = fallback_paths[sound_index] if sound_index < len(fallback_paths) else ''
        for _ in range(pool_size):
            player = QtMultimedia.QMediaPlayer(owner)
            player.setVolume(volume)
            if wav_data:
                buffer = QtCore.QBuffer(player)
                buffer.setData(QtCore.QByteArray(wav_data))
                buffer.open(QtCore.QIODevice.ReadOnly)
                player.setMedia(QtMultimedia.QMediaContent(), buffer)
                buffers.append(buffer)
            elif fallback:
                absolute_path = os.path.abspath(fallback)
                if os.path.exists(absolute_path):
                    player.setMedia(
                        QtMultimedia.QMediaContent(QUrl.fromLocalFile(absolute_path)))
            pool.append(player)
        pools.append(pool)
    return pools, buffers
