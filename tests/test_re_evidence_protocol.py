import hashlib
import json
import socket
import threading

import pytest

from launcher_lib.core.mp_network import (
    MAX_RE_EVIDENCE_BYTES, RE_EVIDENCE_CHUNK_BYTES, RoomClient, RoomServer,
    recv_message, send_message,
)
from tools.re_case_bundle import build_bundle, load_client


def test_re_evidence_metadata_requires_identity_and_bounds_payload():
    valid = {
        "match_id": "match-1", "client_id": "player-1", "status": "stopped",
        "directory_name": "player-1", "bytes": 42,
        "bundle_sha256": "c" * 64,
        "manifest_sha256": "a" * 64, "events_sha256": "b" * 64,
        "files": ["events.jsonl"],
    }
    assert RoomServer._valid_re_evidence_metadata(valid)
    assert not RoomServer._valid_re_evidence_metadata({"match_id": "m"})
    assert not RoomServer._valid_re_evidence_metadata({**valid, "files": ["x"] * 4097})
    assert not RoomServer._valid_re_evidence_metadata({**valid, "events_sha256": "bad"})
    assert not RoomServer._valid_re_evidence_metadata({**valid, "bytes": MAX_RE_EVIDENCE_BYTES + 1})


def test_re_evidence_request_uses_control_message_only():
    server = RoomServer()
    sent = []
    server.send_to_player = lambda player, message: sent.append((player, message)) or True
    metadata = {
        'match_id': 'match-1', 'client_id': 'p1', 'status': 'mismatch-frozen',
        'bytes': 42, 'bundle_sha256': 'c' * 64,
    }
    server._re_evidence_metadata[('p1', 'match-1')] = metadata
    server._clients['p1'] = {'sock': object()}
    assert server.request_re_evidence("p1", "match-1")
    assert sent[0][0] == 'p1'
    assert sent[0][1]['type'] == 're_evidence_request'
    assert sent[0][1]['match_id'] == 'match-1'
    assert sent[0][1]['request_id']
    assert not server.request_re_evidence("p1", "")


def _make_bundle(tmp_path, client_id='client_123'):
    capture = tmp_path / 'capture'
    capture.mkdir()
    (capture / 'manifest.json').write_text(json.dumps({
        'match_id': 'match-loopback', 'client_id': client_id,
        'participants': 2, 'status': 'mismatch-frozen',
    }), encoding='utf-8')
    (capture / 'events.jsonl').write_text('{"seq":0}\n', encoding='utf-8')
    bundle = tmp_path / (client_id + '.zip')
    build_bundle([capture], bundle)
    return capture, bundle


def _metadata(capture, bundle):
    client = load_client(capture)
    return {
        'match_id': client['match_id'], 'client_id': client['client_id'],
        'status': 'mismatch-frozen', 'directory_name': bundle.name,
        'bytes': bundle.stat().st_size,
        'bundle_sha256': hashlib.sha256(bundle.read_bytes()).hexdigest(),
        'manifest_sha256': client['manifest_sha256'],
        'events_sha256': client['events_sha256'],
    }


def test_tcp_upload_is_staged_verified_and_published(tmp_path):
    capture, bundle = _make_bundle(tmp_path)
    metadata = _metadata(capture, bundle)
    server = RoomServer(evidence_root=tmp_path / 'received')
    server._re_evidence_metadata[('client_123', metadata['match_id'])] = metadata
    server._re_evidence_requests['client_123'] = {
        'match_id': metadata['match_id'], 'request_id': 'request-1',
        'metadata': metadata,
    }
    client_sock, host_sock = socket.socketpair()
    received = []
    server.re_evidence_received.connect(
        lambda player, info, path: received.append((player, info, path)))

    def consume():
        try:
            while True:
                message, _ = recv_message(host_sock, timeout=3)
                assert message is not None
                server._handle_re_evidence_upload('client_123', host_sock, message)
                if message['type'] == 're_evidence_upload_end':
                    return
        finally:
            host_sock.close()

    receiver = threading.Thread(target=consume)
    receiver.start()
    client = RoomClient('127.0.0.1', player_id='client_123')
    client._sock = client_sock
    request = dict(metadata, request_id='request-1')
    client._upload_re_evidence_worker(request, bundle)
    receiver.join(5)
    assert not receiver.is_alive()
    published_files = list((tmp_path / 'received').rglob('client_123.zip'))
    assert len(published_files) == 1
    published = str(published_files[0])
    assert published.endswith('client_123.zip')
    assert hashlib.sha256(open(published, 'rb').read()).hexdigest() == metadata['bundle_sha256']
    assert not list((tmp_path / 'received').rglob('*.part'))
    client_sock.close()


@pytest.mark.parametrize('failure', ['wrong-request', 'chunk-order', 'tampered'])
def test_upload_rejects_wrong_identity_order_and_hash(tmp_path, failure):
    capture, bundle = _make_bundle(tmp_path)
    metadata = _metadata(capture, bundle)
    server = RoomServer(evidence_root=tmp_path / 'received')
    server._re_evidence_metadata[('client_123', metadata['match_id'])] = metadata
    server._re_evidence_requests['client_123'] = {
        'match_id': metadata['match_id'], 'request_id': 'request-1',
        'metadata': metadata,
    }
    client_sock, host_sock = socket.socketpair()
    receiver = threading.Thread(target=lambda: _consume_one_upload(
        server, host_sock, failure))
    receiver.start()
    client = RoomClient('127.0.0.1', player_id='client_123')
    client._sock = client_sock
    request = dict(metadata, request_id='request-1')
    if failure == 'wrong-request':
        # The server bound this socket to one request ID; another ID cannot upload.
        send_message(client_sock, {
            'type': 're_evidence_upload_begin', 'match_id': metadata['match_id'],
            'request_id': 'request-other', 'bytes': metadata['bytes'],
            'bundle_sha256': metadata['bundle_sha256'],
        })
    elif failure == 'chunk-order':
        send_message(client_sock, {
            'type': 're_evidence_upload_begin', 'match_id': metadata['match_id'],
            'request_id': 'request-1', 'bytes': metadata['bytes'],
            'bundle_sha256': metadata['bundle_sha256'],
        })
        send_message(client_sock, {
            'type': 're_evidence_upload_chunk', 'request_id': 'request-1',
            'index': 1, 'data': 'YQ==',
        })
    else:
        raw = bundle.read_bytes()
        request['bundle_sha256'] = hashlib.sha256(raw).hexdigest()
        send_message(client_sock, {
            'type': 're_evidence_upload_begin', 'match_id': metadata['match_id'],
            'request_id': 'request-1', 'bytes': len(raw),
            'bundle_sha256': request['bundle_sha256'],
        })
        for index, offset in enumerate(range(0, len(raw), RE_EVIDENCE_CHUNK_BYTES)):
            chunk = raw[offset:offset + RE_EVIDENCE_CHUNK_BYTES]
            if offset == 0:
                chunk = bytes([chunk[0] ^ 1]) + chunk[1:]
            import base64
            send_message(client_sock, {
                'type': 're_evidence_upload_chunk', 'request_id': 'request-1',
                'index': index, 'data': base64.b64encode(chunk).decode('ascii'),
            })
        send_message(client_sock, {
            'type': 're_evidence_upload_end', 'match_id': metadata['match_id'],
            'request_id': 'request-1',
            'chunks': (len(raw) + RE_EVIDENCE_CHUNK_BYTES - 1) // RE_EVIDENCE_CHUNK_BYTES,
            'bytes': len(raw),
        })
    receiver.join(5)
    assert not receiver.is_alive()
    assert not server._re_evidence_uploads
    assert not server._re_evidence_requests
    assert not list((tmp_path / 'received').rglob('*.zip'))
    assert not list((tmp_path / 'received').rglob('*.part'))
    client_sock.close()


def _consume_one_upload(server, sock, failure):
    try:
        message, _ = recv_message(sock, timeout=5)
        assert message is not None
        server._handle_re_evidence_upload('client_123', sock, message)
        if failure in ('chunk-order', 'tampered'):
            while True:
                message, _ = recv_message(sock, timeout=5)
                assert message is not None
                server._handle_re_evidence_upload('client_123', sock, message)
                if (message['type'] == 're_evidence_upload_end' or
                        'client_123' not in server._re_evidence_uploads):
                    break
    finally:
        sock.close()
