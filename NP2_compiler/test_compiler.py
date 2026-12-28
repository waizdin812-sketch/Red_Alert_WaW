from pathlib import Path

import pytest

from NP2_compiler.compiler import export_game
from NP2_compiler.compiler import release_image
from NP2_compiler.patch.patch_exe import PATCHES
from NP2_compiler.patch import infantry_mobile_deploy_payload
from NP2_compiler.patch.ini_auto_loading_payload import build_stub
from NP2_compiler.patch import promoted_sound


@pytest.fixture
def source():
    path = Path(__file__).resolve().parents[1] / '.temp' / 'release' / 'gamemd.exe'
    if not path.is_file():
        pytest.skip('Local release image unavailable')
    return path


def test_export_writes_selected_patches_and_both_version_labels(source, tmp_path):
    original = source.read_bytes()
    output = tmp_path / 'gamemd-5092.exe'
    selected = set(PATCHES) - {'animation_repair'}

    assert export_game(source, output, '5092', selected) == output
    assert source.read_bytes() == original
    data = output.read_bytes()
    assert b'NPatch Special Edition 2.0 #5092\0' in data
    assert b'NPSE 2.0 #5092\0' in data
    assert {name for name, patch in PATCHES.items()
            if patch.is_applied(output, strict=True)} == selected


def test_desktop_tool_uses_its_resident_base_image():
    assert release_image().resolve() == (
        Path(__file__).resolve().parent / 'base' / 'gamemd.exe')


def test_infantry_deploy_payload_reads_new_ini_key():
    assert b'InfantryDeployTo' in infantry_mobile_deploy_payload.IMAGE
    assert b'MobileDeploy.TransformTo' not in infantry_mobile_deploy_payload.IMAGE


def test_conflicting_patches_preserve_existing_export(source, tmp_path):
    output = tmp_path / 'gamemd-5901.exe'
    output.write_bytes(b'previous export')
    with pytest.raises(ValueError, match='animation_repair'):
        export_game(source, output, '5901', ['animation_repair', 'animation_damage_record'])
    assert output.read_bytes() == b'previous export'


def test_bunker_and_container_bonus_export_together(tmp_path):
    source = release_image()
    output = tmp_path / 'gamemd-bunker-bonus.exe'
    export_game(source, output, '359', {
        'bunker_undeploy_eject', 'container_weapon_bonus',
    })
    assert output.is_file()
    assert output.stat().st_size > source.stat().st_size


def test_autoload_respects_capacity_and_uses_native_passenger_entry():
    base = 0x500000
    stub = build_stub(base)
    assert b'\x8B\x88\xE0\x05\x00\x00' in stub  # type.Passengers (FV=1, BFRT=4)
    assert b'\x8B\x88\x64\x05\x00\x00' not in stub
    assert b'\x39\x88\x14\x01\x00\x00' in stub  # current count check
    call_targets = {
        base + offset + 5 + int.from_bytes(stub[offset + 1:offset + 5], 'little', signed=True)
        for offset in range(len(stub) - 4) if stub[offset] == 0xE8
    }
    assert 0x4DE630 in call_targets
    assert 0x4733A0 not in call_targets


def test_autoload_requires_both_factory_paths(tmp_path):
    from NP2_compiler.patch import ini_auto_loading as patch
    target = tmp_path / 'gamemd.exe'
    export_game(release_image(), target, '5903', {'ini_auto_loading'})
    data = bytearray(target.read_bytes())
    assert patch.is_applied(target, strict=True)
    for va, original in ((patch.AI_HOOK_VA, patch.AI_EXPECTED_HOOK),
                         (patch.HOOK_VA, patch.EXPECTED_HOOK)):
        broken = data.copy()
        pos = patch._off(data, va, 5)
        broken[pos:pos+5] = original
        target.write_bytes(broken)
        assert not patch.is_applied(target, strict=True)


def test_promoted_sound_installs_without_external_dll(tmp_path):
    target = tmp_path / 'gamemd-promoted.exe'
    export_game(release_image(), target, '359', {'promoted_sound'})
    assert promoted_sound.is_applied(target, strict=True)
    assert not (tmp_path / 'Ares-promoted-sound.dll').exists()


def test_paralyze_deselect_and_candecloak_export(tmp_path):
    from NP2_compiler.patch import paralyze_deselect
    target = tmp_path / 'gamemd-paralyze.exe'
    export_game(release_image(), target, '359', {'paralyze_deselect'})
    assert paralyze_deselect.is_applied(target, strict=True)
    blob = paralyze_deselect._build(0x10000000)[0]
    assert b'CanDecloak\0' in blob
    assert bytes.fromhex('8b9424f0000000') in blob
    assert bytes.fromhex('80b9ed01000000') in blob
    assert paralyze_deselect.remove(target)['success']
    assert not paralyze_deselect.is_applied(target, strict=True)


def test_passengers_emp_exports_and_removes_hooks(tmp_path):
    from NP2_compiler.patch import emp_passengers
    target = tmp_path / 'gamemd-passengers-emp.exe'
    export_game(release_image(), target, '359', {'emp_passengers'})
    assert emp_passengers.is_applied(target, strict=True)
    blob, entries = emp_passengers._image(0x10000000)
    assert b'PassengersEMP\0' in blob
    assert b'WAW_EMP_PASSENGERS_V1\0' in blob
    assert entries['parse'] < entries['emp']
    assert emp_passengers.remove(target)['success']
    assert not emp_passengers.is_applied(target, strict=True)
