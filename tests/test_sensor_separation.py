"""Regression contract for the optional independent sonar patch."""
from launcher_lib.core.patch.patch_exe import PATCHES
import importlib
import shutil
import struct
from pathlib import Path

import pefile
import pytest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *

from patch_audit_baseline import baseline
SOURCE = baseline()


class Machine:
    """Execute payload against native PE; replace only type getters and INI IO."""
    def __init__(self, raw):
        self.uc = Uc(UC_ARCH_X86, UC_MODE_32)
        pe = pefile.PE(data=raw)
        self.uc.mem_map(0x400000, (pe.OPTIONAL_HEADER.SizeOfImage + 4095) & ~4095)
        self.uc.mem_write(0x400000, pe.get_memory_mapped_image())
        self.uc.mem_map(0x20000000, 0x40000)
        self.obj, self.typ, self.vt = 0x20001000, 0x20003000, 0x20005000
        self.det, self.dt, self.dv = 0x20007000, 0x20009000, 0x2000B000
        self.house, self.cell, self.stack = 0x2000D000, 0x20010000, 0x20030000
        for obj, typ, vt in ((self.obj, self.typ, self.vt), (self.det, self.dt, self.dv)):
            self.put(obj, vt)
            self.put(vt + 0x84, vt + 0x600)
            self.uc.mem_write(vt + 0x600, b'\xb8' + struct.pack('<I', typ) + b'\xc3')
            self.put(obj + 0x21C, self.house)
            self.uc.mem_write(obj + 0x90, b'\x01')
            self.uc.mem_write(obj + 0x74, b'\x01')
            self.put(obj + 0x6C, 100)
            self.put(obj + 0x9C, 50 * 256)
            self.put(obj + 0xA0, 50 * 256)
        self.put(self.house + 0x30, 3)
        self.put(self.vt + 0x48, self.vt + 0x640)
        self.uc.mem_write(self.vt + 0x640, bytes.fromhex('b8') + struct.pack('<I', self.obj + 0x9C) + bytes.fromhex('c20400'))
        self.uc.mem_write(0x565730, bytes.fromhex('b8') + struct.pack('<I', self.cell) + bytes.fromhex('c20400'))
        self.put(0xA8EC7C, 0x20020000)
        self.put(0xA8EC88, 1)
        self.put(0x20020000, self.det)
        self.put(self.vt + 0x2C, self.vt + 0x620)
        self.uc.mem_write(self.vt + 0x620, b'\xb8\x0f\x00\x00\x00\xc3')
        self.uc.mem_write(0x5657A0, b'\xb8' + struct.pack('<I', self.cell) + b'\xc2\x04\x00')
        self.ini = {}
        self.uc.hook_add(UC_HOOK_CODE, self.hook)

    def put(self, addr, value):
        self.uc.mem_write(addr, struct.pack('<I', value & 0xFFFFFFFF))

    def read(self, addr):
        return struct.unpack('<I', self.uc.mem_read(addr, 4))[0]

    def hook(self, uc, addr, size, _):
        if addr in (0x5295F0, 0x5276D0):
            sp = uc.reg_read(UC_X86_REG_ESP)
            key_addr = self.read(sp + 8)
            key = bytes(uc.mem_read(key_addr, 64)).split(b'\x00')[0].decode()
            value = self.ini.get(key, self.read(sp + 12))
            # Native bool result is AL only; upper EAX is unspecified.
            uc.reg_write(UC_X86_REG_EAX, int(value) | (0xA5A50000 if addr == 0x5295F0 else 0))
            uc.reg_write(UC_X86_REG_ESP, sp + 16)
            uc.reg_write(UC_X86_REG_EIP, self.read(sp))

    def configure(self, sonar, radius):
        self.ini = {'Sensors': True, 'SensorsSight': radius, 'SensorsAntiSub': sonar}
        self.uc.reg_write(UC_X86_REG_EBP, self.dt)
        self.uc.reg_write(UC_X86_REG_ESI, 0x20022000)
        self.uc.reg_write(UC_X86_REG_EBX, self.dt + 0x24)
        self.uc.reg_write(UC_X86_REG_EAX, 0)
        self.uc.reg_write(UC_X86_REG_ESP, self.stack)
        self.uc.emu_start(0x7142F5, 0x7142FB, count=10000)

    def sensed(self, underwater, coverage=0, caller=0x6FC274):
        self.uc.mem_write(self.typ + 0xD69, bytes([underwater]))
        self.uc.mem_write(self.cell + 0x7C + 6, struct.pack('<H', coverage))
        self.put(self.stack, caller)
        self.put(self.stack + 4, 3)
        self.uc.reg_write(UC_X86_REG_ESP, self.stack)
        self.uc.reg_write(UC_X86_REG_ECX, self.cell)
        self.uc.reg_write(UC_X86_REG_EBP, self.obj)
        self.uc.reg_write(UC_X86_REG_ESI, self.obj)
        self.uc.emu_start(0x4870D0, caller, count=20000)
        assert self.uc.reg_read(UC_X86_REG_EIP) == caller
        assert self.uc.reg_read(UC_X86_REG_ESP) == self.stack + 8
        return self.uc.reg_read(UC_X86_REG_EAX) & 0xFF


@pytest.fixture
def patched(tmp_path):
    patch = importlib.import_module('launcher_lib.core.patch.sensor_separation')
    path = tmp_path / 'gamemd.exe'
    shutil.copyfile(SOURCE, path)
    result = patch.apply(path)
    assert result['success'], result
    return patch, path


@pytest.mark.parametrize('underwater', [False, True])
def test_current_engine_shares_sensor_count(underwater):
    m = Machine(SOURCE.read_bytes())
    assert m.sensed(underwater, 0) == 0
    assert m.sensed(underwater, 1) == 1


@pytest.mark.parametrize('caller', [0x454529, 0x4DEA3D, 0x6925D2, 0x69272A, 0x20000100])
def test_non_target_counter_consumers_keep_native_semantics(patched, caller):
    # Building cloak/disguise checks and counter removal have no submarine
    # target ABI. Dispatching them through an assumed target would corrupt
    # unrelated behavior or dereference a non-object register.
    _, path = patched
    m = Machine(path.read_bytes())
    m.configure(True, 3)
    m.uc.reg_write(UC_X86_REG_EDI, 0xDEADBEEF)
    assert m.sensed(True, 0, caller) == 0
    assert m.sensed(True, 1, caller) == 1
    assert m.sensed(True, 0xFFFF, caller) == 0  # native signed short > 0


def test_type_constructor_initializes_sonar_without_clobbering_native_store(patched):
    _, path = patched
    m = Machine(path.read_bytes())
    m.put(m.dt + 0xDF4, 0x534E00FF)
    m.uc.reg_write(UC_X86_REG_ESI, m.dt)
    m.uc.reg_write(UC_X86_REG_EBX, 0)
    m.uc.reg_write(UC_X86_REG_ESP, m.stack)
    m.uc.emu_start(0x7113EA, 0x7113F0, count=100)
    assert m.read(m.dt + 0xDF4) == 0
    assert bytes(m.uc.mem_read(m.dt + 0xC9D, 1)) == b'\x00'
    assert m.uc.reg_read(UC_X86_REG_ESI) == m.dt
    assert m.uc.reg_read(UC_X86_REG_ESP) == m.stack


@pytest.mark.parametrize('sonar,coverage,land,sub', [
    (False, 0, 0, 0), (False, 1, 1, 0),
    (True, 0, 0, 1), (True, 1, 1, 1),
])
def test_independent_detection_matrix(patched, sonar, coverage, land, sub):
    _, path = patched
    m = Machine(path.read_bytes())
    m.configure(sonar, 3)
    assert m.sensed(False, coverage) == land
    assert m.sensed(True, coverage) == sub


def test_sonar_tracks_movement_death_limbo_and_house_without_cached_cells(patched):
    _, path = patched
    m = Machine(path.read_bytes())
    m.configure(True, 3)
    assert m.sensed(True) == 1
    m.put(m.det + 0x9C, 53 * 256)  # strict circle excludes radius itself
    assert m.sensed(True) == 0
    m.put(m.det + 0x9C, 52 * 256)
    assert m.sensed(True) == 1
    m.put(m.det + 0x6C, 0)
    assert m.sensed(True) == 0
    m.put(m.det + 0x6C, 100)
    m.uc.mem_write(m.det + 0x81, b'\x01')
    assert m.sensed(True) == 0
    m.uc.mem_write(m.det + 0x81, b'\x00')
    m.put(m.house + 0x30, 4)
    assert m.sensed(True) == 0


def test_install_disable_reenable_and_reject_corruption(patched):
    patch, path = patched
    before = path.read_bytes()
    assert patch.is_applied(path)
    assert patch.apply(path)['patches_applied'] == 0
    assert path.read_bytes() == before
    assert patch.remove(path)['success']
    assert not patch.is_applied(path)
    assert patch.apply(path)['success']
    assert path.read_bytes() == before
    raw = bytearray(before)
    pe = pefile.PE(data=raw)
    section = next(s for s in pe.sections if s.Name.rstrip(b'\x00') == b'.sonar')
    raw[section.PointerToRawData + 1] ^= 1
    path.write_bytes(raw)
    assert not patch.is_applied(path)
    assert not patch.apply(path)['success']
    assert path.read_bytes() == raw


def test_sensor_separation_is_available_as_optional_patch():
    assert 'sensor_separation' in PATCHES


def test_reject_changed_consumer_context_without_writing(tmp_path):
    from launcher_lib.core.patch import sensor_separation as patch
    raw=bytearray(SOURCE.read_bytes())
    pe=pefile.PE(data=raw)
    raw[pe.get_offset_from_rva(0x6FC26B-0x400000)]^=1
    target=tmp_path/'game.exe'
    target.write_bytes(raw)
    result=patch.apply(target)
    assert not result['success']
    assert target.read_bytes()==raw


def test_payload_matches_source_and_real_hook_boundaries():
    import hashlib
    from launcher_lib.core.patch import sensor_separation as patch
    import capstone
    source=Path(__file__).resolve().parents[1]/'launcher_lib/core/patch/sensor_separation.c'
    normalized=source.read_bytes().replace(bytes([13,10]),bytes([10]))
    assert hashlib.sha256(normalized).hexdigest()==patch.payload.META['source_sha256']
    md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
    for site,(_,original) in patch.HOOKS.items():
        assert sum(i.size for i in md.disasm(original,site))==len(original)


def test_launcher_installs_with_all_default_patches(tmp_path):
    from launcher_lib.core.patch.patch_exe import PatchExe, DEFAULT_PATCH_LIST
    class Config(dict):
        def set(self,k,v): self[k]=v
        def save_if_dirty(self): pass
    target=tmp_path/'game.exe'
    shutil.copyfile(SOURCE,target)
    manager=PatchExe(str(target),Config(patch_list=DEFAULT_PATCH_LIST+['sensor_separation']))
    assert manager.ensure(),manager.last_error
    assert manager.ensure(),manager.last_error


@pytest.mark.parametrize('sonar,coverage,want', [(False,1,5),(True,0,3)])
@pytest.mark.parametrize('entry,ship_locomotor', [(0x703860,False), (0x4DA4E0,False), (0x4DA4E0,True)])
def test_complete_native_visual_branch_uses_independent_sonar(patched,sonar,coverage,want,entry,ship_locomotor):
    _,path=patched
    m=Machine(path.read_bytes())
    m.configure(sonar,3)
    m.uc.mem_write(m.typ+0xD69,bytes([1]))
    m.put(m.obj+0x220,2)
    if ship_locomotor:
        # Native Ship GetClassID: 6A3E60; vtable write: 69ECD8.
        # Its ILocomotion vtable +34 resolves to native 55ABC0.
        loco = 0x20018000
        m.put(loco, 0x7F2D8C)
        m.put(m.obj + 0x674, loco)
    m.uc.mem_write(m.cell+0x7C+6,struct.pack('<H',coverage))
    m.put(m.stack,0x20000100)
    m.put(m.stack+4,1)
    m.put(m.stack+8,m.house)
    m.uc.reg_write(UC_X86_REG_ECX,m.obj)
    m.uc.reg_write(UC_X86_REG_ESP,m.stack)
    m.uc.emu_start(entry,0x20000100,count=20000)
    assert m.uc.reg_read(UC_X86_REG_EAX)==want
    assert m.uc.reg_read(UC_X86_REG_ESP)==m.stack+12


@pytest.mark.parametrize('reverse', [False, True])
def test_compatible_with_sensor_tracking_and_launcher_opt_out(tmp_path,reverse):
    from launcher_lib.core.patch import sensor_separation, fix_invisible
    from launcher_lib.core.patch.patch_exe import PatchExe
    class Config(dict):
        def set(self,k,v): self[k]=v
        def save_if_dirty(self): pass
    target=tmp_path/'game.exe'
    shutil.copyfile(SOURCE,target)
    patches=[sensor_separation,fix_invisible]
    if reverse: patches.reverse()
    for feature in patches:
        result=feature.apply(target)
        assert result['success'],result
    for feature in patches: assert feature.is_applied(target)
    manager=PatchExe(str(target),Config(patch_list=['fix_invisible','sensor_separation']))
    assert manager.ensure(),manager.last_error
    manager.user_config['patch_list']=['fix_invisible']
    assert manager.ensure(),manager.last_error
    assert not sensor_separation.is_applied(target)
    assert fix_invisible.is_applied(target)
    manager.user_config['patch_list'].append('sensor_separation')
    assert manager.ensure(),manager.last_error
    assert sensor_separation.is_applied(target)


@pytest.mark.parametrize('sonar,radius,expected', [(False,3,0), (True,0,0), (True,-1,0), (True,256,0), (True,1,1)])
def test_sonar_configuration_bounds(patched, sonar, radius, expected):
    _, path = patched
    m = Machine(path.read_bytes())
    m.configure(sonar, radius)
    assert m.sensed(True, 1) == expected


def test_every_known_sensor_consumer_uses_target_channel(patched):
    patch, path = patched
    for caller, (offset, adjust) in patch.CONSUMERS.items():
        m = Machine(path.read_bytes())
        m.configure(False, 3)
        m.uc.mem_write(m.typ + 0xD69, b'\x01')
        m.uc.mem_write(m.cell + 0x7C + 6, struct.pack('<H', 1))
        m.put(m.stack, caller)
        m.put(m.stack + 4, 3)
        m.uc.reg_write(UC_X86_REG_ESP, m.stack)
        m.uc.reg_write(UC_X86_REG_ECX, m.cell)
        reg = {0: UC_X86_REG_EDI, 4: UC_X86_REG_ESI, 8: UC_X86_REG_EBP}[offset]
        m.uc.reg_write(reg, m.obj + adjust)
        m.uc.emu_start(0x4870D0, caller, count=20000)
        assert m.uc.reg_read(UC_X86_REG_EAX) & 255 == 0, hex(caller)


@pytest.mark.parametrize('borrowed_sonar', [False, True])
def test_nearby_anti_cloak_unit_cannot_force_submarine_to_surface(patched, borrowed_sonar):
    _, path = patched
    for sonar, radius, x, stop in [(False,3,50,0x4D8819), (True,3,50,0x4D8825),
                                    (True,1,52,0x4D8819)]:
        m = Machine(path.read_bytes())
        m.configure(sonar,radius)
        if borrowed_sonar:
            remote = 0x20012000
            remote_type = 0x20014000
            remote_vt = 0x20016000
            m.uc.mem_write(remote, bytes(m.uc.mem_read(m.det, 0x700)))
            m.put(remote, remote_vt)
            m.put(remote_vt + 0x84, remote_vt + 0x600)
            m.uc.mem_write(remote_vt + 0x600, b'\xb8' + struct.pack('<I', remote_type) + b'\xc3')
            m.put(remote_type + 0xDF4, 0x534E0303)
            m.put(0x20020004, remote)
            m.put(0xA8EC88, 2)
        m.uc.mem_write(m.typ + 0xD69, b'\x01')
        m.uc.mem_write(m.dt + 0xC9D, b'\x01')
        m.put(m.det + 0x9C,x*256)
        m.uc.reg_write(UC_X86_REG_EAX,m.dt)
        m.uc.reg_write(UC_X86_REG_ESI,m.obj)
        m.uc.reg_write(UC_X86_REG_EDI,m.det)
        m.uc.reg_write(UC_X86_REG_ESP,m.stack)
        ends=(0x4D8819,0x4D8825)
        def stop_hook(uc,addr,size,_):
            if addr in ends: uc.emu_stop()
        m.uc.hook_add(UC_HOOK_CODE,stop_hook)
        m.uc.emu_start(0x4D8802,0x20000100,count=20000)
        assert m.uc.reg_read(UC_X86_REG_EIP)==stop


@pytest.mark.parametrize('entry', [0x70D420,0x70D460])
@pytest.mark.parametrize('sonar,coverage,want', [(False,1,0),(True,0,1)])
def test_object_sensor_query_wrappers_use_sonar_for_submarine(patched,entry,sonar,coverage,want):
    _,path=patched
    m=Machine(path.read_bytes())
    m.configure(sonar,3)
    m.uc.mem_write(m.typ+0xD69,b'\x01')
    m.uc.mem_write(m.cell+0x7C+6,struct.pack('<H',coverage))
    m.put(0xA83D4C,m.house)
    m.put(m.stack,0x20000100)
    m.put(m.stack+4,m.house)
    m.uc.reg_write(UC_X86_REG_ECX,m.obj)
    m.uc.reg_write(UC_X86_REG_ESP,m.stack)
    m.uc.emu_start(entry,0x20000100,count=20000)
    assert m.uc.reg_read(UC_X86_REG_EAX)&255==want
    assert m.uc.reg_read(UC_X86_REG_ESP)==m.stack+(8 if entry==0x70D460 else 4)


@pytest.mark.parametrize('sonar,coverage,want', [(False,1,0),(True,0,1)])
def test_native_candidate_cast_and_sensor_query_preserve_target(patched, sonar, coverage, want):
    # Execute native 40DD20 object cast and the caller's coordinate/house
    # setup, rather than injecting a return address and target register.
    _, path = patched
    m = Machine(path.read_bytes())
    m.configure(sonar, 3)
    m.uc.mem_write(m.typ + 0xD69, b'\x01')
    m.put(m.obj + 0x220, 2)
    m.put(0xA83D4C, m.house)
    m.uc.mem_write(m.cell + 0x7C + 6, struct.pack('<H', coverage))
    m.uc.reg_write(UC_X86_REG_ESI, m.obj)
    m.uc.reg_write(UC_X86_REG_ESP, m.stack)
    m.uc.emu_start(0x6DA3DA, 0x6DA43A, count=20000)
    assert m.uc.reg_read(UC_X86_REG_EIP) == 0x6DA43A
    assert m.uc.reg_read(UC_X86_REG_EAX) & 255 == want
    assert m.uc.reg_read(UC_X86_REG_ESI) == m.obj
    assert m.uc.reg_read(UC_X86_REG_ESP) == m.stack


def test_native_base_type_stream_round_trip_preserves_sonar(patched):
    _, path = patched
    m = Machine(path.read_bytes())
    m.configure(True, 8)
    # Use the actual InfantryType size virtual, not a synthetic size stub.
    m.put(m.dt, 0x7EB610)
    stream, stream_vt = 0x20018000, 0x20019000
    write, read, end = 0x2001A000, 0x2001A010, 0x20000100
    m.put(stream, stream_vt)
    m.put(stream_vt + 0x10, write)
    m.put(stream_vt + 0x0C, read)
    saved = bytearray()
    cursor = [0]
    sizes = []
    def io_hook(uc, addr, size, _):
        if addr == 0x6CF2C0:
            # External swizzle manager registers object identity, not data.
            sp = uc.reg_read(UC_X86_REG_ESP)
            uc.reg_write(UC_X86_REG_ESP, sp + 16)
            uc.reg_write(UC_X86_REG_EIP, m.read(sp))
            return
        if addr not in (write, read):
            return
        sp = uc.reg_read(UC_X86_REG_ESP)
        buf, count = m.read(sp + 8), m.read(sp + 12)
        sizes.append(count)
        if addr == write:
            saved.extend(uc.mem_read(buf, count))
        else:
            uc.mem_write(buf, bytes(saved[cursor[0]:cursor[0] + count]))
            cursor[0] += count
        uc.reg_write(UC_X86_REG_EAX, 0)
        uc.reg_write(UC_X86_REG_ESP, sp + 20)
        uc.reg_write(UC_X86_REG_EIP, m.read(sp))
    m.uc.hook_add(UC_HOOK_CODE, io_hook)
    for entry in (0x410320, 0x410380):
        m.put(m.stack, end)
        m.put(m.stack + 4, m.dt)
        m.put(m.stack + 8, stream)
        m.put(m.stack + 12, 0)
        m.uc.reg_write(UC_X86_REG_ESP, m.stack)
        m.uc.emu_start(entry, end, count=20000)
        assert m.uc.reg_read(UC_X86_REG_EIP) == end
        assert m.uc.reg_read(UC_X86_REG_EAX) == 0
        if entry == 0x410320:
            assert sizes == [4, 0xEF0]
            assert struct.unpack_from('<I', saved, 4 + 0xDF4)[0] == 0x534E0308
            m.put(m.dt + 0xDF4, 0)
    assert sizes == [4, 0xEF0, 4, 0xEF0]
    assert m.read(m.dt + 0xDF4) == 0x534E0308
    assert m.sensed(True) == 1

@pytest.mark.parametrize('enabled', [False,True])
@pytest.mark.parametrize('sub', [False,True,None])
@pytest.mark.parametrize('cloak', [False,True,None])
def test_sensor_switches_default_on_and_share_radius(patched,enabled,sub,cloak):
    _,path=patched
    m=Machine(path.read_bytes())
    m.ini={'Sensors':enabled,'SensorsSight':6}
    if sub is not None:m.ini['SensorsAntiSub']=sub
    if cloak is not None:m.ini['SensorsAnticloak']=cloak
    m.uc.reg_write(UC_X86_REG_EBP,m.dt)
    m.uc.reg_write(UC_X86_REG_ESI,0x20022000)
    m.uc.reg_write(UC_X86_REG_EBX,m.dt+0x24)
    m.uc.reg_write(UC_X86_REG_EAX,0)
    m.uc.reg_write(UC_X86_REG_ESP,m.stack)
    m.uc.emu_start(0x7142F5,0x7142FB,count=10000)
    want_sub=enabled and sub is not False
    want_cloak=enabled and cloak is not False
    assert bool(m.read(m.dt+0xDF4)&0x100)==want_sub
    assert bool(m.read(m.dt+0xDF4)&0x200)==want_cloak
    assert bool(m.uc.mem_read(m.dt+0xC9D,1)[0])==want_cloak
    assert m.sensed(True)==int(want_sub)
    m.put(m.det+0x9C,56*256)
    assert m.sensed(True)==0
