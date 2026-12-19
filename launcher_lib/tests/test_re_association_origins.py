from tools.re_association_evidence import assignment_origins
import shutil
import subprocess
from pathlib import Path
import pytest


def test_javascript_assignment_callbacks():
    node=shutil.which('node')
    if not node:pytest.skip('Node required for callback fixture')
    result=subprocess.run([node,str(Path(__file__).with_name('re_association_assignment_behavior.cjs'))],
        capture_output=True,text=True,timeout=20)
    assert result.returncode==0,result.stdout+result.stderr


def case(extra=()):
    common=dict(frame=1,thread=1,event_seq=None,pointer='0x100',candidate_id=7,
        vtable=dict(module='gamemd.exe',rva='0x123'),offset=0x11c)
    a=dict(common,kind='field-write-before',seq=1,name='Assignment.Field11C',
        site=dict(module='gamemd.exe',rva='0x33a768'),old_value=0,proposed_value=512)
    b=dict(common,kind='field-write-after',seq=2,before_seq=1,actual_value=512,
        site=dict(module='gamemd.exe',rva='0x33a76e'))
    c=dict(common,kind='association-check-before',seq=5,old_value=512)
    frames={1:{}}
    for r in [a,b,*extra,c]:frames[1].setdefault(r['kind'],[]).append(r)
    return ({'client_id':'a'},frames,[],[]),a,b,c


def test_prior_confirmed_assignment_and_cutoff():
    data,*_=case()
    result=assignment_origins(data)
    assert result['links'][0]['status']=='matches-prior-confirmed-assignment'
    assert not result['root_cause_confirmed']
    assert not assignment_origins(data,5)['links']
    assert assignment_origins(data,2)['issues']


def test_identity_value_and_capture_loss_are_not_causal_proof():
    for key,value,status in [('candidate_id',8,'identity-changed-since-assignment'),
        ('old_value',999,'field-changed-without-observed-writer')]:
        data,a,b,c=case();c[key]=value
        assert assignment_origins(data)['links'][0]['status']==status
    data,*_=case();data[0]['dropped']=1
    assert assignment_origins(data)['links'][0]['status']=='unreliable-assignment-evidence'


def test_observed_lifetime_boundary_or_other_write_invalidates_prior():
    for kind in ('object-id-before','object-destroy-before','field-write-before'):
        data,*_=case([dict(kind=kind,seq=3,pointer='0x100',offset=0x11c)])
        result=assignment_origins(data)
        assert result['links'][0]['assignment'] is None


def test_wrong_confirmation_site_cannot_establish_origin():
    data,a,b,c=case();b['site']['rva']='0x1'
    result=assignment_origins(data)
    assert result['issues']
    assert result['links'][0]['assignment'] is None


def test_method_context_must_match_receiver_and_verified_entry():
    data,a,b,c=case()
    a['method_context']={k:a[k] for k in ('pointer','candidate_id','vtable','thread','event_seq')}
    a['method_context'].update(method=dict(module='gamemd.exe',rva='0x339ec0'),argument_raw=2)
    a['method_context_matches']=True
    assert not assignment_origins(data)['issues']
    a['method_context']['candidate_id']=99
    assert assignment_origins(data)['issues']
