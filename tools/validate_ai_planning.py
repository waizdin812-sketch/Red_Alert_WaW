"""Run native weapon/movement fixture in the isolated clone only."""
import json
import subprocess
import sys
import time
import re
import configparser
import argparse
from pathlib import Path
import frida
import psutil

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--trigger', type=int, default=40)
parser.add_argument('--capacity', type=int, default=100)
parser.add_argument('--fixture', default='validate_ai_planning.js')
parser.add_argument('--visible', action='store_true')
parser.add_argument('--timeout', type=int, default=110)
options, _ = parser.parse_known_args()
clone = Path(json.loads((ROOT / '.temp/ai-planning/staged.json').read_text())['clone'])
assert clone != ROOT and clone.name.startswith('waw-animation-damage-test-')
for p in psutil.process_iter(['exe']):
    if p.info['exe'] and Path(p.info['exe']).parent == clone:
        raise RuntimeError('isolated fixture already running')
ddraw = clone / 'ddraw.ini'
ddraw_original = ddraw.read_bytes()
ddraw.write_text(re.sub(r'(?mi)^(pos[XY])=.*$', lambda m: m.group(1) + ('=160' if options.visible else '=-32000'), ddraw.read_text()), encoding='utf8')
exception_path = clone / 'except.txt'
old_exception = exception_path.stat().st_mtime_ns if exception_path.exists() else None
spawn_path = clone / 'spawn.ini'
spawn_original = spawn_path.read_bytes()
if '--reload' in sys.argv:
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.optionxform = str
    cfg.read_string(spawn_original.decode('utf8'))
    cfg['Settings']['LoadSaveGame'] = 'Yes'
    cfg['Settings']['SaveGameName'] = 'tesla-transport-test.sav'
    with spawn_path.open('w', encoding='utf8') as stream:
        cfg.write(stream)
proc = subprocess.Popen(chr(34) + str(clone / 'Syringe.exe') + chr(34) + ' ' + chr(34) + 'gamemd.exe' + chr(34) + ' -SPAWN -LOG', cwd=clone)
game = session = None
rows = []
try:
    for _ in range(200):
        for p in psutil.process_iter(['name', 'exe']):
            if (p.info['name'] or '').lower() == 'gamemd.exe' and p.info['exe'] and Path(p.info['exe']).parent == clone:
                game = p
                break
        if game:
            break
        time.sleep(.1)
    if not game:
        raise RuntimeError('fixture game did not launch')
    session = frida.attach(game.pid)
    source = Path(__file__).with_name(options.fixture)
    script = session.create_script('const RELOAD=' + str('--reload' in sys.argv).lower() + ';const TEST_TRIGGER=' + str(options.trigger) + ';const TEST_CAPACITY=' + str(options.capacity) + ';' + source.read_text(encoding='utf-8-sig'))
    def message(m, data):
        rows.append(m)
        print(json.dumps(m, ensure_ascii=False), flush=True)
        (ROOT / '.temp/ai-planning/runtime.json').write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding='utf8')
    script.on('message', message)
    script.load()
    deadline = time.monotonic() + options.timeout
    completed_at = None
    while game.is_running() and time.monotonic() < deadline and not any(r.get('payload', {}).get('kind') in ('result', 'error') for r in rows):
        if exception_path.exists() and exception_path.stat().st_mtime_ns != old_exception:
            message({'payload': {'kind': 'error', 'error': 'new game IE', 'details': exception_path.read_text(errors='replace')[:1800]}}, None)
            break
        time.sleep(.2)
    if any(r.get('payload', {}).get('kind') == 'result' for r in rows):
        completed_at = time.monotonic()
        while game.is_running() and time.monotonic() < completed_at + 5:
            if exception_path.exists() and exception_path.stat().st_mtime_ns != old_exception:
                message({'payload': {'kind': 'error', 'error': 'IE after fixture result', 'details': exception_path.read_text(errors='replace')[:1800]}}, None)
                break
            time.sleep(.2)
        if not game.is_running():
            message({'payload': {'kind': 'error', 'error': 'game exited during post-result observation'}}, None)
    suffix = '-reload' if '--reload' in sys.argv else ''
    report = ROOT / '.temp/ai-planning' / f'{source.stem}{suffix}-{options.trigger}-{options.capacity}.json'
    report.write_text(json.dumps({'events': rows, 'new_ie': exception_path.exists() and exception_path.stat().st_mtime_ns != old_exception, 'post_result_seconds': time.monotonic() - completed_at if completed_at else 0}, indent=2, ensure_ascii=False), encoding='utf8')
finally:
    ddraw.write_bytes(ddraw_original)
    spawn_path.write_bytes(spawn_original)
    if session:
        try:
            session.detach()
        except frida.InvalidOperationError:
            pass
    if '--keep-open' not in sys.argv:
        for p in (game, proc):
            if p:
                try:
                    q = psutil.Process(p.pid)
                    if Path(q.exe()).parent == clone:
                        q.kill()
                        q.wait(5)
                except psutil.NoSuchProcess:
                    pass
if any(r.get('type') == 'error' or r.get('payload', {}).get('kind') == 'error' for r in rows) or not any(r.get('payload', {}).get('kind') == 'result' and r['payload'].get('passed') for r in rows):
    sys.exit(1)

