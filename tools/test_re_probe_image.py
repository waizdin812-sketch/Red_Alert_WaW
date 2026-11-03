"""Install/remove the probe in a newly spawned, unresumed 359 process.

This does NOT run a match, exercise hooks, or validate multiplayer performance.
The owned process is killed in finally; existing processes are never attached.
"""
import argparse
import hashlib
import json
import time
from pathlib import Path
import frida
import psutil
if __package__:
    from .record_re_flight import configuration,PROFILE
    from .audit_sync_binary import audit
else:
    from record_re_flight import configuration,PROFILE
    from audit_sync_binary import audit


def validate_image(exe,objects):
    exe=Path(exe).resolve()
    binary=audit(exe)
    config=configuration(binary,65536,objects)
    source=Path(__file__).with_name('re_flight_probe.js').read_text(encoding='utf-8')
    result=dict(schema=1,profile=PROFILE,exe_sha256=binary['sha256'],objects=objects,
        probe_sha256=hashlib.sha256(source.encode()).hexdigest(),frida_version=frida.__version__,
        mode='owned-spawn-never-resumed',status='starting',hook_windows=len(config['sites']),
        limitations=['No simulation or hook callbacks exercised.',
                    'No launcher DLL injection or post-initialization patch compatibility validated.',
                    'No multiplayer latency, overhead or root cause verified.'])
    device=frida.get_local_device()
    pid=None
    session=None
    child=None
    try:
        pid=device.spawn(str(exe),cwd=str(exe.parent),stdio='pipe')
        child=psutil.Process(pid)
        result.update(pid=pid,process_created=child.create_time())
        session=device.attach(pid)
        script=session.create_script('const CONFIG='+json.dumps(config)+';\n'+source)
        errors=[]
        script.on('message',lambda msg,data:errors.append(msg) if msg.get('type')=='error' else None)
        script.load()
        result['before']=script.exports_sync.verify()
        if any(r['actual']!=r['expected'] for r in result['before']):
            raise RuntimeError('Loaded image differs from expected observation windows')
        begin=time.perf_counter()
        start=script.exports_sync.start()
        result.update(install_seconds=time.perf_counter()-begin,start_frame=start['frame'],modules=start['modules'])
        result['stopped']=script.exports_sync.stop()
        result['after']=script.exports_sync.verify()
        result['script_errors']=errors
        if errors or any(r['actual']!=r['expected'] for r in result['after']):
            raise RuntimeError('Hook removal did not restore all inspected bytes')
        if result['stopped']['rows'] or result['stopped']['errors'] or result['stopped']['dropped']:
            raise RuntimeError('Unexpected probe activity in unresumed process')
        result['status']='installation-and-restoration-verified'
    except Exception as exc:
        result.update(status='failed',error=str(exc))
    finally:
        # Kill only the process we created; never resume it to clean up.
        if child is not None:
            try:
                child.kill()
                child.wait(timeout=10)
                result['owned_process_terminated']=True
            except psutil.NoSuchProcess:
                result['owned_process_terminated']=True
            except Exception as exc:
                result.update(owned_process_terminated=False,cleanup_error=str(exc),status='failed')
        elif pid is not None:
            try:
                device.kill(pid)
                result['owned_process_terminated']=True
            except Exception as exc:
                result.update(owned_process_terminated=False,cleanup_error=str(exc),status='failed')
        if session is not None:
            try: session.detach()
            except frida.InvalidOperationError: pass
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe',type=Path,default=Path('gamemd.exe'))
    parser.add_argument('--objects',action='store_true')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    result=validate_image(args.exe,args.objects)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ('before','after','modules')},ensure_ascii=False))
    return 0 if result['status']=='installation-and-restoration-verified' else 1


if __name__=='__main__': raise SystemExit(main())
