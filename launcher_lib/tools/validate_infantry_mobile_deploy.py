"""Run native weapon/movement fixture in the isolated clone only."""
import json
import argparse
import subprocess
import sys
import time
import re
import configparser
from pathlib import Path
import frida
import psutil

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--np2-test', action='store_true')
parser.add_argument('--type-switch', action='store_true')
parser.add_argument('--reload', action='store_true')
parser.add_argument('--keep-open', action='store_true')
args = parser.parse_args()
if args.np2_test:
    report_dir = ROOT.parent / 'NP2_compiler' / 'test'
    clone = report_dir / 'game'
    if clone.resolve() != clone:
        raise RuntimeError('NP2 test game must be an independent directory')
else:
    report_dir = ROOT / '.temp/infantry-deploy'
    clone = Path(json.loads((report_dir / 'staged.json').read_text())['clone'])
    assert clone != ROOT and clone.name.startswith('waw-animation-damage-test-')
for p in psutil.process_iter(['exe']):
    if p.info['exe'] and Path(p.info['exe']).parent == clone:
        raise RuntimeError('isolated fixture already running')
ddraw = clone / 'ddraw.ini'
ddraw.write_text(re.sub(r'(?mi)^(pos[XY])=.*$', lambda m: m.group(1) + '=-32000', ddraw.read_text()), encoding='utf8')
exception_path = clone / 'except.txt'
old_exception = exception_path.stat().st_mtime_ns if exception_path.exists() else None
spawn_path = clone / 'spawn.ini'
spawn_original = spawn_path.read_bytes()
if '--reload' in sys.argv:
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.optionxform = str
    cfg.read_string(spawn_original.decode('utf8'))
    cfg['Settings']['LoadSaveGame'] = 'Yes'
    cfg['Settings']['SaveGameName'] = 'mobile-deploy-test.sav'
    with spawn_path.open('w', encoding='utf8') as stream:
        cfg.write(stream)
if args.np2_test:
    from np2_desktop import TestDesktop
    test_desktop = TestDesktop()
    proc = test_desktop.launch(clone / 'Syringe.exe', '"gamemd.exe" -SPAWN -LOG')
else:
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
    if args.np2_test:
        test_desktop.check(game)
    session = frida.attach(game.pid)
    source = Path(__file__).with_name('validate_infantry_type_switch.js') if '--type-switch' in sys.argv else Path(__file__).with_suffix('.js')
    script = session.create_script('const RELOAD=' + str('--reload' in sys.argv).lower() + ';' + source.read_text(encoding='utf-8-sig'))
    def message(m, data):
        rows.append(m)
        print(json.dumps(m, ensure_ascii=False), flush=True)
        (report_dir / 'runtime.json').write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding='utf8')
    script.on('message', message)
    script.load()
    deadline = time.monotonic() + 110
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
    report = report_dir / ('type-switch-reload-runtime.json' if args.type_switch and args.reload else 'type-switch-runtime.json' if args.type_switch else 'reload-runtime.json' if args.reload else 'combat-runtime.json')
    report.write_text(json.dumps({'events': rows, 'new_ie': exception_path.exists() and exception_path.stat().st_mtime_ns != old_exception, 'post_result_seconds': time.monotonic() - completed_at if completed_at else 0}, indent=2, ensure_ascii=False), encoding='utf8')
finally:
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
    if args.np2_test:
        test_desktop.close()
if any(r.get('type') == 'error' or r.get('payload', {}).get('kind') == 'error' for r in rows) or not any(r.get('payload', {}).get('kind') == 'result' and r['payload'].get('passed') for r in rows):
    sys.exit(1)
