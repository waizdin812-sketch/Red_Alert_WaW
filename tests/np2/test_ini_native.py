"""Execute the production autoload payload with synthetic native engine APIs.

Run: conda run -n waw2 python -B tests/np2/test_ini_native.py
This checks the payload ABI and parsing; it is not a game behavior test.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tests.np2.test_attribution_native import (
    BIAS, BRIDGE, SOURCE, ARGS, REGS, Fixture, dword, run_fixtures,
)
from launcher_lib.core.patch.ini_auto_loading_payload import X86, build_stub

TYPE, INFANTRY, PASSENGER, INI = (BIAS + x for x in (0xE06000, 0xE07000, 0xE08000, 0xE09000))
TRANSPORT_VT, TYPE_VT, PASSENGER_VT = (BIAS + x for x in (0xE0A000, 0xE0B000, 0xE0C000))
COUNTS = BIAS + 0xE00300


def fixture(boolean, passengers, loaded, *, open_topped=False, create_failure=False):
    f = Fixture('autoload %r %r open=%s failure=%s' %
                (boolean, passengers, open_topped, create_failure))
    f.prototype(BRIDGE, build_stub(BRIDGE))
    f.x.jump(BRIDGE)
    f.capture(BIAS + 0x4FB650)
    f.put(SOURCE + 0x21C, dword(0x112233))
    f.put(TYPE + 0x24, b'TRANSPORT\0')
    f.put(TYPE + 0x5E4, bytes((int(open_topped),)))
    f.put(INFANTRY, dword(TYPE_VT))
    f.put(INFANTRY + 0x24, b'E1\0')
    f.put(PASSENGER, dword(PASSENGER_VT))
    f.put(BIAS + 0x887048, dword(INI))
    f.put(INI, dword(0x7E1AF4))  # identity comparison only; never dereferenced as code
    f.put(BIAS + 0xA8E34C, dword(BIAS + 0xE0D000))
    f.put(BIAS + 0xA8E358, dword(1))
    f.put(BIAS + 0xE0D000, dword(INFANTRY))

    # CompletedProduction must run before accessing transport's virtual table.
    completed = X86(BIAS + 0x4CA1A0)
    completed.emit(b'\xff\x05' + dword(COUNTS))
    completed.emit(b'\x89\x0d' + dword(ARGS))
    completed.emit(b'\xc7\x05' + dword(SOURCE, TRANSPORT_VT))
    completed.emit(b'\xb8' + dword(0x8765) + b'\xb9' + dword(0x9999))
    completed.emit(b'\x68' + dword(0x203) + b'\x9d\xc3')
    f.put(BIAS + 0x4CA1A0, completed.finish()[0])
    f.expect(COUNTS, 1)
    f.expect(ARGS, REGS['ebx'])
    f.expect_registers(eax=0x8765, ecx=0x9999)

    f.put(TRANSPORT_VT + 0x84, dword(BIAS + 0xD04000))
    f.put(BIAS + 0xD04000, b'\xb8' + dword(TYPE) + b'\xc3')

    # ReadString: record this/section and copy a NUL-terminated fixture value.
    read = X86(BIAS + 0x528A10)
    read.emit(b'\x89\x0d' + dword(ARGS + 4))
    read.emit(b'\x8b\x44\x24\x04\xa3' + dword(ARGS + 8))
    read.emit(b'\xff\x05' + dword(COUNTS + 4))
    read.emit(b'\x56\x57\x8b\x7c\x24\x18')
    read.emit(b'\x83\x3d' + dword(COUNTS + 4) + b'\x01')
    read.branch(b'\x0f\x85', 'list')
    read.emit(b'\xbe' + dword(BIAS + 0xE0D100))
    read.emit(b'\xb9' + dword(len(boolean) + 1))
    read.branch(b'\xe9', 'copy')
    read.label('list')
    read.emit(b'\xbe' + dword(BIAS + 0xE0D200))
    read.emit(b'\xb9' + dword(len(passengers) + 1))
    read.label('copy')
    read.emit(b'\x8b\xc1\x48\xf3\xa4\x5f\x5e\xc2\x14\x00')
    f.put(BIAS + 0x528A10, read.finish()[0])
    f.put(BIAS + 0xE0D100, boolean.encode('ascii') + b'\0')
    f.put(BIAS + 0xE0D200, passengers.encode('ascii') + b'\0')
    enabled = boolean.strip().lower() in ('yes', 'true', 'on', '1')
    f.expect(COUNTS + 4, 2 if enabled else 1)
    f.expect(ARGS + 4, INI)
    f.expect(ARGS + 8, TYPE + 0x24)

    def callback(address, counter_offset, arguments, result=1, pop=0):
        x = X86(address)
        x.emit(b'\xff\x05' + dword(COUNTS + counter_offset))
        # Last this and explicit argument are enough to detect stack shifts.
        x.emit(b'\x89\x0d' + dword(ARGS + counter_offset * 4))
        if arguments:
            x.emit(b'\x8b\x44\x24\x04\xa3' + dword(ARGS + counter_offset * 4 + 4))
        x.emit(b'\xb8' + dword(result))
        x.emit(b'\xb9' + dword(0xAABB) + b'\xba' + dword(0xCCDD))
        x.emit(b'\xc2' + pop.to_bytes(2, 'little') if pop else b'\xc3')
        f.put(address, x.finish()[0])

    f.put(TYPE_VT + 0x8C, dword(BIAS + 0xD04100))
    callback(BIAS + 0xD04100, 8, True, result=0 if create_failure else PASSENGER, pop=4)
    f.put(PASSENGER_VT + 0x1B4, dword(BIAS + 0xD04200))
    callback(BIAS + 0xD04200, 12, True, pop=4)
    f.put(PASSENGER_VT + 0xD4, dword(BIAS + 0xD04300))
    callback(BIAS + 0xD04300, 16, False)
    callback(BIAS + 0x710470, 20, True, pop=4)
    callback(BIAS + 0x4733A0, 24, True, pop=4)
    f.expect(COUNTS + 8, 1 if create_failure else loaded)
    for offset in (12, 16, 24):
        f.expect(COUNTS + offset, loaded)
    f.expect(COUNTS + 20, loaded if open_topped else 0)
    if loaded:
        for offset, this, arg in ((8, INFANTRY, 0x112233),
                                  (12, PASSENGER, SOURCE + 0x9C),
                                  (24, SOURCE + 0x114, PASSENGER)):
            f.expect(ARGS + offset * 4, this)
            f.expect(ARGS + offset * 4 + 4, arg)
        f.expect(ARGS + 16 * 4, PASSENGER)
        if open_topped:
            f.expect(ARGS + 20 * 4, SOURCE)
            f.expect(ARGS + 20 * 4 + 4, PASSENGER)
        f.expect(PASSENGER + 0x11C, SOURCE)
    return f


if __name__ == '__main__':
    run_fixtures([
        fixture('no', 'E1', 0), fixture('yesplease', 'E1', 0),
        fixture(' \tYeS\t ', ' e1 ,missing, , E1\t', 2),
        fixture('true', 'E1', 1, open_topped=True),
        fixture('ON', 'missing,E1', 1), fixture('1', '', 0),
        fixture('yes', ','.join(['E1'] * 35), 32),
        fixture('yes', 'E1', 0, create_failure=True),
    ])
