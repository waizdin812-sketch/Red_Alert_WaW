"""Native attribution routines under development; not an installable patch yet.

Uses the engine's live TargetIndex, not a cached unit address. The caller must
run on the simulation thread, where object destruction cannot race this lookup.

Anim+180 is mutable native animation ownership and is left untouched. The
experimental source-house index uses Anim+124 (header padding). Full field,
save/load and CRC integration must be verified before installation.
"""
import struct

from launcher_lib.core.patch.ini_auto_loading_payload import X86

TARGET_INDEX = 0x00B0E840
UNIQUE_ID_OFFSET = 0x10
TECHNO_RTTI = (1, 2, 6, 15)  # Unit, Aircraft, Building, Infantry


def build_animation_creation_bridge(base_va, *, trailer=False, source_selector_va=None):
    """Prototype JMP replacement for the impact/trailer constructor CALL.

    Enter with the original constructor arguments and ECX untouched. CALL
    here supplies exactly one return address; a CALL to this bridge would
    instead shift every constructor argument and is not supported.
    Preserve the complete constructor return state before recording attribution.
    D0/124 field compatibility remains a prerequisite for installation.
    """
    x = X86(base_va)
    x.call(0x421EA0)
    x.emit(b'\x9c\x60\x85\xc0')  # preserve constructor result, flags and registers
    x.branch(b'\x0f\x84', 'done')  # null construction: preserve original failure path
    if trailer:
        x.emit(b'\x8b\x96\xd0\x00\x00\x00')  # parent invoker ID
        x.emit(b'\x85\xd2')
        x.branch(b'\x0f\x8e', 'done')
        x.emit(b'\x8b\x8e\x24\x01\x00\x00')  # parent source-house index
    else:
        x.emit(b'\x8b\x96\xb0\x00\x00\x00')  # BulletClass::Owner
        x.emit(b'\x85\xd2')
        x.branch(b'\x0f\x84', 'done')
        if source_selector_va is not None:
            x.emit(b'\x89\xc3\x89\xd0')  # EBX=animation, EAX=direct firer
            x.call(source_selector_va)
            x.emit(b'\x89\xc2\x89\xd8')
        x.emit(b'\x8b\x8a\x1c\x02\x00\x00')  # invoker house
        x.emit(b'\x85\xc9')
        x.branch(b'\x0f\x84', 'no_house')
        x.emit(b'\x8b\x49\x30')  # HouseClass::ArrayIndex (not country index)
        x.branch(b'\xe9', 'house_ready')
        x.label('no_house')
        x.emit(b'\x83\xc9\xff')
        x.label('house_ready')
        x.emit(b'\x8b\x52\x10\x85\xd2')  # invoker ID
        x.branch(b'\x0f\x8e', 'done')
    x.emit(b'\x89\x90\xd0\x00\x00\x00')
    x.emit(b'\x89\x88\x24\x01\x00\x00')
    x.label('done')
    x.emit(b'\x61\x9d')
    x.jump(0x424322 if trailer else 0x469C98)
    return x.finish()[0]


def build_resolve_invoker(base_va):
    """EAX=UniqueID -> EAX=live TechnoClass* or zero; preserve other registers/flags.

    Linear search deliberately avoids native IndexClass lookup's sorting and
    archive mutation. Each candidate is checked for the same ID and Techno RTTI.
    No raw pointer is retained across calls, saves, or destruction.
    """
    x = X86(base_va)
    x.emit(b'\x9c\x60')  # pushfd; pushad
    x.emit(b'\x89\xc3')  # ebx = requested ID
    x.emit(b'\xc7\x44\x24\x1c\0\0\0\0')  # saved EAX = null
    x.emit(b'\x85\xdb')
    x.branch(b'\x0f\x8e', 'done')  # zero/negative IDs are not game units
    x.emit(b'\x8b\x35' + struct.pack('<I', TARGET_INDEX))
    x.emit(b'\x8b\x3d' + struct.pack('<I', TARGET_INDEX + 4))
    x.emit(b'\x85\xf6')
    x.branch(b'\x0f\x84', 'done')
    x.emit(b'\x85\xff')
    x.branch(b'\x0f\x8e', 'done')
    x.label('loop')
    x.emit(b'\x39\x1e')  # cmp [esi], ebx
    x.branch(b'\x0f\x85', 'next')
    x.emit(b'\x8b\x6e\x04\x85\xed')  # ebp = indexed object
    x.branch(b'\x0f\x84', 'done')
    x.emit(b'\x39\x5d' + bytes((UNIQUE_ID_OFFSET,)))
    x.branch(b'\x0f\x85', 'done')
    x.emit(b'\x8b\x45\x00\x89\xe9\xff\x50\x2c')  # WhatAmI(this)
    for kind in TECHNO_RTTI:
        x.emit(b'\x83\xf8' + bytes((kind,)))
        x.branch(b'\x0f\x84', 'found')
    x.branch(b'\xe9', 'done')
    x.label('next')
    x.emit(b'\x83\xc6\x08\x4f')
    x.branch(b'\x0f\x85', 'loop')
    x.branch(b'\xe9', 'done')
    x.label('found')
    # UnInit invalidates a unit before the frame's deferred collection removes
    # its TargetIndex entry. An indexed pointer is not necessarily a live unit.
    # Check only AFTER RTTI validation: other Abstract classes lack these fields.
    x.emit(b'\x80\xbd\x90\x00\x00\x00\x00')  # ObjectClass::IsAlive
    x.branch(b'\x0f\x84', 'done')
    x.emit(b'\x83\x7d\x6c\x00')  # ObjectClass::Health
    x.branch(b'\x0f\x8e', 'done')
    x.emit(b'\x89\x6c\x24\x1c')  # saved EAX = object
    x.label('done')
    x.emit(b'\x61\x9d\xc3')
    return x.finish()[0]


def build_resolve_house(base_va):
    """EAX=house array index -> EAX=House*, preserving other registers/flags.

    Resolve through the current House array, never a stored address. Defeated
    houses remain valid score owners. Do not call FindByIndex, which interprets
    scenario/player selectors rather than directly accepting this array index.
    """
    x = X86(base_va)
    x.emit(b'\x9c\x60\x89\xc3\xc7\x44\x24\x1c\0\0\0\0')
    x.emit(b'\x85\xdb')
    x.branch(b'\x0f\x88', 'done')
    x.emit(b'\x3b\x1d' + struct.pack('<I', 0xA80238))
    x.branch(b'\x0f\x8d', 'done')
    x.emit(b'\x8b\x15' + struct.pack('<I', 0xA8022C))
    x.emit(b'\x85\xd2')
    x.branch(b'\x0f\x84', 'done')
    x.emit(b'\x8b\x04\x9a\x85\xc0')
    x.branch(b'\x0f\x84', 'done')
    x.emit(b'\x39\x58\x30')  # reject mismatching array slot
    x.branch(b'\x0f\x85', 'done')
    x.emit(b'\x89\x44\x24\x1c')
    x.label('done')
    x.emit(b'\x61\x9d\xc3')
    return x.finish()[0]


def build_select_animation_source(base_va, invoker_resolver_va):
    """EAX=direct firer -> EAX=live same-house airstrike designator or direct firer.

    Only aircraft use Airstrike+4C here: buildings being targeted and infantry
    designators can also have Techno+294 populated. Resolve the candidate by
    stable ID and require pointer identity and the same current owning house.
    Must run while direct firer and its Airstrike object are still valid.
    """
    x = X86(base_va)
    x.emit(b'\x9c\x60\x89\xc5\x85\xc0')
    x.branch(b'\x0f\x84', 'done')
    x.emit(b'\x8b\x10\x89\xc1\xff\x52\x2c\x83\xf8\x02')
    x.branch(b'\x0f\x85', 'done')
    x.emit(b'\x8b\x95\x94\x02\x00\x00\x85\xd2')
    x.branch(b'\x0f\x84', 'done')
    x.emit(b'\x8b\x5a\x4c\x85\xdb')
    x.branch(b'\x0f\x84', 'done')
    x.emit(b'\x8b\x43\x10')
    x.call(invoker_resolver_va)
    x.emit(b'\x85\xc0')
    x.branch(b'\x0f\x84', 'done')
    x.emit(b'\x39\xd8')
    x.branch(b'\x0f\x85', 'done')
    x.emit(b'\x8b\x90\x1c\x02\x00\x00\x3b\x95\x1c\x02\x00\x00')
    x.branch(b'\x0f\x85', 'done')
    x.emit(b'\x89\x44\x24\x1c')
    x.label('done')
    x.emit(b'\x61\x9d\xc3')
    return x.finish()[0]


def build_animation_crc_bridge(base_va):
    """JMP replacement of CALL 425443: original ID CRC, then source-house CRC.

    Only attributed animations read +124. Old/unattributed objects may contain
    uninitialized padding there, which must never enter deterministic state.
    Preserve original CRC call's resulting registers/flags for continuation.
    """
    x = X86(base_va)
    x.call(0x4A1D50)
    x.emit(b'\x9c\x60\x83\xbe\xd0\x00\x00\x00\x00')
    x.branch(b'\x0f\x8e', 'done')
    x.emit(b'\xff\xb6\x24\x01\x00\x00\x89\xf9')
    x.call(0x4A1D50)
    x.label('done')
    x.emit(b'\x61\x9d')
    x.jump(0x425448)
    return x.finish()[0]


def build_animation_damage_bridge(base_va, resolver_va, house_resolver_va):
    """Replacement CALL target for 0x424647, pending attribution writers.

    Contract: positive Anim+D0 is a recorded invoker ID; Anim+124 holds its
    recorded house array index (-1 if absent). Other
    animations must retain D0=-1. These writers are not installed yet.
    ECX=coordinates, EDX=damage, ESI=animation. Tail-call the original function
    with its existing return address and fastcall stack arguments intact.
    """
    x = X86(base_va)
    x.emit(b'\x9c\x60')
    x.emit(b'\x8b\x86\xd0\x00\x00\x00\x85\xc0')
    x.branch(b'\x0f\x8e', 'original')
    x.call(resolver_va)
    # Entry stack: return, SourceObject, Warhead, AffectsTiberium, SourceHouse.
    # pushfd+pushad add 36 bytes. Resolver preserves all but EAX.
    x.emit(b'\x89\x44\x24\x28')
    x.emit(b'\x8b\x86\x24\x01\x00\x00')
    x.call(house_resolver_va)
    x.emit(b'\x89\x44\x24\x34')
    x.label('original')
    x.emit(b'\x61\x9d')
    x.jump(0x00489280)
    return x.finish()[0]
