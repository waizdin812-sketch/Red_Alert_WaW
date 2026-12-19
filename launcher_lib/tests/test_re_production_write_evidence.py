import copy
import json
import struct
from collections import defaultdict
from pathlib import Path

from tools.audit_sync_binary import SHA256
from tools.re_production_write_evidence import analyze_client,compare_writes


def case(client='a',pointer='0x1000',cost=900):
    meta=dict(client_id=client,match_id='synthetic-store',participants=2,exe_sha256=SHA256,
        profile='359-rng-crc-events-v13-production',module_hashes={'gamemd.exe':SHA256},status='stopped',
        start_frame=0,dropped=0,probe_errors=0)
    identity=lambda n:dict(module='gamemd.exe',rva=hex(n))
    state=dict(pointer=pointer,factory_id=42,owner=None,object=None,queue=[],queue_count=0,balance=0)
    rows=[dict(kind='event-enter',seq=1,frame=0,thread=1,parent_event_seq=None,event_type=14,house=0,event_frame=0,
               payload_hex=(struct.pack('<iiI',6,0,0)+bytes(92)).hex()),
          dict(kind='factory-lifetime',phase='construct-enter',seq=2,frame=0,thread=1,pointer=pointer,event_seq=1,
               caller=identity(10),site=identity(20),prior_unclosed_birth=None),
          dict(kind='factory-lifetime',phase='construct-leave',seq=3,frame=0,thread=1,pointer=pointer,event_seq=1,
               enter_seq=2,state=copy.deepcopy(state),returned_pointer=pointer),
          dict(kind='production-enter',seq=4,frame=0,thread=1,event_seq=1,parent_call_seq=None,name='DemandProduction',
               state=copy.deepcopy(state),caller=identity(30)),
          dict(kind='production-write-before',seq=5,frame=0,thread=1,event_seq=1,name='set-production-cost',
               site=identity(40),confirm_site=identity(45),pointer=pointer,factory_id=42,
               lifetime=dict(birth_seq=3,candidate_id=42,status='live'),call_seq=4,call_name='DemandProduction',
               fields=[dict(name='balance',offset=96,width=4,old_value=0,proposed_value=cost,
                    operand=dict(source='eax',value=cost,subtract_register=None,subtract_value=None),instruction=identity(42))]),
          dict(kind='production-write-after',seq=6,frame=0,thread=1,event_seq=1,name='set-production-cost',
               before_seq=5,pointer=pointer,factory_id=42,lifetime=dict(birth_seq=3,candidate_id=42,status='live'),
               call_seq=4,fields=[dict(name='balance',offset=96,width=4,actual_value=cost)]),
          dict(kind='production-leave',seq=7,frame=0,thread=1,event_seq=1,name='DemandProduction',call_seq=4,
               state=dict(state,balance=cost),return_value=True),
          dict(kind='event-leave',seq=8,frame=0,thread=1,event_seq=1)]
    frames=defaultdict(lambda:defaultdict(list))
    for r in rows:frames[r['frame']][r['kind']].append(r)
    return meta,frames


def row(c,kind,index=0):return c[1][0][kind][index]


def test_confirmed_numeric_store_input_difference_and_local_addresses():
    a,b=case(),case('b','0x9000',800)
    result=compare_writes([a,b])
    assert result['matched_writes']==1 and not result['issues']
    assert result['findings'][0]['classification']=='confirmed-store-input-or-result-difference'
    assert result['findings'][0]['evidence'][1]['fields'][0]['operand']['value']==800
    assert result['root_cause_confirmed'] is False
    assert compare_writes([a,case('b','0x9000')])['total']==0


def test_wrong_actual_value_is_failed_confirmation_not_confirmed_root():
    a,b=case(),case('b')
    row(b,'production-write-after')['fields'][0]['actual_value']=800
    result=compare_writes([a,b])
    assert result['matched_writes']==0
    assert 'production store confirmation differs from input' in ' '.join(result['issues'])


def test_byte_store_ignores_unused_upper_register_bits_but_retains_evidence():
    a,b=case(cost=1),case('b',cost=1)
    for c,value in [(a,60085505),(b,59888897)]:
        field=row(c,'production-write-before')['fields'][0]
        field.update(name='suspended',offset=112,width=1)
        field['operand'].update(source='ebx',value=value)
        row(c,'production-write-after')['fields'][0].update(name='suspended',offset=112,width=1)
    result=compare_writes([a,b])
    assert result['matched_writes']==1 and result['total']==0 and not result['issues']
    assert result['clients'][0]['writes'][0]['fields'][0]['operand']['value']==60085505
    assert result['clients'][1]['writes'][0]['fields'][0]['operand']['value']==59888897
    row(b,'production-write-before')['fields'][0].update(proposed_value=2)
    row(b,'production-write-before')['fields'][0]['operand']['value']+=1
    row(b,'production-write-after')['fields'][0]['actual_value']=2
    assert compare_writes([a,b])['total']==1


def test_missing_birth_call_return_and_recording_boundary_are_explicit():
    a,b=case(),case('b')
    b[1][0]['factory-lifetime']=[]
    assert 'live factory birth' in ' '.join(compare_writes([a,b])['issues'])
    b=case('b');b[1][0]['production-leave']=[]
    assert 'call link' in ' '.join(compare_writes([a,b])['issues'])
    assert 'unconfirmed' in ' '.join(compare_writes([a,case('b')],[6,6])['issues'])


def test_address_reuse_without_destruction_is_rejected():
    c=case();rows=c[1][0]['factory-lifetime'];entry=copy.deepcopy(rows[0]);leave=copy.deepcopy(rows[1])
    entry['seq']=9;leave.update(seq=10,enter_seq=9);rows.extend([entry,leave])
    result=analyze_client(c)
    assert 'address reused' in ' '.join(result['issues'])


def test_timed_store_keeps_birth_origin_without_claiming_active_command():
    c=case()
    row(c,'production-write-before').update(call_seq=None,call_name=None,event_seq=None)
    row(c,'production-write-after').update(call_seq=None,event_seq=None)
    write=analyze_client(c)['writes'][0]
    assert not write['issues']
    assert write['anchor']['command'] is None
    assert write['anchor']['lifetime']['command']['event_type']==14


def test_raw_product_pointers_do_not_compare_as_cross_client_ids():
    a,b=case(),case('b','0x9000')
    for c,address in [(a,1000),(b,9000)]:
        field=row(c,'production-write-before')['fields'][0]
        field.update(name='object_pointer',offset=88,proposed_value=address)
        field['operand']['value']=address
        row(c,'production-write-after')['fields'][0].update(name='object_pointer',offset=88,actual_value=address)
    result=compare_writes([a,b])
    assert result['matched_writes']==1 and result['total']==0
    assert result['clients'][0]['writes'][0]['local_pointer_fields'][0]['actual']==1000


def test_missing_operand_sources_and_fake_lifetime_candidate_are_rejected():
    c=case();row(c,'production-write-before')['fields'][0]['operand']['value']=901
    assert 'operand calculation' in ' '.join(analyze_client(c)['issues'])
    c=case()
    for kind in ('production-write-before','production-write-after'):row(c,kind)['lifetime']['candidate_id']=999
    assert 'live factory birth' in ' '.join(analyze_client(c)['issues'])


def test_duplicate_store_anchor_and_module_difference_are_not_silently_aligned():
    a,b=case(),case('b')
    b[0]['module_hashes']['gamemd.exe']='different'
    assert compare_writes([a,b])['findings'][0]['classification']=='write-evidence-incomplete'
    c=case();before=copy.deepcopy(row(c,'production-write-before'));after=copy.deepcopy(row(c,'production-write-after'))
    before.update(seq=9,call_seq=None,call_name=None);after.update(seq=10,before_seq=9,call_seq=None)
    # Make both original stores detached timed writes, then duplicate the exact anchor.
    row(c,'production-write-before').update(call_seq=None,call_name=None)
    row(c,'production-write-after')['call_seq']=None
    c[1][0]['production-write-before'].append(before);c[1][0]['production-write-after'].append(after)
    result=compare_writes([c,copy.deepcopy(c)])
    assert result['findings'][0]['classification']=='write-alignment-unresolved'


def test_full_analysis_keeps_new_records_and_renders_writer_section(tmp_path):
    from tools.re_diagnose import analyze_to_report
    paths=[]
    for c,crc in [(case(),1),(case('b',cost=800),2)]:
        meta,frames=c;path=tmp_path/meta['client_id'];path.mkdir();paths.append(path)
        rows=sorted((r for values in frames.values() for group in values.values() for r in group),key=lambda r:r['seq'])
        rows.append(dict(kind='crc',seq=9,frame=0,crc=crc));meta.update(rows=9,last_seq=9)
        (path/'manifest.json').write_text(json.dumps(meta),encoding='utf-8')
        (path/'events.jsonl').write_text(''.join(json.dumps(r)+chr(10) for r in rows),encoding='utf-8')
    analyze_to_report(paths,tmp_path/'report')
    result=json.loads((tmp_path/'report/analysis.json').read_text(encoding='utf-8'))
    assert result['production_write_evidence']['matched_writes']==1
    assert result['production_write_evidence']['total']==1
    assert '生产字段的实际写入与工厂生命周期' in (tmp_path/'report/report.html').read_text(encoding='utf-8')
