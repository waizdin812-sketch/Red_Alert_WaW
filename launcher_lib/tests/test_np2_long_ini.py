import shutil
from pathlib import Path

from launcher_lib.core.patch import np2_long_ini as patch

ROOT = Path(__file__).resolve().parents[2]


def test_ai_strategy_lists_use_extended_stack_buffers(tmp_path):
    source = ROOT / 'NP2_compiler/base/gamemd.exe'
    target = tmp_path / 'gamemd.exe'
    shutil.copyfile(source, target)
    original = target.read_bytes()

    result = patch.apply(target)

    assert result['success'], result
    assert patch.is_applied(target)
    assert patch.apply(target)['patches_applied'] == 0
    data = target.read_bytes()
    assert len(data) == len(original)
    assert patch._read(data, 0x672B18, 5) == patch.BUFFER_ORIGINAL
    for site in patch.BUFFER_SITES:
        assert patch._read(data, site, 5) == patch.BUFFER_REPLACEMENT
    # The loader's largest local buffer begins at ESP+0x48. The expanded
    # 0x480-byte allocation leaves room for its 0x448-byte read limit.
    frame_size = int.from_bytes(patch.FRAME_REPLACEMENT[2:6], 'little')
    buffer_size = int.from_bytes(patch.BUFFER_REPLACEMENT[1:5], 'little')
    assert frame_size >= buffer_size
    assert frame_size >= 0x48 + 0x448
    assert buffer_size == 0x448
    assert patch.remove(target)['success']
    restored = target.read_bytes()
    from launcher_lib.core.patch.fix_rng import _va_offset
    for site, value in ((patch.FRAME_SITE, patch.FRAME_ORIGINAL), *(
            (site, patch.BUFFER_ORIGINAL) for site in patch.BUFFER_SITES)):
        offset = _va_offset(restored, site)
        assert restored[offset:offset+len(value)] == value
