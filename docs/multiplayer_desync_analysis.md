# Multiplayer RE / SYNC analysis plan

Root `SYNC0.TXT`–`SYNC3.TXT` are one example, not a representative diagnosis. Their frame/network metadata and CRC differences show where snapshots differ, but do not establish why. The root `gamemd.exe` and `.temp/release/gamemd.exe` have different SHA-256 values, so compare each client's actual files before interpreting simulation CRCs.

The Ghidra findings and evidence limits are in [gamemd_sync_reverse_evidence.md](gamemd_sync_reverse_evidence.md) and [gamemd-sync-ghidra-evidence.txt](gamemd-sync-ghidra-evidence.txt). Candidate debugger collection is in [x32dbg_sync_logging.md](x32dbg_sync_logging.md).

For the full operator sequence with copy-paste collection, aggregation and debugger commands, see [re_diagnosis_runbook.md](re_diagnosis_runbook.md).

## Incident workflow

1. Make one incident folder with one child folder per client. On each machine, run `tools/collect_re_case.py --root <game-root> --output <incident>/client0 --label client0 --sync-dir <game-root>`. If the SYNC files were copied elsewhere, pass the explicit file with repeatable `--sync <path>`. Add relevant DLL/MIX, active map, rules, spawn config and launch parameters using `--include <path>`; review each manifest to verify the files actually present.
2. Compare SYNC reports with `conda run -n waw2 python tools/analyze_sync.py SYNC0.TXT SYNC1.TXT ... --json sync-analysis.json`. The parser aligns indexed CRC records by index plus duplicate occurrence, so a CRC row mismatch is not falsely shifted just because a neighboring row was inserted. Object/COORD rows still need manual identity validation. CPU labels are environment clues, not proof.
3. Use `conda run -n waw2 python tools/diagnose_re_cases.py <incident-folder> --output <incident-folder>/analysis.json` to aggregate the per-client folders. It aligns rows by best-effort identity, reports cross-client artifact hash differences and recurring state clues. These are navigation clues only; the report cannot infer a causal instruction from end-state SYNC files.
4. If clients share binaries/config, capture multi-client logs at the observation points in `x32dbg_sync_logging.md`. Record the in-game frame, registers, memory, call stack and repeat occurrence. Do not infer frame number from breakpoint count. Compare logs using `tools/compare_sync_debug_logs.py`.
5. From the earliest repeated state difference, trace the responsible object, command/event, random-state consumption or configuration. Re-run controlled matches changing one candidate variable at a time. Call it a cause only when the earliest divergence and its upstream writer are reproducible and the controlled change moves/removes that divergence.

## Static evidence status

Ghidra 12.1.4 successfully analyzed the current root `gamemd.exe` (SHA-256 `0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`, image base `0x00400000`). `FUN_0064DEA0` writes the main `SYNC%01d.TXT` report; `FUN_006516F0` writes a slot report containing object/map, random-number and offending-event fields. The raw instruction references for the two formats were confirmed at `0x0064DEC4` and `0x00651716`.

In version 359, Ghidra and instruction decoding identify the actual check in `FUN_0064C380`: `0x0064C6F0` is `CMP EDX,ESI`, comparing the local per-frame CRC ring entry at `[0x00B04474+(((event_frame-event_slot)&0xff)*4)]` with the CRC carried at offset `+0x07` of a type `0x1C` framesync event. `0x0064C6F2` branches to the report path on mismatch; `0x0064CCF2` is a later notification point. Local CRC calculation starts at `0x0064DAB0` and is stored by `0x0064731C`. This explains the RE trigger, while the differing simulation input/state that caused the CRC mismatch still needs multi-client first-divergence tracing. Historical archives predate version 359 and are useful as a fault corpus: excluding mixed-version/frame SYNC365, 30/30 same-frame, same-version incidents differ in Building, BuildingType, Factory, Infantry Type and Unit report sections; those are investigation priorities, not causal findings. See `docs/RE/legacy_sync_summary.json`.

No per-client artifact manifests or multi-client debugger logs are present for the sample incident. The current evidence therefore supports a repeatable analysis workflow, but it does not prove the root cause of this particular RE.
