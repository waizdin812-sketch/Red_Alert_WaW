from pathlib import Path

import pytest

from NP2_compiler.compiler import export_game
from NP2_compiler.compiler import release_image
from launcher_lib.core.patch.patch_exe import PATCHES
from launcher_lib.core.patch import infantry_mobile_deploy_payload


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
