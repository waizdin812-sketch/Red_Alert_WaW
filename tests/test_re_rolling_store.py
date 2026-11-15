import json
from tools.re_rolling_store import RollingCapture
from tools.analyze_re_flight import analyze
from tools.re_event_payload import decode_event, SHA256
from tools.re_difference_inventory import inventory


def test_production_writes_and_lifetime_remain_in_summary(tmp_path):
    kinds=['factory-lifetime','production-write-before','production-write-after']
    with RollingCapture(tmp_path,8192) as store:
        for seq,kind in enumerate(kinds,1):store.append(dict(kind=kind,seq=seq,frame=0))
    rows=[json.loads(line) for line in (tmp_path/'summary.jsonl').read_text().splitlines()]
    assert [r['kind'] for r in rows]==kinds


def test_cancel_result_summary_preserves_outcome_after_detail_rotation(tmp_path):
    with RollingCapture(tmp_path,8192) as store:
        store.append(dict(seq=1,frame=0,kind='input-queue-check',name='cancel-one-queue',
                          queue_count=128,accepted_by_capacity=False,attempted_event_hex='aa'*111))
        store.append(dict(seq=2,frame=0,kind='input-queue-result',name='cancel-one-queue',
            queue_check_seq=1,queue_count_before=128,queue_count_after=128,queue_count_delta=0,
            queue_tail_before=0,queue_tail_after=0,queue_delta_indicates_enqueue=False,
            observation_point='cancel-queue-join',queued_event_hex=None))
        for seq in range(3,300):store.append(dict(seq=seq,kind='event-enter',frame=seq,payload='x'*100))
    details=[json.loads(line) for line in (tmp_path/'events.jsonl').read_text().splitlines()]
    summary=[json.loads(line) for line in (tmp_path/'summary.jsonl').read_text().splitlines()]
    assert details[0]['seq']>2
    assert summary[1]['queue_check_seq']==1
    assert summary[1]['queue_delta_indicates_enqueue'] is False
    assert summary[1]['observation_point']=='cancel-queue-join'
    assert 'attempted_event_hex' not in summary[0]

def test_long_match_keeps_tail_and_initialization_with_bounded_bytes(tmp_path):
    with RollingCapture(tmp_path,8192) as store:
        store.append(dict(seq=1,frame=0,kind='seed-write-before',proposed_value=123))
        for seq in range(2,4001):
            store.append(dict(seq=seq,frame=seq,kind='event-enter',payload='x'*150))
            if seq%100==0:store.flush()
            m=store.metadata()
            assert m['detail']['bytes']+m['summary']['bytes']+m['initialization_bytes']<=8192
        store.append(dict(seq=4001,frame=4001,kind='mismatch',local_crc=1,remote_crc=2))
        m=store.metadata()
        assert m['detail']['evicted_rows']>0
        assert m['detail']['last_seq']==4001
    rows=[json.loads(l) for l in (tmp_path/'events.jsonl').read_text().splitlines()]
    assert len(rows)==m['detail']['rows']
    assert [r['seq'] for r in rows]==list(range(rows[0]['seq'],4002))
    assert rows[-1]['kind']=='mismatch'
    assert json.loads((tmp_path/'initialization.jsonl').read_text())['proposed_value']==123
    assert not (tmp_path/'detail-segments').exists()
    assert store.metadata()['detail']['segments']==[]
    assert store.metadata()['detail']['published_file']=='events.jsonl'

def test_oversized_record_is_explicit_and_does_not_stop_later_capture(tmp_path):
    with RollingCapture(tmp_path,4096) as store:
        store.append(dict(seq=1,kind='event-enter',frame=1,payload='x'*5000))
        store.append(dict(seq=2,kind='crc',frame=2,crc=7))
        assert store.metadata()['detail']['oversized_rows']==1
    assert json.loads((tmp_path/'events.jsonl').read_text())['seq']==2

def test_segments_are_readable_before_game_exit(tmp_path):
    with RollingCapture(tmp_path,8192) as store:
        store.append(dict(seq=1,kind='crc',frame=1,crc=7));store.flush()
        paths=list((tmp_path/'detail-segments').glob('*.jsonl'))
        assert json.loads(paths[0].read_text())['crc']==7

def cases(rows):
    meta=dict(exe_sha256=SHA256,profile='359-rng-crc-events-v13-production')
    return [(dict(meta,client_id=str(n)),{10:{'event-enter':r}},[],[]) for n,r in enumerate(rows)]

def event(seq,index,kind=0x26):
    import struct
    return dict(seq=seq,kind='event-enter',frame=10,event_type=kind,house=0,event_frame=10,
                payload_hex=(struct.pack('<iiI',6,index,0)+bytes(92)).hex())

def test_bulk_payload_and_all_retained_event_differences():
    a=[event(1,7),event(2,9)];b=[event(1,8),event(2,10)]
    result=inventory(cases([a,b]))
    assert result['total']==2
    assert [r['ordinal'] for r in result['differences']]==[0,1]
    assert decode_event(a[0],cases([a,b])[0][0])['event_name']=='ProduceBulk'

def test_unknown_payload_difference_is_visible_without_semantic_claim():
    result=inventory(cases([[event(1,7,0x60)],[event(1,8,0x60)]]))
    assert result['differences'][0]['classification']=='unparsed-payload-byte-difference'
    assert result['differences'][0]['values'][0]['payload_hex']!=result['differences'][0]['values'][1]['payload_hex']
    assert result['unsupported_events'][0]['events'][0]['count']==1

def test_rolling_window_still_analyzes_but_never_claims_full_history(tmp_path):
    paths=[]
    for name,crc in [('a',7),('b',8)]:
        p=tmp_path/name;p.mkdir();paths.append(p)
        with RollingCapture(p,4096) as store:
            for seq in range(1,101):
                store.append(dict(seq=seq,kind='crc',frame=seq,crc=crc))
            retention=store.metadata()
        meta=dict(client_id=name,match_id='m',profile='test',exe_sha256='same',participants=2,
            status='mismatch-frozen',rows=retention['detail']['rows'],last_seq=100,
            start_frame=0,dropped=0,probe_errors=0,retention=retention,
            retained_first_seq=retention['detail']['first_seq'],module_hashes={'gamemd.exe':'same'})
        (p/'manifest.json').write_text(json.dumps(meta))
    result=analyze(paths)
    assert result['first_observed_crc_difference']
    assert any('earlier detail evicted' in s for s in result['coverage_issues'])
    assert not any('sequence gap' in s for s in result['coverage_issues'])
    assert not result['root_cause_confirmed']


def test_summary_preserves_earlier_crc_difference_after_detail_rotation(tmp_path):
    from tools.re_history_summary import compare_summaries
    paths=[]
    for name,crc in [('a',7),('b',8)]:
        p=tmp_path/name;p.mkdir();paths.append(p)
        with RollingCapture(p,8192) as store:
            store.append(dict(seq=1,kind='crc',frame=10,crc=crc))
            for seq in range(2,501):
                store.append(dict(seq=seq,kind='event-enter',frame=seq+10,payload='x'*100))
        details=[json.loads(line) for line in (p/'events.jsonl').read_text().splitlines()]
        assert details[0]['frame']>10
    result=compare_summaries(paths)
    assert result['first_retained_summary_difference']==dict(frame=10,values=[[7],[8]])


def test_transfer_checkpoint_preserves_link_but_does_not_reconstruct_evicted_payload(tmp_path):
    with RollingCapture(tmp_path,8192) as store:
        store.append(dict(seq=1,kind='input-queue-transfer-before',frame=10,queue_count=1,
            queue_head=127,destination_tail=16383,destination_count=0,scheduled_delay=7,
            scheduled_house=3,queued_event_hex='aa'*111))
        store.append(dict(seq=2,kind='input-queue-transfer-after',frame=10,before_seq=1,
            queue_count=0,queue_head=0,destination_tail=0,destination_count=1,
            observation_point='dequeue-join',destination_event_hex='bb'*111))
        for seq in range(3,300):
            store.append(dict(seq=seq,kind='event-enter',frame=seq,payload='x'*100))
    summary=[json.loads(line) for line in (tmp_path/'summary.jsonl').read_text().splitlines()]
    assert summary[0]['scheduled_delay']==7
    assert summary[1]['before_seq']==1
    assert summary[1]['destination_tail']==0
    assert 'queued_event_hex' not in summary[0]
    assert 'destination_event_hex' not in summary[1]
