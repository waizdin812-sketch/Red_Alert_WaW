"""Explicit isolated local game attribution validation."""
import argparse,json,subprocess,time
from pathlib import Path
import frida,pefile,psutil

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--radiation',action='store_true');ap.add_argument('--dead',action='store_true');ap.add_argument('--weapon');ap.add_argument('--animation');ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    statefile=Path('.temp/animation_damage_record/runtime.json');state=json.loads(statefile.read_text());clone=Path(state['clone']).resolve()
    if clone==Path.cwd() or not clone.name.startswith('waw-animation-damage-test-'):raise ValueError('isolated clone required')
    for q in psutil.process_iter(['exe']):
        if q.info['exe'] and Path(q.info['exe']).parent==clone:raise RuntimeError('clone running')
    proc=subprocess.Popen('"'+str(clone/'Syringe.exe')+'" "gamemd.exe" -SPAWN -LOG',cwd=str(clone));game=None
    for _ in range(120):
        for q in psutil.process_iter(['name','exe']):
            if q.info['name'] and q.info['name'].lower()=='gamemd.exe' and q.info['exe'] and Path(q.info['exe']).parent==clone:game=q;break
        if game:break
        time.sleep(.1)
    if game is None:raise RuntimeError('no game')
    state.update(pid=game.pid,parent_pid=proc.pid);statefile.write_text(json.dumps(state))
    pe=pefile.PE(str(clone/'gamemd.exe'));sec=next((s for s in pe.sections if s.Name.rstrip(bytes([0]))==b'.dmgattr'),None)
    cfg=dict(context=hex(0x400000+sec.VirtualAddress+0xf000) if sec else None,radiation=args.radiation,dead=args.dead,weapon=args.weapon,animation=args.animation);rows=[];session=None
    try:
        session=frida.attach(game.pid)
        source='const CONFIG='+json.dumps(cfg)+';'+chr(10)+Path(__file__).with_suffix('.js').read_text()
        script=session.create_script(source)
        def message(m,data):
            rows.append(m);args.output.write_text(json.dumps(dict(config=cfg,game_pid=game.pid,rows=rows),ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(m,ensure_ascii=False),flush=True)
        script.on('message',message);script.load();deadline=time.monotonic()+40
        while time.monotonic()<deadline:
            if any(r.get('payload',{}).get('kind') in ('result','error') for r in rows):break
            time.sleep(.1)
    finally:
        if session:session.detach()
        for pid in (game.pid,proc.pid):
            try:
                q=psutil.Process(pid)
                if Path(q.exe()).parent==clone:q.kill();q.wait(5)
            except psutil.NoSuchProcess:pass
    if not any(r.get('payload',{}).get('kind')=='result' for r in rows):raise RuntimeError('no verified result')
if __name__=='__main__':main()
