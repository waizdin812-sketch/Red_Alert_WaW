import shutil
from pathlib import Path

from launcher_lib.core.patch import ai_traffic_jam, ai_trigger_modify
from launcher_lib.core.patch.fix_rng import _layout
from patch_audit_baseline import baseline


def test_traffic_jam_is_independent_opt_in_and_preserves_ai_payload(tmp_path):
    game = tmp_path / 'gamemd.exe'
    shutil.copyfile(baseline(), game)
    assert ai_trigger_modify.apply(game)['success']
    assert not ai_traffic_jam.is_applied(game)
    original = game.read_bytes()
    assert ai_traffic_jam.apply(game)['success']
    assert ai_traffic_jam.is_applied(game)
    assert ai_trigger_modify.is_applied(game)
    assert game.read_bytes() != original
    assert ai_traffic_jam.apply(game)['patches_applied'] == 0
    assert ai_traffic_jam.remove(game)['success']
    assert not ai_traffic_jam.is_applied(game)
    assert ai_trigger_modify.is_applied(game)


def test_selecting_traffic_recovery_adds_its_base_patch():
    from launcher_lib.core.patch.patch_exe import PatchExe, ai_trigger_modify
    manager = PatchExe('unused.exe', {'patch_list': [ai_traffic_jam.NAME]})
    assert manager.patch_names() == [ai_trigger_modify.NAME, ai_traffic_jam.NAME]


def test_traffic_payload_requires_long_stuck_window_and_repeated_orders():
    source = Path(__file__).resolve().parents[1] / 'core/patch/ai_trigger_modify.c'
    text = source.read_text()
    assert 's->jam_elapsed<900' in text
    assert 's->jam_orders<3' in text
    assert 'if(!jam_enabled)return 0;' in text
    assert 'seed=(U)I(u,0x10)*1664525u' in text
