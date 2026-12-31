"""Keep the four 60-button strips within their native allocation."""
from .native_hooks import HookPatch, Hooks

NAME = 'sidebar_rows'
# Last two instructions of signed division by 50. All callers use the
# quotient, including layout, button registration, redraw and navigation.
SITES = {}
for signature, addresses in (
    ('c1e81f03d0', (0x6a5234,0x6a6661,0x6a6a9f,0x6a6b70,0x6a6bc7,0x6a6d95,
                    0x6a7b9d,0x6a8268,0x6a8376,0x6a88cb,0x6a8987,0x6a8a3c,
                    0x6a8aa3,0x6a8ba2,0x6a943c,0x6a9637,0x6aa669,0x6abf58,0x6ac392)),
    ('c1e91f03d1', (0x6a672e,0x6a698f,0x6a7520,0x6a7678,0x6a79ff,0x6a7be2,0x6a7cd4,0x6a7f4d)),
    ('c1e91f03c1', (0x6ac421,0x6ac471)),
):
    for va in addresses:
        SITES[f'rows_{va:x}'] = va, bytes.fromhex(signature)


def build(base):
    x = Hooks(base, SITES)
    for name, (va, original) in SITES.items():
        x.label(name)
        x.emit(original)
        # Preserve the original ADD flags and leave negative counts alone.
        x.emit(bytes.fromhex('9c 83f81e 7e05 b81e000000 9d' if original[-1] == 0xc1
                             else '9c 83fa1e 7e05 ba1e000000 9d'))
        x.resume(name, replay=False)
    return x.build(b'NP2_SIDEBAR_ROWS_V1\0')


_patch = HookPatch(NAME, b'.rows30', SITES, {
    0x6abf96: bytes.fromhex('ff5264 8b16 8bce ff5248'),
    0x6abfb2: bytes.fromhex('81c6200d0000 81fe00b3b000'),
}, build)
apply, remove, is_applied = _patch.apply, _patch.remove, _patch.is_applied
