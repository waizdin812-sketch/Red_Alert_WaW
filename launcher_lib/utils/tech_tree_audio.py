"""Disk-backed sound lookup across the game's MIX archives and audio banks."""

import mmap
from pathlib import Path

from launcher_lib.utils.basereader import MixReader
from launcher_lib.utils.formats.ini import parse_ini
from launcher_lib.utils.mix_resources import MixAudioLibrary


class GameAudioLibrary:
    """Index mod overrides first; read only the requested sample during playback."""

    NESTED_MIXES = ('audiomd.mix', 'audio.mix', 'soundmd.mix', 'sounds.mix',
                   'sound.mix', 'localmd.mix', 'local.mix', 'cachemd.mix', 'cache.mix')

    def __init__(self, root):
        self.root = Path(root)
        self.entries = {}
        self._files = {}
        self._wav_cache = {}
        paths = {path.name.lower(): path for path in self.root.glob('*.mix')}
        expansions = sorted((name for name in paths if name.startswith(('expand', 'ecache', 'elocal'))),
                            reverse=True)
        base = [name for name in ('langmd.mix', 'language.mix', 'ra2md.mix', 'ra2.mix')
                if name in paths]
        others = sorted(set(paths) - set(expansions) - set(base))
        for name in expansions + base + others:
            path = paths[name]
            with path.open('rb') as source:
                with mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as data:
                    self._index_mix(MixReader(data), path, 0)
        self.sound_rules = {}
        for name in ('soundmd.ini', 'sound.ini'):
            data = self._read_file(name)
            if data is not None:
                self.sound_rules = parse_ini(data)
                break

    def _index_mix(self, reader, path, base_offset):
        for key, entry in reader.hash_map.items():
            self._files.setdefault(key, (path, base_offset + entry.offset, entry.size))
        idx = reader.hash_map.get(reader.filename_to_key('audio.idx'))
        bag = reader.hash_map.get(reader.filename_to_key('audio.bag'))
        if idx is not None and bag is not None:
            entries = MixAudioLibrary._parse_index(bytes(reader.read(idx)), bag.size)
            for name, entry in entries.items():
                self.entries.setdefault(name, (path, base_offset + bag.offset + entry.offset,
                                               entry.size, entry))
        for name in self.NESTED_MIXES:
            entry = reader.hash_map.get(reader.filename_to_key(name))
            if entry is not None:
                with memoryview(reader.data)[entry.offset:entry.offset + entry.size] as nested:
                    self._index_mix(MixReader(nested), path, base_offset + entry.offset)

    @staticmethod
    def _key(name):
        return str(name).strip().lstrip('$#').lower().removesuffix('.wav')

    @staticmethod
    def _read_location(location):
        path, offset, size = location[:3]
        with path.open('rb') as source:
            source.seek(offset)
            data = source.read(size)
        if len(data) != size:
            raise ValueError(f'Truncated sound resource in {path.name}')
        return data

    def _read_file(self, name):
        loose = self.root / name
        if loose.is_file():
            return loose.read_bytes()
        location = self._files.get(MixReader.filename_to_key(None, name))
        return self._read_location(location) if location else None

    def __contains__(self, name):
        key = self._key(name)
        return (key in self.entries or (self.root / (key + '.wav')).is_file()
                or MixReader.filename_to_key(None, key + '.wav') in self._files)

    def wav_bytes(self, name):
        key = self._key(name)
        if key not in self._wav_cache:
            data = self._read_file(key + '.wav')
            if data is None:
                location = self.entries.get(key)
                if location is None:
                    raise KeyError(f'audio sample {name!r} not found')
                entry = location[3]
                pcm, channels, width = MixAudioLibrary._decode_sample(
                    entry, self._read_location(location))
                data = MixAudioLibrary._build_wav(pcm, entry.sample_rate, channels, width)
            self._wav_cache[key] = data
        return self._wav_cache[key]
