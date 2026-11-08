"""Read-only audit of live default config and synthetic analyzer blind spots."""
import json
import struct
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.audit_sync_binary import audit, SHA256
from tools.record_re_flight import configuration, PROFILE
from tools.re_event_payload import decode_event
from tools.analyze_re_flight import event_boundary

config = configuration(audit(ROOT/'gamemd.exe'), 65536)
meta = dict(exe_sha256=SHA256, profile=PROFILE, module_hashes={'gamemd.exe': SHA256})
def event(seq, kind, index):
    raw = bytearray(104)
    struct.pack_into('<iiI', raw, 0, 6, index, 0)
    return dict(seq=seq, frame=10, thread='game', event_type=kind, house=0,
                event_frame=10, caller={'module':'gamemd.exe','rva':'0x24c916'},
                payload_hex=raw.hex())
def compare(left, right):
    issues=[]
    cases=[(meta,{10:{'event-enter':rows}},[],[]) for rows in (left,right)]
    result=event_boundary(cases,[999,999],issues)
    return dict(boundary=result, issues=issues)
report={
    'scope':'Static default configuration and synthetic isolated comparator checks; not a game reproduction',
    'profile':PROFILE,
    'default_audited_site_count':len(config['sites']),
    'default_object_sites':config['objectSites'],
    'default_damage_functions':config['damageFunctions'],
    'default_write_sites':config['writeSites'],
    'production_sites_present':{hex(a):any(s['va']==a for s in config['sites']) for a in
        [0x4c9c70,0x4c9ff0,0x4ca1a0,0x4ca5a0,0x4ca620,0x4faa10,0xc4b000]},
    'bulk_0x26_decoding':decode_event(event(1,0x26,7),meta),
    'bulk_same_header_different_payload':compare([event(1,0x26,7)],[event(1,0x26,8)]),
    'ordinary_same_header_different_payload':compare([event(1,0x0e,7)],[event(1,0x0e,8)]),
    'two_known_payload_differences':compare([event(1,0x0e,7),event(2,0x0e,9)],
                                            [event(1,0x0e,8),event(2,0x0e,10)]),
}
assert report['bulk_0x26_decoding']['status']=='unsupported-event-type'
assert report['bulk_same_header_different_payload']['boundary'] is None
assert report['ordinary_same_header_different_payload']['boundary']['kind']=='event-payload-input-divergence'
assert report['two_known_payload_differences']['boundary']['ordinal']==0
target=Path(__file__).with_name('capture_coverage_result.json')
target.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))
