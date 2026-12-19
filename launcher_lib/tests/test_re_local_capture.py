import json
from tools import re_rolling_store, re_capture_artifacts


def test_time_window_keeps_five_minutes_even_over_old_budget(tmp_path):
    with re_rolling_store.TimeWindowCapture(tmp_path, retention_seconds=300) as store:
        for seq, second in enumerate((0, 299, 300, 301, 600), 1):
            store.append(dict(seq=seq, kind='event-enter', frame=seq,
                              capture_time_ms=second*1000, payload='x'*5000))
    rows=[json.loads(line) for line in (tmp_path/'events.jsonl').read_text().splitlines()]
    assert [r['seq'] for r in rows] == [3,4,5]
    assert store.metadata()['mode']=='rolling-time-window'
    assert store.metadata()['retention_seconds']==300


def test_new_incident_copies_debug_larger_than_previous_limit(tmp_path):
    root=tmp_path/'game';root.mkdir()
    capture=tmp_path/'capture';capture.mkdir()
    (capture/'manifest.json').write_text('{}')
    (root/'DEBUG.txt').write_bytes(b'x'*(32*1024*1024+1))
    (root/'sync0.txt').write_text('sync')
    (root/'except.txt').write_text('except')
    re_capture_artifacts.append_final(root,capture,{})
    dest=capture/'postgame-artifacts'
    assert (dest/'DEBUG.txt').stat().st_size==32*1024*1024+1
    assert (dest/'sync0.txt').read_text()=='sync'


def test_re_completion_only_prompts_for_local_zip(monkeypatch):
    import ast
    from pathlib import Path
    from types import SimpleNamespace
    source=Path('launcher_lib/ui/multiplayer_window.py').read_text()
    cls=next(n for n in ast.parse(source).body if isinstance(n,ast.ClassDef) and n.name=='MultiPlayerWindow')
    method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_on_local_re_bundle_ready')
    messages=[]
    ns={'_msg_info':lambda *args:messages.append(args[-1]),'os':__import__('os')}
    exec(compile(ast.Module(body=[method],type_ignores=[]),'<handler>','exec'),ns)
    window=SimpleNamespace(_add_chat_system_msg=messages.append,
        _re_evidence_pending={},_re_evidence_received={})
    ns[method.name](window,'m','/tmp/local.zip',dict(status='mismatch-frozen',capture='/tmp/capture'))
    assert any('CC' in m and '/tmp/local.zip' in m for m in messages)
    assert not window._re_evidence_received


def test_automatic_transfer_and_analysis_handlers_are_disabled():
    import ast
    from pathlib import Path
    from types import SimpleNamespace
    cls=next(n for n in ast.parse(Path('launcher_lib/ui/multiplayer_window.py').read_text()).body
             if isinstance(n,ast.ClassDef) and n.name=='MultiPlayerWindow')
    for name,args in (('_on_re_evidence_requested',({},)),
                      ('_announce_completed_re_evidence',('m',)),
                      ('_request_available_re_evidence',('m',)),
                      ('_merge_received_re_evidence',('m',))):
        node=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name==name)
        ns={}
        exec(compile(ast.Module(body=[node],type_ignores=[]),'<handler>','exec'),ns)
        assert ns[name](SimpleNamespace(),*args) is None


def test_time_cleanup_rotates_sparse_logs_before_publish(tmp_path):
    with re_rolling_store.TimeWindowCapture(tmp_path) as store:
        store.append(dict(seq=1,kind='crc',frame=0,capture_time_ms=0))
        store.append(dict(seq=2,kind='crc',frame=1,capture_time_ms=301000))
        assert store.metadata()['detail']['first_seq']==2
        assert store.metadata()['detail']['evicted_rows']==1


def test_normal_finish_does_not_prompt_for_re():
    import ast
    from pathlib import Path
    from types import SimpleNamespace
    cls=next(n for n in ast.parse(Path('launcher_lib/ui/multiplayer_window.py').read_text()).body
             if isinstance(n,ast.ClassDef) and n.name=='MultiPlayerWindow')
    node=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_on_local_re_bundle_ready')
    ns={}
    exec(compile(ast.Module(body=[node],type_ignores=[]),'<handler>','exec'),ns)
    ns[node.name](SimpleNamespace(),'m','/tmp/local.zip',dict(status='stopped'))


def test_real_local_bundle_contains_trace_and_changed_crash_files(tmp_path):
    import zipfile
    from tools.re_case_bundle import build_bundle
    root=tmp_path/'game';root.mkdir()
    capture=tmp_path/'capture';capture.mkdir()
    (capture/'manifest.json').write_text(json.dumps(dict(client_id='p1',match_id='m',participants=2,status='mismatch-frozen')))
    (capture/'events.jsonl').write_text('{"seq":1}\n')
    before=re_capture_artifacts.baseline(root)
    for name in ('SYNC0.TXT','DEBUG.txt','except.txt'):
        (root/name).write_text(name)
    re_capture_artifacts.append_final(root,capture,before)
    archive=tmp_path/'local.zip'
    build_bundle([capture],archive)
    with zipfile.ZipFile(archive) as zipped:
        assert 'clients/p1/events.jsonl' in zipped.namelist()
        for name in ('SYNC0.TXT','DEBUG.txt','except.txt'):
            assert zipped.read('clients/p1/postgame-artifacts/'+name).decode()==name


def test_capture_worker_notifies_local_archive_after_exit(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from tools import re_capture_launch as module
    session=module.CaptureLaunch(tmp_path,'match','player',2,
        on_bundle_ready=lambda path,meta:notifications.append((path,meta)))
    session.directory.mkdir(parents=True)
    session.gate=SimpleNamespace(wait_ready=lambda:None,release=lambda:{},close=lambda:None)
    game=SimpleNamespace(pid=42,create_time=lambda:1,is_running=lambda:False)
    monkeypatch.setattr(session,'_find_game',lambda _:game)
    notifications=[]
    def record(*args,**kwargs):
        assert kwargs['retention_seconds']==300
        session.capture.mkdir()
        meta=dict(client_id='player',match_id='match',participants=2,status='mismatch-frozen')
        (session.capture/'manifest.json').write_text(json.dumps(meta))
        (session.capture/'events.jsonl').write_text('')
        for name in ('SYNC0.TXT','DEBUG.txt','except.txt'):(tmp_path/name).write_text(name)
        return meta
    monkeypatch.setattr(module,'record',record)
    session._capture(SimpleNamespace(wait=lambda:None))
    assert len(notifications)==1
    path,meta=notifications[0]
    assert path.is_file() and meta['capture']==str(session.capture)
    assert meta['status']=='mismatch-frozen'
    assert 'host_notified' not in json.loads((session.directory/'result.json').read_text())


def test_previous_match_artifacts_are_not_attributed_to_new_re(tmp_path):
    capture=tmp_path/'capture';capture.mkdir()
    (capture/'manifest.json').write_text('{}')
    (tmp_path/'SYNC0.TXT').write_text('old')
    before=re_capture_artifacts.baseline(tmp_path)
    (tmp_path/'DEBUG.txt').write_text('new')
    re_capture_artifacts.append_final(tmp_path,capture,before)
    assert not (capture/'postgame-artifacts'/'SYNC0.TXT').exists()
    assert (capture/'postgame-artifacts'/'DEBUG.txt').read_text()=='new'
