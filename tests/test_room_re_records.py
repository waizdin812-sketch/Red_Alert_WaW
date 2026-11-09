import json
from types import SimpleNamespace
from unittest.mock import Mock

from test_multiplayer_paths import method
from tools.re_case_bundle import build_bundle


def test_normal_completion_requests_ready_players():
    case = {'ready': {'guest': {}}, 'requested': set(), 'capture_enabled': True}
    window = SimpleNamespace(_re_evidence_pending={'match': case},
                             _re_evidence_received={},
                             _re_collection_is_current=lambda case: True,
                             _room_server=SimpleNamespace(request_re_evidence=Mock(return_value=True)))
    method('_request_available_re_evidence')(window, 'match')
    window._room_server.request_re_evidence.assert_called_once_with('guest', 'match')


def test_archive_preserves_files_and_sanitizes_player_names(tmp_path):
    from launcher_lib.utils.re_records import archive_player_record
    capture = tmp_path / 'capture'
    capture.mkdir()
    (capture / 'manifest.json').write_text(json.dumps(dict(
        match_id='match', client_id='guest', participants=2, status='stopped')))
    (capture / 'events.jsonl').write_text('{"seq":0}\n')
    bundle = tmp_path / 'guest.zip'
    build_bundle([capture], bundle)
    output = archive_player_record(tmp_path / 'records', 'match', '../玩家', 'guest', bundle)
    assert output.parent == tmp_path / 'records' / 'match'
    assert (output / 'events.jsonl').read_text() == '{"seq":0}\n'
    assert archive_player_record(tmp_path / 'records', 'match', '../玩家', 'guest', bundle) == output
