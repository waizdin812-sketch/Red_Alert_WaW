"""Execute exact invulnerability instruction slices with explicit synthetic state.

No game launch or EXE write. Rendering/ReceiveDamage callbacks are recorded
stubs where declared; tests do not establish naturally reachable gameplay.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path
import pefile
import unicorn
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_ESP, UC_X86_REG_EIP
from export_infantry_pe_evidence import EXPECTED_SHA256

OBJ, TYPE, VTAB, RULES, WH, DAMAGE = [0x20000000+i*0x2000 for i in range(6)]
STUB, STACK, STOP = 0x21000000, 0x30000000, 0x21000F00

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists(): parser.error('Refusing overwrite')
    raw=Path('gamemd.exe').read_bytes()
    digest=hashlib.sha256(raw).hexdigest()
    assert digest==EXPECTED_SHA256
    pe=pefile.PE(data=raw,fast_load=True)
    image=pe.get_memory_mapped_image()
    base=pe.OPTIONAL_HEADER.ImageBase
    pack=lambda x:struct.pack('<I',x&0xffffffff)
    rows=[]

    def setup():
        uc=unicorn.Uc(unicorn.UC_ARCH_X86,unicorn.UC_MODE_32)
        uc.mem_map(base,(max(len(image),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095)
        uc.mem_write(base,image)
        uc.mem_map(OBJ,0x10000); uc.mem_map(STUB,0x1000); uc.mem_map(STACK,0x10000)
        w=lambda a,x:uc.mem_write(a,pack(x))
        r=lambda a:struct.unpack('<I',bytes(uc.mem_read(a,4)))[0]
        w(OBJ,VTAB);w(OBJ+0x6c0,TYPE);w(TYPE+0xa0,125)
        w(VTAB+0x160,0x41bf40);w(VTAB+0x16c,STUB)
        w(0x8871e0,RULES);w(RULES+0xfa8,WH)
        w(OBJ+0x18c,100);w(OBJ+0x194,60);w(OBJ+0x1c4,0);w(OBJ+0x6c,100)
        w(0xa8ed84,110);w(OBJ+0x9c,256);w(OBJ+0xa0,512);w(OBJ+0xa4,0)
        return uc,w,r

    def direct(name,entry,arguments,expected):
        uc,w,r=setup();sp=STACK+0x8000
        for i,arg in enumerate([STOP]+arguments):w(sp+i*4,arg)
        uc.reg_write(UC_X86_REG_ESP,sp);uc.reg_write(UC_X86_REG_ECX,OBJ)
        trace=[];captured=[]
        def hook(engine,address,size,unused):
            trace.append(address)
            if address==STUB:
                s=engine.reg_read(UC_X86_REG_ESP)
                aa=[r(s+4+i*4) for i in range(7)]
                captured.append({'damage':r(aa[0]),'distance':aa[1],'warhead':hex(aa[2]),
                                 'attacker':hex(aa[3]),'ignore_defenses':aa[4],
                                 'prevent_escape':aa[5],'source_house':hex(aa[6])})
                engine.reg_write(UC_X86_REG_EAX,0)
                engine.reg_write(UC_X86_REG_ESP,s+32);engine.reg_write(UC_X86_REG_EIP,r(s))
        uc.hook_add(unicorn.UC_HOOK_CODE,hook)
        uc.emu_start(entry,STOP,count=1000)
        assert uc.reg_read(UC_X86_REG_EIP)==STOP
        actual={'timer_start':r(OBJ+0x18c),'timer_duration':r(OBJ+0x194),
                'force_shield':r(OBJ+0x1c4),'captured_damage':captured}
        for key,value in expected.items():assert actual[key]==value,(name,key,actual)
        rows.append({'name':name,'entry':hex(entry),'arguments':arguments,'actual':actual,
                     'passed':True,'stubs':['ReceiveDamage capture only; damage body not executed'] if captured else [],
                     'executed_addresses':list(map(hex,trace))})

    for force in (0,1):
        direct(f'generic_timer_force_{force}',0x70e2b0,[240,0x22222222,force],
               {'timer_start':110,'timer_duration':240,'force_shield':force})
        direct(f'infantry_application_force_{force}',0x522600,[240,0x22222222,force],
               {'timer_start':100,'timer_duration':60,'force_shield':0,
                'captured_damage':[{'damage':125,'distance':0,'warhead':hex(WH),'attacker':'0x0',
                                    'ignore_defenses':1,'prevent_escape':0,'source_house':'0x22222222'}]})

    def damage_case(name,damage=20,force=0,now=110,ignore=0,start=100,duration=60,expect_block=True):
        uc,w,r=setup();frame=STACK+0x7000
        w(OBJ+0x18c,start);w(OBJ+0x194,duration);w(OBJ+0x1c4,force);w(0xa8ed84,now)
        w(DAMAGE,damage);w(frame+0xd8,ignore);w(frame+0xd0,WH)
        uc.mem_write(frame+0x13,bytes([int(damage<0)]))
        # Synthetic frame matching the already-established 0x701900 prologue.
        w(frame+0xc4,STOP)
        uc.reg_write(UC_X86_REG_ESP,frame);uc.reg_write(UC_X86_REG_ESI,OBJ)
        uc.reg_write(UC_X86_REG_EBX,DAMAGE)
        trace=[];effects=[]
        def hook(engine,address,size,unused):
            trace.append(address)
            if address==0x701aad:engine.emu_stop()
            if address==0x48a620:
                s=engine.reg_read(UC_X86_REG_ESP)
                effects.append({'strength_arg':engine.reg_read(UC_X86_REG_ECX),
                                'warhead':hex(engine.reg_read(UC_X86_REG_EDX)),
                                'coords':[r(s+4+i*4) for i in range(3)],
                                'force_effect':r(s+16),'effect_flags':r(s+20)})
                engine.reg_write(UC_X86_REG_EAX,0);engine.reg_write(UC_X86_REG_ESP,s+24)
                engine.reg_write(UC_X86_REG_EIP,r(s))
        uc.hook_add(unicorn.UC_HOOK_CODE,hook)
        uc.emu_start(0x701a3b,STOP,count=1000)
        stop=uc.reg_read(UC_X86_REG_EIP)
        assert stop in (STOP,0x701aad)
        blocked=stop==STOP
        assert blocked==expect_block,(name,hex(stop))
        assert r(DAMAGE)==(0 if blocked else damage&0xffffffff)
        assert r(OBJ+0x18c)==start&0xffffffff and r(OBJ+0x194)==duration
        assert r(OBJ+0x6c)==100
        if blocked:assert effects[0]['effect_flags']==(6 if force==1 else 1)
        else:assert not effects
        rows.append({'name':name,'entry':'0x701a3b','inputs':{'damage':damage,'force':force,'now':now,
                    'ignore_defenses':ignore,'timer_start':start,'timer_duration':duration},
                    'blocked':blocked,'damage_after':r(DAMAGE),'timer_after':[r(OBJ+0x18c),r(OBJ+0x194)],
                    'health_after':r(OBJ+0x6c),'effect_calls':effects,'passed':True,
                    'stubs':['0x48A620 effect capture; rendering/allocator not executed'],
                    'executed_addresses':list(map(hex,trace))})

    damage_case('iron_hit_20')
    damage_case('force_hit_20',force=1)
    damage_case('force_large_hit',force=1,damage=50000)
    damage_case('force_flag_other',force=2)
    damage_case('ignore_defenses_bypasses',force=1,ignore=1,expect_block=False)
    damage_case('healing_bypasses',damage=-20,expect_block=False)
    damage_case('last_tick_still_blocks',now=159)
    damage_case('expired_does_not_block',now=160,expect_block=False)
    damage_case('zero_duration_does_not_block',duration=0,expect_block=False)
    damage_case('stopped_timer_positive_blocks',start=-1,duration=10)

    out={'schema':'infantry-shield-followup-emulation-v1','binary_sha256':digest,
         'unicorn_version':unicorn.__version__,'passed':len(rows),'failed':0,'cases':rows,
         'limitations':['Damage test enters 0x701A3B with constructed prologue frame; earlier armor/extension transformations are not executed.',
                        'Unblocked test stops before remaining damage logic; does not assert final damage or death.',
                        'Infantry application captures ReceiveDamage arguments; does not assert death.',
                        'No game execution, EXE patch, save/load, multiplayer, or naturally reachable timer setup proof.']}
    with args.output.open('x',encoding='utf-8') as f:json.dump(out,f,ensure_ascii=False,indent=2)
    print(json.dumps({'output':str(args.output),'passed':len(rows),'failed':0}))

if __name__=='__main__':main()
