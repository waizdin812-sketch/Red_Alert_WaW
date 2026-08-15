from __future__ import print_function

import os
import struct


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PATH = os.path.join(ROOT, "initialpayload_debug.bin")

STAGES = {
    0x01: "HOOK: hook entered",
    0x11: "FAIL: ESI product pointer is null",
    0x12: "FAIL: local Player pointer is null",
    0x13: "FAIL: product Owner is not local Player",
    0x20: "TYPE_OK: GetTechnoType returned a pointer",
    0x21: "FAIL: GetTechnoType returned null",
    0x30: "FORTRESS: product ID matched BFRT or FORTRESS",
    0x31: "FAIL: product ID is not BFRT/FORTRESS",
    0x40: "FAIL: InfantryType array is empty/invalid",
    0x41: "E1_FOUND: numeric E1 type was found",
    0x42: "FAIL: numeric E1 type was not found",
    0x50: "FAIL: passenger capacity/size check failed",
    0x52: "FAIL: E1 CreateObject returned null",
    0x60: "PASSENGER_ADDED: one AddPassenger sequence completed",
    0x70: "SUCCESS: four E1 AddPassenger sequences completed",
}


def main():
    with open(PATH, "rb") as source:
        data = source.read()
    if len(data) != 36:
        raise ValueError("expected a 36-byte record, got %d" % len(data))
    magic, stage, product, work, player, owner, techno_type, e1_type, count = \
        struct.unpack("<4s8I", data)
    if magic != b"IPD1":
        raise ValueError("invalid diagnostic magic: %r" % (magic,))
    print("stage=0x%02X %s" % (stage, STAGES.get(stage, "UNKNOWN")))
    print("product=0x%08X work=0x%08X" % (product, work))
    print("player=0x%08X owner=0x%08X" % (player, owner))
    print("techno_type=0x%08X e1_type=0x%08X passengers=%u" %
          (techno_type, e1_type, count))


if __name__ == "__main__":
    main()