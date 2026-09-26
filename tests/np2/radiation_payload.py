"""Radiation attribution prototype, pending persistent RadSite source storage."""
import struct

from launcher_lib.core.patch.ini_auto_loading_payload import X86


def build_radiation_damage_bridge(base_va, lookup_va, invoker_resolver_va, house_resolver_va):
    """JMP replacement at 4DA603, with EDI=NPSE selected site and ST0=level.

    lookup(EAX=site) returns EAX=invoker ID, EDX=house index; missing is 0/-1.
    It must preserve other registers and the x87 stack. No provider is installed
    yet. This does not assume extra bytes exist in the current 0x78-byte RadSite.
    The original weapon-specific/default factor, warhead and conversion remain.
    """
    x = X86(base_va)
    x.emit(b'\x9c\x60\x89\xf8\x85\xc0')
    x.branch(b'\x0f\x85', 'lookup')
    x.emit(b'\x83\xca\xff')
    x.branch(b'\xe9', 'resolve')
    x.label('lookup')
    x.call(lookup_va)
    x.label('resolve')
    x.call(invoker_resolver_va)
    x.emit(b'\x89\x44\x24\x1c\x89\xd0')  # saved EAX=source, EAX=house index
    x.call(house_resolver_va)
    x.emit(b'\x89\x44\x24\x14\x61\x9d')  # saved EDX=house
    x.emit(b'\x52\x50')  # per-call locals: source, house (safe for nested damage)
    x.emit(b'\x85\xff')
    x.branch(b'\x0f\x84', 'default')
    x.emit(b'\x8b\x7f\x74\x85\xff')
    x.branch(b'\x0f\x84', 'default')
    x.emit(b'\xdc\x8f\x74\x01\x00\x00\x8b\xbf\x90\x01\x00\x00')
    x.branch(b'\xe9', 'convert')
    x.label('default')
    x.emit(b'\x8b\x3d'+struct.pack('<I', 0x8871E0))
    x.emit(b'\xdc\x8f\x18\x18\x00\x00\x8b\xbf\x34\x18\x00\x00')
    x.label('convert')
    x.call(0x7C5F00)
    x.emit(b'\x89\x44\x24\x18')  # original caller's damage local at entry ESP+10
    x.emit(b'\x8d\x54\x24\x18')  # EDX=&original damage local, including callee mutations
    # locals: source, house. ReceiveDamage has seven stack parameters.
    x.emit(b'\xff\x74\x24\x04\x6a\x01\x6a\x00')  # house, prevent escape, !ignore defenses
    x.emit(b'\xff\x74\x24\x0c\x57\x6a\x00\x52')  # source, WH, distance, &damage
    x.emit(b'\x8b\x06\x89\xf1\xff\x90\x6c\x01\x00\x00')
    x.emit(b'\x83\xc4\x08')
    x.jump(0x4DA62F)
    return x.finish()[0]
