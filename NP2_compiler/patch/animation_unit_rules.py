"""Read an opt-in boolean from the firing Techno's rules section (NPSE 359)."""
import struct

from .ini_auto_loading_payload import CCINI_VTABLE_VA, RULES_INI_POINTER_VA, X86


def unit_flag_reader(key):
    """Position-independent thiscall helper: ECX = Techno, EAX = boolean."""
    x = X86(0)
    x.emit(bytes.fromhex('85c9'))  # Null firing unit.
    x.branch(b'\x0f\x84', 'no')
    x.emit(bytes.fromhex('8b01 ff9084000000 85c0'))  # Techno.GetType().
    x.branch(b'\x0f\x84', 'no')
    x.emit(bytes.fromhex('8d5024 803a00'))  # Type ID is inline at +24h.
    x.branch(b'\x0f\x84', 'no')
    x.emit(b'\x8b\x0d' + struct.pack('<I', RULES_INI_POINTER_VA) + b'\x85\xc9')
    x.branch(b'\x0f\x84', 'no')
    x.emit(b'\x81\x39' + struct.pack('<I', CCINI_VTABLE_VA))
    x.branch(b'\x0f\x85', 'no')
    x.emit(b'\x6a\x00')  # ReadBool defaults to false.
    x.branch(b'\xe8', 'read')  # Get the adjacent key string's address.
    x.emit(key + b'\0')
    x.label('read')
    x.emit(bytes.fromhex('58 50 52 b8f0955200 ffd0 0fb6c0 c3'))
    x.label('no')
    x.emit(bytes.fromhex('31c0 c3'))
    return x.finish()[0]


def type_flag_reader(key, *, art):
    """ECX points to an AnimType or WeaponType. Missing keys default to no."""
    x = X86(0)
    x.emit(bytes.fromhex('85c9'))
    x.branch(b'\x0f\x84', 'no')
    x.emit(bytes.fromhex('8d5124 803a00'))
    x.branch(b'\x0f\x84', 'no')
    x.emit(bytes.fromhex('b980718800' if art else '8b0d48708800'))
    x.emit(bytes.fromhex('85c9'))
    x.branch(b'\x0f\x84', 'no')
    x.emit(b'\x6a\x00')
    x.branch(b'\xe8', 'read')
    x.emit(key + b'\0')
    x.label('read')
    x.emit(bytes.fromhex('58 50 52 b8f0955200 ffd0 0fb6c0 c3'))
    x.label('no')
    x.emit(bytes.fromhex('31c0 c3'))
    return x.finish()[0]
