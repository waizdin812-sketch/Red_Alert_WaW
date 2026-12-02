"""Execute real x86 sensor loops: mismatched removal must leave no ghost cells."""
import shutil
import struct
from pathlib import Path

import pefile
import pytest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
from launcher_lib.core.patch import fix_invisible as patch
from launcher_lib.core.patch.patch_exe import PatchExe

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'gamemd.exe'

class SensorMachine:
    def __init__(self, data):
        self.uc=Uc(UC_ARCH_X86,UC_MODE_32)
        pe=pefile.PE(data=data)
        self.uc.mem_map(0x400000, (pe.OPTIONAL_HEADER.SizeOfImage+0xFFF)&~0xFFF)
        self.uc.mem_write(0x400000, pe.get_memory_mapped_image())
        self.uc.mem_map(0x20000000,0x20000)
        self.uc.mem_map(0x30000000,0x20000)
        self.obj=0x20001000;self.vtable=0x20003000;self.owner=0x20005000
        self.type=0x20006000;self.coords=0x20007000
        self.counts={};self.current=(12,13);self.radius=3
        self.write(self.obj,self.vtable)
        self.write(self.obj+0x21C,self.owner)
        self.write(self.owner+0x30,0)
        self.write(self.vtable+0x84,0x20000100)
        self.write(self.vtable+0x48,0x20000200)
        self.uc.mem_write(0x20000100,b'\xc3')
        self.uc.mem_write(0x20000200,b'\xc2\x04\x00')
        self.uc.hook_add(UC_HOOK_CODE,self.hook)
        self.uc.reg_write(UC_X86_REG_EFLAGS,0x202)

    def write(self,addr,value):self.uc.mem_write(addr,struct.pack('<I',value))
    def read(self,addr):return struct.unpack('<I',self.uc.mem_read(addr,4))[0]
    def ret(self,value=0,args=0):
        sp=self.uc.reg_read(UC_X86_REG_ESP)
        self.uc.reg_write(UC_X86_REG_EAX,value)
        self.uc.reg_write(UC_X86_REG_ESP,sp+4+args)
        self.uc.reg_write(UC_X86_REG_EIP,self.read(sp))
    def hook(self,uc,addr,size,user):
        if addr==0x20000100:
            self.ret(self.type)
        elif addr==0x20000200:
            self.ret(self.coords,4)
        elif addr==0x5657A0:
            # Execute the actual sensor loops, replacing map lookup only.
            sp=uc.reg_read(UC_X86_REG_ESP)
            xy=self.read(self.read(sp+4))
            self.cell=(xy&65535,xy>>16)
            self.ret(0x20008000,4)
        elif addr in (0x487150,0x487160,0x4870D0):
            if addr==0x487150:self.counts[self.cell]=self.counts.get(self.cell,0)+1
            elif addr==0x487160:self.counts[self.cell]=self.counts.get(self.cell,0)-1
            self.ret(int(self.counts.get(self.cell,0)>0),4)
        elif addr==0x47C520:self.ret(0)

    def call(self,va,cell=(0,0)):
        self.write(self.type+0x5F0,self.radius)
        self.uc.mem_write(self.coords,struct.pack('<iii',self.current[0]*256,self.current[1]*256,0))
        sp=0x30010000
        self.write(sp,0x20000400)
        self.write(sp+4,cell[0]|cell[1]<<16)
        self.uc.reg_write(UC_X86_REG_ESP,sp)
        self.uc.reg_write(UC_X86_REG_ECX,self.obj)
        self.uc.emu_start(va,0x20000400,count=100000)
        assert self.uc.reg_read(UC_X86_REG_EIP)==0x20000400
        assert self.uc.reg_read(UC_X86_REG_ESP)==sp+8
    def add(self,cell):self.call(0x4DE7B0,cell)
    def remove(self,cell):self.call(0x4DE940,cell)

@pytest.fixture
def patched(tmp_path):
    path=tmp_path/'gamemd.exe';shutil.copyfile(SOURCE,path)
    result=patch.apply(path)
    assert result['success'],result
    return path


def test_original_sensor_loops_reproduce_ghost_cells():
    machine=SensorMachine(SOURCE.read_bytes())
    machine.add((12,13))
    machine.current=(13,13)
    machine.remove((0,0))
    assert any(v>0 for v in machine.counts.values())


def test_patched_real_x86_loops_clear_last_added_cell(patched):
    machine=SensorMachine(patched.read_bytes())
    machine.add((12,13))
    assert any(v>0 for v in machine.counts.values())
    machine.current=(13,13)
    machine.remove((0,0))
    assert all(v==0 for v in machine.counts.values())
    machine.remove((23,24))  # No second decrement after limbo/death cleanup.
    assert all(v==0 for v in machine.counts.values())


def test_movement_and_overlapping_detectors(patched):
    machine=SensorMachine(patched.read_bytes())
    machine.add((12,13))
    # A second detector overlaps. Its count must survive the first dog's death.
    machine.obj+=0x1000
    machine.write(machine.obj,machine.vtable)
    machine.write(machine.obj+0x21C,machine.owner)
    machine.add((12,13))
    machine.obj-=0x1000
    machine.remove((30,31))
    assert all(v==1 for v in machine.counts.values())
    machine.obj+=0x1000
    machine.remove((5,6))
    assert all(v==0 for v in machine.counts.values())
    machine.add((30,31));machine.remove((0,0));machine.add((31,31))
    machine.remove((0,0))
    assert all(v==0 for v in machine.counts.values())


def test_saved_tracking_field_restores_without_side_table(patched):
    machine=SensorMachine(patched.read_bytes())
    machine.add((12,13))
    obj=bytes(machine.uc.mem_read(machine.obj,0x6C0))
    restored=SensorMachine(patched.read_bytes())
    restored.uc.mem_write(restored.obj,obj)
    restored.counts=dict(machine.counts)
    restored.current=(40,41)
    restored.remove((0,0))
    assert all(v==0 for v in restored.counts.values())


def test_patch_verification_idempotence_and_corruption(patched):
    before=patched.read_bytes()
    assert patch.is_applied(patched)
    assert patch.apply(patched)['patches_applied']==0
    assert patched.read_bytes()==before
    pe=pefile.PE(data=before)
    section=next(s for s in pe.sections if s.Name.rstrip(b'\0')==b'.invfix')
    data=bytearray(before);data[section.PointerToRawData]^=1
    patched.write_bytes(data)
    assert not patch.is_applied(patched)
    assert not patch.apply(patched)['success']
    assert patched.read_bytes()==data


def test_patch_list_dispatch_and_conflict_rejection(tmp_path):
    path=tmp_path/'gamemd.exe';shutil.copyfile(SOURCE,path)
    config={'patch_list':['jump','fix_rng','ini_auto_loading','fix_invisible']}
    class Config(dict):
        def set(self,k,v):self[k]=v
        def save_if_dirty(self):pass
    manager=PatchExe(str(path),Config(config))
    assert manager.ensure(),manager.last_error
    assert patch.is_applied(path)
    assert manager.ensure()
    data=bytearray(SOURCE.read_bytes());data[patch.HOOKS['add'][0]-0x400000]^=1
    path.write_bytes(data);before=path.read_bytes()
    assert not patch.apply(path)['success']
    assert path.read_bytes()==before


def test_constructor_initializes_only_unused_field(patched):
    machine=SensorMachine(patched.read_bytes())
    machine.write(machine.obj+patch.FIELD,0xDEADBEEF)
    machine.write(machine.obj+patch.FIELD-4,0x12345678)
    machine.uc.reg_write(UC_X86_REG_ESI,machine.obj)
    machine.uc.reg_write(UC_X86_REG_ESP,0x30010000)
    machine.uc.emu_start(0x4D345D,0x4D3463,count=100)
    assert machine.read(machine.obj+patch.FIELD)==patch.EMPTY
    assert machine.read(machine.obj+patch.FIELD-4)==0x12345678
    assert machine.read(machine.obj)==0x7E8C94


def test_unpatched_save_falls_back_to_native_removal(patched):
    machine=SensorMachine(patched.read_bytes())
    machine.add((12,13))
    machine.write(machine.obj+patch.FIELD,0)  # Untagged pre-patch save.
    machine.remove((12,13))
    assert all(v==0 for v in machine.counts.values())


def test_opt_out_does_not_touch_executable(tmp_path):
    target=tmp_path/'gamemd.exe';shutil.copyfile(SOURCE,target)
    before=target.read_bytes()
    class Config(dict):
        def set(self,k,v):self[k]=v
        def save_if_dirty(self):pass
    assert PatchExe(str(target),Config(patch_list=[])).ensure()
    assert target.read_bytes()==before


@pytest.mark.parametrize('engine', [
    Path(r'D:\wenjian\moxing\qt5\waw_setup_test20260523\gamemd_反隐身.exe'),
    ROOT/'Ares/small_Ares/TASK/ini_auto_loading/gamemd_357_jump_iniautoload.exe',
])
def test_357_engine_compatibility(engine,tmp_path):
    if not engine.exists():
        pytest.skip('External engine fixture unavailable')
    target=tmp_path/'gamemd.exe';shutil.copyfile(engine,target)
    result=patch.apply(target)
    assert result['success'],result
    machine=SensorMachine(target.read_bytes())
    machine.add((12,13));machine.current=(13,13);machine.remove((0,0))
    assert all(v==0 for v in machine.counts.values())


def test_all_optional_patch_orders(tmp_path):
    from launcher_lib.core.patch import animation_repair, fix_rng, ini_auto_loading, jumpover_list
    for reverse in (False,True):
        path=tmp_path/('reverse.exe' if reverse else 'forward.exe')
        shutil.copyfile(SOURCE,path)
        features=[jumpover_list,fix_rng,ini_auto_loading,animation_repair,patch]
        if reverse:features.reverse()
        for feature in features:
            result=feature.apply(path)
            assert result['success'],(feature.NAME,result)
        for feature in features:
            assert feature.is_applied(path),feature.NAME
        machine=SensorMachine(path.read_bytes())
        machine.add((12,13));machine.remove((32,33))
        assert all(v==0 for v in machine.counts.values())


def test_animation_repair_lifecycle(tmp_path):
    from launcher_lib.core.patch import animation_repair

    path = tmp_path / 'animation-repair.exe'
    shutil.copyfile(SOURCE, path)

    assert animation_repair.apply(path)['success']
    installed = path.read_bytes()
    assert animation_repair.is_applied(path)
    assert animation_repair.apply(path)['patches_applied'] == 0
    assert path.read_bytes() == installed

    assert animation_repair.remove(path)['success']
    assert not animation_repair.is_applied(path)
    assert animation_repair.apply(path)['success']
    assert animation_repair.is_applied(path)


@pytest.mark.parametrize('cell',[(1,1),(100,200),(510,510)])
def test_actual_empty_coordinate_argument_and_range_edges(patched,cell):
    machine=SensorMachine(patched.read_bytes())
    machine.current=cell
    machine.add((0,0))
    machine.current=(cell[0]+1,cell[1]+1)
    machine.remove((0,0))
    assert all(value==0 for value in machine.counts.values())


def test_conflicting_function_body_is_rejected_before_write(tmp_path):
    target=tmp_path/'gamemd.exe'
    data=bytearray(SOURCE.read_bytes())
    pe=pefile.PE(data=data)
    off=pe.get_offset_from_rva(0x4DE888-0x400000)
    data[off]^=1
    target.write_bytes(data)
    result=patch.apply(target)
    assert not result['success']
    assert '函数体签名' in result['message']
    assert target.read_bytes()==data
