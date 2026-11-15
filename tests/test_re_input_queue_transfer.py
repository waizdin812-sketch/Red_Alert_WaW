from collections import defaultdict
import json
from pathlib import Path
import struct

import pytest

from tools.re_input_queue_transfer import pair_issues, queued_event, summarize
from tools import analyze_re_flight, re_diagnose


def event(frame=10, house=2, executed=3):
    return (bytes((0x10, executed, house))+struct.pack('<I', frame)+b'Q'*104).hex()


def observations(full=False):
    before = dict(kind='input-queue-transfer-before', seq=3, frame=100, thread=1, name='transfer',
        event_seq=None, queue_count=128, queue_head=127, destination_count=16384 if full else 0,
        destination_tail=16383, scheduled_delay=7, scheduled_house=3, queued_event_hex=event())
    after = dict(kind='input-queue-transfer-after', seq=4, frame=100, thread=1, name='transfer',
        event_seq=None, before_seq=3, queue_count=128 if full else 127, queue_head=127 if full else 0,
        destination_count=16384 if full else 1, destination_tail=16383 if full else 0,
        observation_point='loop-exit' if full else 'dequeue-join',
        queued_event_hex=event(107, 3, 2), destination_event_hex=None if full else event(107, 3, 2))
    enqueue = dict(kind='input-queue-result', seq=2, frame=10, queue_delta_indicates_enqueue=True,
                   queued_event_hex=event())
    dispatched = dict(kind='event-enter', seq=5, frame=107, **queued_event(event(107, 3, 2)))
    return [enqueue, before, after, dispatched]


def analyze(rows, limit=float('inf')):
    frames = defaultdict(lambda:defaultdict(list))
    for row in rows:
        frames[row['frame']][row['kind']].append(row)
    return summarize([(dict(client_id='a'), frames)], [limit])[0]


def test_transfer_links_changed_header_to_original_and_future_dispatch_candidates():
    result = analyze(observations())
    assert result['issues'] == []
    row = result['observations'][0]
    assert row['classification'] == 'transferred-to-local-dispatch-queue'
    assert row['original_event']['event_frame'] == 10
    assert row['scheduled_event']['event_frame'] == 107
    assert row['enqueue_candidates'] == [2]
    assert row['dispatch_candidates'] == [5]
    assert row['network_delivery_proven'] is False


def test_destination_full_retains_rewritten_source_without_claiming_transfer():
    result = analyze(observations(full=True))
    assert result['issues'] == []
    row = result['observations'][0]
    assert row['classification'] == 'destination-capacity-blocked'
    assert row['dispatch_candidates'] == []


@pytest.mark.parametrize('patch', [dict(queue_count=128), dict(queue_head=9),
    dict(destination_tail=16383), dict(destination_count=0), dict(destination_event_hex='zz'*111),
    dict(queued_event_hex=event(106, 3, 2)), dict(thread=2), dict(before_seq=999),
    dict(observation_point='unknown'), dict(queue_count='127')])
def test_invalid_transfer_never_supports_dispatch_or_enqueue_links(patch):
    rows = observations(); rows[2].update(patch)
    result = analyze(rows)
    assert result['issues']
    for row in result['observations']:
        assert row['classification'] == 'transfer-outcome-not-established'
        assert row['dispatch_candidates'] == []
        assert row['enqueue_candidates'] == []


def test_only_origins_before_input_and_dispatches_after_result_are_candidates():
    rows = observations()
    earlier = dict(rows[3], seq=1)
    later = dict(rows[0], seq=6)
    rows.extend([earlier, later, dict(rows[3], seq=7)])
    row = analyze(rows)['observations'][0]
    assert row['enqueue_candidates'] == [2]
    assert row['dispatch_candidates'] == [5, 7]
    assert row['dispatch_candidate_count'] == 2


def test_dispatch_storage_slot_is_additional_local_evidence_not_unique_command_identity():
    rows=observations()
    rows[3]['event_storage']=dict(queue='DoList',slot=16383)
    rows.append(dict(rows[3],seq=6,event_storage=dict(queue='DoList',slot=4)))
    row=analyze(rows)['observations'][0]
    assert row['dispatch_candidates']==[5,6]
    assert row['matching_storage_candidates']==[5]
    assert row['network_delivery_proven'] is False


def test_storage_reuse_blocks_later_identical_dispatch_for_earlier_transfer():
    rows=observations()
    rows[3]['event_storage']=dict(queue='DoList',slot=16383)
    rows.extend([dict(rows[1],seq=6),dict(rows[2],seq=7,before_seq=6),dict(rows[3],seq=8)])
    result=analyze(rows)['observations']
    assert result[0]['dispatch_candidates']==[5,8]
    assert result[0]['matching_storage_candidates']==[5]
    assert result[1]['matching_storage_candidates']==[8]


def test_storage_candidate_index_is_not_limited_to_first_twenty_content_matches():
    rows=observations()
    rows.extend(dict(rows[3],seq=n) for n in range(6,35))
    rows.append(dict(rows[3],seq=35,event_storage=dict(queue='DoList',slot=16383)))
    row=analyze(rows)['observations'][0]
    assert len(row['dispatch_candidates'])==20
    assert row['dispatch_candidate_count']==31
    assert row['matching_storage_candidates']==[35]
    assert row['matching_storage_candidate_count']==1


def test_crc_boundary_does_not_use_later_transfer_result():
    result = analyze(observations(), limit=4)
    assert result['analysis_boundary'] == 'before-first-differing-crc'
    assert result['observations'][0]['after_seq'] is None
    assert result['observations'][0]['dispatch_candidates'] == []


def test_duplicate_result_is_not_a_second_confirmed_transfer():
    rows = observations(); rows.append(dict(rows[2], seq=6))
    result = analyze(rows)
    assert 'duplicate outbound transfer result' in result['issues']
    assert result['observations'][-1]['classification'] == 'transfer-outcome-not-established'


def test_unsigned_schedule_frame_wrap_is_preserved():
    rows = observations(); before, after = rows[1:3]
    before.update(frame=0xfffffffe, scheduled_delay=7)
    after.update(frame=0xfffffffe, queued_event_hex=event(5,3,2),destination_event_hex=event(5,3,2))
    assert pair_issues(before, after) == []


def test_serialization_path_uses_observed_scheduled_frame_including_protocol_rounding():
    rows=observations();before,after=rows[1:3]
    before.pop('scheduled_delay');before['scheduled_frame']=120
    after.update(queued_event_hex=event(120,3,2),destination_event_hex=event(120,3,2))
    assert pair_issues(before,after)==[]
    before['scheduled_frame']='120'
    assert 'invalid outbound transfer scheduling inputs' in pair_issues(before,after)


def test_transfer_evidence_reaches_main_analysis_and_html(tmp_path):
    paths=[]
    for name, crc in [('a',123),('b',456)]:
        path=tmp_path/name;path.mkdir();paths.append(path)
        rows=observations()[1:3]
        for seq,row in enumerate(rows,1):row['seq']=seq
        rows[1]['before_seq']=1
        rows.append(dict(seq=3,kind='crc',frame=100,crc=crc))
        (path/'manifest.json').write_text(json.dumps(dict(client_id=name,match_id='same',
            profile='test',exe_sha256='same',module_hashes={'gamemd.exe':'same'},participants=2,
            start_frame=0,status='stopped',rows=3,last_seq=3,dropped=0,probe_errors=0)),encoding='utf-8')
        (path/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf-8')
    result=analyze_re_flight.analyze(paths)
    assert result['input_queue_transfers'][0]['observations'][0]['scheduled_event']['event_frame']==107
    assert '本地出队与调度改帧证据' in re_diagnose.render_report(result,[])
    assert result['root_cause_confirmed'] is False


def test_static_store_inventory_agrees_with_current_image_and_retained_rea_evidence():
    from tools.audit_re_outlist import audit
    root=Path(__file__).resolve().parents[1]
    if not (root/'gamemd.exe').exists():pytest.skip('Audited image not present')
    report=audit(root/'gamemd.exe',root/'log/re_clean_outlist_xrefs_20261114.json')
    assert report['candidate_count']==46
    assert report['rea_comparison']['candidate_stores_missing_from_xrefs']==[
        '0x443849','0x647020','0x6ab083','0x6ab188','0x6ab28a']
