#!/usr/bin/env python3
"""List entries in a Westwood MIX archive, especially ``music.mix``.

Usage from the repository root::

    python tools/list_music_mix.py [path/to/music.mix]

MIX archives store hashes instead of original filenames, so the output can
only show the entry hash unless a separate filename dictionary is available.
"""

from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launcher_lib.core.config import GLOBAL_MIX_DATABASE_URL  # noqa: E402
from launcher_lib.utils.basereader import MixReader  # noqa: E402
from launcher_lib.utils.mix_name_database import (  # noqa: E402
    ensure_global_mix_database,
    resolve_mix_names,
)


def is_mp3(data: bytes) -> bool:
    """Match the MP3 sync check used by MusicMixin."""
    return len(data) >= 2 and data[0] == 0xFF and data[1] & 0xE0 == 0xE0


def list_entries(mix_path: Path) -> int:
    reader = MixReader(mix_path.read_bytes())
    database_path = ROOT / ".temp" / "global mix database.dat"
    if not database_path.is_file():
        try:
            ensure_global_mix_database(str(database_path), GLOBAL_MIX_DATABASE_URL)
        except Exception as exc:
            print(f"warning: global name database unavailable: {exc}", file=sys.stderr)
    names = resolve_mix_names(reader, database_path)
    print(f"archive: {mix_path}")
    print(f"entries: {len(reader.entries)}")
    print("index\tname\thash\toffset\tsize\ttype")
    for index, entry in enumerate(reader.entries, 1):
        entry_type = "mp3" if is_mp3(reader.read(entry)) else "binary"
        name = names.get(entry.hash, "<unknown>")
        print(f"{index}\t{name}\t{entry.hash:08X}\t{entry.offset}\t{entry.size}\t{entry_type}")
    return len(reader.entries)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mix_path",
        nargs="?",
        type=Path,
        default=ROOT / "music.mix",
        help="MIX archive path (default: repository root/music.mix)",
    )
    args = parser.parse_args()
    if not args.mix_path.is_file():
        parser.error(f"MIX file not found: {args.mix_path}")
    try:
        list_entries(args.mix_path)
    except (OSError, ValueError, struct.error) as exc:
        parser.error(f"failed to read MIX: {exc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
