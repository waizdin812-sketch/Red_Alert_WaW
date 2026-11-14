"""Structured, low-risk runtime evidence for multiplayer launches."""

import hashlib
import json
import os
from configparser import ConfigParser
import socket
import time
import zlib
from pathlib import Path
from datetime import datetime, timezone


NP2_SHA256 = 'a0c23ecf5d0f83d826153de7ed29d955b40b5a25a28fa52dcfa0580cc4404c9a'


def calculate_np2_key_report(root):
    """Return the calculator's text and the exact RULESMD.INI bytes from expandmd99.mix."""
    from launcher_lib.utils.basereader import MixReader

    root = Path(root)
    settings = ConfigParser(interpolation=None)
    with (root / 'spawn.ini').open('r', encoding='utf-8-sig') as stream:
        settings.read_file(stream)
    game_id = settings.getint('Settings', 'GameID')
    scenario_path = root / settings.get('Settings', 'Scenario')
    mix_path = root / 'expandmd99.mix'
    scenario_bytes = scenario_path.read_bytes()
    mix = MixReader(mix_path.read_bytes())
    entry = mix.hash_map.get(mix.filename_to_key('RULESMD.INI'))
    if entry is None:
        raise ValueError(f'RULESMD.INI is absent from {mix_path}')
    rules_bytes = mix.read(entry)
    scenario_crc = zlib.crc32(scenario_bytes)
    rules_crc = zlib.crc32(rules_bytes, scenario_crc)
    key = (rules_crc + (game_id >> 16)) & 0xffffffff
    rules_sha256 = hashlib.sha256(rules_bytes).hexdigest()
    report = '\n'.join((
        f'Scenario: {scenario_path} ({len(scenario_bytes)} bytes)',
        f'  SHA256: {hashlib.sha256(scenario_bytes).hexdigest()}',
        f'RULESMD.INI: {mix_path}!RULESMD.INI ({len(rules_bytes)} bytes)',
        f'  SHA256: {rules_sha256}',
        f'GameID: {game_id} (high 16 bits: {game_id >> 16})',
        f'Scenario CRC32: {scenario_crc:#010x}',
        f'Rules CRC32:    {rules_crc:#010x}',
        f'NP2 key:        {key:#010x}',
    ))
    return report, rules_bytes, rules_sha256


def key_input_evidence(root):
    """Inventory disk candidates for the NP2 key, without claiming game lookup order."""
    from configparser import ConfigParser
    from launcher_lib.utils.basereader import MixReader

    root = Path(root)
    result = {'root': str(root.resolve()), 'formula':
              'crc32(rulesmd_bytes, crc32(scenario_bytes, 0)) + (game_id >> 16)',
              'containers': [], 'candidates': []}
    try:
        settings = ConfigParser(interpolation=None)
        with (root / 'spawn.ini').open('r', encoding='utf-8-sig') as stream:
            settings.read_file(stream)
        game_id = settings.getint('Settings', 'GameID')
        scenario_name = settings.get('Settings', 'Scenario')
        scenario = root / scenario_name
        scenario_bytes = scenario.read_bytes()
        seed_crc = zlib.crc32(scenario_bytes)
        result.update(game_id=game_id, scenario=scenario_name,
                      scenario_sha256=hashlib.sha256(scenario_bytes).hexdigest(),
                      scenario_size=len(scenario_bytes), scenario_crc32=hex(seed_crc))
    except Exception as exc:
        result['input_error'] = str(exc)
        return result

    def add_candidate(source, data):
        rules_crc = zlib.crc32(data, seed_crc)
        result['candidates'].append({
            'source': source, 'size': len(data),
            'sha256': hashlib.sha256(data).hexdigest(),
            'rules_crc32': hex(rules_crc),
            'predicted_key': hex((rules_crc + (game_id >> 16)) & 0xffffffff),
        })

    loose = root / 'RULESMD.INI'
    if loose.is_file():
        try:
            add_candidate(str(loose), loose.read_bytes())
        except OSError as exc:
            result['candidates'].append({'source': str(loose), 'error': str(exc)})
    for path in sorted(root.glob('*.mix'), key=lambda p: p.name.lower()):
        try:
            data = path.read_bytes()
            container = {'name': path.name, 'size': len(data),
                         'sha256': hashlib.sha256(data).hexdigest()}
            result['containers'].append(container)
            reader = MixReader(data)
            entry = reader.hash_map.get(reader.filename_to_key('RULESMD.INI'))
            if entry is not None:
                add_candidate(f'{path.name}!RULESMD.INI', reader.read(entry))
        except Exception as exc:
            result['containers'].append({'name': path.name, 'error': str(exc)})
    return result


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
        from launcher_lib.core.sync_diagnostics import read_sync_diagnostic_state
        return {'available': True, 'dll_base': hex(base),
                'dll_sha256': digest['sha256'],
                'sync_diagnostics': read_sync_diagnostic_state(process.read_bytes),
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
