"""Portable history codec and evidence format checks."""
import json
import re
import struct
from pathlib import Path
import pytest
from tools.fuck_re.decode_history import unpack_runs, parse_frame, decode_debug
HERE=Path(__file__).resolve().parents[1]/'tools/fuck_re'
def test_lossless_runs_and_malformed_data():
    assert unpack_runs(struct.pack('<I',0x80000004),b'abcd',4)==b'abcd'
    assert unpack_runs(struct.pack('<I',2)+b'XY',b'ab',2)==bytes([ord('X')^ord('a'),ord('Y')^ord('b')])
    for data,size in [(b'x',4),(struct.pack('<I',100),4),(struct.pack('<I',0),0)]:
        with pytest.raises(ValueError):unpack_runs(data,b'',size)
def test_layout_covers_all_original_report_categories():
    d=json.loads((HERE/'layout.json').read_text())
    sample=HERE.parents[1]/'docs/RE/1124/1/SYNC0.TXT'
    headings=re.findall(r'^\*+\s*(.*?)\s*\*+\s*$', sample.read_text(encoding='latin1'), re.M)
    native=[g['name'] for g in sorted(d['groups'], key=lambda g:g['report_site']) if g['report_site']]
    assert native==headings
    assert "Bullet Type's" in native
    assert len(d['groups'])==len(headings)+12
    assert any(t['rtti']==4 for t in d['types'])
    assert any(t['rtti']==8 for t in d['types'])
def test_debug_roundtrip_and_truncation(tmp_path):
    d=json.loads((HERE/'layout.json').read_text())
    raw=struct.pack('<6I',0x32485246,123,456,0,1,0)+struct.pack('<I',0)
    parsed=parse_frame(raw,d)
    assert parsed['frame']==123 and parsed['crc']==hex(456)
    packed=struct.pack('<I',len(raw))+raw
    lines=['[Fuck_RE] HISTORY_BEGIN schema=2',f'[Fuck_RE] FRAME number=123 key=1 raw={len(raw)} packed={len(packed)} issues=0','[Fuck_RE] DATA '+packed.hex(),'[Fuck_RE] HISTORY_END trigger=123']
    lines.insert(1,'[Fuck_RE] OffendingEvent Type=28 Frame=123 ID=-1 CRC=c041863e CommandCount=1405 Delay=15')
    path=tmp_path/'DEBUG.txt';path.write_text(chr(10).join(lines))
    result=decode_debug(path,d)
    assert result[0]['frames'][0]['frame']==123
    assert result[0]['offending_event']==dict(type=28,frame=123,id=-1,crc='c041863e',command_count=1405,delay=15)
    path.write_text(chr(10).join(lines[:-1]))
    with pytest.raises(ValueError,match='incomplete'):decode_debug(path,d)

def test_native_globals_extension_preserves_crc_history():
    d=json.loads((HERE/'layout.json').read_text())
    raw=struct.pack('<5I',0x32485246,55,456,0,0)
    values=[123,3,15,2,1,5]+list(range(256))
    extension=struct.pack('<262I',*values)
    raw+=struct.pack('<3I',0x33585445,1,len(extension))+extension
    parsed=parse_frame(raw,d)
    assert parsed['native_globals']['crc_history']==list(range(256))
    assert parsed['native_globals']['average_fps']==41
    assert parsed['native_globals']['max_ahead']==15
    assert parsed['native_globals']['latency']==2
    assert parsed['native_globals']['game_speed']==1
    assert parsed['native_globals']['frame_send_rate']==5
    assert parsed['native_globals'].get('session_type') is None
    with pytest.raises(ValueError):parse_frame(raw[:-1],d)

def test_session_mode_is_archived_without_changing_crc_slots():
    layout=json.loads((HERE/'layout.json').read_text())
    for mode in (0,3,5):
        values=[123,3,15,2,1,5]+list(range(256))+[mode]
        raw=struct.pack('<5I',0x32485246,55,456,0,0)
        raw+=struct.pack('<3I',0x33585445,1,263*4)+struct.pack('<263I',*values)
        frame=parse_frame(raw,layout)
        assert frame['native_globals']['session_type']==mode
        assert frame['native_globals']['crc_history']==list(range(256))
    raw+=struct.pack('<8I',0x33434f4c,1,0x1000,0x2000,7,12,34,56)
    parsed=parse_frame(raw,layout)
    assert parsed['locomotors']['0x1000']==dict(address='0x2000',valid=7,track_number=12,track_index=34,speed_accum=56)
    with pytest.raises(ValueError):parse_frame(raw[:-1],layout)
    raw+=struct.pack('<7I',0x33545845,1,0x3000,12,0x1000,0,0x2000)
    parsed=parse_frame(raw,layout)
    assert parsed['external_blocks']['0x3000']==struct.pack('<3I',0x1000,0,0x2000).hex()
    with pytest.raises(ValueError):parse_frame(raw[:-1],layout)

def test_rng_preview_matches_actual_exe_machine_code():
    import hashlib
    import random
    import pefile
    import unicorn
    from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_ESP
    from tools.fuck_re.decode_history import preview_native_rng
    raw_exe=(HERE.parents[1]/'gamemd.exe').read_bytes()
    layout=json.loads((HERE/'layout.json').read_text())
    assert hashlib.sha256(raw_exe).hexdigest()==layout['exe_sha256']
    pe=pefile.PE(data=raw_exe)
    cpu=unicorn.Uc(unicorn.UC_ARCH_X86,unicorn.UC_MODE_32)
    cpu.mem_map(0x650000,0x10000)
    cpu.mem_write(0x65c780,pe.get_data(0x25c780,0x51))
    cpu.mem_map(0x100000,0x10000)
    cpu.mem_map(0x200000,0x10000)
    rng=random.Random(42)
    for first,second,disabled in [(249,2,0),(0,0,0),(250,999,1)]+[
            (rng.randrange(250),rng.randrange(250),0) for _ in range(100)]:
        state=struct.pack('<253I',disabled,first,second,*[rng.getrandbits(32) for _ in range(250)])
        cpu.mem_write(0x100000,state)
        cpu.mem_write(0x208000,struct.pack('<I',0x65c7d1))
        cpu.reg_write(UC_X86_REG_ECX,0x100000)
        cpu.reg_write(UC_X86_REG_ESP,0x208000)
        cpu.emu_start(0x65c780,0x65c7d1,count=100)
        before=bytes(state)
        assert preview_native_rng(state)==cpu.reg_read(UC_X86_REG_EAX)
        assert state==before
    assert preview_native_rng(b'') is None
    invalid=struct.pack('<253I',0,250,0,*([0]*250))
    assert preview_native_rng(invalid) is None

def test_reference_identities_preserve_unavailable_fields():
    layout=json.loads((HERE/'layout.json').read_text())
    raw=struct.pack('<5I',0x32485246,55,456,0,0)
    raw+=struct.pack('<3I',0x33585445,1,263*4)+bytes(263*4)
    raw+=struct.pack('<4I',0x33434f4c,0,0x33545845,0)
    raw+=struct.pack('<10I',0x33464552,2,0x1000,3,123,15,0x2000,2,0,6)
    parsed=parse_frame(raw,layout)
    assert parsed['references']=={'0x1000':dict(valid=3,uid=123,rtti=15),
                                 '0x2000':dict(valid=2,uid=None,rtti=6)}
    with pytest.raises(ValueError):parse_frame(raw[:-1],layout)


def test_streamed_gzip_history_keeps_trigger_separate(tmp_path):
    import gzip
    import io
    from tools.fuck_re.decode_history import write_json

    layout=json.loads((HERE/'layout.json').read_text())
    def record(number, marker):
        raw=struct.pack('<5I',0x32485246,number,456,0,0)
        packed=struct.pack('<I',len(raw))+raw
        return [f'[Fuck_RE] {marker} number={number} key=1 raw={len(raw)} packed={len(packed)} issues=0 capture_us=15',
                '[Fuck_RE] DATA '+packed.hex()]
    lines=['[Fuck_RE] HISTORY_BEGIN schema=2 trigger=9',
           *record(8,'FRAME'),*record(9,'TRIGGER_SNAPSHOT'),
           '[Fuck_RE] TRIGGER_END missing_cumulative_crc=0','[Fuck_RE] HISTORY_END trigger=9']
    path=tmp_path/'DEBUG.txt.gz'
    with gzip.open(path,'wt',encoding='utf-8') as f:
        f.write('\n'.join(lines))
    output=io.StringIO()
    assert write_json(path,layout,output)==1
    dumps=json.loads(output.getvalue())
    assert dumps==decode_debug(path,layout)
    assert [item['frame'] for item in dumps[0]['frames']]==[8]
    assert dumps[0]['frames'][0]['capture_us']==15
    assert dumps[0]['trigger_snapshot']['frame']==9
