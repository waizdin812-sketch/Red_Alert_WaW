import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_ECX, UC_X86_REG_ESP, UC_X86_REG_EAX

from launcher_lib.core.patch import tesla_transport as patch
from launcher_lib.core.patch.fix_rng import _va_offset
from launcher_lib.core.user_config import UserConfig

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def image(tmp_path):
    data = bytearray((ROOT / 'gamemd.exe').read_bytes())
    offset = _va_offset(data, patch.SITE)
    data[offset:offset + 2] = patch.ORIGINAL
    path = tmp_path / 'gamemd.exe'
    path.write_bytes(data)
    return path


def test_install_remove_and_reenable_are_idempotent(image):
    assert not patch.is_applied(image)
    assert patch.apply(image)['success']
    installed = image.read_bytes()
    assert patch.is_applied(image)
    assert patch.apply(image)['patches_applied'] == 0
    assert image.read_bytes() == installed
    assert patch.remove(image)['success']
    assert not patch.is_applied(image)
    assert patch.apply(image)['success']
    assert image.read_bytes() == installed


@pytest.mark.parametrize('address', [patch.SITE, *patch.CONTEXT_SIGNATURES])
def test_incompatible_image_is_not_modified(image, address):
    data = bytearray(image.read_bytes())
    data[_va_offset(data, address)] ^= 0x55
    image.write_bytes(data)
    assert not patch.apply(image)['success']
    assert image.read_bytes() == data


@pytest.mark.parametrize('alive,kind,limbo,accepted', [(1,1,1,True),(1,1,0,True),(0,1,1,False),(1,2,1,False)])
def test_native_owner_lifecycle(image, alive, kind, limbo, accepted):
    assert patch.apply(image)['success']
    data = image.read_bytes()
    emu = Uc(UC_ARCH_X86, UC_MODE_32)
    emu.mem_map(0x400000, 0x100000)
    for address, size in [(0x4C2BD0,0x53),(0x4C299F,0x1A)]:
        offset = _va_offset(data, address)
        emu.mem_write(address, data[offset:offset+size])
    emu.mem_map(0x1000000,0x10000)
    unit,bolt,vtable,method,stack,stop=0x1001000,0x1002000,0x1003000,0x1004000,0x1008000,0x1005000
    def put(address, value): emu.mem_write(address, value.to_bytes(4,'little'))
    def get(address): return int.from_bytes(emu.mem_read(address,4),'little')
    put(unit,vtable); put(vtable+0x2c,method)
    emu.mem_write(method,b'\xb8'+kind.to_bytes(4,'little')+b'\xc3')
    emu.mem_write(unit+0x90,bytes([alive])); emu.mem_write(unit+0x81,bytes([limbo]))
    put(stack,stop);put(stack+4,unit);put(stack+8,2)
    emu.reg_write(UC_X86_REG_ESP,stack);emu.reg_write(UC_X86_REG_ECX,bolt)
    emu.emu_start(0x4C2BD0,stop,count=100)
    assert emu.reg_read(UC_X86_REG_ESP)==stack+12
    assert get(bolt+0x20)==(unit if accepted else 0)
    if accepted:
        assert get(bolt+0x24)==2
        put(unit+0x6dc,bolt)
        emu.reg_write(UC_X86_REG_EAX,bolt)
        emu.emu_start(0x4C299F,0x4C29B9,count=30)
        assert get(unit+0x6dc)==0 and get(bolt+0x20)==0
        put(unit+0x6dc,bolt);put(bolt+0x20,unit);put(stack,stop)
        emu.reg_write(UC_X86_REG_ESP,stack);emu.reg_write(UC_X86_REG_ECX,bolt)
        emu.emu_start(0x4C2C10,stop,count=30)
        assert get(unit+0x6dc)==0 and get(bolt+0x20)==0


def test_revision_eight_migrates_once_and_preserves_opt_out(tmp_path):
    path=tmp_path/'user_config.json'
    path.write_text(json.dumps(dict(patch_list=['jump'],default_patch_revision=8,kbn_catalog_version=1113)))
    config=UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    assert config.load()
    assert config.get('patch_list')==['jump','tesla_transport','build_limit_bonus']
    assert config.get('default_patch_revision')==10
    config.set('patch_list',['jump']);config.save_if_dirty()
    other=UserConfig(SimpleNamespace(src_dir=str(tmp_path)));other.load()
    assert other.get('patch_list')==['jump']


def test_launcher_installs_and_removes_selected_patch(image, monkeypatch):
    from launcher_lib.core.patch import patch_exe
    from unittest.mock import Mock
    config=Mock()
    config.get.return_value=['tesla_transport']
    # Other patch checks are outside this feature's integration boundary.
    manager=patch_exe.PatchExe(image,config)
    original_check=manager._check
    monkeypatch.setattr(manager,'_check',lambda name: original_check(name) if name==patch.NAME else False)
    monkeypatch.setattr(patch_exe.sensor_separation,'is_applied',lambda *a,**k: False)
    assert manager.ensure()
    assert patch.is_applied(image)
    config.get.return_value=[]
    assert manager.ensure()
    assert not patch.is_applied(image)


def test_resource_change_preserves_other_members_and_is_idempotent(tmp_path):
    from tools.enable_tesla_transport_resources import install, WEAPONS
    from launcher_lib.utils.basereader import MixReader
    archive=tmp_path/'expandmd99.mix'
    archive.write_bytes((ROOT/'expandmd99.mix').read_bytes())
    before=MixReader(archive.read_bytes())
    install(archive)
    after=MixReader(archive.read_bytes())
    assert before.extract_raw('artmd.ini')==after.extract_raw('artmd.ini')
    import configparser
    config=configparser.ConfigParser(strict=False,interpolation=None)
    config.read_string(after.extract_raw('rulesmd.ini').decode('latin1'))
    assert all(config.get(w,'FireInTransport')=='yes' for w in WEAPONS)
    assert not install(archive)['changed']
