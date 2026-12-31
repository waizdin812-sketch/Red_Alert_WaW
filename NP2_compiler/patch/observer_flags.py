"""WaW spectator flags. Country IDs are independent of Countries list order."""
from .native_hooks import Hooks, HookPatch
from .observer_flag_images import FLAGS

NAME = 'observer_flags'
SITES = {'flag': (0x6AA164, bytes.fromhex('8b80b8000000'))}


def build(base):
    x = Hooks(base, SITES)
    x.label('flag')
    # EAX = country type, ESI = house. Only replace ESI on a match.
    x.emit(bytes.fromhex('51 52'))
    for country in FLAGS:
        miss = 'next_' + country
        for i, value in enumerate(country.lower().encode('ascii')):
            x.emit(bytes((0x8a, 0x50, 0x24+i, 0x80, 0xca, 32, 0x80, 0xfa, value)))
            x.branch(b'\x0f\x85', miss)
        x.emit(bytes((0x80, 0x78, 0x24+len(country), 0)))
        x.branch(b'\x0f\x85', miss)
        x.emit(bytes.fromhex('5a 59 be'))
        x.address(country)
        x.emit(bytes.fromhex('31c0'))  # non-Yuri observer palette
        x.jump(0x6AA1DB)
        x.label(miss)
    x.emit(bytes.fromhex('5a 59'))
    x.resume('flag')
    for country, shape in FLAGS.items():
        x.label(country)
        x.emit(shape)
    return x.build(b'WAW_OBSERVER_FLAGS_V1\0')


_patch = HookPatch(NAME, b'.obsflag', SITES, {
    0x6AA159: bytes.fromhex('8b4634 85c0'),
    0x6AA1DB: bytes.fromhex('85f6 0f84eb000000'),
    0x6AA2BA: bytes.fromhex('8b15d0f68700'),
}, build)
apply, remove, is_applied = _patch.apply, _patch.remove, _patch.is_applied
