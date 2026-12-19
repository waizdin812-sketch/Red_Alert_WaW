"""Experimental 359 flight recorder. Run on EVERY client before simulation.

This explicitly attaches Frida to the selected PID and hooks running game code.
It is a developer diagnostic, not yet a production-safe launcher feature.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import threading
import time
from pathlib import Path
if __package__:
    from .audit_sync_binary import audit, SHA256
    from .re_production_probe import production_configuration
    from .re_rolling_store import RollingCapture, TimeWindowCapture
else:
    from audit_sync_binary import audit, SHA256
    from re_production_probe import production_configuration
    from re_rolling_store import RollingCapture, TimeWindowCapture

PROFILE = '359-rng-crc-events-v13-production'
DAMAGE_PROFILE = '359-rng-crc-events-v12-area-damage'

def validate_fixture_options(local_validation,participants,map_load,damage,fixture_attack):
    if map_load and not local_validation:
        raise ValueError('Map loader observations are local validation only')
    if fixture_attack and not (local_validation and map_load and damage and participants==1):
        raise ValueError('Fixture attack requires explicit isolated single-client damage/map capture')

def save_manifest(output,manifest):
    """Keep previous valid JSON on bounded Windows reader/AV sharing races."""
    tmp=output/'manifest.tmp'
    content=json.dumps(manifest,ensure_ascii=False,indent=2)+chr(10)
    for attempt in range(8):
        try:
            tmp.write_text(content,encoding='utf-8')
            tmp.replace(output/'manifest.json')
            return
        except OSError as exc:
            if getattr(exc,'winerror',None) not in (5,32,33) or attempt==7: raise
            time.sleep(min(.01*(2**attempt),.1))


def configuration(binary: dict, capacity: int, objects=False, damage=False) -> dict:
    lookup = {int(r['address'],16):r for w in binary['windows'].values() for r in w['instructions']}
    sites=[]
    write_sites=[
        dict(va=0x4521C0,after=0x4521C7,name='DisableTemporal.HasPower',pointer='ecx',offset=0x660,value=dict(constant=0),atFunctionEntry=True),
        dict(va=0x452210,after=0x452217,name='EnableTemporal.HasPower',pointer='ecx',offset=0x660,value=dict(constant=1),atFunctionEntry=True),
        dict(va=0x452287,after=0x45228D,name='GoOnline.HasPower',pointer='esi',offset=0x660,value=dict(register='eax'),functionEntry=0x452260),
        dict(va=0x452393,after=0x45239A,name='GoOffline.HasPower',pointer='esi',offset=0x660,value=dict(constant=0),functionEntry=0x452360),
    ]
    # Predicates are taken BEFORE the original test/compare executes. Width matters.
    factory_sites=[
        dict(va=0x5F7933,name='candidate-status-81',left=dict(base='esi',offset=0x81,width=1),right=dict(constant=0),op='ne'),
        dict(va=0x5F794E,name='factory-category',left=dict(base='ecx',offset=0xEB8,width=4),right=dict(register='eax'),op='ne'),
        dict(va=0x5F7962,name='power-state-660',left=dict(base='esi',offset=0x660,width=1),right=dict(constant=0),op='eq'),
        dict(va=0x5F797A,name='mission-virtual',left=dict(register='eax'),right=dict(constant=0x13),op='eq'),
        dict(va=0x5F7983,name='mission-b4',left=dict(base='esi',offset=0xB4,width=4),right=dict(constant=0x13),op='eq'),
        dict(va=0x5F79A8,name='can-build-result',left=dict(register='eax'),right=dict(constant=0),op='signed-le'),
        dict(va=0x5F79BB,name='owner-mask-intersection',left=dict(base='esp',offset=0x10,width=4),right=dict(register='eax'),op='and-zero'),
    ]
    object_sites = [
        {'va':0x64DAD6,'collection':'set1','phase':'input','pointer':'eax','index':'esi'},
        {'va':0x64DB4A,'collection':'set1','phase':'store','value':'eax'},
        {'va':0x64DB70,'collection':'set2','phase':'input','pointer':'edi','index':'ebx'},
        {'va':0x64DC0E,'collection':'set2','phase':'store','value':'eax'},
        {'va':0x64DC32,'collection':'set3','phase':'input','pointer':'eax','index':'esi'},
        {'va':0x64DCA6,'collection':'set3','phase':'store','value':'eax'},
    ] if objects else []
    writer_functions=[
        dict(va=0x452260,name='GoOnline',fields=[dict(name='has_power',offset=0x660,width=1),dict(name='blocker_504',offset=0x504,width=4)]),
        dict(va=0x452360,name='GoOffline',fields=[dict(name='has_power',offset=0x660,width=1),
            dict(name='type_power_ee4',indirect=0x520,offset=0xEE4,width=4),dict(name='type_flag_1573',indirect=0x520,offset=0x1573,width=1)]),
    ]
    rng_copies=[dict(va=0x52FE2C,after=0x52FE33,name='scenario-seed-copy-a'),
                dict(va=0x52FE7B,after=0x52FE82,name='scenario-seed-copy-b')]
    # This is the first directly verified overwrite window; other static
    # A8ED94 xrefs remain candidates until their instruction bytes are audited.
    seed_writes=[dict(va=0x52FDF4,source='eax',name='scenario-seed-original-write',bypass=0x52FC68)]
    for site in seed_writes:
        ins=lookup[site['va']]
        site['after']=site['va']+ins['size']
    for start in [0x65C6D0,0x64DAB0,0x65C780,0x64C6F0,0x65C7E0,0x65C84B,0x4C6CB0,0x4FA42A,0x4FA43E,0x5F7900]+[a for s in rng_copies for a in (s['va'],s['after'])]+[a for s in seed_writes for a in (s['va'],s['after'],s['bypass'])]+[s['va'] for s in factory_sites]+[s['va'] for s in object_sites]+[a for s in write_sites for a in (s['va'],s['after'])]+[s['va'] for s in writer_functions]:
        cursor=start
        code=''
        while len(code)//2 < 8:
            ins=lookup[cursor]
            code+=ins['bytes']
            cursor+=ins['size']
        sites.append({'va':start,'bytes':code})
    damage_functions=[dict(va=0x442230,name='Building.ReceiveDamage',typePointerOffset=0x520),
                      dict(va=0x4165C0,name='Aircraft.ReceiveDamage')] if damage else []
    for site in damage_functions+([dict(va=0x489280)] if damage else []):
        cursor=site['va']
        code=''
        while len(code)//2 < 8:
            ins=lookup[cursor]
            code+=ins['bytes']
            cursor+=ins['size']
        sites.append(dict(va=site['va'],bytes=code))
    return dict(module='gamemd.exe',preferredBase=0x400000,frame=0xA8ED84,
                syncDiagnostics=dict(selector=0x64CC61,bytes='a08048b00084c07439',flag=0xB04880),
                damageFunctions=damage_functions,
                areaEntry=0x489280 if damage else None,
                rngInitializer=0x65C6D0,rngCopies=rng_copies,
                scenarioGlobal=0xA8B230,randomOffset=0x218,rngEntry=0x65C780,
                crcEntry=0x64DAB0,accumulator=0xAC51FC,compare=0x64C6F0,
                eventBase=0x8B4204,capacity=capacity,sites=sites,objectSites=object_sites,
                objectIdOffset=0x10,coordinateOffset=0x9C,rangedEntry=0x65C7E0,rangedStore=0x65C84B,
                eventEntry=0x4C6CB0,branchSites=[dict(va=0x4FA43E,register='eax',
                    name='produce-eligibility-result',nonzeroTarget=0x4FA46A,zeroTarget=0x4FA447,
                inputVa=0x4FA42A,virtualObjectRegister='eax',virtualOffset=0x94)],
                factoryEntry=0x5F7900,factoryReturn=0x4FA43E,factorySites=factory_sites,seedWrites=seed_writes,seedGlobal=0xA8ED94,
                factoryCandidateRegister='esi',factoryIndexRegister='ebp',writeSites=write_sites,
                writerFunctions=writer_functions)


def capture_configuration(exe: Path, capacity=65536, objects=False, damage=False,
                          retain_hooks_on_stop=False) -> dict:
    """Build the exact hook set selected for one executable and capture mode."""
    binary=audit(exe)
    config=configuration(binary,capacity,objects,damage)
    config['retainHooksOnFailure']=retain_hooks_on_stop
    if binary and binary.get('sha256')==SHA256:
        config.update(production_configuration(exe))
        config['sites'].extend(config['productionAuditSites'])
        if retain_hooks_on_stop:
            if __package__:
                from .re_production_writes import configuration as production_write_configuration
            else:
                from re_production_writes import configuration as production_write_configuration
            detail=production_write_configuration(exe)
            config.update(detail)
            config['sites'].extend(detail['productionWriteAuditSites'])
    return config


def hook_installation_manifest(config: dict, started: dict) -> dict:
    """Describe configured hooks only after the probe confirms start completed."""
    count=started.get('installed_hook_count')
    return dict(status='all-hooks-attached' if isinstance(count,int) else 'unconfirmed',
        installed_hook_count=count,preflight_window_count=len(config.get('sites',[])),
        input_queue_functions=[dict(name=s['name'],va=hex(s['va'])) for s in config.get('inputQueueFunctions',[])],
        input_queue_transfers=[dict(name=s['name'],before=hex(s['va']),after=hex(s['after']),bypass=hex(s['bypass']))
                               for s in config.get('inputQueueTransfers',[])],
        production=dict(
            functions=[dict(name=s['name'],va=hex(s['va'])) for s in config.get('productionFunctions',[])],
            points=[dict(name=s['name'],va=hex(s['va'])) for s in config.get('productionPoints',[])],
            write_pairs=[dict(name=s['name'],before=hex(s['va']),after=hex(s['after']))
                         for s in config.get('productionWrites',[])],
            lifetimes=[dict(name=s['name'],va=hex(s['va'])) for s in config.get('productionLifetimes',[])],
            scope='Configured observations; event rows are required to prove a particular path executed.'))

_retained_hook_owners = set()


class RetainedHookOwner:
    """Hold native handles until the launcher/harness proves its target exited."""
    def __init__(self):
        self.handles = None

    def retain(self, process, session, script, detached):
        if self.handles is not None:
            raise RuntimeError('Retained hook owner is already in use')
        self.handles = (process, session, script, detached)
        _retained_hook_owners.add(self)

    def release_after_exit(self):
        if self.handles is None:
            return
        process, session, script, detached = self.handles
        if process.is_running():
            raise RuntimeError('Cannot release hooks while owned process is alive')
        # Target death releases native instrumentation. Do not unload a live hook.
        self.handles = None
        _retained_hook_owners.discard(self)


def record(pid: int, match_id: str, client_id: str, participants: int,
           output: Path, stop_event=None, max_bytes=256*1024*1024, objects=False, on_ready=None,
           local_validation=False, expected_create_time=None, damage=False, map_load=False, fixture_attack=False, fixture_aircraft=False, network_fixture=None, teardown_observe=False, retain_hooks_on_stop=False, retained_hook_owner=None, retention_seconds=None, fixture_transport=False, production_fixture=None, production_stress_cycles=0) -> dict:
    """Blocking worker API; invoke off the Qt GUI thread. Returns saved manifest."""
    validate_fixture_options(local_validation,participants,map_load,damage,fixture_attack)
    if production_stress_cycles and production_fixture is None:
        raise ValueError('Stress cycles require isolated production fixture')
    if production_fixture is not None and not (local_validation and participants==2 and
            production_fixture in ('sender','observer') and not network_fixture and not fixture_attack):
        raise ValueError('Production requests require an explicit isolated two-client experiment')
    if fixture_transport and (network_fixture is None or fixture_aircraft):
        raise ValueError('Transport requires isolated network fixture without aircraft')
    if teardown_observe and not local_validation: raise ValueError('Staged teardown is isolated-test only')
    if retain_hooks_on_stop and not local_validation and expected_create_time is None:
        raise ValueError('Retained launcher hooks require expected process creation time')
    if retain_hooks_on_stop and (not isinstance(retained_hook_owner, RetainedHookOwner) or retained_hook_owner.handles is not None):
        raise ValueError('Retained hooks require an unused explicit owned-process handle owner')
    if teardown_observe and retain_hooks_on_stop:
        raise ValueError('Choose staged teardown or retained hooks, not both')
    if network_fixture is not None and not (network_fixture in ('sender','observer') and
            local_validation and map_load and damage and participants==2 and not fixture_attack):
        raise ValueError('Network fixture requires an explicit isolated two-client damage/map experiment')
    import frida
    import psutil
    if participants < (1 if local_validation else 2) or not match_id.strip() or not client_id.strip():
        raise ValueError('Need a match ID, unique client ID, and >=2 participants')
    proc=psutil.Process(pid)
    exe=Path(proc.exe())
    if exe.name.lower() != 'gamemd.exe':
        raise ValueError('PID must identify gamemd.exe')
    created=proc.create_time()
    if expected_create_time is not None and created!=expected_create_time:
        raise RuntimeError('Selected process identity changed before recorder preflight')
    config=capture_configuration(exe,65536,objects,damage,retain_hooks_on_stop)
    config['fixtureRequireAircraft']=fixture_aircraft
    if production_fixture is not None:
        from tools.re_production_fixture import configuration as production_fixture_configuration
        config['productionFixture']=production_fixture_configuration(exe,production_fixture,production_stress_cycles)
        config['sites'].extend(dict(va=s['va'],bytes=s['bytes']) for s in config['productionFixture']['targets'].values())
    if network_fixture is not None:
        # Full ID instrumentation emits ~218k startup rows before frame60.
        # Bound isolated experiment buffering explicitly; production stays 65536.
        config['capacity']=262144
        from tools.re_network_fixture import configuration as network_configuration
        from tools.re_mission_probe import configuration as mission_configuration
        from tools.re_mission_probe import target_write_configuration
        from tools.re_mission_probe import target_policy_configuration
        from tools.re_mission_probe import mission_activation_configuration
        config['networkFixture']=network_configuration(exe,network_fixture)
        config['networkFixture']['scenario']='transport' if fixture_transport else 'combat'
        config['sites'].extend(dict(va=r['va'],bytes=r['bytes']) for r in config['networkFixture']['targets'].values())
        config['missionSites']=mission_configuration(exe)
        config['missionTargetWrite']=target_write_configuration(exe)
        config['missionTargetPolicy']=target_policy_configuration(exe)
        config['sites'].extend(config['missionTargetPolicy'])
        config['missionActivationSites']=mission_activation_configuration(exe)
        config['sites'].extend(config['missionActivationSites'])
        write=config['missionTargetWrite']
        config['sites'].extend([dict(va=write['va'],bytes=write['bytes']),
                               dict(va=write['after'],bytes=write['afterBytes'])])
        for site in config['missionSites']:
            config['sites'].extend([dict(va=site['va'],bytes=site['bytes']),
                                   dict(va=site['after'],bytes=site['afterBytes'])])
    if fixture_attack:
        from tools.audit_re_fixture_commands import inspect as command_audit
        config['fixtureAttack']=command_audit(exe)['targets']
        config['sites'].extend(dict(va=r['va'],bytes=r['bytes']) for r in config['fixtureAttack'].values())
    if map_load:
        from tools.re_map_load_probe import configuration as map_configuration, damage_branches
        config['mapLoadSites']=map_configuration(exe)
        config['sites'].extend(config['mapLoadSites'])
        if damage:
            config['damageBranchSites']=damage_branches(exe)
            config['sites'].extend(config['damageBranchSites'])
    output.mkdir(parents=True,exist_ok=False)
    manifest={'schema':1,'profile':DAMAGE_PROFILE if damage else PROFILE,'match_id':match_id,'client_id':client_id,
              'damage_capture':damage,
              'map_load_capture':map_load,
              'test_intervention': 'production-queue-fixture' if production_fixture else 'native-network-fixture' if network_fixture else 'native-fixture-attack' if fixture_attack else None,
              'production_fixture_role':production_fixture,
              'production_stress_cycles':production_stress_cycles,
              'network_fixture_role':network_fixture,
              'network_fixture_scenario':'transport' if fixture_transport else 'combat' if network_fixture else None,
              'area_capture':damage,
              'participants':participants,'exe_sha256':SHA256,'pid':pid,'objects':objects,
              'capture_scope':'local-validation' if local_validation else 'multiplayer',
              'attachment_mode':'gate-requested' if on_ready is not None else 'ungated-attach',
              'initialization_capture_guaranteed':False,
              'created_time':created,'start_frame':None,'status':'starting',
              'dropped':0,'probe_errors':0,'rows':0,'module_hashes':{},
              'limitations':['Prototype overhead unmeasured in multiplayer.',
                'RNG table snapshot is first observed use, not the seed; same-address resets and concurrent writes are not fully captured.',
                'Scenario RNG, main CRC, mismatch; optional first three CRC collections.',
                'Seed write at 0x52FDF4 is captured before and at the following instruction; other static A8ED94 writers remain unhooked.',
                'Object ID offset follows matching local headers; cross-client lifetime identity is not independently proven.',
                'Native event dispatch entry/return captured; extension bypass paths and other state writers remain unobserved.',
                'Event payload is opaque; unused bytes are not semantic differences.',
                'Optional damage capture covers DamageArea and Building/Aircraft entry/return; individual AOE enumeration, other damage targets, branch exits and object lifetime identity remain unobserved.']}
    try:
        process=psutil.Process(pid)
        manifest['process_identity']={
            'exe':process.exe(),'command_line':process.cmdline(),'parent_pid':process.ppid(),
            'parent':(lambda p:{'pid':p.pid,'name':p.name(),'exe':p.exe(),'command_line':p.cmdline()}
                      )(psutil.Process(process.ppid())) if process.ppid() else None,
            'cwd':process.cwd(),
            'scope':'Captured before hooks; parent/cwd may be unavailable under access restrictions.'}
    except Exception as exc:
        manifest['process_identity_error']=str(exc)
    stop_event=stop_event or threading.Event()
    detached=threading.Event()
    session=None
    script=None
    hooks_retained=False
    hook_start_attempted=False
    def lifecycle(phase):
        entry={'phase':phase,'time':time.time(),'monotonic':time.monotonic()}
        if local_validation:
            path=exe.parent/'syringe.log'
            try:
                entry['native_exceptions']=[line for line in path.read_text(encoding='utf-8',errors='replace').splitlines()
                                            if 'Exception (Code:' in line]
            except OSError as exc: entry['log_read_error']=str(exc)
        manifest.setdefault('lifecycle',[]).append(entry)
    def save():
        save_manifest(output,manifest)
    save()
    try:
        if psutil.Process(pid).create_time()!=created:
            raise RuntimeError('PID reused during preflight')
        session=frida.attach(pid)
        session.on('detached',lambda *args:detached.set())
        source=Path(__file__).with_name('re_flight_probe.js').read_text(encoding='utf-8')
        if config.get('productionFunctions'):
            source+=chr(10)+Path(__file__).with_name('re_production_probe.js').read_text(encoding='utf-8')
            manifest['production_coverage']=config['productionCoverage']
        if config.get('productionWrites'):
            source+=chr(10)+Path(__file__).with_name('re_production_writes.js').read_text(encoding='utf-8')
            manifest['production_write_coverage']=config['productionWriteCoverage']
        if fixture_attack:
            source+='\n'+Path(__file__).with_name('re_fixture_attack.js').read_text(encoding='utf-8')
        if production_fixture:
            source+=chr(10)+Path(__file__).with_name('re_production_fixture.js').read_text(encoding='utf-8')
        if network_fixture:
            source+='\n'+Path(__file__).with_name('re_network_fixture.js').read_text(encoding='utf-8')
            source+='\n'+Path(__file__).with_name('re_mission_probe.js').read_text(encoding='utf-8')
        manifest['probe_source_sha256']=hashlib.sha256(source.encode('utf-8')).hexdigest()
        manifest['probe_config_sha256']=hashlib.sha256(json.dumps(config,sort_keys=True).encode('utf-8')).hexdigest()
        (output/'probe.js').write_bytes(source.encode('utf-8'))
        (output/'probe-config.json').write_bytes(json.dumps(config,sort_keys=True).encode('utf-8'))
        script=session.create_script('const CONFIG='+json.dumps(config)+';\n'+source)
        def message(msg,data):
            if msg.get('type')=='error':
                manifest['probe_errors']+=1
                manifest['script_error']=msg.get('description','unknown')
                stop_event.set()
        script.on('message',message)
        script.load()
        inspected=script.exports_sync.inspect()
        for module in inspected['modules']:
            try:
                manifest['module_hashes'][module['name'].lower()]=hashlib.sha256(Path(module['path']).read_bytes()).hexdigest()
            except OSError:
                manifest['module_hashes'][module['name'].lower()]=None
        # A failed RPC can follow partial native installation. Keep its script
        # alive too; a missing success response does not prove no hooks exist.
        hook_start_attempted=True
        started=script.exports_sync.start()
        manifest['hook_installation']=hook_installation_manifest(config,started)
        manifest.update(start_frame=started['frame'],status='recording',modules=started['modules'])
        before={(m['name'].lower(),m['path'],m['base'],m['size']) for m in inspected['modules']}
        for module in started['modules']:
            identity=(module['name'].lower(),module['path'],module['base'],module['size'])
            if identity not in before:
                manifest['module_hashes'][module['name'].lower()]=None
        manifest['module_identity_scope']='Disk hashes before hooks, matched to loaded path/base/size at start; later loads and in-memory modifications are not fully tracked.'
        save()
        with (TimeWindowCapture(output, retention_seconds) if retention_seconds is not None
              else RollingCapture(output, max_bytes)) as stream:
            manifest['retention']=stream.metadata()
            save()
            # Explicit launch gate may resume only after hooks and output exist.
            if on_ready is not None:
                manifest['launch_gate']=on_ready()
                save()
            def consume(batch):
                manifest['dropped']=batch['dropped']
                manifest['probe_errors']=max(manifest['probe_errors'],batch['errors'])
                manifest['last_seq']=batch['seq']
                for row in batch['rows']:
                    stream.append(row)
                stream.flush()
                manifest['retention']=stream.metadata()
                manifest['rows']=stream.detail.rows
                manifest['retained_first_seq']=stream.detail.metadata()['first_seq']
                if batch.get('freeze_reason')=='mismatch':
                    manifest['status']='mismatch-frozen'
            try:
                while not stop_event.is_set() and not detached.is_set():
                    batch=script.exports_sync.drain()
                    consume(batch)
                    save()
                    if batch['frozen']: break
                    stop_event.wait(0.1)
            except KeyboardInterrupt:
                manifest['status']='stopped'
            finally:
                if not detached.is_set():
                    if retain_hooks_on_stop:
                        lifecycle('before-freeze-retain-hooks')
                        consume(script.exports_sync.freeze())
                        lifecycle('after-freeze-retain-hooks')
                        retained_hook_owner.retain(proc,session,script,detached)
                        hooks_retained=True
                        manifest['hooks_retained_for_owned_process_termination']=True
                    else:
                        if teardown_observe:
                            lifecycle('before-freeze-hooks-retained')
                            consume(script.exports_sync.freeze())
                            time.sleep(2)
                            lifecycle('after-freeze-hooks-retained')
                        lifecycle('before-probe-stop')
                        batch=script.exports_sync.stop()
                        manifest['probe_stop_diagnostics']={k:batch[k] for k in
                            ('restoration_mismatches','active_contexts') if k in batch}
                        if teardown_observe: time.sleep(2)
                        lifecycle('after-probe-stop')
                        consume(batch)
                    if manifest['status']=='recording':
                        manifest['status']='stopped'
                elif manifest['status']=='recording':
                    manifest['status']='detached-incomplete'
        manifest['retention']=stream.metadata()
        manifest['rows']=stream.detail.rows
        manifest['retained_first_seq']=stream.detail.metadata()['first_seq']
    except Exception as exc:
        manifest.update(status='failed',error=str(exc))
        if 'stream' in locals():
            manifest['retention']=stream.metadata()
        raise
    finally:
        if (retain_hooks_on_stop and hook_start_attempted and session is not None and
                not detached.is_set() and not hooks_retained):
            # Even a failed freeze/drain must not unload an active trampoline.
            retained_hook_owner.retain(proc,session,script,detached)
            hooks_retained=True
            manifest['hooks_retained_for_owned_process_termination']=True
        if session is not None and not detached.is_set() and not hooks_retained:
            try:
                lifecycle('before-session-detach')
                session.detach()
                if teardown_observe: time.sleep(2)
                lifecycle('after-session-detach')
            except Exception as exc: manifest['detach_error']=str(exc)
        # These are end-of-capture artifacts, not proven effective game inputs.
        manifest['artifacts']=[]
        evidence=output/'artifacts'
        evidence.mkdir(exist_ok=True)
        for path in sorted(set(exe.parent.glob('SYNC*.TXT')) |
                           {exe.parent/name for name in ('spawn.ini','spawnmap.ini','DEBUG.txt')}):
            if not path.is_file(): continue
            try:
                before=path.stat()
                if before.st_size>32*1024*1024:
                    manifest['artifacts'].append({'name':path.name,'error':'over 32 MiB artifact limit'})
                    continue
                raw=path.read_bytes()
                after=path.stat()
                (evidence/path.name).write_bytes(raw)
                manifest['artifacts'].append({'name':path.name,'sha256':hashlib.sha256(raw).hexdigest(),
                    'size':len(raw),'mtime_ns':after.st_mtime_ns,
                    'stable_during_read':(before.st_mtime_ns,before.st_size)==(after.st_mtime_ns,after.st_size),
                    'match_attribution':'unverified; may predate this capture'})
            except OSError as exc:
                manifest['artifacts'].append({'name':path.name,'error':str(exc)})
        save()
    return manifest


def record_until_exit(pid, match_id, client_id, participants, output, **options):
    """Standalone owner: freeze at RE/stop, keep native hooks until game exit.

    The output manifest is saved when recording ends. The worker deliberately
    stays alive afterward so returning from a CLI cannot unload live hooks.
    """
    import psutil
    process=psutil.Process(pid)
    options.setdefault('expected_create_time',process.create_time())
    owner=RetainedHookOwner()
    try:
        return record(pid,match_id,client_id,participants,output,
                      retain_hooks_on_stop=True,retained_hook_owner=owner,**options)
    finally:
        if owner.handles is not None:
            while process.is_running():
                try:
                    time.sleep(0.5)
                except KeyboardInterrupt:
                    # A second Ctrl+C must not accidentally unload live hooks.
                    continue
            owner.release_after_exit()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid',required=True,type=int)
    parser.add_argument('--match',required=True)
    parser.add_argument('--client',required=True)
    parser.add_argument('--participants',required=True,type=int)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--objects',action='store_true',help='also capture first three object CRC collections; higher overhead')
    parser.add_argument('--damage',action='store_true',help='experimental nested Building/Aircraft damage capture; overhead unmeasured')
    args=parser.parse_args()
    print(json.dumps(record_until_exit(args.pid,args.match,args.client,args.participants,args.output,objects=args.objects,damage=args.damage),ensure_ascii=False))

if __name__=='__main__': main()
