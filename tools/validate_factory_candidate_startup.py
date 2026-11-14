"""Launch one isolated local candidate, sample read-only memory, stop owned game.

Uses existing single-player spawn configuration, never connects a second human,
and never injects fixture commands or forces SYNC. MIX assets are read-only inputs
shared by hardlink; mutable configs/binaries are copied into a fresh directory.
"""
import argparse
import hashlib
import json
import os
import shutil
import struct
import subprocess
import tempfile
import time
from pathlib import Path

import psutil
import pymem.process
from collect_np2_runtime import ReadOnlyProcess
from decode_factory_ring import decode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--output',type=Path,default=Path('log/re_factory_candidate_startup_20261113.json'))
    args = parser.parse_args()
    if args.output.exists(): parser.error('Refusing to overwrite validation output')
    source = Path.cwd().resolve()
    meta = json.loads(args.candidate.with_suffix('.exe.json').read_text(encoding='utf-8'))
    assert hashlib.sha256(args.candidate.read_bytes()).hexdigest() == meta['candidate_sha256']
    assert hashlib.sha256((source / 'gamemd.exe').read_bytes()).hexdigest() == meta['input_sha256']
    spawn = (source / 'spawn.ini').read_text(encoding='utf-8-sig')
    # Do not accidentally clone a human multiplayer session from current settings.
    import re
    if not re.search(r'^PlayerCount\s*=\s*1\s*$', spawn, re.M | re.I):
        raise ValueError('Only an existing one-player spawn configuration is accepted')
    if re.search(r'^\[(Other[0-9]+|Tunnel)\]', spawn, re.M | re.I):
        raise ValueError('Peer/tunnel configuration present; refuse network session')
    root = Path(tempfile.mkdtemp(prefix='factory_game_startup_', dir=source / 'log'))
    for item in source.iterdir():
        if not item.is_file(): continue
        extension = item.suffix.lower()
        if extension == '.mix': os.link(item, root / item.name)
        elif extension in ('.dll', '.ini', '.fnt', '.pal', '.csf', '.pkt', '.bag', '.idx'):
            shutil.copy2(item, root / item.name)
    shutil.copy2(source / 'Syringe.exe', root / 'Syringe.exe')
    shutil.copy2(args.candidate, root / 'gamemd.exe')
    if (source / 'Shaders').is_dir(): shutil.copytree(source / 'Shaders', root / 'Shaders')
    # Confine display configuration changes to copied files.
    ddraw = root / 'ddraw.ini'
    text = ddraw.read_text(encoding='utf-8-sig')
    for key, value in (('windowed', 'true'), ('fullscreen', 'false'),
                       ('devmode', 'true'), ('border', 'true'), ('renderer', 'gdi')):
        text = re.sub(r'^' + key + r'=.*$', key + '=' + value, text, flags=re.M | re.I)
    ddraw.write_text(text, encoding='utf-8')
    result = dict(directory=str(root), candidate_sha256=meta['candidate_sha256'],
        status='starting', samples=[], limitations=[
            'One-player local startup test, not multiplayer RE reproduction.',
            'Read-only process sampling; no forced SYNC or fixture events.',
            ('Self-test dump is explicitly triggered once on normal production completion; not an RE incident.'
             if meta.get('selftest_dump') else
             'No disk dump is expected unless the game naturally enters SYNC.')])
    process = None
    game = None
    reader = None
    try:
        info = subprocess.STARTUPINFO()
        info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        info.wShowWindow = 0
        # Syringe's parser requires an explicitly quoted target even without spaces.
        command = '"' + str(root / 'Syringe.exe') + '" "gamemd.exe" -SPAWN -LOG'
        process = subprocess.Popen(command,
                                   cwd=root, startupinfo=info)
        deadline = time.monotonic() + 25
        while time.monotonic() < deadline:
            for child in psutil.process_iter(['pid', 'name', 'exe']):
                if (child.info['name'] or '').lower() == 'gamemd.exe' and child.info['exe']:
                    if Path(child.info['exe']).resolve() == root / 'gamemd.exe':
                        game = child; break
            if game: break
            if process.poll() is not None: break
            time.sleep(0.1)
        if not game: raise RuntimeError('Owned game process did not appear')
        result['pid'] = game.pid
        reader = ReadOnlyProcess(game.pid)
        sites = list(meta['hooks'])
        if meta.get('sync_dump'): sites.append(dict(meta['sync_dump'], name='SYNC-entry'))
        for index in range(30):
            reader.ensure_alive()
            try:
                dll = pymem.process.module_from_name(reader.handle, 'CnCNet-Spawner-NP2.dll')
                sample = dict(frame=int.from_bytes(reader.read(0xA8ED84, 4), 'little'),
                    ring=list(struct.unpack('<III', reader.read(int(meta['header'], 16), 12))),
                    np2_loaded=dll is not None,
                    hooks=[dict(site=h['site'], name=h['name'], matches=(
                        reader.read(int(h['site'], 16), len(bytes.fromhex(h['patch']))).hex() == h['patch']))
                        for h in sites])
                if dll is not None and 'np2_identity' not in result:
                    result['np2_identity'] = dict(path=dll.filename,
                        sha256=hashlib.sha256(Path(dll.filename).read_bytes()).hexdigest())
                result['samples'].append(sample)
            except OSError as exc:
                result['samples'].append(dict(read_error=str(exc)))
            time.sleep(0.5)
        result['status'] = 'sampled-live-process'
        result['max_frame'] = max((s.get('frame', 0) for s in result['samples']), default=0)
        if meta.get('sync_dump'):
            dump = meta['sync_dump']
            for attempt in range(5):
                before = reader.read(int(meta['header'], 16), 12)
                snapshot = reader.read(int(dump['buffer'], 16), dump['length'])
                after = reader.read(int(meta['header'], 16), 12)
                if before == after:
                    decoded = decode(snapshot, allow_selftest=meta.get('selftest_dump', False))
                    (root / 'read_only_memory_snapshot.bin').write_bytes(snapshot)
                    (root / 'read_only_memory_snapshot.json').write_text(
                        json.dumps(decoded, indent=2) + '\n', encoding='utf-8')
                    result['memory_snapshot'] = dict(retained=decoded['retained'],
                        operations={name: sum(row['operation'] == name for row in decoded['records'])
                                    for name in sorted(set(row['operation'] for row in decoded['records']))},
                        scope='Host ReadProcessMemory snapshot, NOT a game-triggered SYNC disk dump; header stability checked, no atomic capture guarantee')
                    break
            else: result['memory_snapshot'] = dict(error='Ring changed during all snapshot attempts')
        files = list(root.glob('WAW_FACTORY_*.bin'))
        result['game_written_dumps'] = []
        for file in files:
            parsed = decode(file.read_bytes(), allow_selftest=meta.get('selftest_dump', False))
            result['game_written_dumps'].append(dict(path=str(file), bytes=file.stat().st_size,
                retained=parsed['retained'], selftest=parsed['selftest'],
                source_exe_sha256=parsed['source_exe_sha256']))
        if meta.get('selftest_dump') and not files:
            raise RuntimeError('Self-test candidate did not produce its expected game-written dump')
    except Exception as exc:
        result['status'] = 'failed'; result['error'] = str(exc)
    finally:
        if reader: reader.close()
        # Only processes whose executable path matches this new isolated directory.
        for item in (game, psutil.Process(process.pid) if process and process.poll() is None else None):
            if item:
                try:
                    if Path(item.exe()).resolve().parent == root:
                        item.terminate()
                        try: item.wait(5)
                        except psutil.TimeoutExpired: item.kill(); item.wait(5)
                except psutil.NoSuchProcess: pass
        result['production_sha256_after'] = hashlib.sha256((source / 'gamemd.exe').read_bytes()).hexdigest()
        (root / 'startup_result.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
        with args.output.open('x',encoding='utf-8') as stream: json.dump(result,stream,indent=2)
    print(json.dumps({key: value for key, value in result.items() if key != 'samples'}, indent=2))
    if result['status']=='failed': raise SystemExit(1)


if __name__ == '__main__':
    main()
