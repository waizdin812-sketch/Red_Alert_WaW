"""Manual x86 hook test on an owned fixture; never starts gamemd.exe."""
import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
import frida
import pefile

C_SOURCE = r'''
#include <stdio.h>
typedef struct { unsigned disabled, i, j, table[250]; } State;
State rng_state = {0,0,1,{1,2,4,8}};
State *scenario = &rng_state;
State temporary_state = {0};
__declspec(naked) void initialize_state(void) {
  __asm {
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    mov eax,[esp+4]
    mov dword ptr [ecx],0
    mov dword ptr [ecx+4],0
    mov dword ptr [ecx+8],1
    mov [ecx+12],eax
    mov dword ptr [ecx+16],2
    mov dword ptr [ecx+20],4
    mov dword ptr [ecx+24],8
    ret 4
  }
}
__declspec(naked) void copy_state(void) {
  __asm {
    mov ecx,253
    rep movsd
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    ret
  }
}
unsigned frame=1, accumulator=0;
unsigned fixture_seed=9;
__declspec(naked) void seed_write(void) {
  __asm {
    mov fixture_seed,eax
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    ret
  }
}
unsigned char event_record[111]={0};
unsigned object_data[420]={0};
__declspec(naked) void power_write(void) {
  __asm {
    mov byte ptr [ecx+660h],0
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    ret
  }
}
__declspec(naked) void power_function(void) {
  __asm {
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    call power_write
    ret
  }
}
unsigned char command_record[111]={1,0,2,1};
unsigned char nested_record[111]={2,0,2,1};
unsigned event_result=0;
unsigned virtual_table[38]={0};
__declspec(naked) void factory_check(void) {
  __asm {
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    ret
  }
}
__declspec(naked) unsigned factory_lookup(void) {
  __asm {
    nop
    nop
    nop
    nop
    nop
    push esi
    push ebp
    lea esi,object_data
    xor ebp,ebp
    call factory_check
    cmp byte ptr [esi+660h],0
    je rejected
    lea eax,object_data
    jmp finished
  rejected:
    xor eax,eax
  finished:
    pop ebp
    pop esi
    ret
  }
}
__declspec(naked) void factory_invoke(void) {
  __asm {
    call factory_lookup
    ret
  }
}
__declspec(naked) void branch_input(void) {
  __asm {
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    ret
  }
}
__declspec(naked) void branch_value(void) {
  __asm {
    test eax,eax
    nop
    nop
    nop
    nop
    nop
    nop
    ret
  }
}
__declspec(naked) void ranged_store(void) {
  __asm {
    mov [eax],esi
    nop
    nop
    nop
    nop
    nop
    nop
    ret
  }
}
__declspec(naked) unsigned ranged_value(void) {
  __asm {
    nop
    nop
    nop
    nop
    nop
    push esi
    mov edx,ecx
    mov eax,[edx+4]
    mov ecx,[edx+8]
    mov esi,[edx+eax*4+12]
    xor esi,[edx+ecx*4+12]
    lea eax,[edx+eax*4+12]
    call ranged_store
    inc dword ptr [edx+4]
    inc dword ptr [edx+8]
    mov eax,esi
    pop esi
    ret 8
  }
}
__declspec(naked) void object_input(void) {
  __asm {
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    ret
  }
}
__declspec(naked) void object_store(void) {
  __asm {
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    ret
  }
}
__declspec(naked) unsigned __fastcall random_value(State *p) {
  __asm {
    nop
    nop
    nop
    nop
    nop
    mov eax, [ecx+4]
    mov edx, [ecx+8]
    mov edx, [ecx+edx*4+12]
    xor edx, [ecx+eax*4+12]
    mov [ecx+eax*4+12], edx
    inc dword ptr [ecx+4]
    inc dword ptr [ecx+8]
    mov eax, edx
    ret
  }
}
unsigned aircraft_data[32]={0};
unsigned char building_type[64]={0};
int fixture_damage=50;
__declspec(naked) void aircraft_damage(void) {
  __asm {
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    cmp dword ptr [esp+8],256
    jne use_ranged
    lea ecx,rng_state
    call random_value
    ret 28
  use_ranged:
    push 100
    push 0
    lea ecx,rng_state
    call ranged_value
    ret 28
  }
}
__declspec(naked) void building_damage(void) {
  __asm {
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    push ebp
    mov ebp,esp
    push dword ptr [ebp+32]
    push dword ptr [ebp+28]
    push dword ptr [ebp+24]
    push dword ptr [ebp+20]
    push dword ptr [ebp+16]
    push dword ptr [ebp+12]
    push dword ptr [ebp+8]
    lea ecx,aircraft_data
    call aircraft_damage
    pop ebp
    ret 28
  }
}
int impact_coords[3]={100,200,30};
__declspec(naked) void area_damage(void) {
  __asm {
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    push 0
    push 1
    push 0
    push 0
    push 0
    push 255
    push offset fixture_damage
    lea ecx,object_data
    call building_damage
    ret 16
  }
}
__declspec(noinline) void __fastcall event_dispatch(unsigned char *e) {
  if (e[0]==1) {
    event_dispatch(nested_record);
  } else {
    virtual_table[37]=(unsigned)factory_lookup;
    object_data[0]=(unsigned)virtual_table;
    object_data[4]=42;
    object_data[27]=1000;
    object_data[0x520/4]=(unsigned)building_type;
    building_type[0x24]='G'; building_type[0x25]='A';
    building_type[0x26]='A'; building_type[0x27]='I';
    building_type[0x28]='R'; building_type[0x29]='C';
    aircraft_data[0]=(unsigned)virtual_table;
    aircraft_data[4]=43;
    aircraft_data[27]=200;
    ((unsigned char*)object_data)[0x660]=1;
    __asm {
      lea ecx,object_data
      call branch_input
      lea ecx,object_data
      call power_function
      call factory_invoke
      push 0
      push 1
      push 0
      push 0
      mov edx,50
      lea ecx,impact_coords
      call area_damage
      mov event_result,eax
      lea ecx,object_data
      call branch_value
    }
  }
}
__declspec(noinline) unsigned crc_value(void) {
  object_data[0]=(unsigned)crc_value;
  object_data[4]=42;
  object_data[39]=100;
  object_data[40]=200;
  object_data[41]=0;
  __asm {
    push esi
    xor esi,esi
    lea eax,object_data
    call object_input
    mov eax,123
    call object_store
    pop esi
  }
  accumulator=123;
  return accumulator;
}
__declspec(naked) void compare_values(void) {
  __asm {
    cmp edx,esi
    nop
    nop
    nop
    nop
    nop
    nop
    ret
  }
}
int main(void) {
  unsigned a,b,c,r,outside;
  printf("%u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u\n", (unsigned)random_value,
    (unsigned)crc_value,(unsigned)compare_values,(unsigned)&frame,
    (unsigned)&scenario,(unsigned)&accumulator,(unsigned)event_record,
    (unsigned)object_input,(unsigned)object_store,(unsigned)ranged_value,(unsigned)ranged_store,(unsigned)event_dispatch,(unsigned)branch_value,(unsigned)branch_input,
    (unsigned)factory_lookup,(unsigned)factory_invoke,(unsigned)factory_check,(unsigned)power_write,(unsigned)power_function,
    (unsigned)initialize_state,(unsigned)copy_state);
  printf("%u %u\n", (unsigned)seed_write, (unsigned)&fixture_seed);
  printf("%u %u\n", (unsigned)building_damage, (unsigned)aircraft_damage);
  printf("%u\n", (unsigned)area_damage);
  fflush(stdout);
  if (getchar()!='g') return 2;
  __asm {
    mov eax,7
    call seed_write
    mov eax,1
    call seed_write
  }
  scenario=0;
  __asm {
    lea ecx,temporary_state
    push fixture_seed
    call initialize_state
  }
  scenario=&rng_state;
  __asm {
    push esi
    push edi
    lea esi,temporary_state
    lea edi,rng_state
    call copy_state
    pop edi
    pop esi
  }
  a=random_value(&rng_state); b=random_value(&rng_state);
  event_dispatch(command_record);
  r=event_result;
  __asm {
    push 0
    push 1
    push 0
    push 0
    push 0
    push 256
    push offset fixture_damage
    lea ecx,object_data
    call building_damage
    mov outside,eax
  }
  c=crc_value();
  event_record[0]=28; event_record[2]=1; event_record[3]=1;
  __asm {
    push esi
    xor eax,eax
    mov edx,123
    mov esi,456
    call compare_values
    pop esi
  }
  printf("RESULT %u %u %u %u %u %u %u\n",a,b,c,rng_state.i,rng_state.j,r,outside);
  fflush(stdout);
  getchar();
  return 0;
}
'''

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vcvars',default='D:/Programs/VisualStudio/VS2022/VC/Auxiliary/Build/vcvars32.bat')
    parser.add_argument('--output',type=Path,help='Save complete owned-fixture evidence and print a compact summary')
    parser.add_argument('--damage',action='store_true',help='exercise optional nested damage hooks')
    args=parser.parse_args()
    probe=Path(__file__).with_name('re_flight_probe.js').read_text(encoding='utf-8')
    with tempfile.TemporaryDirectory(prefix='waw-probe-test-') as directory:
        root=Path(directory)
        (root/'fixture.c').write_text(C_SOURCE,encoding='utf-8')
        batch=root/'build.cmd'
        batch.write_text('@echo off\ncall "'+args.vcvars+'" >nul\nif errorlevel 1 exit /b 1\ncl /nologo /Od /W3 fixture.c /Fe:fixture.exe /link /DYNAMICBASE:NO\n',encoding='utf-8')
        built=subprocess.run(['cmd.exe','/d','/c',str(batch)],cwd=root,capture_output=True,text=True)
        if built.returncode: raise RuntimeError(built.stdout+built.stderr)
        image=pefile.PE(str(root/'fixture.exe'))
        preferred=image.OPTIONAL_HEADER.ImageBase
        process=subprocess.Popen([str(root/'fixture.exe')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        session=None
        try:
            keys=('rng','crc','compare','frame','scenario','accumulator','event','object_input','object_store','ranged','ranged_store','dispatch','branch','branch_input','factory','factory_invoke','factory_check','power_write','power_function','initializer','copy')
            info=dict(zip(keys,map(int,process.stdout.readline().split())))
            info.update(zip(('seed_write','seed_global'),map(int,process.stdout.readline().split())))
            info.update(zip(('building_damage','aircraft_damage'),map(int,process.stdout.readline().split())))
            info['area_damage']=int(process.stdout.readline().strip())
            seed_bytes=image.get_data(info['seed_write']-preferred,5)
            assert seed_bytes==b'\xa3'+info['seed_global'].to_bytes(4,'little'),seed_bytes.hex()
            cfg=dict(module='fixture.exe',preferredBase=preferred,frame=info['frame'],
                seedGlobal=info['seed_global'],seedWrites=[dict(va=info['seed_write'],after=info['seed_write']+5,source='eax',name='fixture-seed-write')],
                rngInitializer=info['initializer'],rngCopies=[dict(va=info['copy'],after=info['copy']+7,name='fixture-state-copy')],
                scenarioGlobal=info['scenario'],randomOffset=0,rngEntry=info['rng'],
                crcEntry=info['crc'],accumulator=info['accumulator'],compare=info['compare'],
                eventBase=info['event'],capacity=100,sites=[],objectIdOffset=0x10,coordinateOffset=0x9c,
                rangedEntry=info['ranged'],rangedStore=info['ranged_store'],eventEntry=info['dispatch'],
                factoryEntry=info['factory'],factoryReturn=info['branch'],factoryCallerReturn=info['factory_invoke']+5,
                factoryCandidateRegister='esi',factoryIndexRegister='ebp',
                writeSites=[dict(va=info['power_write'],after=info['power_write']+7,name='fixture-power-write',
                    pointer='ecx',offset=0x660,value=dict(constant=0),functionEntry=info['power_function'])],
                writerFunctions=[dict(va=info['power_function'],name='fixture-power-function',
                    fields=[dict(name='has_power',offset=0x660,width=1)])],
                factorySites=[dict(va=info['factory_check'],name='power-state-660',
                    left=dict(base='esi',offset=0x660,width=1),right=dict(constant=0),op='eq')],
                branchSites=[dict(va=info['branch'],register='eax',name='fixture-predicate',
                    inputVa=info['branch_input'],
                    nonzeroTarget=info['branch']+2,zeroTarget=info['branch']+3,
                    virtualObjectRegister='ecx',virtualOffset=0x94)],
                objectSites=[{'va':info['object_input'],'collection':'set1','phase':'input','pointer':'eax','index':'esi'},
                             {'va':info['object_store'],'collection':'set1','phase':'store','value':'eax'}])
            info['power_after']=info['power_write']+7
            cfg['damageFunctions']=[dict(va=info[key],name=key) for key in ('building_damage','aircraft_damage')] if args.damage else []
            if args.damage: cfg['damageFunctions'][0]['typePointerOffset']=0x520
            cfg['areaEntry']=info['area_damage'] if args.damage else None
            if args.damage:
                cfg['sites'].append(dict(va=info['area_damage'],bytes=image.get_data(info['area_damage']-preferred,8).hex()))
            for site in cfg['damageFunctions']:
                cfg['sites'].append(dict(va=site['va'],bytes=image.get_data(site['va']-preferred,8).hex()))
            info['copy_after']=info['copy']+7
            for address in (info['seed_write'],info['seed_write']+5):
                cfg['sites'].append({'va':address,'bytes':image.get_data(address-preferred,8).hex()})
            for key in ('initializer','copy','copy_after','rng','crc','compare','object_input','object_store','ranged','ranged_store','dispatch','branch','branch_input','factory','factory_check','power_write','power_after','power_function'):
                cfg['sites'].append({'va':info[key],'bytes':image.get_data(info[key]-preferred,8).hex()})
            session=frida.attach(process.pid)
            script=session.create_script('const CONFIG='+json.dumps(cfg)+';'+probe)
            failures=[]
            script.on('message',lambda msg,data:failures.append(msg) if msg.get('type')=='error' else None)
            script.load()
            inspected=script.exports_sync.inspect()
            assert any(m['name'].lower()=='fixture.exe' for m in inspected['modules'])
            started=script.exports_sync.start()
            process.stdin.write('g')
            process.stdin.flush()
            output=process.stdout.readline().strip()
            batch=script.exports_sync.drain()
            stopped=script.exports_sync.stop()
            assert stopped['freeze_reason']=='mismatch',stopped
            session.detach()
            session=None
            assert output=='RESULT 3 6 123 4 5 12 8',output
            assert not failures,failures
            assert batch['errors']==0 and batch['dropped']==0,batch
            seed_rows=[r for r in batch['rows'] if r['kind'].startswith('seed-write-')]
            assert [r['kind'] for r in seed_rows]==['seed-write-before','seed-write-after']*2,seed_rows
            for index,(old,new) in enumerate(((9,7),(7,1))):
                before,after=seed_rows[index*2:index*2+2]
                assert before['old_value']==old and before['proposed_value']==new,seed_rows
                assert after['actual_value']==new and after['before_seq']==before['seq'],seed_rows
                assert after['thread']==before['thread'],seed_rows
            initialization=[r for r in batch['rows'] if not r['kind'].startswith('seed-write-')][:4]
            assert [r['kind'] for r in initialization]==['rng-init-before','rng-init-after','rng-copy-before','rng-copy-after'],initialization
            ib,ia,cb,ca=initialization
            assert ib['seed']==1 and not ib['is_scenario_at_entry'],ib
            assert ia['before_seq']==ib['seq'] and not ia['is_scenario_at_return'],ia
            assert cb['source_pointer']==ia['pointer'] and ca['before_seq']==cb['seq'],initialization
            assert ia['table']==cb['table']==ca['table']==[1,2,4,8]+[0]*246,initialization
            snapshots=[r for r in batch['rows'] if r['kind']=='rng-state']
            assert len(snapshots)==1,snapshots
            initial=snapshots[0]
            assert initial['reason']=='first-observed-use' and initial['epoch']==1,initial
            assert initial['i']==0 and initial['j']==1 and initial['disabled']==0,initial
            assert initial['table']==[1,2,4,8]+[0]*246,initial
            for row in batch['rows']:
                if row['kind']=='rng':
                    assert row['state_seq']==initial['seq'] and row['state_epoch']==initial['epoch'],row
            # Retain original event checks without hiding the snapshot in output.
            complete_batch=batch
            damage_rows=[r for r in batch['rows'] if r['kind'].startswith('damage-')]
            area_rows=[r for r in batch['rows'] if r['kind'].startswith('area-')]
            if args.damage:
                assert [r['kind'] for r in area_rows]==['area-enter','area-leave'],area_rows
                area_enter,area_leave=area_rows
                assert area_enter['parent_area_seq'] is None and area_enter['damage_seq'] is None,area_rows
                assert area_enter['inputs']['coordinates']==[100,200,30] and area_enter['inputs']['damage']==50,area_rows
                assert area_enter['inputs']['affects_tiberium'] and area_enter['inputs']['source_pointer']=='0x0',area_rows
                assert area_leave['area_seq']==area_enter['seq'] and area_leave['result']==12,area_rows
                assert [r['kind'] for r in damage_rows]==['damage-enter','damage-enter','damage-leave','damage-leave']*2,damage_rows
                outer,inner,inner_return,outer_return=damage_rows[:4]
                assert outer['parent_damage_seq'] is None and inner['parent_damage_seq']==outer['seq'],damage_rows
                assert inner_return['damage_seq']==inner['seq'] and outer_return['damage_seq']==outer['seq'],damage_rows
                assert [r['object']['candidate_id'] for r in (outer,inner)]==[42,43],damage_rows
                assert [r['object']['health'] for r in (outer,inner)]==[1000,200],damage_rows
                assert outer['object']['type_id_candidate']=='GAAIRC',damage_rows
                assert all(r['inputs']['damage']==50 and r['inputs']['distance']==255 and r['inputs']['prevent_passenger_escape'] for r in (outer,inner)),damage_rows
                assert all(r['result']==12 for r in (inner_return,outer_return)),damage_rows
                direct_outer,direct_inner,direct_leave,direct_outer_leave=damage_rows[4:]
                assert direct_outer['parent_damage_seq'] is None and direct_outer['event_seq'] is None,damage_rows
                assert direct_inner['parent_damage_seq']==direct_outer['seq'],damage_rows
                assert direct_leave['damage_seq']==direct_inner['seq'] and direct_outer_leave['damage_seq']==direct_outer['seq'],damage_rows
                assert direct_leave['result']==direct_outer_leave['result']==8,damage_rows
                for row in batch['rows']:
                    if row['kind'] in ('damage-enter','damage-leave','rng','rng-range-result'):
                        expected_area=area_enter['seq'] if area_enter['seq']<row['seq']<area_leave['seq'] else None
                        assert row['area_seq']==expected_area,row
                    if row['kind'] in ('rng','rng-range-result'):
                        expected=inner['seq'] if row.get('mode')=='ranged-step' or row['kind']=='rng-range-result' else None
                        if direct_inner['seq']<row['seq']<direct_leave['seq']: expected=direct_inner['seq']
                        assert row['damage_seq']==expected,row
            else:
                assert not damage_rows,damage_rows
                assert not area_rows,area_rows
            batch=dict(batch,rows=[r for r in batch['rows'] if not r['kind'].startswith(('damage-','area-'))])
            batch=dict(batch,rows=[r for r in batch['rows'] if r['kind'] not in ('seed-write-before','seed-write-after','rng-state','rng-init-before','rng-init-after','rng-copy-before','rng-copy-after')])
            assert [r['kind'] for r in batch['rows']]==['rng','rng','event-enter','event-enter','event-call-input','writer-enter','field-write-before','field-write-after','writer-leave','factory-enter','factory-check','factory-leave','rng','rng-range-result','event-branch','event-leave','event-leave','rng','object-input','object-contribution','crc','mismatch'],batch
            assert [r['result'] for r in batch['rows'][:2]]==[3,6],batch
            input_row=batch['rows'][4]
            entry,before,after,leave=batch['rows'][5:9]
            assert entry['fields']['has_power']==1,batch
            assert before['writer_seq']==entry['seq']==leave['writer_seq'],batch
            assert before['caller']==entry['caller'],batch
            assert leave['observed_writes']==1 and leave['has_power']==0,batch
            assert before['old_value']==1 and before['proposed_value']==0,batch
            assert after['actual_value']==0 and after['before_seq']==before['seq'],batch
            factory_rows=[r for r in batch['rows'] if r['kind'].startswith('factory-')]
            assert factory_rows[0]['input_seq']==input_row['seq'],batch
            assert factory_rows[1]['factory_seq']==factory_rows[0]['seq']==factory_rows[2]['factory_seq'],batch
            assert factory_rows[1]['candidate_id']==42 and factory_rows[1]['rejects_candidate'],batch
            assert factory_rows[1]['left']==0 and factory_rows[1]['right']==0,batch
            assert factory_rows[1]['pointer']==after['pointer'],batch
            assert not factory_rows[2]['found'] and factory_rows[2]['candidate_id'] is None,batch
            rows=[r for r in batch['rows'] if r['kind']!='event-call-input' and not r['kind'].startswith(('factory-','field-write-','writer-'))]
            assert rows[6]['input_seq']==input_row['seq'],batch
            assert rows[4]['mode']=='ranged-step' and rows[4]['result']==12,batch
            assert rows[4]['low']==0 and rows[4]['high']==100,batch
            assert rows[2]['parent_event_seq'] is None and rows[3]['parent_event_seq']==rows[2]['seq'],batch
            assert rows[4]['event_seq']==rows[3]['seq']==rows[5]['event_seq']==rows[6]['event_seq']==rows[7]['event_seq'],batch
            assert rows[6]['value']==12 and rows[6]['predicate_nonzero'],batch
            assert rows[6]['virtual_method']['rva']==hex(info['factory']-preferred),batch
            assert rows[8]['event_seq']==rows[2]['seq'],batch
            assert rows[0]['event_seq'] is None and rows[9]['event_seq'] is None,batch
            assert len(rows[2]['payload_hex'])==208,batch
            assert rows[10]['coordinates']==[100,200,0],batch
            assert rows[11]['contribution']==123,batch
            assert rows[11]['object_id']==42,batch
            assert rows[11]['input_seq']==rows[10]['seq'],batch
            assert batch['frozen'],batch
            assert batch['freeze_reason']=='mismatch',batch
            # Feed actual emitted rows into the same offline pairing logic.
            from collections import defaultdict
            if __package__:
                from .re_rng_evidence import validate_initialization, initialization_origin
            else:
                from re_rng_evidence import validate_initialization, initialization_origin
            frames=defaultdict(lambda:defaultdict(list))
            for row in complete_batch['rows']: frames[row['frame']][row['kind']].append(row)
            assert validate_initialization(frames)==[]
            if __package__:
                from .re_damage_evidence import DamageLinks, damage_context
            else:
                from re_damage_evidence import DamageLinks, damage_context
            damage_links=DamageLinks(args.damage,args.damage)
            for row in complete_batch['rows']: damage_links.consume(row)
            assert damage_links.finish('mismatch-frozen')==[],damage_links.issues
            if __package__:
                from .analyze_re_flight import load_case
            else:
                from analyze_re_flight import load_case
            capture=root/'capture'
            capture.mkdir()
            (capture/'manifest.json').write_text(json.dumps(dict(profile='fixture',rows=len(complete_batch['rows']),
                last_seq=complete_batch['seq'],status='mismatch-frozen',damage_capture=args.damage,area_capture=args.damage)),encoding='utf-8')
            (capture/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in complete_batch['rows']),encoding='utf-8')
            loaded=load_case(capture)
            assert loaded[3]==[],loaded[3]
            if args.damage:
                damage_rng=next(r for r in complete_batch['rows'] if r['kind']=='rng' and r.get('mode')=='ranged-step')
                chain=damage_context(({},frames),damage_rng)['chain']
                assert len(chain)==2 and all(r['area_context']['chain'][0]['seq']==area_enter['seq'] for r in chain)
            origin=initialization_origin(({},frames),initial)
            assert origin['copy_confirmed'] and origin['initializer_matches_copy_source'] and origin['matches_first_use'],origin
            assert origin['initializer']['seed']==1 and not origin['initializer']['is_scenario_at_entry'],origin
            result={'status':'passed','target':'owned synthetic x86 fixture',
                    'probe_sha256':hashlib.sha256(probe.encode()).hexdigest(),
                    'fixture_sha256':hashlib.sha256((root/'fixture.exe').read_bytes()).hexdigest(),
                    'function_results':output,'events':complete_batch,'seed_write_pairs':len(seed_rows)//2,
                    'damage_enabled':args.damage,'damage_call_pairs':len(damage_rows)//2,
                    'area_call_pairs':len(area_rows)//2,
                    'initialization_origin':origin,'start_frame':started['frame']}
            if args.output:
                args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
                print(json.dumps(dict(status=result['status'],rows=len(complete_batch['rows']),
                    dropped=complete_batch['dropped'],errors=complete_batch['errors'],output=str(args.output),
                    initialization_origin=origin)))
            else: print(json.dumps(result))
        finally:
            if session is not None: session.detach()
            process.kill()
            process.wait(timeout=5)
            process.stdin.close()
            process.stdout.close()
            image.close()

if __name__=='__main__': main()
