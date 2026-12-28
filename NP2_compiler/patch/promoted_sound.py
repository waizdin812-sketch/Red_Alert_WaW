"""Replace the EVA name only at the two native promotion announcements."""
import struct

from . import promoted_sound_payload as payload
from .native_hooks import HookPatch, Hooks

NAME = 'promoted_sound'
SITES = {name: (va, bytes.fromhex('b938318400')) for name, va in
         [('elite', 0x6FA0C6), ('veteran', 0xC2EC78)]}


def build(base):
    image = bytearray(payload.IMAGE)
    for offset in payload.META['relocs']:
        value, = struct.unpack_from('<I', image, offset)
        struct.pack_into('<I', image, offset, value + base - payload.META['image_base'])
    x = Hooks(base, SITES)
    x.emit(image)
    for name in SITES:
        x.label(name)
        x.emit(bytes.fromhex('60 56'))
        x.call(base + payload.META['exports']['promoted_sound_hook'])
        x.emit(bytes.fromhex('83c404 89442418 61'))  # replace saved ECX
        x.resume(name, replay=False)
    return x.build(b'WAW_PROMOTED_SOUND_V2\0')


_patch = HookPatch(NAME, b'.promsnd', SITES, {0x702FF5: bytes.fromhex('8b078bcfff5038')}, build)
apply, remove, is_applied = _patch.apply, _patch.remove, _patch.is_applied
