import json
import struct
from tools.re_event_payload import decode_event, SHA256
from tools.analyze_re_flight import analyze

META={'exe_sha256':SHA256,'profile':'359-rng-crc-events-v5'}


def payload(type_index=7,naval=1,tail=0):
    raw=bytearray([tail]*104)
    struct.pack_into('<iiIhh',raw,0,6,type_index,naval,-12,34)
    return raw.hex()


def test_decodes_only_consumed_fields():
    row={'event_type':0xB,'payload_hex':payload()}
    decoded=decode_event(row,META)
    assert decoded['fields']==dict(abstract_type=6,type_index=7,naval=True,cell_x=-12,cell_y=34)
    assert decode_event(dict(row,payload_hex=payload(naval=99,tail=255)),META)['fields']==decoded['fields']


def test_unsupported_version_and_short_payload():
    row={'event_type':0xE,'payload_hex':payload()}
    assert decode_event(row,dict(META,exe_sha256='wrong'))['status']=='unsupported-binary-or-profile'
    assert decode_event(dict(row,payload_hex='00'),META)['status']=='invalid-payload'
    assert decode_event(dict(row,event_type=0x60),META)['status']=='unsupported-event-type'


def write_case(root,name,crc=123,index=7,naval=1,tail=0,branch=1,method='0x111'):
    path=root/name
    path.mkdir()
    module=lambda rva:dict(module='gamemd.exe',rva=rva)
    rows=[dict(seq=1,kind='event-enter',frame=1,thread=name,parent_event_seq=None,
               event_type=0xE,house=2,event_frame=1,executed=0,caller=module('0x24c916'),
               payload_hex=payload(index,naval,tail)),
          dict(seq=2,kind='event-branch',frame=1,thread=name,event_seq=1,name='produce-eligibility-result',
               site=module('0xfa43e'),value=branch,predicate_nonzero=branch!=0,
               next_path=module('0xfa46a' if branch else '0xfa447'),virtual_method=module(method)),
          dict(seq=3,kind='event-leave',frame=1,thread=name,event_seq=1),
          dict(seq=4,kind='crc',frame=1,crc=crc)]
    rows.insert(1,dict(seq=2,kind='event-call-input',frame=1,thread=name,event_seq=1,
        site=module('0xfa42a'),name='produce-eligibility-result',virtual_method=module(method)))
    for seq,row in enumerate(rows,1): row['seq']=seq
    rows[2]['input_seq']=2
    meta=dict(META,client_id=name,match_id='one',participants=2,start_frame=0,status='stopped',
              dropped=0,probe_errors=0,rows=5,last_seq=5,module_hashes={'gamemd.exe':SHA256})
    (path/'manifest.json').write_text(json.dumps(meta))
    (path/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    return path


def test_known_production_parameter_difference_is_localized(tmp_path):
    result=analyze([write_case(tmp_path,'a'),write_case(tmp_path,'b',crc=456,index=8)])
    assert result['event_boundary']['kind']=='event-payload-input-divergence'
    assert result['event_boundary']['decoded_payloads'][1]['fields']['type_index']==8
    assert result['verdict']=='execution-divergence-localized'
    assert not result['root_cause_confirmed']


def test_padding_and_noncanonical_true_do_not_prove_divergence(tmp_path):
    result=analyze([write_case(tmp_path,'a'),write_case(tmp_path,'b',crc=456,tail=255,naval=99)])
    assert result['event_boundary'] is None
    assert result['event_branch_boundary'] is None
    assert result['verdict']=='insufficient-evidence'


def test_equal_command_unequal_predicate_identifies_control_path(tmp_path):
    result=analyze([write_case(tmp_path,'a'),write_case(tmp_path,'b',crc=456,branch=0)])
    assert result['event_boundary'] is None
    boundary=result['event_branch_boundary']
    assert boundary['kind']=='event-branch-input-divergence'
    assert boundary['raw_values']==[1,0]
    assert result['verdict']=='execution-divergence-localized'
    assert not result['root_cause_confirmed']


def test_unequal_commands_do_not_prove_same_branch_invocation(tmp_path):
    result=analyze([write_case(tmp_path,'a'),write_case(tmp_path,'b',crc=456,index=8,branch=0)])
    assert 'branch command identity unknown/different' in result['coverage_issues']
    assert result['verdict']=='insufficient-evidence'


def test_nonzero_returns_take_same_path(tmp_path):
    result=analyze([write_case(tmp_path,'a'),write_case(tmp_path,'b',crc=456,branch=2)])
    assert result['event_branch_boundary'] is None


def test_virtual_target_difference_is_visible(tmp_path):
    result=analyze([write_case(tmp_path,'a'),write_case(tmp_path,'b',crc=456,method='0x222')])
    assert result['event_branch_boundary']['values'][1]['virtual_method']['rva']=='0x222'


def test_missing_call_input_prevents_branch_verdict(tmp_path):
    a=write_case(tmp_path,'a')
    b=write_case(tmp_path,'b',crc=456,branch=0)
    rows=[json.loads(line) for line in (b/'events.jsonl').read_text().splitlines()]
    rows[2]['input_seq']=999
    (b/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    result=analyze([a,b])
    assert result['verdict']=='insufficient-evidence'


def test_repeated_identical_command_does_not_hide_alignment_shift(tmp_path):
    a=write_case(tmp_path,'a')
    b=write_case(tmp_path,'b',crc=456,branch=0)
    rows=[json.loads(line) for line in (b/'events.jsonl').read_text().splitlines()]
    prefix=[dict(rows[0]),dict(rows[3])]
    prefix[1]['seq']=2
    for row in rows:
        row['seq']+=2
        for key in ('event_seq','input_seq'):
            if key in row: row[key]+=2
    rows=prefix+rows
    (b/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    meta=json.loads((b/'manifest.json').read_text())
    meta.update(rows=7,last_seq=7)
    (b/'manifest.json').write_text(json.dumps(meta))
    result=analyze([a,b])
    assert 'branch command identity unknown/different' in result['coverage_issues']
    assert result['verdict']=='insufficient-evidence'


def factory_case(root,name,crc=123,status=0,candidate=42):
    p=write_case(root,name,crc=crc,branch=1 if status==0 else 0,method='0x1f7900')
    rows=[json.loads(line) for line in (p/'events.jsonl').read_text().splitlines()]
    factory=[dict(kind='factory-enter',thread=name,frame=1,event_seq=1,input_seq=2),
             dict(kind='factory-check',thread=name,frame=1,event_seq=1,input_seq=2,factory_seq=3,
                  index=0,candidate_id=candidate,vtable={'module':'gamemd.exe','rva':'0x100'},
                  site={'module':'gamemd.exe','rva':'0x1f7933'},name='candidate-status-81',
                  left=status,right=0,op='ne',rejects_candidate=status!=0),
             dict(kind='factory-leave',thread=name,frame=1,event_seq=1,factory_seq=3,
                  found=status==0,candidate_id=candidate if status==0 else None)]
    rows=rows[:2]+factory+rows[2:]
    for seq,row in enumerate(rows,1): row['seq']=seq
    (p/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    meta=json.loads((p/'manifest.json').read_text())
    meta.update(profile='359-rng-crc-events-v6',rows=8,last_seq=8)
    (p/'manifest.json').write_text(json.dumps(meta))
    return p


def test_factory_filter_identifies_rejection_input(tmp_path):
    result=analyze([factory_case(tmp_path,'a'),factory_case(tmp_path,'b',crc=456,status=1)])
    boundary=result['factory_boundary']
    assert boundary['kind']=='factory-filter-input-divergence'
    assert [v['rejects_candidate'] for v in boundary['values']]==[False,True]
    assert result['verdict']=='execution-divergence-localized'
    assert not result['root_cause_confirmed']


def test_different_factory_objects_do_not_prove_same_field_changed(tmp_path):
    result=analyze([factory_case(tmp_path,'a'),factory_case(tmp_path,'b',crc=456,status=1,candidate=43)])
    assert result['factory_boundary']['kind']=='factory-traversal-or-identity-divergence'


def test_wrong_factory_predicate_invalidates_result(tmp_path):
    a=factory_case(tmp_path,'a')
    b=factory_case(tmp_path,'b',crc=456,status=1)
    rows=[json.loads(line) for line in (b/'events.jsonl').read_text().splitlines()]
    rows[3]['rejects_candidate']=False
    (b/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    result=analyze([a,b])
    assert result['verdict']=='insufficient-evidence'


def test_factory_predicate_signed_return_and_bitmask():
    from tools.analyze_re_flight import filter_predicate
    assert filter_predicate('signed-le',0xffffffff,0)
    assert not filter_predicate('signed-le',1,0)
    assert filter_predicate('and-zero',2,4)
    assert not filter_predicate('and-zero',2,6)
