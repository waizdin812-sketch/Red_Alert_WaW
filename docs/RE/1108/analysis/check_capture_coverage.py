"""Read-only audit of live default config and synthetic analyzer blind spots."""
import json
import struct
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.audit_sync_binary import audit, SHA256
from tools.record_re_flight import configuration, capture_configuration, PROFILE
from tools.re_event_payload import decode_event
from tools.analyze_re_flight import event_boundary

binary = audit(ROOT/'gamemd.exe')
base_config = configuration(binary, 65536)
# CaptureLaunch uses retain_hooks_on_stop=True for the actual room recorder.
config = capture_configuration(ROOT/'gamemd.exe', 65536, retain_hooks_on_stop=True)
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
    'scope':'Static exact room capture configuration and synthetic isolated comparator checks; not a game reproduction or runtime hook validation',
    'profile':PROFILE,
    'base_audited_site_count':len(base_config['sites']),
    'room_capture_audited_site_count':len(config['sites']),
    'room_capture_mode':{'retain_hooks_on_stop':True,'objects':False,'damage':False},
    'default_object_sites':config['objectSites'],
    'default_damage_functions':config['damageFunctions'],
    'default_write_sites':config['writeSites'],
    'room_production_functions':config['productionFunctions'],
    'room_production_points':config['productionPoints'],
    'room_production_point_sites_present':{hex(a):any(s['va']==a for s in config['sites']) for a in
        [0xc4b000,0xc4b094,0x4fb650,0x6ab204,0x6ab236,0x6ab28f,0x6ab773,0x6ab7cc,0x6521c9]},
    'room_input_queue_functions':config['inputQueueFunctions'],
    'room_input_queue_transfers':config['inputQueueTransfers'],
    'room_input_queue_transfer_status':config['inputQueueTransferStatus'],
    'room_production_writes':[{'name':s['name'],'va':hex(s['va']),'after':hex(s['after'])}
                              for s in config['productionWrites']],
    'room_factory_lifetimes':config['productionLifetimes'],
    'room_production_coverage':config['productionCoverage'],
    'room_production_write_coverage':config['productionWriteCoverage'],
    'room_production_sites_present':{hex(a):any(s['va']==a for s in config['sites']) for a in
        [0x4c9c70,0x4c9ff0,0x4ca1a0,0x4ca5a0,0x4ca620,0xc4b000]},
    'bulk_0x26_decoding':decode_event(event(1,0x26,7),meta),
    'bulk_same_header_different_payload':compare([event(1,0x26,7)],[event(1,0x26,8)]),
    'ordinary_same_header_different_payload':compare([event(1,0x0e,7)],[event(1,0x0e,8)]),
    'two_known_payload_differences':compare([event(1,0x0e,7),event(2,0x0e,9)],
                                            [event(1,0x0e,8),event(2,0x0e,10)]),
}
assert report['bulk_0x26_decoding']['status']=='decoded'
assert report['bulk_0x26_decoding']['event_name']=='ProduceBulk'
assert all(report['room_production_sites_present'].values())
assert all(report['room_production_point_sites_present'].values())
assert len(config['productionFunctions'])==8
assert len(config['productionPoints'])==9
assert len(config['inputQueueFunctions'])==1
assert any(s['va']==0x6521c0 for s in config['sites'])
assert len(config['inputQueueTransfers'])==1
assert config['inputQueueTransfers'][0]['va']==0x64b9b3
assert config['inputQueueTransferStatus']['extra_legacy_path_enabled'] is False
assert all(any(s['va']==va for s in config['sites']) for va in (0x64b9b3,0x64bd4b,0x64bda7))
assert len(config['productionWrites'])==9
assert len(config['productionLifetimes'])==3
assert report['bulk_same_header_different_payload']['boundary']['kind']=='event-payload-input-divergence'
assert report['ordinary_same_header_different_payload']['boundary']['kind']=='event-payload-input-divergence'
assert report['two_known_payload_differences']['boundary']['ordinal']==0
target=Path(__file__).with_name('capture_coverage_result.json')
target.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))
