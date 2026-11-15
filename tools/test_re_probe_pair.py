"""Run two owned game copies over loopback and retain both flight recordings.

This validates real multiplayer execution on one machine, not remote-network
coverage, player actions, or a diagnosed historical RE. Invoke with python -m.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import socket
import subprocess
import threading
import time
import uuid

import psutil

from launcher_lib.core.mp_spawn_config import build_spawn_ini_contents
from .test_re_probe_game import prepare, set_ini_values
from .re_start_gate import StartGate, build_gate
from .record_re_flight import record
from .analyze_re_flight import analyze


def pair_configs(directories, ports, game_id, seed_delta=0,protocol=2):
    if type(protocol) is not int or protocol not in (0,2):raise ValueError('Protocol must be 0 or 2')
    if len(ports)!=2 or ports[0]==ports[1] or any(not 1024<=p<=65535 for p in ports):
        raise ValueError('Two distinct unprivileged UDP ports required')
    players=[dict(player_id=str(i),name='REProbe'+str(i),ip='127.0.0.1',
                  config=dict(country='USA',color='color'+str(i),position=str(i+1),team=chr(65+i)))
             for i in range(2)]
    contents=build_spawn_ini_contents(players,[],{'USA':0},{'color0':0,'color1':1},
        dict(map_maxplayers=8,scenario='spawnmap.ini',game_speed=4,credits=10000,
             unit_count=1,game_mode=3,host_player_id='0'),
        rng=random.Random(359),seed=585333145,game_id=game_id)
    for i,directory in enumerate(directories):
        path=directory/'spawn.ini'
        path.write_bytes(contents[str(i)].encode('utf-8'))
        set_ini_values(path,'Settings',{'Port':str(ports[i]),'Protocol':str(protocol)})
        set_ini_values(path,'Other1',{'Port':str(ports[1-i])})
        if i==1 and seed_delta:
            set_ini_values(path,'Settings',{'Seed':str(585333145+seed_delta)})


def summarize_capture(directory):
    counts=Counter(); frames=[]; crcs={}
    with (directory/'events.jsonl').open(encoding='utf-8') as stream:
        for line in stream:
            row=json.loads(line); counts[row['kind']]+=1
            if type(row.get('frame')) is int: frames.append(row['frame'])
            if row['kind']=='crc': crcs.setdefault(row['frame'],[]).append(row['crc'])
    return dict(events=dict(counts),frame_range=[min(frames),max(frames)] if frames else None,
                crc_frames=len(crcs)),crcs


def sync_inventory(directory):
    return {p.name:dict(name=p.name,size=p.stat().st_size,mtime_ns=p.stat().st_mtime_ns,
                       sha256=hashlib.sha256(p.read_bytes()).hexdigest())
            for p in directory.glob('SYNC*.TXT')}


def sync_changes(before, after):
    return [dict(row,changed_since_launch=before.get(name)!=row,
                 attribution='created-or-changed' if before.get(name)!=row else 'unchanged-preexisting')
            for name,row in sorted(after.items())]


def validate_pair_reuse(source,workspace):
    from .audit_sync_binary import audit
    source=source.resolve();workspace=workspace.resolve()
    if workspace==source or workspace.is_relative_to(source) or not workspace.is_dir():
        raise ValueError('Pair reuse requires existing isolated workspace outside source')
    directories=[workspace/('client'+str(i)) for i in range(2)]
    for d in directories:
        if d.resolve().parent!=workspace: raise ValueError('Pair client escapes workspace')
        audit(d/'gamemd.exe')
        for name in ('spawn.ini','spawnmap.ini','Syringe.exe'):
            if not (d/name).is_file(): raise ValueError('Missing isolated input '+str(d/name))
    for proc in psutil.process_iter(['exe']):
        try:
            if proc.info['exe'] and Path(proc.info['exe']).resolve().parent in directories:
                raise RuntimeError('Pair workspace has a running process')
        except (psutil.NoSuchProcess,psutil.AccessDenied): pass
    return directories


def run(source,workspace,seconds,ports,seed_delta=0,reuse=False,combat=False,teardown_observe=False,aircraft=False,transport=False,production=False,stress_cycles=0,protocol=2):
    workspace=workspace.resolve()
    if type(protocol) is not int or protocol not in (0,2):raise ValueError('Protocol must be 0 or 2')
    if type(stress_cycles) is not int or not 0<=stress_cycles<=32 or (stress_cycles and not production):
        raise ValueError('Stress cycles require production fixture and integer 0..32')
    if transport and (not combat or aircraft): raise ValueError('Transport requires combat harness without aircraft')
    if combat and seed_delta: raise ValueError('Combat fixture must use equal seeds')
    if production and (combat or seed_delta or aircraft or transport):
        raise ValueError('Production fixture requires equal seeds and its own scenario')
    if reuse: validate_pair_reuse(source,workspace)
    else: workspace.mkdir(parents=True,exist_ok=False)
    run_id=uuid.uuid4().hex[:12]
    output_root=workspace/('experiment-'+run_id) if reuse else workspace
    if reuse: output_root.mkdir(exist_ok=False)
    report=dict(status='preparing',workspace=str(workspace),match_id='loopback-'+uuid.uuid4().hex,
                limitations=['Two local processes, not two physical computers.',
                             'No player input or induced divergence; not a root-cause validation.',
                             'Prototype overhead not measured.'],clients=[])
    report.update(output_directory=str(output_root),reused=reuse,combat_fixture=combat,aircraft_fixture=aircraft)
    report['transport_fixture']=transport
    report['production_fixture']=production
    report['requested_protocol']=protocol
    report['controlled_intervention']={'kind':'client1-spawn-seed-delta','delta':seed_delta,
        'baseline_seed':585333145,'experimental':bool(seed_delta),
        'meaning':'Deliberate test configuration change; never evidence of a historical RE cause.'}
    report['limitations'][1]='No player input; any seed intervention is explicitly labelled and is not a historical RE reproduction.'
    directories=[workspace/('client'+str(i)) for i in range(2)]
    captures=[d/('capture-'+run_id if reuse else 'capture') for d in directories]
    originals={};sync_before={}
    gates=[]; parents=[]; owned={}; streams=[]; futures=[]; pool=None
    from .record_re_flight import RetainedHookOwner
    hook_owners=[RetainedHookOwner(),RetainedHookOwner()]
    stop=threading.Event(); barrier=threading.Barrier(2,timeout=20)
    try:
        for port in ports:
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
                sock.bind(('0.0.0.0',port))
        if not reuse:
            for directory in directories: prepare(source,directory)
        for i,directory in enumerate(directories):
            sync_before[directory.name]=sync_inventory(directory)
            backup=output_root/('original-client'+str(i));backup.mkdir()
            if (directory/'syringe.log').is_file():
                shutil.copy2(directory/'syringe.log',backup/'previous-syringe.log')
            for name in ('spawn.ini','spawnmap.ini','WawReGate.dll'):
                path=directory/name
                originals[path]=path.read_bytes() if path.is_file() else None
                if originals[path] is not None: (backup/name).write_bytes(originals[path])
        pair_configs(directories,ports,int(uuid.uuid4().hex[:6],16),seed_delta,protocol)
        if production:
            from .test_re_airfield_combat import section
            raw=originals[directories[0]/'spawnmap.ini']
            # The game creates each player's starting MCV even with UnitCount=0.
            # Additional preplaced MCVs can obstruct its deployment footprint.
            for name in ('Units','Structures','Aircraft','Infantry'):raw=section(raw,name,[])
            for d in directories:
                (d/'spawnmap.ini').write_bytes(raw)
                set_ini_values(d/'spawn.ini','Settings',{'GameSpeed':'0','UnitCount':'0','ShortGame':'No'})
            report['controlled_intervention']={'kind':'production-queue-fixture','sender':'client0',
                'observer':'client1','direct_factory_state_writes':False,'historical_re_reproduction':False}
            report['limitations'][1]='Native constructors and mirrored OutList append; test-generated requests, not user UI clicks or a historical RE.'
        if combat:
            from .test_re_airfield_combat import section
            raw=originals[directories[0]/'spawnmap.ini']
            raw=section(raw,'Units',[f'{i}=REProbe0,HTNK,256,42,{125+i},64,Sleep,None,0,-1,0,-1,1,1' for i in range(6)])
            # EXE359 map loader skips structures owned by CurrentPlayer in multiplayer.
            # Neutral ownership makes preplacement identical on both clients.
            raw=section(raw,'Structures',['0=Neutral,GAAIRC,256,46,128,64,None,0,0,1,0,0,None,None,None,0,0'])
            raw=section(raw,'Aircraft',['0=Neutral,ORCA,256,50,130,64,Sleep,None,0,-1,0,0'] if aircraft else [])
            raw=section(raw,'Infantry',[])
            if transport:
                raw=section(raw,'Units',['0=REProbe0,HTNK,256,42,128,64,Sleep,None,0,-1,0,-1,1,1',
                    '1=REProbe0,SAPC,256,46,128,64,Sleep,None,0,-1,0,-1,1,1'])
                raw=section(raw,'Structures',[])
            for d in directories:
                (d/'spawnmap.ini').write_bytes(raw)
                set_ini_values(d/'spawn.ini','Settings',{'GameSpeed':'0','UnitCount':'0','ShortGame':'No'})
            report['controlled_intervention']={'kind':'native-outgoing-attack','sender':'client0',
                'observer':'client1','direct_simulation_commands':False,'historical_re_reproduction':False}
            report['limitations'][1]='Synthetic client0 native outgoing commands; requires proof of execution on both clients.'
            if transport:report['controlled_intervention']['kind']='native-outgoing-enter'
        for i,d in enumerate(directories):
            backup=output_root/('fixture-client'+str(i));backup.mkdir()
            for name in ('spawn.ini','spawnmap.ini'): (backup/name).write_bytes((d/name).read_bytes())
        report['prelaunch_spawn_sha256']=[hashlib.sha256((d/'spawn.ini').read_bytes()).hexdigest() for d in directories]
        dll=build_gate(directories[0])
        shutil.copy2(dll,directories[1]/dll.name)
        report['gate_sha256']=hashlib.sha256(dll.read_bytes()).hexdigest()
        # Exactly the same gate binary on both ends: module identity is compared.
        gates=[StartGate(),StartGate()]
        report['test_only_instance_override']=dict(site='0x6bbe56',resume='0x6bbee3',
            reason='Permit two owned game copies on the same Windows desktop')
        games=[]
        for i,directory in enumerate(directories):
            stream=(output_root/('validation-launch-client'+str(i)+'.log')).open('xb');streams.append(stream)
            parent=subprocess.Popen('Syringe.exe "gamemd.exe" -SPAWN -LOG',cwd=directory,
                shell=True,stdout=stream,stderr=subprocess.STDOUT,
                env=dict(os.environ,WAW_RE_GATE_TOKEN=gates[i].token,WAW_RE_LOCAL_PAIR='1'))
            parents.append(parent); process=psutil.Process(parent.pid);owned[parent.pid]=process
            deadline=time.monotonic()+15; game=None
            while time.monotonic()<deadline and game is None:
                for child in process.children(recursive=True):
                    owned[child.pid]=child
                    if child.name().lower()=='gamemd.exe' and Path(child.exe()).resolve()==directory/'gamemd.exe':
                        game=child
                if game is None: time.sleep(.05)
            if game is None: raise RuntimeError('Owned client did not start: '+str(i))
            games.append(game)
        for gate in gates: gate.wait_ready()
        pool=ThreadPoolExecutor(max_workers=2)
        def capture(i):
            def ready():
                barrier.wait()
                return dict(kind='owned-loopback-pair',site='0x52ba60',
                            release_after_hooks=True,**gates[i].release())
            return record(games[i].pid,report['match_id'],'client'+str(i),2,
                          captures[i],stop_event=stop,on_ready=ready,expected_create_time=games[i].create_time(),
                          local_validation=combat or production,damage=combat,map_load=combat,fixture_aircraft=aircraft,
                          fixture_transport=transport,
                          teardown_observe=teardown_observe,
                          retain_hooks_on_stop=not teardown_observe,
                          retained_hook_owner=hook_owners[i],
                          network_fixture=('sender' if i==0 else 'observer') if combat else None,
                          production_fixture=('sender' if i==0 else 'observer') if production else None,
                          production_stress_cycles=stress_cycles)
        futures=[pool.submit(capture,i) for i in range(2)]
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:
            if all(f.done() for f in futures): break
            if any(f.done() and f.exception() is not None for f in futures): break
            if any(not p.is_running() for p in games): break
            time.sleep(.2)
        report['stop_requested_time']=time.time()
        stop.set()
        for i,future in enumerate(futures):
            # Freeze/drain and final artifact publication may outlast 20 seconds
            # under two instrumented games. Keep a bounded, explicit stop budget.
            report['waiting_for_recorder_client']=i
            report['recorder_stop_timeout_seconds']=60
            manifest=future.result(timeout=60)
            report.setdefault('recorder_return_times',{})[str(i)]=time.time()
            summary,_=summarize_capture(captures[i])
            report['clients'].append(dict(client=i,pid=games[i].pid,capture_directory=str(captures[i]),manifest=manifest,**summary))
        report.pop('waiting_for_recorder_client',None)
        paths=captures
        comparison=analyze(paths)
        (output_root/'analysis.json').write_text(json.dumps(comparison,ensure_ascii=False,indent=2),encoding='utf-8')
        maps=[summarize_capture(p)[1] for p in paths]
        common=sorted(set(maps[0])&set(maps[1]))
        report['common_crc_frames']=len(common)
        report['common_crc_frame_range']=[common[0],common[-1]] if common else None
        report['equal_common_crc_frames']=sum(maps[0][f]==maps[1][f] for f in common)
        report['analysis_verdict']=comparison['verdict']
        report['first_observed_crc_difference']=comparison.get('first_observed_crc_difference')
        report['coverage_issues']=comparison['coverage_issues']
        report['status']='multiplayer-crc-observed' if common else 'no-common-crc-observed'
        if not teardown_observe:
            # Do not immediately kill the clients and hide delayed teardown faults.
            observed_at=time.monotonic()
            time.sleep(2)
            report['retained_stop_observation']={
                'seconds':time.monotonic()-observed_at,
                'clients_alive':[game.is_running() for game in games],
                'owners_retained':[owner.handles is not None for owner in hook_owners]}
            if not all(report['retained_stop_observation']['clients_alive']):
                report['status']='client-exited-after-freeze'
    except Exception as exc:
        report.update(status='failed',error=repr(exc))
    finally:
        stop.set();barrier.abort()
        if pool: pool.shutdown(wait=True)
        for parent in parents:
            try:
                for child in psutil.Process(parent.pid).children(recursive=True): owned[child.pid]=child
            except psutil.NoSuchProcess: pass
        errors=[]
        for process in reversed(list(owned.values())):
            try: process.kill()
            except psutil.NoSuchProcess: pass
            except Exception as exc: errors.append(str(exc))
        _,alive=psutil.wait_procs(list(owned.values()),timeout=5)
        for owner in hook_owners:
            try: owner.release_after_exit()
            except Exception as exc: errors.append('Retained hook release: '+str(exc))
        for parent in parents:
            try: parent.wait(timeout=5)
            except subprocess.TimeoutExpired: pass
        for gate in gates: gate.close()
        for stream in streams: stream.close()
        report['cleanup']=dict(remaining_owned_pids=[p.pid for p in alive],errors=errors)
        for directory in directories:
            path=directory/'syringe.log'
            if path.exists():
                shutil.copy2(path,output_root/(directory.name+'-syringe.log'))
                exceptions=[line for line in path.read_text(encoding='utf-8',errors='replace').splitlines()
                            if 'Exception (Code:' in line]
                report.setdefault('injector_exceptions',{})[directory.name]=exceptions
            report.setdefault('sync_artifacts',{})[directory.name]=sync_changes(
                sync_before.get(directory.name,{}),sync_inventory(directory))
        if any(report.get('injector_exceptions',{}).values()):
            report['status']='runtime-exception-observed'
        if report['cleanup']['remaining_owned_pids'] or errors:
            report['status']='cleanup-incomplete'
        restored={}
        for path,raw in originals.items():
            if raw is None:
                if path.exists(): path.unlink()
                restored[str(path)]=not path.exists()
            else:
                path.write_bytes(raw);restored[str(path)]=path.read_bytes()==raw
        report['restored_inputs']=restored
        if combat and len(report['clients'])==2:
            from .validate_re_network_fixture import validate
            try:
                if transport:
                    from .validate_re_transport_fixture import validate as validate_transport
                    validation=validate_transport(captures,report)
                else:validation=validate(captures,report,require_aircraft_observation=aircraft)
                report['fixture_validation']={k:v for k,v in validation.items() if k!='clients'}
            except Exception as exc:
                report['fixture_validation']={'experiment_validated':False,'error':repr(exc)}
        if production and len(report['clients'])==2:
            from .validate_re_production_fixture import validate
            try:
                report['fixture_validation']=validate(captures,report)
            except Exception as exc:
                report['fixture_validation']={'experiment_validated':False,'error':repr(exc)}
        (output_root/'run.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=Path('.'))
    parser.add_argument('--workspace',type=Path,required=True)
    parser.add_argument('--seconds',type=int,default=40)
    parser.add_argument('--ports',type=int,nargs=2,default=[23194,23195])
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--reuse',action='store_true')
    parser.add_argument('--combat',action='store_true')
    parser.add_argument('--production',action='store_true',help='Isolated network deployment and production requests')
    parser.add_argument('--stress-cycles',type=int,default=0)
    parser.add_argument('--protocol',type=int,choices=(0,2),default=2)
    parser.add_argument('--transport',action='store_true',help='Isolated HTNK entering SAPC via native network mission')
    parser.add_argument('--aircraft',action='store_true',
                        help='Add one neutral ORCA to the owned network fixture; no docking claim')
    parser.add_argument('--teardown-observe',action='store_true')
    parser.add_argument('--seed-delta',type=int,choices=(0,1),default=0,
                        help='Explicit controlled experiment: change only client1 Settings.Seed by one')
    args=parser.parse_args()
    if not 10<=args.seconds<=120: parser.error('seconds must be 10..120')
    if args.aircraft and not args.combat: parser.error('aircraft requires combat fixture')
    if args.teardown_observe and not args.combat: parser.error('teardown observation requires isolated combat fixture')
    result=run(args.source.resolve(),args.workspace,args.seconds,args.ports,args.seed_delta,args.reuse,args.combat,args.teardown_observe,args.aircraft,args.transport,args.production,args.stress_cycles,args.protocol)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    summary={k:v for k,v in result.items() if k not in ('clients','fixture_validation')}
    if 'fixture_validation' in result:
        validation=result['fixture_validation']
        summary['fixture_validation']={k:validation[k] for k in
            ('experiment_validated','root_cause_confirmed','issues','common_crc_frames','crc_frame_range','differing_crc_frames','error')
            if k in validation}
    print(json.dumps(summary,ensure_ascii=False))
    if args.combat or args.production:
        return 0 if result.get('fixture_validation',{}).get('experiment_validated') else 1
    return 0 if result['status']=='multiplayer-crc-observed' and not result.get('coverage_issues') else 1


if __name__=='__main__': raise SystemExit(main())
