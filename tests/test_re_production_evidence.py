"""Synthetic call streams verify linkage, not any historical RE root cause."""
import copy
import json
import struct
from collections import defaultdict

from tools.audit_sync_binary import SHA256
from tools.re_production_evidence import compare_production


def case(name, *, seq_offset=0, pointer='0x1000', before=100, after=80,
         factory=42, extra=False, frame=10):
    meta = dict(client_id=name, match_id='synthetic-production', participants=2,
                profile='359-rng-crc-events-v13-production', exe_sha256=SHA256,
                module_hashes={'gamemd.exe': SHA256}, status='mismatch-frozen', start_frame=0,
                dropped=0, probe_errors=0)
    identity = dict(pointer=pointer, candidate_id=3, vtable=dict(module='gamemd.exe', rva='0x111'))
    def state(balance):
        return dict(pointer=pointer, factory_id=factory, owner=identity, object=None, queue=[],
                    queue_count=0, queue_capacity=8, balance=balance, queue_truncated=False)
    rows = [dict(kind='event-enter', seq=1+seq_offset, frame=frame, thread=1, parent_event_seq=None,
                 event_type=0x0E, house=0, event_frame=frame,
                 caller=dict(module='gamemd.exe', rva='0x222'),
                 payload_hex=(struct.pack('<iiI', 6, 7, 0)+bytes(92)).hex()),
            dict(kind='production-enter', seq=2+seq_offset, frame=frame, thread=1,
                 event_seq=1+seq_offset, name='DemandProduction', parent_call_seq=None,
                 caller=dict(module='gamemd.exe', rva='0x333'), args=[123, 0, 1], state=state(before)),
            dict(kind='production-leave', seq=3+seq_offset, frame=frame, thread=1,
                 event_seq=1+seq_offset, call_seq=2+seq_offset, name='DemandProduction',
                 state=state(after), return_value=True),
            dict(kind='event-leave', seq=4+seq_offset, frame=frame, thread=1, event_seq=1+seq_offset)]
    if extra:
        inserted = copy.deepcopy(rows[1:3])
        for row in inserted:
            row['state']['factory_id'] = 99
        for row in rows[1:]:
            row['seq'] += 2
        rows[2]['call_seq'] += 2
        rows[1:1] = inserted
    frames = defaultdict(lambda: defaultdict(list))
    for row in rows:
        frames[row['frame']][row['kind']].append(row)
    return meta, frames, [], []


def item(c, kind, n=0):
    return c[1][10][kind][n]


def test_process_addresses_and_local_sequences_are_not_semantic_differences():
    a, b = case('a'), case('b', seq_offset=100, pointer='0x7777')
    item(b, 'production-enter')['args'] = [9999, 0, 1]
    assert compare_production([a, b])['total'] == 0


def test_same_observed_input_different_result_has_command_call_and_field_evidence():
    result = compare_production([case('a'), case('b', after=70)])
    finding = result['first_retained_call_difference']
    assert finding['classification'] == 'production-call-transition-divergence'
    assert finding['anchor']['command'][0]['fields']['type_index'] == 7
    assert finding['evidence'][1]['changes'] == [dict(field='balance', before=100, after=70)]
    assert [finding['evidence'][0][k] for k in ('entry_seq','leave_seq')] == [2,3]
    assert not result['root_cause_confirmed']


def test_existing_input_difference_is_not_assigned_to_this_function():
    result = compare_production([case('a'), case('b', before=90)])
    assert result['first_retained_call_difference']['classification'] == 'production-observed-input-divergence'


def test_insertion_does_not_shift_unrelated_factories():
    result = compare_production([case('a', extra=True), case('b', after=70)])
    assert result['total'] == 2
    assert result['first_retained_call_difference']['anchor']['factory_id'] == 42
    unresolved = next(f for f in result['findings'] if f['classification'].endswith('unresolved'))
    assert unresolved['anchor']['factory_id'] == 99


def test_repeated_identical_anchors_are_ambiguous_even_if_counts_match():
    a, b = case('a', extra=True), case('b', extra=True)
    for c in (a, b):
        for kind in ('production-enter','production-leave'):
            item(c, kind)['state']['factory_id'] = 42
    result = compare_production([a,b])
    assert result['findings'][0]['counts'] == [2,2]
    assert result['first_retained_call_difference'] is None


def test_return_after_crc_boundary_cannot_explain_the_prior_crc():
    result = compare_production([case('a'), case('b',after=70)], [3,3])
    assert result['first_retained_call_difference'] is None
    assert any('incomplete before comparison boundary' in issue for issue in result['issues'])


def test_broken_return_thread_or_parent_is_not_localized():
    for change in ('thread','parent'):
        a,b = case('a'),case('b',after=70)
        if change == 'thread':
            item(b,'production-leave')['thread'] = 2
        else:
            item(b,'production-enter')['parent_call_seq'] = 999
        result = compare_production([a,b])
        assert result['first_retained_call_difference'] is None
        assert result['issues']


def test_truncated_snapshot_and_unknown_command_and_module_cannot_claim_alignment():
    for change in ('queue','command','module'):
        a,b = case('a'),case('b',after=70)
        if change=='queue':
            item(b,'production-leave')['state']['queue_truncated'] = True
        elif change=='command':
            item(b,'event-enter')['event_type'] = 0x60
        else:
            b[0]['module_hashes']['gamemd.exe'] = 'different'
        result = compare_production([a,b])
        assert result['first_retained_call_difference'] is None
        assert result['total']


def test_full_report_exposes_production_chain_and_never_confirms_root(tmp_path):
    from tools.re_diagnose import analyze_to_report
    paths = []
    for c, crc in [(case('a',frame=0),7),(case('b',after=70,frame=0),8)]:
        path=tmp_path/c[0]['client_id'];path.mkdir();paths.append(path)
        rows=sorted((r for frame in c[1].values() for kind in frame.values() for r in kind),key=lambda r:r['seq'])
        rows.append(dict(seq=5,kind='crc',frame=0,crc=crc))
        c[0].update(rows=5,last_seq=5)
        (path/'manifest.json').write_text(json.dumps(c[0]),encoding='utf-8')
        (path/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf-8')
    report=analyze_to_report(paths,tmp_path/'report')
    result=json.loads((tmp_path/'report/analysis.json').read_text(encoding='utf-8'))
    html=(tmp_path/'report/report.html').read_text(encoding='utf-8')
    assert '生产命令 → 函数调用 → 字段变化' in html
    assert 'DemandProduction' in html and 'balance: 100 → 70' in html
    assert result['production_evidence']['first_retained_call_difference']
    assert not report['root_cause_confirmed']


def test_four_clients_preserve_each_value_without_treating_host_as_truth():
    result = compare_production([case('host'),case('peer1'),case('peer2',after=70),case('peer3',after=70)])
    finding = result['first_retained_call_difference']
    field = next(f for f in finding['cross_client_fields']['after'] if f['field']=='balance')
    assert [v['value'] for v in field['values']] == [80,80,70,70]
    assert len(finding['evidence']) == 4


def test_result_limit_does_not_hide_summary_difference():
    result = compare_production([case('a'),case('b',after=70)], limit=0)
    assert result['findings'] == []
    assert result['total'] == result['omitted'] == 1
    assert result['first_retained_call_difference'] is not None


def test_repeated_method_is_disambiguated_only_by_matching_unique_call_sites():
    streams=[case('a'),case('b')]
    for c in streams:
        frame=c[1][10]
        entry=copy.deepcopy(frame['production-enter'][0]);leave=copy.deepcopy(frame['production-leave'][0])
        entry.update(seq=5,caller=dict(module='gamemd.exe',rva='0x444'))
        leave.update(seq=6,call_seq=5)
        frame['production-enter'].append(entry);frame['production-leave'].append(leave)
    assert compare_production(streams)['total']==0
    streams[1][1][10]['production-leave'][1]['state']['balance']=55
    result=compare_production(streams)
    assert result['total']==1
    assert result['first_retained_call_difference']['anchor']['caller_site']['rva']=='0x444'
    streams[1][1][10]['production-enter'][1]['caller']['rva']='0x555'
    result=compare_production(streams)
    assert result['first_retained_call_difference'] is None
    assert result['findings'][0]['classification']=='production-call-alignment-unresolved'


def test_nested_calls_keep_parent_path_and_corrupted_pairing_is_visible():
    streams = [case('a'),case('b',after=70)]
    for c in streams:
        frame = c[1][10]
        outer, leave = frame['production-enter'][0], frame['production-leave'][0]
        child = copy.deepcopy(outer)
        child.update(seq=3,name='SetObject',parent_call_seq=outer['seq'])
        child_return = copy.deepcopy(leave)
        child_return.update(seq=4,name='SetObject',call_seq=3)
        child_return.pop('return_value')
        leave['seq']=5
        frame['event-leave'][0]['seq']=6
        frame['production-enter'].append(child)
        frame['production-leave'].append(child_return)
    result=compare_production(streams)
    assert not result['issues']
    child=next(f for f in result['findings'] if len(f['anchor']['call_path'])==2)
    assert child['anchor']['call_path'] == ['DemandProduction','SetObject']
    assert child['evidence'][1]['entry_seq'] == 3


def test_report_marks_synthetic_origin_and_escapes_record_text():
    from tools.re_diagnose import render_report
    result = dict(verdict='insufficient-evidence', clients=['a','b'],
                  production_evidence=compare_production([case('a'),case('b',after=70)]))
    result['production_evidence']['findings'][0]['evidence'][0]['client']='<script>bad()</script>'
    source = dict(client_id='a', match_id='demo', path='synthetic', status='stopped',
                  evidence_origin='合成验证：非游戏实录 <script>bad()</script>')
    document = render_report(result, [source])
    assert '合成验证：非游戏实录' in document
    assert '<script>bad()</script>' not in document
    assert '&lt;script&gt;bad()&lt;/script&gt;' in document
