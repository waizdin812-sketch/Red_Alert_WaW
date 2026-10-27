#!/usr/bin/env python3
"""Generate a debugger-neutral breakpoint/logging plan for gamemd.exe RE analysis."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

BREAKPOINTS = [
    {
        "address": "0x0069873D",
        "role": "state-collection-loop",
        "record": ["frame counter", "current object/index registers", "command queue pointer"],
    },
    {
        "address": "0x0064C6F0",
        "role": "framesync-event-crc-compare",
        "record": ["EAX event-ring record pointer/index derivation", "EDX=[0x00B04474+(((event_frame-event_slot)&0xff)*4)]", "ESI=[event_record+0x07]", "event frame [record+0x03]", "event slot byte [record+0x0D]", "event type [record]", "event ID [record+0x02]", "current frame [0x00A8ED84]", "EFLAGS", "call stack"],
    },
    {
        "address": "0x0064C6F2",
        "role": "framesync-event-crc-mismatch-branch",
        "record": ["same fields as 0x0064C6F0", "branch outcome / next instruction"],
    },
    {
        "address": "0x0064DAB0",
        "role": "per-frame-state-crc-calculation",
        "record": ["frame [0x00A8ED84]", "result [0x00AC51FC]", "call stack", "CRC checkpoint after each major collection loop; see crc_checkpoint_sites", "tracked object/global inputs if practical"],
    },
    {
        "address": "0x0064DE3F",
        "role": "main-crc-final-xor-state-call",
        "record": ["ECX points to state structure", "byte [ECX] enable flag", "indices [ECX+4]/[ECX+8]", "current/peer DWORD slots", "return EAX", "main accumulator before and after call"],
    },
    {
        "address": "0x0064DB4A",
        "role": "main-crc-checkpoint-entity-set-1",
        "record": ["frame [0x00A8ED84]", "CRC accumulator [0x00AC51FC] after loop over [0x00A83DEC] count [0x00A83DF8]", "object pointer/index and contributing source fields"],
    },
    {
        "address": "0x0064DC0E",
        "role": "main-crc-checkpoint-entity-set-2",
        "record": ["frame [0x00A8ED84]", "CRC accumulator [0x00AC51FC] after loop over [0x008B410C] count [0x008B4118]", "object pointer/index and contributing source fields"],
    },
    {
        "address": "0x0064DCA6",
        "role": "main-crc-checkpoint-entity-set-3",
        "record": ["frame [0x00A8ED84]", "CRC accumulator [0x00AC51FC] after loop over [0x00A8EB44] count [0x00A8EB50]", "object pointer/index and contributing source fields"],
    },
    {
        "address": "0x0064DCDD",
        "role": "main-crc-checkpoint-object-category-arrays",
        "record": ["frame [0x00A8ED84]", "CRC accumulator [0x00AC51FC] during fixed object-category array traversal", "category base/index and object pointer"],
    },
    {
        "address": "0x0064DD73",
        "role": "main-crc-checkpoint-map-layers",
        "record": ["frame [0x00A8ED84]", "CRC accumulator [0x00AC51FC] after per-object map-layer update", "layer base/index, object pointer and object type"],
    },
    {
        "address": "0x0064DE1F",
        "role": "main-crc-checkpoint-logic-layer",
        "record": ["frame [0x00A8ED84]", "CRC accumulator [0x00AC51FC] after per-object logic-layer update", "logic object pointer/index and type"],
    },
    {
        "address": "0x0064DE3F",
        "role": "player-diagnostic-state-capture",
        "record": ["player index and object pointer", "per-player CRC accumulator [0x00AC51FC]", "player identity/house", "report-side diagnostic only; not a component of the main frame CRC"],
    },
    {
        "address": "0x0064731C",
        "role": "framesync-crc-ring-buffer-store",
        "record": ["frame [0x00A8ED84]", "CRC [0x00AC51FC]", "ring index frame&0xff", "stored value [0x00B04474+index*4]"],
    },
    {
        "address": "0x0064DEA0",
        "role": "sync-report-writer-entry",
        "record": ["ECX", "[0x00A83D4C]", "DWORD [[0x00A83D4C]+0x30]", "frame counter", "caller return address"],
    },
    {
        "address": "0x0064DEC4",
        "role": "sync-report-filename-format-call-1",
        "record": ["format string at 0x838EB0", "DWORD [[0x00A83D4C]+0x30]", "output buffer pointer", "stack arguments"],
    },
    {
        "address": "0x006516F0",
        "role": "sync-report-writer-2-entry",
        "record": ["ECX/EDI", "EDX", "DWORD [[0x00A83D4C]+0x30]", "frame counter", "caller return address"],
    },
    {
        "address": "0x00651716",
        "role": "sync-report-filename-format-call-2",
        "record": ["format string at 0x839194", "EDI", "DWORD [[0x00A83D4C]+0x30]", "output buffer pointer", "stack arguments"],
    },
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    result = {
        "target": "gamemd.exe",
        "image_base": "0x00400000",
        "breakpoints": BREAKPOINTS,
        "crc_checkpoint_sites": [
            {"address": "0x0064DAB0", "label": "reset and begin main frame CRC"},
            {"address": "0x0064DB4A", "label": "after first object collection [0x00A83DEC/count 0x00A83DF8]"},
            {"address": "0x0064DC0E", "label": "after second object collection [0x008B410C/count 0x008B4118]"},
            {"address": "0x0064DCA6", "label": "after third object collection [0x00A8EB44/count 0x00A8EB50]"},
            {"address": "0x0064DCDD", "label": "within fixed object-category array traversal; checkpoint accumulator and current category"},
            {"address": "0x0064DD73", "label": "map-layer per-object accumulator update"},
            {"address": "0x0064DE1F", "label": "logic-layer per-object accumulator update"},
            {"address": "0x0064DE3F", "label": "call into XOR ring-state updater; capture passed structure/indices/slots and accumulator before/after"},
            {"address": "0x0064DE44", "label": "main accumulator read immediately after XOR ring-state updater"},
            {"address": "0x0064DE4A", "label": "main accumulator write after adding XOR ring-state updater return"},
        ],
        "crc_checkpoint_sites": [
            {"address": "0x0064DAB0", "label": "reset and begin frame CRC; object collection [0x00A83DEC/count 0x00A83DF8]"},
            {"address": "0x0064DAF?", "label": "after second object collection [0x008B410C/count 0x008B4118]; resolve exact instruction in debugger before use"},
            {"address": "0x0064DB?", "label": "after third object collection [0x00A8EB44/count 0x00A8EB50]; resolve exact instruction in debugger before use"},
            {"address": "0x0064DB?", "label": "after global/player-byte and object-category loops; resolve exact instruction in debugger before use"},
            {"address": "0x0064DE3F", "label": "FUN_00650A90 enters per-player report accumulator; separate from main frame CRC"},
        ],
        "capture_protocol": [
            "Run all clients with identical binary/configuration manifests.",
            "At every breakpoint record the same frame and register/memory fields on every client.",
            "The first breakpoint whose values differ is evidence of the earliest observable divergence.",
            "Do not patch or continue past a report call until the register and stack snapshot is saved.",
        ],
        "interpretation": {
            "0x0064C6F0": "Actual CMP EDX,ESI in FUN_0064C380: EDX is the locally computed per-frame CRC ring entry [0x00B04474+((event frame-event slot)&0xff)*4]; ESI is the CRC carried in the type-0x1c event record at +0x07.",
            "0x0064C6F2": "JNZ to 0x0064CC61 enters report generation after the per-frame CRC mismatch.",
            "0x0064DAB0": "FUN_0064DAB0 calculates the state CRC in [0x00AC51FC]; called by the frame-sync paths before storing the CRC ring entry.",
            "0x0064DE3F/0x0064DE44/0x0064DE4A": "FUN_0064DAB0 calls FUN_0065C780 with ECX pointing at a ring-state structure; the return is then added to the running main accumulator. Capture the passed structure and its meaning before calling it RNG; this routine is a generic XOR ring-state updater until its caller context proves more.",
            "0x0064DB4A/0x0064DC0E/0x0064DCA6": "Instruction addresses are MOV writes to [0x00AC51FC] after their respective indexed object loops; live context registers/indices are required to identify the exact collection element.",
            "0x0064DCDD/0x0064DD73/0x0064DE1F": "Instruction addresses are confirmed writes to [0x00AC51FC] inside later object-category, map-layer and logic-layer traversal loops. These are snapshots of the running accumulator, not independent section hashes.",
            "0x0064DE3F": "Calls FUN_00650A90 after the main frame CRC calculation. FUN_00650A90 resets [0x00AC51FC] per player and calculates report-side House/Infantry/Building/Aircraft CRCs; these are diagnostic section accumulators and do not feed back into the already calculated main frame CRC.",
            "crc_checkpoint_sites": "The function has sequential aggregation loops and report labels; checkpoint boundaries must be resolved against exact instruction addresses in the matching binary before setting live breakpoints. Do not treat guessed addresses as valid breakpoints.",
            "0x0064731C": "Stores [0x00AC51FC] into [0x00B04474+(frame&0xff)*4].",
            "0x0064CCF2": "Loads TXT_OUT_OF_SYNC later in the mismatch/report path; it is a notification result point, not the trigger comparison.",
            "0x0064DEA0": "SYNC report writer entry; the filename format call is at 0x0064DEC4 (0x0064DEC5 is inside its immediate operand).",
            "0x006516F0": "Second SYNC report writer; at 0x00651716 it formats SYNC%01d_%03d.TXT using EDI and [0x00A83D4C]+0x30. Their semantic identities require runtime validation.",
        },
        "excluded_candidates": {
            "0x00698A2D": "TEST AL,2 in a configuration/debug-option loading path; not a validated runtime RE check.",
            "0x00698C35": "conditional JNE, not a comparison. Nearby CMP instructions at 0x00698C24 and 0x00698C37 compare values while parsing PrintCRC configuration; not validated game-state sync checks.",
            "0x00698A41/0x00698C5A": "nearby calls are part of SyncBug/PrintCRC option parsing/report setup and remain unvalidated as runtime RE events.",
        },
        "limitations": [
            "Addresses are valid for gamemd.exe SHA-256 0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba only.",
            "The plan does not attach to or execute the game and cannot prove runtime behavior by itself.",
            "ASLR, a different patch build, or a different executable requires regenerating addresses.",
        ],
    }
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output.resolve()), "breakpoints": len(BREAKPOINTS)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
