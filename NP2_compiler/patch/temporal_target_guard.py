"""Validate the victim's TemporalTargetingMe before the native Update call."""
from .native_hooks import HookPatch, Hooks

NAME = 'temporal_target_guard'
# NPSE #359 has a different BuildingClass update layout from vanilla YR.
_EAX = bytes.fromhex('8b8e78020000 85c9 7405 8b01 ff505c')
_EDX = bytes.fromhex('8b8e78020000 85c9 7405 8b11 ff525c')
SITES = {
    'infantry': (0x51BB6E, _EAX),
    'vehicle': (0x736204, _EAX),
    'aircraft': (0x414BDB, _EDX),
    'building': (0x43FDA3, _EDX),
}


def build(base):
    x = Hooks(base, SITES)
    for name, (_, original) in SITES.items():
        x.label(name)
        x.emit(original[:8])  # ecx = victim->TemporalTargetingMe, test ecx
        x.branch(b'\x0f\x84', name + '_done')
        x.emit(b'\x60')  # pushad, preserve the exact native call context
        x.branch(b'\xe8', 'validate')
        x.emit(b'\x61')  # popad preserves ZF
        x.branch(b'\x0f\x85', name + '_done')
        x.emit(original[10:])  # verified, call Update with the original stack
        x.label(name + '_done')
        x.resume(name, replay=False)

    # ESI = victim. Search TemporalClass::Array without dereferencing ECX.
    # DynamicVector layout: Items +4, Capacity +8, Count +16.
    x.label('validate')
    x.emit(bytes.fromhex('a1 70ecb000 85c0'))  # count
    x.branch(b'\x0f\x8e', 'release')
    x.emit(bytes.fromhex('3b05 68ecb000'))
    x.branch(b'\x0f\x87', 'release')
    x.emit(bytes.fromhex('8b15 64ecb000 85d2'))
    x.branch(b'\x0f\x84', 'release')
    x.label('scan')
    x.emit(bytes.fromhex('48 390c82'))  # --eax, cmp [edx+eax*4],ecx
    x.branch(b'\x0f\x84', 'member')
    x.emit(bytes.fromhex('85c0'))
    x.branch(b'\x0f\x85', 'scan')
    x.branch(b'\xe9', 'release')
    x.label('member')
    x.emit(bytes.fromhex('8139 80517f00'))  # TemporalClass vtable
    x.branch(b'\x0f\x85', 'release')
    x.emit(bytes.fromhex('3971 28'))  # effect->Target == victim, also catches reuse
    x.branch(b'\x0f\x85', 'release')
    x.emit(b'\xc3')  # ZF=1

    # Mirror the victim side of LetGo (71AC0E..71AC5D). Never write to
    # the old effect or its helpers. No Limbo, deletion or RNG changes.
    x.label('release')
    x.emit(bytes.fromhex('31c0 8986 78020000 8886 70020000'))
    x.emit(bytes.fromhex('8bce 8b01 ff502c 83f8 06'))  # WhatAmI == Building
    x.branch(b'\x0f\x85', 'redraw')
    x.emit(bytes.fromhex('8b86 1c020000 85c0'))
    x.branch(b'\x0f\x84', 'redraw')
    x.emit(bytes.fromhex('c680 78570000 01 8bce'))
    x.call(0x452210)
    x.emit(bytes.fromhex('8b86 1c020000 85c0'))
    x.branch(b'\x0f\x84', 'redraw')
    x.emit(bytes.fromhex('c680 fc010000 01'))
    x.label('redraw')
    x.emit(bytes.fromhex('8bce 8b01 6a02 ff90 24010000'))
    x.emit(bytes.fromhex('83c8ff c3'))  # ZF=0, skip Update
    return x.build(b'WAW_TEMPORAL_TARGET_GUARD_V1\0')


_patch = HookPatch(NAME, b'.tguard', SITES, {
    0x7F51DC: bytes.fromhex('60a77100'),
    0x71AC0E: bytes.fromhex('899878020000 8b4628 889870020000'),
    0x71AC3D: bytes.fromhex('e8ce75d3ff'),
}, build)
apply, remove, is_applied = _patch.apply, _patch.remove, _patch.is_applied
