"""Evaluate eligible radar buildings before the power ratio early exit."""
from .field_rules import RADAR, radar
from .native_hooks import HookPatch

NAME = 'no_power_radar'
SECTION_NAME = b'.npradar'
_patch = HookPatch('断电后继续使用雷达', SECTION_NAME, RADAR, {
    0x508E4A: bytes.fromhex('8b91a45300008b81a8530000'),
    0x508F20: bytes.fromhex('ff92d4010000'),
    0x508F2A: bytes.fromhex('c644241001'),
}, radar)
apply = _patch.apply
remove = _patch.remove
is_applied = _patch.is_applied
