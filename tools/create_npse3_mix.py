"""Create an NPSE MIX variant with senp.csf exposed as stringtable00.csf."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from launcher_lib.utils.basereader import MixReader


source = Path("NPSE2.0.mix")
target = Path("NPSE3.0.mix")
data = bytearray(source.read_bytes())
reader = MixReader(data)
old_hash = reader.filename_to_key("senp.csf")
new_hash = reader.filename_to_key("stringtable00.csf")
matches = [index for index, entry in enumerate(reader.entries) if entry.hash == old_hash]
if len(matches) != 1:
    raise RuntimeError(f"expected one senp.csf entry, found {len(matches)}")
if any(entry.hash == new_hash for entry in reader.entries):
    raise RuntimeError("stringtable00.csf already exists in the source MIX")

# This unencrypted RA/TS-format MIX stores the directory at offset 10,
# with 12-byte entries. The first two bytes are the format marker, followed
# by flags and the entry count.
entry_index = matches[0]
hash_offset = 10 + entry_index * reader.INDEX_ENTRY_SIZE
data[hash_offset:hash_offset + 4] = new_hash.to_bytes(4, "little")
target.write_bytes(data)

check = MixReader(target.read_bytes())
assert any(entry.hash == new_hash for entry in check.entries)
assert not any(entry.hash == old_hash for entry in check.entries)
print(f"wrote {target} ({target.stat().st_size} bytes)")
