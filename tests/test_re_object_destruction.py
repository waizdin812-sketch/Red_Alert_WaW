from tools.re_object_destruction import summarize,lifecycle_links
from tests.test_re_object_identity import pair

def destroy():
    return [dict(kind='object-destroy-before',seq=3,frame=0,thread=1,event_seq=None,
        pointer='0x100',candidate_id=7,site=dict(module='gamemd.exe',rva='0x59f20'),delete_flags=1),
        dict(kind='object-destroy-after',seq=4,before_seq=3,frame=0,thread=1,event_seq=None,pointer='0x100',candidate_id=7)]

def test_confirmed_destructor_link():
    r=lifecycle_links(pair(1,7)+destroy())
    assert not r['issues'] and r['links'][0]['id_matches']
    assert not r['root_cause_confirmed']

def test_unknown_origin_is_not_fabricated():
    r=lifecycle_links(destroy())
    assert r['links'][0]['assignment'] is None
    assert not r['links'][0]['id_matches']

def test_missing_return_and_wrong_context():
    rows=destroy()
    assert summarize(rows[:1])['issues']
    rows[1]['candidate_id']=8
    assert summarize(rows)['issues']

def test_zero_flag_means_no_delete_request_not_no_destruction():
    rows=destroy();rows[0]['delete_flags']=0
    r=summarize(rows)
    assert not r['issues'] and not r['completed'][0]['delete_requested']

def test_command_after_destroy_is_not_linked_as_live_identity():
    from tests.test_re_object_identity import origins,call
    rows=pair(1,7)+destroy()+[call(5,7)]
    assert origins(rows)['command_links'][0]['status']=='reference-after-observed-destruction-without-new-assignment'
    rows+=pair(6,8)+[call(8,8)]
    assert origins(rows)['command_links'][1]['status']=='matches-last-observed-assignment'
