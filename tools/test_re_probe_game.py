"""Owned local single-player validation through the existing Syringe command.

Copies game assets into a NEW directory; never runs from or changes the source
game directory. Default polling can miss initialization; --early uses the
explicit Syringe initialization gate with native release acknowledgement.
"""
import argparse
from collections import Counter
from configparser import ConfigParser
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import threading
import time
import uuid
import psutil
if __package__:
    from .record_re_flight import record
    from .audit_sync_binary import audit
else:
    from record_re_flight import record
    from audit_sync_binary import audit


def set_ini_values(path,section,values):
    """Preserve all unrelated bytes, case, comments and original encoding."""
    raw=path.read_bytes()
    pattern=rb'(?im)^\['+re.escape(section.encode('ascii'))+rb'\][^\r\n]*\r?\n'
    match=re.search(pattern,raw)
    if match is None: raise ValueError('Missing INI section '+section)
    next_section=re.search(rb'(?m)^\[',raw[match.end():])
    end=match.end()+next_section.start() if next_section else len(raw)
    block=raw[match.end():end]
    for key,value in values.items():
        entry=re.compile(rb'(?im)^'+re.escape(key.encode('ascii'))+rb'\s*=[^\r\n]*')
        new=(key+'='+value).encode('ascii')
        if entry.search(block): block=entry.sub(lambda _:new,block)
        else: block+=new+b'\r\n'
    path.write_bytes(raw[:match.end()]+block+raw[end:])


def prepare(source,destination):
    source=source.resolve(); destination=destination.resolve()
    audit(source/'gamemd.exe')
    config=ConfigParser(interpolation=None,strict=False,inline_comment_prefixes=(';',))
    config.read(source/'spawn.ini',encoding='utf-8-sig')
    if config.getint('Settings','PlayerCount')!=1:
        raise ValueError('Owned runtime validation requires a one-human local source configuration')
    if any(section.lower().startswith('other') for section in config.sections()):
        raise ValueError('Remote participant sections are not admitted in this local validation')
    scenario=Path(config.get('Settings','Scenario'))
    if scenario.is_absolute() or len(scenario.parts)!=1:
        raise ValueError('Validation currently requires a root-local scenario file')
    destination.mkdir(parents=True,exist_ok=False)
    files=[p for p in source.iterdir() if p.is_file() and
           (p.suffix.lower() in ('.mix','.dll','.fnt','.tlb','.dsk','.lcf') or p.name.lower() in
            ('gamemd.exe','syringe.exe','spawn.ini','ra2md.ini','keyboardmd.ini',
             'conquer.dat','conquermd.dat','patchget.dat','patchgetmd.dat','woldata.key') or p.name==scenario.name)]
    for path in files: shutil.copy2(path,destination/path.name)
    if (source/'Shaders').is_dir(): shutil.copytree(source/'Shaders',destination/'Shaders')
    set_ini_values(destination/'spawn.ini','Settings',{'GameSpeed':'4','AutoSaveInterval':'0'})
    for section,values in {'Video':{'ScreenWidth':'800','ScreenHeight':'600'},
                           'Audio':{'SoundVolume':'0','VoiceVolume':'0','ScoreVolume':'0'}}.items():
        set_ini_values(destination/'RA2MD.INI',section,values)
    (destination/'ddraw.ini').write_text('[ddraw]\nwindowed=true\nfullscreen=false\nrenderer=gdi\nwidth=800\nheight=600\n',encoding='ascii')
    return dict(source=str(source),clone=str(destination),files=len(files),
                exe_sha256=hashlib.sha256((destination/'gamemd.exe').read_bytes()).hexdigest())


def validate_reuse(source,clone):
    source=source.resolve();clone=clone.resolve()
    if clone==source or not clone.is_dir() or clone.is_relative_to(source):
        raise ValueError('Reuse requires a separate existing isolated directory outside source')
    audit(clone/'gamemd.exe')
    config=ConfigParser(interpolation=None,strict=False,inline_comment_prefixes=(';',))
    config.read(clone/'spawn.ini',encoding='utf-8-sig')
    if config.getint('Settings','PlayerCount')!=1 or any(s.lower().startswith('other') for s in config.sections()):
        raise ValueError('Reuse requires one-human configuration without remote participants')
    scenario=Path(config.get('Settings','Scenario'))
    if scenario.is_absolute() or len(scenario.parts)!=1 or not (clone/scenario).is_file():
        raise ValueError('Reuse scenario must exist in clone root')
    for proc in psutil.process_iter(['exe']):
        try:
            if proc.info['exe'] and Path(proc.info['exe']).resolve().parent==clone:
                raise RuntimeError('Isolated directory already has a running process')
        except (psutil.NoSuchProcess,psutil.AccessDenied): pass
    return dict(source=str(source),clone=str(clone),reused=True,
                exe_sha256=hashlib.sha256((clone/'gamemd.exe').read_bytes()).hexdigest())


def run(source,clone,seconds,baseline=False,early=False,reuse=False,damage=False,map_load=False,fixture_attack=False,fixture_aircraft=False):
    result=validate_reuse(source,clone) if reuse else prepare(source,clone)
    suffix=uuid.uuid4().hex[:12] if reuse else None
    capture=clone/('capture-'+suffix if suffix else 'capture')
    launch_log=clone/('validation-launch-'+suffix+'.log' if suffix else 'validation-launch.log')
    result['capture_directory']=str(capture)
    result['damage_enabled']=damage
    result.update(status='starting',mode='owned-local-single-player-syringe-baseline' if baseline else 'owned-local-single-player-syringe-polling-attach',
                  limitations=['Polling attach may miss all initialization; this is not an early-capture gate.',
                               'Single client only, no multiplayer or root-cause validation.',
                               'Windowed GDI and muted cloned settings differ from user presentation settings.'])
    parent=None; game=None; owned={}; timer=None; watchdog=None; gate=None
    stop=threading.Event()
    try:
        environment=None
        if early:
            if __package__: from .re_start_gate import StartGate,build_gate
            else: from re_start_gate import StartGate,build_gate
            if (clone/'WawReGate.dll').is_file():
                raise ValueError('Isolated clone contains a local-pair gate; use a fresh clone')
            if reuse and (clone/'WawReCaptureGate.dll').is_file():
                backup=clone/('WawReCaptureGate-'+suffix+'.dll.backup')
                shutil.copy2(clone/'WawReCaptureGate.dll',backup)
                result['previous_gate_backup']=str(backup)
            dll=build_gate(clone,capture_only=True)
            gate=StartGate()
            environment=dict(os.environ,WAW_RE_GATE_TOKEN=gate.token)
            result['mode']='owned-local-single-player-syringe-initialization-gate'
            result['gate_dll_sha256']=hashlib.sha256(dll.read_bytes()).hexdigest()
            result['limitations'][0]='Gate waits at 0x52BA60 for at most 30 seconds; earlier process startup and unrelated paths are not captured.'
        with launch_log.open('xb') as output:
            parent=subprocess.Popen('Syringe.exe "gamemd.exe" -SPAWN -LOG',cwd=clone,
                                    shell=True,stdout=output,stderr=subprocess.STDOUT,env=environment)
            parent_process=psutil.Process(parent.pid)
            owned[parent.pid]=parent_process
            deadline=time.monotonic()+20
            while time.monotonic()<deadline and game is None:
                try:
                    for child in parent_process.children(recursive=True):
                        owned[child.pid]=child
                        if child.name().lower()=='gamemd.exe' and Path(child.exe()).resolve()==(clone/'gamemd.exe').resolve():
                            game=child
                except psutil.NoSuchProcess: break
                if game is None: time.sleep(.05)
            if game is None: raise RuntimeError('No owned gamemd process appeared before deadline')
            result['game_pid']=game.pid
            if baseline:
                until=time.monotonic()+seconds
                while time.monotonic()<until and game.is_running(): time.sleep(.1)
                result.update(status='baseline-process-alive' if game.is_running() else 'baseline-process-exited')
                return result
            # Syringe installs hooks at the entry point; waiting is only a
            # compatibility experiment and does NOT guarantee initialization coverage.
            if gate: gate.wait_ready()
            else: time.sleep(1)
            timer=threading.Timer(seconds,stop.set);timer.start()
            def deadline_cleanup():
                # A blocked synchronous Frida RPC cannot observe stop_event.
                # Terminate only this harness-owned Process (PID reuse checked).
                result['watchdog_expired']=True
                stop.set()
                try: game.kill()
                except psutil.NoSuchProcess: pass
                except Exception as exc: result['watchdog_error']=str(exc)
            watchdog=threading.Timer(seconds+15,deadline_cleanup)
            watchdog.start()
            def ready():
                # Deadline failure never silently becomes an early capture.
                if stop.is_set(): raise RuntimeError('Recorder readiness deadline expired')
                acknowledgement=gate.release()
                return {'kind':'syringe-diagnostic-gate','site':'0x52ba60','release_after_hooks':True,
                        **acknowledgement,'scope':'Local diagnostic run; acknowledgement precedes game initialization'}
            manifest=record(game.pid,'local-validation','local-only',1,capture,stop_event=stop,
                            on_ready=ready if gate else None,local_validation=True,damage=damage,
                            expected_create_time=game.create_time(),map_load=map_load,fixture_attack=fixture_attack,fixture_aircraft=fixture_aircraft)
            result['manifest']=manifest
            counts=Counter(); frames=[]; observed_frames=[]
            with (capture/'events.jsonl').open(encoding='utf-8') as stream:
                for line in stream:
                    row=json.loads(line);counts[row['kind']]+=1
                    if type(row.get('frame')) is int: observed_frames.append(row['frame'])
                    if row['kind']=='crc': frames.append(row['frame'])
            result.update(event_counts=dict(counts),crc_frame_range=[min(frames),max(frames)] if frames else None,
                          observed_frame_range=[min(observed_frames),max(observed_frames)] if observed_frames else None,
                          status='crc-path-observed' if frames else
                            ('simulation-frames-observed-no-crc' if observed_frames and max(observed_frames)>0 else 'no-simulation-frames-observed'))
    except Exception as exc:
        result.update(status='failed',error=str(exc))
    finally:
        stop.set()
        if timer: timer.cancel()
        if watchdog: watchdog.cancel()
        if parent is not None:
            try:
                for child in psutil.Process(parent.pid).children(recursive=True): owned[child.pid]=child
            except psutil.NoSuchProcess: pass
        failures=[]
        # psutil.Process.kill checks PID reuse; only owned process objects are used.
        for process in reversed(list(owned.values())):
            try: process.kill()
            except psutil.NoSuchProcess: pass
            except Exception as exc: failures.append(str(exc))
        _,alive=psutil.wait_procs(list(owned.values()),timeout=5)
        result['cleanup']={'remaining_owned_pids':[p.pid for p in alive],'errors':failures}
        if gate: gate.close()
        if parent is not None:
            try: parent.wait(timeout=5)
            except subprocess.TimeoutExpired: pass
        result['artifacts_directory']=str(clone)
        for name in ('syringe.log','DEBUG.txt','spawn.ini','spawnmap.ini'):
            path=clone/name
            if path.is_file():
                result.setdefault('artifact_hashes',{})[name]=hashlib.sha256(path.read_bytes()).hexdigest()
                if name=='syringe.log':
                    lines=path.read_text(encoding='utf-8',errors='replace').splitlines()
                    result['injector_exceptions']=[line for line in lines if 'Exception (Code:' in line]
        if result.get('injector_exceptions') and result['status']!='failed':
            result['status']='runtime-exception-observed'
        if result.get('watchdog_expired'):
            result['status']='failed'
            result.setdefault('error','Owned runtime validation exceeded shutdown deadline')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=Path('.'))
    parser.add_argument('--clone',type=Path,required=True,help='New directory for isolated copied game')
    parser.add_argument('--seconds',type=float,default=20)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--baseline',action='store_true',help='Run without importing or attaching Frida')
    parser.add_argument('--early',action='store_true',help='Build diagnostic x86 gate in the new clone before launch')
    parser.add_argument('--reuse',action='store_true',help='Use an existing isolated one-human clone, writing a unique capture directory')
    parser.add_argument('--damage',action='store_true',help='Validate optional area/building/aircraft damage hooks')
    args=parser.parse_args()
    if not 1<=args.seconds<=60: parser.error('seconds must be between 1 and 60')
    if args.baseline and args.early: parser.error('baseline and early are mutually exclusive')
    result=run(args.source.resolve(),args.clone.resolve(),args.seconds,args.baseline,args.early,args.reuse,args.damage)
    args.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='manifest'},ensure_ascii=False))
    return 0 if result['status'] in ('crc-path-observed','simulation-frames-observed-no-crc','baseline-process-alive') and not result['cleanup']['remaining_owned_pids'] else 1


if __name__=='__main__': raise SystemExit(main())
