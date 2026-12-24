"""The application launches the installed game without loading the compiler."""
from pathlib import Path

import pytest


@pytest.mark.parametrize('file', [
    'core/game_launch.py', 'core/game_start_diagnostics.py', 'core/threads.py',
    'core/user_config.py', 'core/version_mixin.py',
    'ui/singleplayer_window.py', 'ui/multiplayer_window.py',
])
def test_launcher_has_no_exe_patch_stage(file):
    source = (Path(__file__).resolve().parents[1] / file).read_text(encoding='utf-8-sig')
    for token in ('core.patch', 'NP2_compiler', 'PagePatchPreparation', 'PatchExe',
                  'patch_list', 'patch_lock', 'wait_for_patch', '_page_patch'):
        assert token not in source
