"""Shared NPSE hook assembly for opt-in radar, launcher and particle rules."""
import struct

from .native_hooks import Hooks, HookPatch
from .field_rules_payload import FUNCTIONS


def append_function(x, name):
    entry, origin, relocs, code = FUNCTIONS[name]
    here = x.base_va + len(x.code)
    body = bytearray(code)
    for off in relocs:
        old, = struct.unpack_from('<I', body, off)
        struct.pack_into('<I', body, off, old - origin + here)
    x.emit(body)
    return here + entry


RADAR = {'power': (0x508E56, bytes.fromhex('3bd089542414')),
         'refresh': (0x4F84F1, bytes.fromhex('8a8679570000'))}
PARTICLE = {'frame': (0x62CFB5, bytes.fromhex('ff90e8010000'))}


def radar(base):
    x = Hooks(base, RADAR)
    check = append_function(x, 'radar')
    x.label('power')
    x.emit(bytes.fromhex('3bd0'))  # production >= consumption
    x.branch(b'\x0f\x8d', 'native')
    x.emit(bytes.fromhex('6051'))
    x.call(check)
    x.emit(bytes.fromhex('83c40485c061'))
    x.branch(b'\x0f\x84', 'native')
    x.jump(0x508F2A)  # online; blackout/observer logic has already run
    x.label('native')
    x.resume('power')
    # Building placement can dirty the radar before construction completes.
    # Recheck just the local offline radar, and only during a power deficit.
    x.label('refresh')
    x.emit(bytes.fromhex('803dc00c880000'))
    x.branch(b'\x0f\x85', 'unchanged')
    x.emit(bytes.fromhex('f60584eda8001f'))
    x.branch(b'\x0f\x85', 'unchanged')
    x.emit(bytes.fromhex('3b354c3da800'))
    x.branch(b'\x0f\x85', 'unchanged')
    x.emit(bytes.fromhex('50 8b86a4530000 3b86a8530000 58'))
    x.branch(b'\x0f\x8d', 'unchanged')
    x.emit(bytes.fromhex('60 56'))
    x.call(check)
    x.emit(bytes.fromhex('83c404 85c0 61'))
    x.branch(b'\x0f\x84', 'unchanged')
    x.emit(bytes.fromhex('b001'))
    x.resume('refresh', replay=False)
    x.label('unchanged')
    x.resume('refresh')
    return x.build(b'WAW_RADAR_2\0')


def particle(base):
    x = Hooks(base, PARTICLE)
    choose = append_function(x, 'particle')
    x.label('frame')
    x.emit(PARTICLE['frame'][1])
    x.emit(bytes.fromhex('9c60 50 55 57'))  # original frame, SHP, Particle
    x.call(choose)
    x.emit(bytes.fromhex('83c40c 8944241c 619d'))
    x.resume('frame', replay=False)
    return x.build(b'WAW_PARTICLE_32_1\0')


particle_faces = HookPatch('轨道炮粒子方向', b'.pfaces', PARTICLE, {
    0x62CFB0: bytes.fromhex('be00280000'),
}, particle)
particle_faces.NAME = 'particle_faces'
