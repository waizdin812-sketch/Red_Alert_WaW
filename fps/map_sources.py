"""Resolve loose and archived WaW maps with loose files taking precedence."""
from dataclasses import dataclass
from mmap import ACCESS_READ, mmap
from pathlib import Path

from launcher_lib.utils.basereader import MixReader
from launcher_lib.utils.mix.names import resolve_mix_names


@dataclass(frozen=True)
class MapSource:
    name: str
    path: Path
    offset: int = 0
    size: int = -1

    def read_bytes(self):
        with self.path.open("rb") as stream:
            stream.seek(self.offset)
            return stream.read(self.size)


def discover_maps(root):
    sources = {}
    extensions = {".map", ".mpr", ".yrm"}
    for directory in (root, root / "maps"):
        for path in sorted(directory.iterdir()):
            if path.is_file() and path.suffix.lower() in extensions:
                sources.setdefault(path.name.lower(), MapSource(path.name, path))
    for path in sorted(root.glob("*.mix"), reverse=True):
        with path.open("rb") as stream, mmap(stream.fileno(), 0, access=ACCESS_READ) as data:
            reader = MixReader(data)
            try:
                names = resolve_mix_names(reader, None)
            except ValueError:
                names = {}
            for entry in reader.entries:
                name = Path(names.get(entry.hash, "").replace("\\", "/")).name.lower()
                if Path(name).suffix not in extensions or name in sources:
                    continue
                sources[name] = MapSource(name, path, entry.offset, entry.size)
    return sources


def compiled_maps(data):
    for name in (data / "maps.txt").read_text(encoding="utf-8").splitlines():
        yield data / (name + ".bin")
