from tools.re_object_identity import summarize,command_origins

def pair(seq,value):
    context=dict(frame=0,thread=1,event_seq=None,pointer='0x100')
    return [dict(context,kind='object-id-before',seq=seq,old_id=0xffffffff,
                 site=dict(module='gamemd.exe',rva='0x10230')),
            dict(context,kind='object-id-after',seq=seq+1,before_seq=seq,assigned_id=value)]

def test_reassignment_is_explicit_without_claiming_destruction():
    r=summarize(pair(1,1)+pair(3,2))
    assert not r['issues']
    assert [a['observed_assignment_epoch'] for a in r['assignments']]==[1,2]
    assert not r['root_cause_confirmed']

def test_missing_and_wrong_context_rejected():
    rows=pair(1,1)
    assert summarize(rows[:1])['issues']
    rows[1]['pointer']='0x200'
    assert summarize(rows)['issues']

def origins(rows,limit=99):
    from collections import defaultdict
    frames=defaultdict(lambda:defaultdict(list))
    for row in rows:frames[row['frame']][row['kind']].append(row)
    return command_origins(({'client_id':'a'},frames),limit)

def call(seq,value=1):
    return dict(seq=seq,kind='mission-call-before',frame=0,name='target',event_seq=99,
        object=dict(pointer='0x100',candidate_id=value))

def test_command_origin_changes_only_after_confirmed_assignment():
    rows=pair(1,1)+[call(3)]+pair(4,2)+[call(6,2)]
    result=origins(rows)
    assert [x['assignment']['observed_assignment_epoch'] for x in result['command_links']]==[1,2]
    assert all(x['status']=='matches-last-observed-assignment' for x in result['command_links'])

def test_later_assignment_cannot_explain_earlier_identity():
    rows=[call(1)]+pair(2,1)+[call(4,2)]
    links=origins(rows)['command_links']
    assert links[0]['status']=='no-prior-observed-assignment'
    assert links[1]['status']=='identity-changed-without-observed-assignment'
    assert origins(rows,4)['command_links']==links[:1]

def test_invalid_site_cannot_be_reported_as_matching_origin():
    rows=pair(1,1)+[call(3)]
    rows[0]['site']['rva']='0x1'
    assert origins(rows)['command_links'][0]['status']=='invalid-assignment-evidence'
