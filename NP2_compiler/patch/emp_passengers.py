"""Use the transport's accepted EMP and current passenger relationship."""
from .native_hooks import HookPatch, Hooks

NAME = 'emp_passengers'
SITES = {
    'init': (0x75D01A, bytes.fromhex('889d6e010000')),
    'parse': (0x75D7AC, bytes.fromhex('8a8e54010000')),
    'emp': (0xB9914C, bytes.fromhex('8b07898604050000')),
    'fire': (0x6FC5C7, bytes.fromhex('8b881c010000')),
}


def _image(base):
    x = Hooks(base, SITES)
    # Warhead padding between BombDisarm and Paralyzes.
    x.label('init')
    x.emit(bytes.fromhex('889d6f010000'))
    x.resume('init')
    x.warhead_bool(0x16F, b'PassengersEMP')
    # Only reached after immunity and duration checks. Store a two-byte
    # marker in Object alignment padding. A replacement EMP updates it.
    x.label('emp')
    x.emit(bytes.fromhex('9c50 8b442438 8a806f010000 b4e7 66898692000000 589d'))
    x.resume('emp')
    # EAX = current transporter of an open-topped passenger in CanFire.
    x.label('fire')
    x.emit(bytes.fromhex('6681b89200000001e7'))
    x.branch(b'\x0f\x85', 'normal')
    x.emit(bytes.fromhex('83b80405000000'))
    x.branch(b'\x0f\x8e', 'normal')
    x.jump(0x6FC0DF)  # FireError::REARM, retry when the timer expires
    x.label('normal')
    x.resume('fire')
    return x.build(b'WAW_EMP_PASSENGERS_V1\0')


_patch = HookPatch(NAME, b'.psemp', SITES, {
    0xB95100: bytes.fromhex('8b4424308a8054010000'),
    0x6FC5BD: bytes.fromhex('8b861c01000085c0740e'),
}, _image)
apply, remove, is_applied = _patch.apply, _patch.remove, _patch.is_applied
