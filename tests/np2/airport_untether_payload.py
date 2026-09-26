"""Unregistered airport radio-state prototype; not a proven RE fix."""
from launcher_lib.core.patch.ini_auto_loading_payload import X86


def build_restore_tether(base_va, *, exclude_sender=True):
    """JMP hook at 6F4BB3, after reciprocal RequestUntether completes.

    ESI=this. RadioLinks items/capacity are +E4/+E8; IsTether is +418.
    Restore when a remaining peer is tethered, then replay the seven-byte
    epilogue prefix. Exclude the peer currently being untethered: reciprocal
    calls can otherwise re-tether that peer before its RadioLink is removed.
    The false option retains the naive variant for the regression reproducer.
    """
    x = X86(base_va)
    x.emit(b'\x9c\x60')
    x.emit(b'\x8b\x86\xe4\x00\x00\x00')
    x.emit(b'\x8b\x8e\xe8\x00\x00\x00\x85\xc0')
    x.branch(b'\x0f\x84', 'done')
    x.emit(b'\x85\xc9')
    x.branch(b'\x0f\x8e', 'done')
    x.label('loop')
    x.emit(b'\x8b\x10\x85\xd2')
    x.branch(b'\x0f\x84', 'next')
    if exclude_sender:
        # Native hook stack sender +1C, then pushfd/pushad adds 24h.
        x.emit(b'\x3b\x54\x24\x40')
        x.branch(b'\x0f\x84', 'next')
    x.emit(b'\x80\xba\x18\x04\x00\x00\x00')
    x.branch(b'\x0f\x85', 'restore')
    x.label('next')
    x.emit(b'\x83\xc0\x04\x49')
    x.branch(b'\x0f\x85', 'loop')
    x.branch(b'\xe9', 'done')
    x.label('restore')
    x.emit(b'\xc6\x86\x18\x04\x00\x00\x01')
    x.label('done')
    x.emit(b'\x61\x9d\x5f\x5e\xb8\x01\x00\x00\x00')
    x.jump(0x6F4BBA)
    return x.finish()[0]
