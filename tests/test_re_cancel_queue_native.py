"""Opt-in copied-code x86 test; no game or natural UI behavior is claimed."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import threading

import pytest

from tools.audit_sync_binary import SHA256
from tools.analyze_re_flight import queue_check_issues, queue_pair_issues
from tools.re_input_queue_transfer import pair_issues


@pytest.mark.skipif(os.environ.get('WAW_RE_NATIVE_TEST')!='1',reason='Explicit native x86 integration opt-in')
def test_real_frida_cancel_join_matches_uninstrumented_queue_results(tmp_path):
    import frida
    root=Path(__file__).resolve().parents[1]
    vcvars=Path('D:/Programs/VisualStudio/VS2022/VC/Auxiliary/Build/vcvars32.bat')
    if os.name!='nt' or not vcvars.exists():pytest.skip('Windows x86 MSVC required')
    assert hashlib.sha256((root/'gamemd.exe').read_bytes()).hexdigest()==SHA256
    source=Path(__file__).with_name('re_cancel_queue_native.c')
    fixture=tmp_path/'cancel-fixture.exe'
    batch=tmp_path/'build.cmd'
    batch.write_text('@echo off\ncall "'+str(vcvars)+'" >nul\nif errorlevel 1 exit /b 1\n'+
        'cl /nologo /MT /O2 /GS- "'+str(source)+'" /Fe:"'+str(fixture)+'" '+
        '/link /MACHINE:X86 /BASE:0x10000000 /FIXED /DYNAMICBASE:NO\n',encoding='utf-8')
    built=subprocess.run(['cmd.exe','/d','/c',str(batch)],cwd=tmp_path,capture_output=True,text=True,timeout=60)
    assert built.returncode==0,built.stdout+built.stderr
    config=dict(productionPoints=[dict(va=0x6ab204,name='cancel-all-queue',queueCheck='cancel'),
        dict(va=0x6ab236,name='cancel-one-queue',queueCheck='cancel'),
        dict(va=0x6ab28f,name='cancel-queue-result',queueResult='cancel'),
        dict(va=0x6ab773,name='produce-buy-queue',queueCheck='produce'),
        dict(va=0x6ab7cc,name='produce-queue-result',queueResult='produce'),
        dict(va=0x6521c9,name='general-event-queue',queueCheck='general',eventStackOffset=4)],
        inputQueueFunctions=[dict(va=0x6521c0,name='general-event-enqueue',queueResult='general')],
        inputQueueTransfers=[dict(va=0x649dfb,after=0x649f4a,bypass=0x649f63,name='outlist-to-dolist-and-buffer')])
    preamble='const CONFIG='+json.dumps(config)+''';
      const hooks=[],rows=[],errors=[];let frozen=false;
      const at=va=>ptr(ARENA).add(va-0x400000),currentFrame=()=>at(0xa8ed84).readU32(),activeEvent=()=>null;
      const callerIdentity=p=>({module:'fixture',rva:p.toString()}),boundedAscii=()=>'';
      const bytes=(p,n)=>Array.from(new Uint8Array(p.readByteArray(n)),v=>v.toString(16).padStart(2,'0')).join('');
      const append=row=>{row.seq=rows.length+1;rows.push(row);};
      const guarded=f=>{try{f();}catch(e){errors.push(String(e));}};
    '''
    javascript=preamble+(root/'tools/re_production_probe.js').read_text(encoding='utf-8')+'''
      rpc.exports={start(){installProduction();return hooks.length;},read(){return {rows,errors};}};
    '''
    proc=subprocess.Popen([str(fixture),str(root/'gamemd.exe')],stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,cwd=tmp_path)
    watchdog=threading.Timer(45,lambda:proc.kill() if proc.poll() is None else None);watchdog.start()
    session=None;script=None
    try:
        baseline=[]
        while True:
            line=proc.stdout.readline().strip()
            assert line,'Fixture exited before READY: '+str(proc.poll())+' '+proc.stderr.read()
            if line.startswith('READY '):arena=int(line.split()[1]);break
            baseline.append(json.loads(line))
        javascript='const ARENA='+str(arena)+';'+javascript
        session=frida.attach(proc.pid);script=session.create_script(javascript);script.load()
        assert script.exports_sync.start()==10
        proc.stdin.write('run\n');proc.stdin.flush()
        instrumented=[]
        while True:
            line=proc.stdout.readline().strip()
            assert line,'Fixture exited during native callbacks: '+str(proc.poll())
            if line=='DONE':break
            instrumented.append(json.loads(line))
        evidence=script.exports_sync.read()
        assert evidence['errors']==[]
        rows=evidence['rows'];checks={r['seq']:r for r in rows if r['kind']=='input-queue-check'}
        results=[r for r in rows if r['kind']=='input-queue-result']
        assert len(baseline)==len(instrumented)==46
        assert len(checks)==len(results)==30
        assert [{k:v for k,v in r.items() if k!='phase'} for r in baseline]==[
                {k:v for k,v in r.items() if k!='phase'} for r in instrumented]
        for row,native in zip(results,[r for r in instrumented if not r.get('transfer')]):
            check=checks[row['queue_check_seq']]
            assert queue_check_issues(check)==[]
            assert queue_pair_issues(check,row)==[]
            assert row['queue_delta_indicates_enqueue']==native['accepted']
            assert row['queue_count_after']==native['after']
            assert row['observation_point']==('general-function-return' if native['entry']==0x6521c0 else
                ('produce' if native['entry']==0x6ab773 else 'cancel')+'-queue-join')
            if native['entry']==0x6521c0:assert row['return_value'] is native['accepted']
        transfer_inputs={r['seq']:r for r in rows if r['kind']=='input-queue-transfer-before'}
        transfer_results=[r for r in rows if r['kind']=='input-queue-transfer-after']
        assert len(transfer_inputs)==len(transfer_results)==16
        for row,native in zip(transfer_results,[r for r in instrumented if r.get('transfer')]):
            assert pair_issues(transfer_inputs[row['before_seq']],row)==[]
            assert row['observation_point']==('loop-exit' if native['destination_full'] else 'dequeue-join')
        output=os.environ.get('WAW_RE_NATIVE_EVIDENCE')
        if output:
            Path(output).write_text(json.dumps(dict(scope='Copied EXE instructions in owned x86 fixture; not game UI/network evidence',
                exe_sha256=SHA256,probe_sha256=hashlib.sha256(javascript.encode()).hexdigest(),
                fixture_source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),relocated_arena=arena,
                baseline=baseline,instrumented=instrumented,probe=evidence),indent=2),encoding='utf-8')
        proc.stdin.write('exit\n');proc.stdin.flush();assert proc.wait(timeout=5)==0
    finally:
        watchdog.cancel()
        if proc.poll() is None:proc.kill();proc.wait(timeout=5)
        if session:session.detach()
