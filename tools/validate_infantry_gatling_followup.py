"""Current PE Gatling helpers with the ACTUAL Infantry vtable in isolated Unicorn.

Synthetic object/type/weapon/target state; audio calls alone are stubbed.
This does not execute a game update scheduler, load an INI, or validate gameplay.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import struct
from pathlib import Path
import pefile
import unicorn
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EIP, UC_X86_REG_ESP
from export_infantry_pe_evidence import EXPECTED_SHA256

OBJ, TYPE, EXT, TARGET, TARGET_VTABLE = 0x20000000, 0x20002000, 0x20005000, 0x20006000, 0x20007000
WEAPONS, PROJECTILE, STUB, STACK, STOP = 0x20008000, 0x2000F000, 0x20011000, 0x30000000, 0x3000F000

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        p.error('Refusing to overwrite evidence')
    raw = Path('gamemd.exe').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != EXPECTED_SHA256:
        raise ValueError('Unexpected EXE identity')
    pe = pefile.PE(data=raw, fast_load=True)
    base, mapped = pe.OPTIONAL_HEADER.ImageBase, pe.get_memory_mapped_image()
    cases = []
    def run(name, entry, stage, value, expected, frames=1, elite=False, cyclic=False, air=False, special=False, sequence=0, flag82=False, alternate=-1):
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        u.mem_map(base, (max(len(mapped), pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095)
        u.mem_write(base, mapped)
        u.mem_map(OBJ, 0x20000)
        u.mem_map(STACK, 0x10000)
        def w(addr, val): u.mem_write(addr, struct.pack('<I', val&0xffffffff))
        def r(addr): return struct.unpack('<i', bytes(u.mem_read(addr,4)))[0]
        w(OBJ, 0x7EB058)
        w(OBJ+0x6C0, TYPE)
        w(OBJ+0x6C4, sequence)
        u.mem_write(OBJ+0x82, bytes([flag82]))
        w(OBJ+0x140, stage)
        w(OBJ+0x144, value)
        u.mem_write(OBJ+0x150, struct.pack('<f', 3.0 if elite else 0.0))
        u.mem_write(TYPE+0xCD5, b'\x01')
        u.mem_write(TYPE+0x6AC, bytes([special]))
        w(TYPE+0x6A8, 7)
        w(TYPE+0xD50, alternate)
        w(TYPE+0xCD8, 3)
        for i, threshold in enumerate((5,40,400)):
            w(TYPE+0xCDC+4*i, threshold)
            w(TYPE+0xCF4+4*i, threshold//2)
        w(TYPE+0xD0C, 1)
        w(TYPE+0xD10, 10)
        w(TYPE+0xA90, EXT)
        u.mem_write(EXT+0xEB, bytes([cyclic]))
        for rank_base, weapon_base in ((0x898, WEAPONS), (0xA94, WEAPONS+0x3000)):
            for slot in range(12):
                address = weapon_base+0x300*slot
                w(TYPE+rank_base+28*slot, address)
                w(address+0xA0, PROJECTILE)
                w(address+0xCC, 0)  # no random sound choice; audio controller calls separately stubbed
        u.mem_write(PROJECTILE+0x2A4, b'\x01')
        w(TARGET, TARGET_VTABLE)
        u.mem_write(TARGET+0x14, b'\x01')
        w(TARGET_VTABLE+0x54, STUB)
        u.mem_write(STUB, b'\xb8'+struct.pack('<I',int(air))+b'\xc3')
        sp = STACK+0x8000
        arg = TARGET if entry == 0x5218E0 else frames
        w(sp, STOP); w(sp+4, arg)
        u.reg_write(UC_X86_REG_ESP, sp)
        u.reg_write(UC_X86_REG_ECX, OBJ)
        trace, stubs = [], []
        def hook(engine, address, size, _):
            trace.append(address)
            if address in (0x405D40, 0x406060):
                stubs.append({'address':hex(address),'reason':'synthetic no-op audio controller'})
                esp=engine.reg_read(UC_X86_REG_ESP)
                ret=struct.unpack('<I',bytes(engine.mem_read(esp,4)))[0]
                engine.reg_write(UC_X86_REG_EAX,0)
                engine.reg_write(UC_X86_REG_ESP,esp+4)
                engine.reg_write(UC_X86_REG_EIP,ret)
            if address == STUB:
                stubs.append({'address':hex(address),'reason':'synthetic target virtual +0x54 predicate','return':int(air)})
        u.hook_add(UC_HOOK_CODE,hook)
        u.emu_start(entry, STOP, timeout=1_000_000, count=4000)
        actual = {'stage':r(OBJ+0x140),'value':r(OBJ+0x144)}
        if entry==0x5218E0: actual['weapon_index']=u.reg_read(UC_X86_REG_EAX)
        if any(actual[k]!=v for k,v in expected.items()):
            raise AssertionError((name,actual,expected))
        if u.reg_read(UC_X86_REG_EIP)!=STOP or u.reg_read(UC_X86_REG_ESP)!=sp+8:
            raise AssertionError('Execution did not return with expected stack')
        cases.append({'name':name,'entry':hex(entry),'state':{'stage':stage,'value':value,'frames':frames,'elite':elite,'cyclic':cyclic,'air':air,'special':special,'sequence':sequence,'flag82':flag82,'alternate':alternate},'actual':actual,'expected':expected,'passed':True,'stub_calls':stubs,'trace':[hex(x) for x in trace]})
    for elite in (False,True):
        for stage in range(3):
            for air in (False,True):
                run(f'select_stage_{stage}_air_{air}_elite_{elite}',0x5218E0,stage,99,{'stage':stage,'value':99,'weapon_index':stage*2+int(air)},elite=elite,air=air)
    run('special_deployed_selection_bypasses_gatling',0x5218E0,2,99,{'weapon_index':7,'stage':2,'value':99},special=True,sequence=28)
    run('special_standing_selection_bypasses_gatling',0x5218E0,2,99,{'weapon_index':0,'stage':2,'value':99},special=True,sequence=0)
    for enabled in (False, True):
        for sequence in (3, 27, 28, 29, 30, 31):
            for air in (False, True):
                selected = (7 if 27 <= sequence <= 30 else 0) if enabled else 4 + int(air)
                run(f'deploy_priority_enabled_{enabled}_seq_{sequence}_air_{air}',0x5218E0,2,99,
                    {'weapon_index':selected,'stage':2,'value':99},special=enabled,sequence=sequence,air=air)
    for alternate in (-1, 9):
        run(f'flag82_priority_alternate_{alternate}',0x5218E0,2,99,
            {'weapon_index':max(0,alternate),'stage':2,'value':99},special=True,sequence=28,flag82=True,alternate=alternate)
    for name,stage,value,expected,elite,cyclic in [
        ('rise_reaches_threshold_no_stage_yet',0,4,(0,5),False,False),
        ('rise_previous_value_at_threshold',0,5,(1,6),False,False),
        ('rise_second_threshold',1,40,(2,41),False,False),
        ('rise_elite_threshold',0,2,(1,3),True,False),
        ('rise_saturated_noncyclic',2,400,(2,400),False,False),
        ('rise_saturated_cyclic',2,400,(0,0),False,True)]:
        run(name,0x70DE70,stage,value,{'stage':expected[0],'value':expected[1]},elite=elite,cyclic=cyclic)
    for name,stage,value,frames,expected in [
        ('decay_one_stage',2,40,1,(1,30)),
        ('decay_zero_frame_resets_value',2,40,0,(1,0)),
        ('decay_zero_value_only_one_stage',2,1,1,(1,0)),
        ('decay_stays_zero',0,0,1,(0,0)),
        ('decay_equal_boundary_stays_stage',1,15,1,(1,5))]:
        run(name,0x70E000,stage,value,{'stage':expected[0],'value':expected[1]},frames=frames)
    result={'schema':'infantry-gatling-followup-emulation-v1','binary_sha256':digest,'unicorn_version':unicorn.__version__,'infantry_vtable':'0x7EB058','count':len(cases),'passed':sum(c['passed'] for c in cases),'cases':cases,'limitations':['Original attacker Infantry vtable, type getter, veterancy predicate, weapon getter, selectors and Gatling helper bytes execute unchanged.','Object/type/weapon/target values are artificial; no INI loader or real scheduler is executed.','Audio controllers are no-op stubs and target +0x54 is an explicit boolean stub.','This proves local helper compatibility, not that Infantry update invokes the helpers naturally; no game/save/network/patch validation.']}
    with a.output.open('x',encoding='utf-8') as f: json.dump(result,f,ensure_ascii=False,indent=2); f.write('\n')
    print(json.dumps({'output':str(a.output),'tests':len(cases),'passed':result['passed'],'sha256':digest}))
if __name__=='__main__': main()
