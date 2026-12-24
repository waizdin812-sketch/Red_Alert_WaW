"""Clear selection on parasite attachment and control damage-induced reveal."""
from .native_hooks import HookPatch, Hooks

NAME = 'paralyze_deselect'
SITES = {
    'attach': (0x62AB2B, bytes.fromhex('898d94060000896e28')),
    'damage': (0x702819, bytes.fromhex('8b168bceff92fc000000')),
}


def _build(base):
    x = Hooks(base, SITES)
    # Successful TryInfect only. Read the same primary weapon as UpdateSquid
    # and UpdateParasite without modifying their repeated timer refreshes.
    x.label('attach')
    x.emit(SITES['attach'][1])
    x.emit(bytes.fromhex('9c60 8b01 6a00 ff90f8030000'))
    for load in ('8b00', '8b80ac000000'):
        x.emit(bytes.fromhex('85c0'))
        x.branch(b'\x0f\x84', 'done')
        x.emit(bytes.fromhex(load))
    x.emit(bytes.fromhex('85c0'))
    x.branch(b'\x0f\x84', 'done')
    x.emit(bytes.fromhex('81b870010000ff7f0000'))
    x.branch(b'\x0f\x85', 'done')
    x.emit(bytes.fromhex('8b4628 85c0'))
    x.branch(b'\x0f\x84', 'done')
    x.emit(bytes.fromhex('80b88300000000'))
    x.branch(b'\x0f\x84', 'done')
    x.emit(bytes.fromhex('8b881c020000 85c9'))
    x.branch(b'\x0f\x84', 'done')
    x.emit(bytes.fromhex('80b9ed01000000'))
    x.branch(b'\x0f\x84', 'done')
    x.emit(bytes.fromhex('8bc8 8b10 ff9250010000'))  # virtual Deselect
    x.label('done')
    x.emit(bytes.fromhex('619d'))
    x.resume('attach', replay=False)

    x.label('damage')
    # ReceiveDamage has 0xB4 locals, four saved registers and WH arg 3.
    x.emit(bytes.fromhex('60 8b9424f0000000 85d2'))
    x.branch(b'\x0f\x84', 'native')
    x.emit(bytes.fromhex('8b0d48708800 85c9'))
    x.branch(b'\x0f\x84', 'native')
    x.emit(bytes.fromhex('6a0168'))
    x.address('key')
    x.emit(bytes.fromhex('83c22452'))
    x.call(0x5295F0)
    x.emit(bytes.fromhex('84c0'))
    x.branch(b'\x0f\x84', 'skip')
    x.label('native')
    x.emit(b'\x61')
    x.resume('damage')
    x.label('skip')
    x.emit(b'\x61')
    x.resume('damage', replay=False)
    x.label('key')
    x.emit(b'CanDecloak\0')
    return x.build(b'WAW_PARALYZE_DESELECT_V2\0')


_patch = HookPatch(NAME, b'.parsel', SITES, {
    0x62AB27: bytes.fromhex('8b4e245f'),
}, _build)
apply, remove, is_applied = _patch.apply, _patch.remove, _patch.is_applied
