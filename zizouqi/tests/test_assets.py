import struct
from pathlib import Path
from zizouqi.assets import AssetStore

def mix(items):
    from launcher_lib.utils.basereader import MixReader
    hasher=MixReader.__new__(MixReader)
    offset=0; entries=[]; body=b''
    for name,data in items.items():
        entries.append(struct.pack('<III',hasher.filename_to_key(name),offset,len(data)))
        body+=data;offset+=len(data)
    return struct.pack('<HI',len(entries),len(body))+b''.join(entries)+body

def test_nested_override_and_provenance(tmp_path):
    (tmp_path/'ra2.mix').write_bytes(mix({'local.mix':mix({'unit.shp':b'base','unique.shp':b'nested'})}))
    (tmp_path/'expandmd99.mix').write_bytes(mix({'unit.shp':b'override'}))
    store=AssetStore(tmp_path,load_rules=False)
    assert store.read('UNIT.SHP')==b'override'
    assert store.read('unique.shp')==b'nested'
    assert store.source('unique.shp').endswith('ra2.mix/local.mix')
    assert store.read('missing.shp') is None

def test_loose_file_overrides_mix(tmp_path):
    (tmp_path/'expandmd99.mix').write_bytes(mix({'unit.shp':b'archive'}))
    (tmp_path/'UNIT.SHP').write_bytes(b'loose')
    assert AssetStore(tmp_path,load_rules=False).read('unit.shp')==b'loose'
