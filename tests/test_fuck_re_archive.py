"""The player-facing compact file keeps every input byte and stable cross-client identities."""
import base64
import struct
import subprocess
import pytest
from tools.fuck_re.expand_history import expanded_path
from tools.fuck_re.decode_history import decode_debug
from tools.fuck_re.compare_players import differences, identity
import json
from tools.fuck_re.expand_history import HERE

def literal(data):
    h=2166136261
    for b in data:h=((h^b)*16777619)&0xffffffff
    return (f' block_raw={len(data)} size={len(data)} lz4=0 hash={h:08x}\n'
            + ('[Fuck_RE] B64 '+base64.b64encode(data).decode()+'\n' if data else ''))

def test_compact_archive_and_damaged_block(tmp_path):
    frame=struct.pack('<5I',0x32485246,8,0x80000000,0,0)
    trigger=struct.pack('<5I',0x32485246,9,0xffffffff,0,0)
    text=('[Fuck_RE] HISTORY_BEGIN schema=3 trigger=9 reason=manual-Ctrl+L frames=1 first=8 last=8\n'
          +'[Fuck_RE] BASE3'+literal(frame)
          +'[Fuck_RE] FRAME3 number=8 raw=20 issues=0 capture_us=14 read_us=9'+literal(b'')
          +'[Fuck_RE] BASE3'+literal(trigger)
          +'[Fuck_RE] TRIGGER3 number=9 raw=20 issues=0 capture_us=0 read_us=0'+literal(b'')
          +'[Fuck_RE] HISTORY_END trigger=9\n')
    path=tmp_path/'DEBUG.txt'
    path.write_text(text)
    records=decode_debug(path,json.loads((HERE/'layout.json').read_text()))
    assert records[0]['frames'][0]['crc']=='0x80000000'
    assert records[0]['frames'][0]['capture_us']==14
    assert records[0]['trigger_snapshot']['crc']=='0xffffffff'
    for corrupt in (text[:-20],text.replace(base64.b64encode(frame).decode(),
                                          base64.b64encode(bytes(20)).decode())):
        path.write_text(corrupt)
        with pytest.raises(subprocess.CalledProcessError),expanded_path(path):pass

def test_peer_identity_and_cumulative_index():
    def state(addr,crc,health):
        other='0xdead'
        data=bytearray(0x700)
        return dict(crc='0',rng_raw='',layer_crc={},native_globals={'crc_history':[]},
                    memberships={'Infantry CRCs':[other,addr]},native_crc={'Infantry CRCs':[dict(index=1,value=crc)]},
                    objects={addr:dict(type_id='E2',type_address='0x12',address=addr,rtti=15,uid=123,
                                       raw=data.hex(),health=health)},
                    references={},locomotors={},external_blocks={})
    a,b=state('0x1','aaa',125),state('0xabc','aaa',125)
    a['objects']['0x1']['turret_current_raw']=0xffff0000
    b['objects']['0xabc']['turret_current_raw']=0
    assert identity(a,'0x1')==identity(b,'0xabc')
    assert list(differences(a,b,['Infantry CRCs'],set()))==[]
    b=state('0xabc','ffa',124)
    result=list(differences(a,b,['Infantry CRCs'],set()))
    assert 'index=1' in result[0][1] and 'health 125 -> 124' in result[0][1]
    assert any('uid=123 health' in name for name,_ in result)

def test_three_players_compare_all_pairs_and_ignore_unmatched_trigger_phases(tmp_path,capsys):
    from tools.fuck_re.compare_players import compare
    layout=json.loads((HERE/'layout.json').read_text())
    paths=[]
    for i in range(3):
        path=tmp_path/f'player-{i}.txt'
        frame=struct.pack('<5I',0x32485246,8,1 if i==2 else 2,0,0)
        trigger=struct.pack('<5I',0x32485246,9,0x1234,0,0)
        text=('[Fuck_RE] HISTORY_BEGIN schema=3 trigger=9 reason=manual-Ctrl+L frames=1 first=8 last=8\n'
              +f'[Fuck_RE] exe_sha256={layout["exe_sha256"]}\n'
              +'[Fuck_RE] BASE3'+literal(frame)
              +'[Fuck_RE] FRAME3 number=8 raw=20 issues=0 capture_us=14 read_us=9'+literal(b'')
              +'[Fuck_RE] BASE3'+literal(trigger)
              +'[Fuck_RE] TRIGGER3 number=9 raw=20 issues=0 capture_us=0 read_us=0'+literal(b'')
              +'[Fuck_RE] HISTORY_END trigger=9\n')
        path.write_text(text)
        paths.append(path)
    assert compare(paths)
    out=capsys.readouterr().out
    assert out.count('frame 8 | crc')==2
    assert out.count('1 common history frames, aligned trigger=False')==3
