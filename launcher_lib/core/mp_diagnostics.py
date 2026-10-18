"""Structured, low-risk runtime evidence for multiplayer launches."""

import hashlib
import json
import os
import socket
import time
from datetime import datetime, timezone


NP2_SHA256 = 'a0c23ecf5d0f83d826153de7ed29d955b40b5a25a28fa52dcfa0580cc4404c9a'


def _sha256(path):
    try:
        h = hashlib.sha256()
        with open(path, 'rb') as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                h.update(block)
        return {'path': os.path.abspath(path), 'size': os.path.getsize(path),
                'sha256': h.hexdigest()}
    except OSError as exc:
        return {'path': os.path.abspath(path), 'error': str(exc)}


def runtime_snapshot(pid, root, game_id, files=()):
    """Return one JSON-safe process/network snapshot; never raises for access errors."""
    row = {'timestamp': datetime.now(timezone.utc).isoformat(),
           'monotonic': time.monotonic(), 'game_id': str(game_id), 'pid': pid,
           'root': os.path.abspath(root), 'files': [_sha256(p) for p in files]}
    try:
        import psutil
        proc = psutil.Process(int(pid))
        with proc.oneshot():
            row.update(name=proc.name(), exe=proc.exe(), cwd=proc.cwd(),
                       cmdline=proc.cmdline(), status=proc.status(),
                       create_time=proc.create_time())
            try:
                row['returncode'] = proc.wait(timeout=0)
            except Exception:
                row['returncode'] = None
            try:
                row['modules'] = [m.path for m in proc.memory_maps()
                                  if m.path and any(x in m.path.lower()
                                                    for x in ('syringe', 'cncnet', 'gamemd'))]
            except Exception as exc:
                row['modules_error'] = str(exc)
            try:
                row['connections'] = [
                    {'family': str(c.family), 'type': str(c.type),
                     'laddr': list(c.laddr) if c.laddr else None,
                     'raddr': list(c.raddr) if c.raddr else None,
                     'status': c.status}
                    for c in proc.net_connections(kind='udp')
                    if c.laddr and (len(c.laddr) < 2 or c.laddr[1] == 1234)]
            except Exception as exc:
                row['connections_error'] = str(exc)
    except Exception as exc:
        row['process_error'] = str(exc)
    row['np2'] = _np2_snapshot(pid)
    return row


def _np2_snapshot(pid):
    """Best-effort NP2 state read; fixed offsets are fingerprinted by the DLL."""
    process = None
    try:
        import pymem
        import pymem.process
        process = pymem.Pymem(int(pid))
        module = pymem.process.module_from_name(process.process_handle,
                                                'CnCNet-Spawner-NP2.dll')
        if module is None:
            return {'available': False, 'reason': 'module-not-found'}
        digest = _sha256(module.filename)
        if digest.get('sha256') != NP2_SHA256:
            return {'available': False, 'reason': 'unsupported-dll',
                    'dll_sha256': digest.get('sha256'),
                    'dll_error': digest.get('error')}
        base = int(module.lpBaseOfDll)
        return {'available': True, 'dll_base': hex(base),
                'dll_sha256': digest['sha256'],
                **_decode_np2_state(process.read_bytes, base)}
    except Exception as exc:
        return {'available': False, 'error': str(exc)}
    finally:
        if process is not None:
            process.close_process()


def _decode_np2_state(read, base):
    """DLL offsets are relative to base; gamemd globals are absolute VAs."""
    def dll_number(offset, size=4, order='little'):
        return int.from_bytes(read(base + offset, size), order)

    def game_number(address):
        return int.from_bytes(read(address, 4), 'little')

    peers = []
    for slot in range(8):
        offset = 0x61CC8 + slot * 8
        port = dll_number(offset, 2, 'big')
        peers.append({'slot': slot, 'port': port,
                      'ip': socket.inet_ntoa(read(base + offset + 4, 4)),
                      'active': bool(port)})
    return {'key': hex(dll_number(0x6E120)),
            'rotated_game_id': hex(dll_number(0x6E11C)),
            'raw_game_id': game_number(0xB779D4),
            'session': game_number(0xA8B238),
            'frame': game_number(0xA8ED84),
            'tunnel_id': dll_number(0x61D08, 2, 'big'),
            'tunnel_ip': socket.inet_ntoa(read(base + 0x61D0C, 4)),
            'tunnel_port': dll_number(0x61D10, 2, 'big'),
            'ignore_source_port': bool(dll_number(0x3221C, 1)),
            'peers': peers}


def append_snapshot(path, row):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'a', encoding='utf-8') as stream:
        stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + '\n')
