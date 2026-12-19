import json
import struct
from tools.re_event_payload import decode_event, SHA256
from tools.analyze_re_flight import analyze

META={'exe_sha256':SHA256,'profile':'359-rng-crc-events-v12-area-damage'}


def payload(destination=200, target=0, mission=7, padding=0, planning=0):
    raw=bytearray([padding]*104)
    for offset,value,kind in [(0,100,0x34),(7,target,0x34 if target else 0),
                              (12,destination,0x34),(17,0xdeadbeef,0)]:
        struct.pack_into('<IB',raw,offset,value,kind)
    raw[5]=mission;raw[22]=planning
    return raw


def decode(raw):
    return decode_event({'event_type':4,'payload_hex':raw.hex()},META)


def test_mission_target_and_destination_remain_separate():
    fields=decode(payload())['fields']
    assert fields['mission']==7
    assert fields['source']=={'id':100,'kind':0x34}
    assert fields['target']=={'id':0,'kind':0}
    assert fields['destination']=={'id':200,'kind':0x34}
    assert fields['follow']=={'id':0,'kind':0}
    assert decode(payload(target=300))['fields']['target']['id']==300


def test_padding_and_null_target_payloads_are_not_false_input_differences():
    a=payload();b=payload(padding=255)
    struct.pack_into('<I',b,7,0xffffffff)
    assert decode(a)['fields']==decode(b)['fields']
    assert decode(payload(planning=1))['status']=='unsupported-event-variant'
    assert decode(payload(planning=2))['fields']==decode(a)['fields']
    assert decode_event({'event_type':5,'payload_hex':a.hex()},META)['status']=='unsupported-event-type'


def case(root,name,raw,crc):
    path=root/name;path.mkdir()
    rows=[dict(seq=1,kind='event-enter',frame=1,thread=1,parent_event_seq=None,
               event_type=4,house=0,event_frame=1,executed=0,
               caller={'module':'gamemd.exe','rva':'0x24c916'},payload_hex=raw.hex()),
          dict(seq=2,kind='event-leave',frame=1,thread=1,event_seq=1),
          dict(seq=3,kind='crc',frame=1,crc=crc)]
    meta=dict(META,client_id=name,match_id='same',participants=2,start_frame=0,status='stopped',
              dropped=0,probe_errors=0,rows=3,last_seq=3,module_hashes={'gamemd.exe':SHA256})
    (path/'manifest.json').write_text(json.dumps(meta))
    (path/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    return path


def test_general_analyzer_localizes_destination_input_before_crc(tmp_path):
    result=analyze([case(tmp_path,'a',payload(),123),case(tmp_path,'b',payload(destination=201),456)])
    assert result['event_boundary']['kind']=='event-payload-input-divergence'
    assert result['event_boundary']['decoded_payloads'][1]['fields']['destination']['id']==201
    assert result['verdict']=='execution-divergence-localized'
    assert not result['root_cause_confirmed']


def test_equal_mission_padding_does_not_localize_false_cause(tmp_path):
    result=analyze([case(tmp_path,'a',payload(),123),case(tmp_path,'b',payload(padding=255),456)])
    assert result['event_boundary'] is None
    assert result['verdict']=='insufficient-evidence'
