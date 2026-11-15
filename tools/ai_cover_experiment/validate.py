import json,time,subprocess,sys
from pathlib import Path
import frida,psutil
ROOT=Path(__file__).resolve().parents[2]
clone=Path(json.loads((ROOT/'.temp/animation_damage_record/runtime.json').read_text())['clone'])
cfg=json.loads((clone/'ai-cover-experiment.json').read_text())
assert clone!=ROOT and clone.name.startswith('waw-animation-damage-test-')
for p in psutil.process_iter(['exe']):
    if p.info['exe'] and Path(p.info['exe']).parent==clone:raise RuntimeError('clone running')
proc=subprocess.Popen(chr(34)+str(clone/'Syringe.exe')+chr(34)+' '+chr(34)+'gamemd.exe'+chr(34)+' -SPAWN -LOG',cwd=clone)
game=None;session=None;rows=[]
try:
    for i in range(200):
        for p in psutil.process_iter(['name','exe']):
            if p.info['name'] and p.info['name'].lower()=='gamemd.exe' and p.info['exe'] and Path(p.info['exe']).parent==clone:game=p;break
        if game:break
        time.sleep(.1)
    if not game:raise RuntimeError('no game')
    session=frida.attach(game.pid)
    source=Path(__file__).with_name('validate_target.js') if '--target' in sys.argv else Path(__file__).with_name('validate_regroup.js') if '--regroup' in sys.argv else Path(__file__).with_name('validate_team.js') if '--team' in sys.argv else Path(__file__).with_suffix('.js')
    script=session.create_script('const CONFIG='+json.dumps(cfg)+';'+chr(10)+source.read_text())
    def message(m,data):
        rows.append(m);print(json.dumps(m,ensure_ascii=False),flush=True)
        (ROOT/'.temp/ai-path-audit'/('target-runtime.json' if '--target' in sys.argv else 'regroup-runtime.json' if '--regroup' in sys.argv else 'cover-team-runtime.json' if '--team' in sys.argv else 'cover-runtime.json')).write_text(json.dumps(rows,indent=2,ensure_ascii=False),encoding='utf8')
    script.on('message',message);script.load();end=time.monotonic()+110
    while game.is_running() and (('--keep-open' in sys.argv) or (time.monotonic()<end and not any(r.get('payload',{}).get('kind') in ('result','error') for r in rows))):time.sleep(.2)
finally:
    if session:
        try:session.detach()
        except frida.InvalidOperationError:pass
    for p in ([] if '--keep-open' in sys.argv else [game,proc]):
        if p:
            try:
                q=psutil.Process(p.pid)
                if Path(q.exe()).parent==clone:q.kill();q.wait(5)
            except psutil.NoSuchProcess:pass
if not any(r.get('payload',{}).get('kind')=='result' and r['payload'].get('passed') for r in rows):sys.exit(1)
