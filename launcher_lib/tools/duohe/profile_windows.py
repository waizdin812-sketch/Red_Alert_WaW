"""External Windows sampler for the audited x86 gamemd.exe.

Usage: python tools/duohe/profile_windows.py --pid 1234 --seconds 20
Run from Windows with either x86 or x64 Python. Captures thread CPU deltas,
sampled EIP addresses and loaded modules. Does not patch
instructions or inject a DLL. Brief thread suspension DOES perturb timing;
use a local diagnostic match, not a performance claim from a network match.
"""
from __future__ import annotations
import argparse
from collections import Counter
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
import os
from pathlib import Path
import signal
import time

HERE = Path(__file__).resolve().parent
EXPECTED_SHA256 = '6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5'


class ThreadEntry(C.Structure):
    _fields_ = [('size',W.DWORD),('usage',W.DWORD),('tid',W.DWORD),('pid',W.DWORD),
                ('base_priority',W.LONG),('delta_priority',W.LONG),('flags',W.DWORD)]


class ModuleEntry(C.Structure):
    _fields_ = [('size',W.DWORD),('module_id',W.DWORD),('pid',W.DWORD),
                ('global_usage',W.DWORD),('process_usage',W.DWORD),
                ('base',C.c_void_p),('image_size',W.DWORD),('module',W.HMODULE),
                ('name',W.WCHAR*256),('path',W.WCHAR*260)]


class FloatSave(C.Structure):
    _fields_ = [(name,C.c_uint32) for name in ('control','status','tag','error_offset',
                 'error_selector','data_offset','data_selector')] + [('registers',C.c_ubyte*80),('cr0',C.c_uint32)]


class Context32(C.Structure):
    _fields_ = [('flags',C.c_uint32)] + [(name,C.c_uint32) for name in ('dr0','dr1','dr2','dr3','dr6','dr7')] + [
        ('floating',FloatSave)] + [(name,C.c_uint32) for name in (
        'gs','fs','es','ds','edi','esi','ebx','edx','ecx','eax','ebp','eip','cs','eflags','esp','ss')] + [
        ('extended',C.c_ubyte*512)]


def summarize(samples, modules):
    counts = Counter()
    for sample in samples:
        ip = sample['eip']
        module = next((m for m in modules if m['base'] <= ip < m['base']+m['size']), None)
        name = module['name'] if module else '<unmapped>'
        rva = ip-module['base'] if module else ip
        counts[(sample['tid'],name,rva//256*256)] += 1
    return [{'tid':tid,'module':name,'rva_page':hex(rva),'samples':n}
            for (tid,name,rva),n in counts.most_common()]


def run(pid, seconds, interval_ms):
    if os.name != 'nt':
        raise RuntimeError('Windows runtime required; static audits and tests run on Linux.')
    k=C.WinDLL('kernel32',use_last_error=True)
    def bind(name,restype,argtypes):
        f=getattr(k,name);f.restype=restype;f.argtypes=argtypes;return f
    snapshot=bind('CreateToolhelp32Snapshot',W.HANDLE,[W.DWORD,W.DWORD])
    close=bind('CloseHandle',W.BOOL,[W.HANDLE])
    first=bind('Thread32First',W.BOOL,[W.HANDLE,C.POINTER(ThreadEntry)])
    nxt=bind('Thread32Next',W.BOOL,[W.HANDLE,C.POINTER(ThreadEntry)])
    mf=bind('Module32FirstW',W.BOOL,[W.HANDLE,C.POINTER(ModuleEntry)])
    mn=bind('Module32NextW',W.BOOL,[W.HANDLE,C.POINTER(ModuleEntry)])
    op=bind('OpenProcess',W.HANDLE,[W.DWORD,W.BOOL,W.DWORD])
    ot=bind('OpenThread',W.HANDLE,[W.DWORD,W.BOOL,W.DWORD])
    suspend=bind('SuspendThread',W.DWORD,[W.HANDLE])
    resume=bind('ResumeThread',W.DWORD,[W.HANDLE])
    context=bind('Wow64GetThreadContext' if C.sizeof(C.c_void_p)==8 else 'GetThreadContext',W.BOOL,[W.HANDLE,C.POINTER(Context32)])
    times=bind('GetThreadTimes',W.BOOL,[W.HANDLE]+[C.POINTER(W.FILETIME)]*4)
    query=bind('QueryFullProcessImageNameW',W.BOOL,[W.HANDLE,W.DWORD,W.LPWSTR,C.POINTER(W.DWORD)])
    invalid=C.c_void_p(-1).value
    process=op(0x1000|0x10,False,pid)
    if not process:raise C.WinError(C.get_last_error())
    handles={};samples=[];errors=Counter();module_rows=[];cpu_rows=[];stopping=False
    def stop(signum,frame):
        nonlocal stopping
        stopping=True  # defer interruption until sampled thread has resumed
    previous=signal.signal(signal.SIGINT,stop)
    start=time.perf_counter()
    try:
        size=W.DWORD(32768);name=C.create_unicode_buffer(size.value)
        if not query(process,0,name,C.byref(size)):raise C.WinError(C.get_last_error())
        exe=Path(name.value)
        digest=hashlib.sha256(exe.read_bytes()).hexdigest()
        if exe.name.lower()!='gamemd.exe' or digest!=EXPECTED_SHA256:
            raise RuntimeError('Executable identity differs; re-audit before profiling.')
        snap=snapshot(0x8|0x10,pid)
        if snap==invalid:raise C.WinError(C.get_last_error())
        try:
            m=ModuleEntry();m.size=C.sizeof(m);ok=mf(snap,C.byref(m))
            while ok:
                module_rows.append({'name':m.name,'path':m.path,'base':m.base,'size':m.image_size})
                ok=mn(snap,C.byref(m))
        finally:close(snap)
        exe_module=next(m for m in module_rows if m['name'].lower()=='gamemd.exe')
        if exe_module['base']!=0x400000:raise RuntimeError('Unexpected image base.')
        snap=snapshot(4,0)
        if snap==invalid:raise C.WinError(C.get_last_error())
        try:
            t=ThreadEntry();t.size=C.sizeof(t);ok=first(snap,C.byref(t))
            while ok:
                if t.pid==pid:
                    h=ot(0x2|0x8|0x40,False,t.tid)
                    if h:handles[t.tid]=h
                    else:errors['open_thread_failed']+=1
                ok=nxt(snap,C.byref(t))
        finally:close(snap)
        if not handles:raise RuntimeError('No accessible game threads.')
        def cpu_time(h):
            a,b,c,d=(W.FILETIME() for _ in range(4))
            if not times(h,C.byref(a),C.byref(b),C.byref(c),C.byref(d)):return None
            return ((c.dwHighDateTime<<32)|c.dwLowDateTime)+((d.dwHighDateTime<<32)|d.dwLowDateTime)
        initial={tid:cpu_time(h) for tid,h in handles.items()}
        while time.perf_counter()-start<seconds and not stopping:
            tick=time.perf_counter()
            for tid,h in handles.items():
                ctx=Context32();ctx.flags=0x10001
                before=time.perf_counter_ns()
                count=suspend(h)
                if count==0xffffffff:
                    errors['suspend_failed']+=1;continue
                try:
                    valid=bool(context(h,C.byref(ctx)))
                finally:
                    resumed=resume(h)
                if resumed==0xffffffff:
                    # Keep reporting the failure; do not silently leave a stopped thread.
                    errors['resume_failed']+=1
                    if resume(h)==0xffffffff:raise RuntimeError('ResumeThread failed twice.')
                if valid:
                    samples.append({'tid':tid,'eip':ctx.eip,'elapsed_ns':time.perf_counter_ns()-before,
                                    'time_s':tick-start})
                else:errors['context_failed']+=1
            elapsed=time.perf_counter()-tick
            time.sleep(max(0,interval_ms/1000-elapsed))
        duration=time.perf_counter()-start
        for tid,h in handles.items():
            final=cpu_time(h);begin=initial[tid]
            if final is not None and begin is not None:
                cpu_rows.append({'tid':tid,'cpu_seconds':(final-begin)/1e7,
                                 'one_core_percent':100*(final-begin)/1e7/duration})
        return {'kind':'external-sampling-profile','pid':pid,'exe_sha256':digest,
                'duration_seconds':duration,'interval_ms':interval_ms,'modules':module_rows,
                'thread_cpu':cpu_rows,'errors':dict(errors),'samples':samples,
                'hot_pages':summarize(samples,module_rows),
                'limits':['Suspension changes scheduling; samples are not a speed benchmark.',
                          'Samples include waiting threads; interpret alongside thread CPU time.',
                          'Threads and modules are enumerated at start only.',
                          'No call stack or per-frame cost attribution; no multiplayer equivalence proof.']}
    finally:
        signal.signal(signal.SIGINT,previous)
        for h in handles.values():close(h)
        close(process)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pid',type=int,required=True)
    p.add_argument('--seconds',type=float,default=20)
    p.add_argument('--interval-ms',type=float,default=10)
    a=p.parse_args()
    if not 0<a.seconds<=60 or not 1<=a.interval_ms<=1000:p.error('seconds: (0,60]; interval-ms: [1,1000]')
    result=run(a.pid,a.seconds,a.interval_ms)
    folder=HERE/'profiles';folder.mkdir(exist_ok=True)
    path=folder/f'profile-{a.pid}-{time.time_ns()}.json'
    path.write_text(json.dumps(result,indent=2)+'\n')
    print(path)
    print(json.dumps({'thread_cpu':result['thread_cpu'],'hot_pages':result['hot_pages'][:20]},indent=2))

if __name__=='__main__':main()
