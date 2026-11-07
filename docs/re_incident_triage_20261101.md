# RE incident triage update: 2026-11-01

## Findings from the four root SYNC files

The root `SYNC0.TXT` through `SYNC3.TXT` identify themselves as NPatch Special Edition 2.0 #352 and report frame 55365. They are distinct from the newer #359 incident under `docs/RE/new`; do not combine these incidents or treat the current #359 executable as the binary that produced the #352 reports.

Read-only output: `docs/RE/root-four-20261101-triage.json`.

- All four reports contain 256 CRC slots. Eighteen consecutive slots, 52 through 69, differ. Assuming the ring stores the latest value for each slot at or before the report frame, these correspond to candidate frames 55348 through 55365. SYNC2 is one group; SYNC0, SYNC1, and SYNC3 form the other. This is a retained-window clue, not proof that the first bad write occurred at frame 55348.
- All reports show a type 28 event at frame 55365 with delay 15. SYNC0/1/3 report ID 2, CRC `36ee6ded`, command count 8248. SYNC2 reports ID 0, CRC `3f7e8d6d`, command count 5039. These fields are preserved as raw evidence. The event-to-CRC semantics have not been verified against the #352 executable; the sender or majority group is not automatically at fault.
- Differing category summaries include Aircraft, Anim, Building, BuildingType, Bullet, Factory, Infantry, Infantry Type, and Unit CRCs. These summaries narrow what to inspect but are not additive components of the main simulation CRC and do not establish chronology.
- Snapshot blocks differ in LOGIC LAYER, MAP LAYER 2/3, Nordiceurope Infantry, and Nordiceurope Units. Examples include FTIGER coordinates/tracker fields and shifted bullet/unit ordinals. Because rows are ordinal and not stable object identities, these cannot establish which object first diverged or which client created/deleted it incorrectly.

Conclusion for this case: the SYNC files show a sustained two-group divergence in the final 18-frame candidate window, with SYNC2 isolated from the other three. They do not identify the triggering command, function, or first incorrect state write. No root cause is confirmed.

## Analyzer version guard

`tools/triage_re_sync_case.py` previously applied the EXE359 type-28 `event_frame - delay` mapping to every report version. That was not justified for the #352 files. The analyzer now computes this lookup only when the report identifies version #359; other or missing versions retain the raw event frame and delay with status `version-semantics-unverified`. Regression coverage is in `tests/test_re_sync_triage.py`.

## What the next capture must establish

To move from SYNC discrepancy to cause, every participant needs an early, bounded recorder tied to a common match ID and exact executable/module/configuration hashes. It should retain:

1. Frame CRC write times and mismatch event enqueue/receive/consume times, so the actual comparison source frame can be aligned for that exact executable version.
2. Deterministic command identity and execution: sender/player slot, command payload, enqueue sequence, frame, dispatch function, and whether each peer executed it.
3. Stable object identity across clients using network object IDs plus generation/lifetime, with create/destroy, owner/type, target/association, mission, position, and the first write that changes a divergent field.
4. Relevant call ancestry and branch inputs for the first divergent operation. For combat cases this includes area-damage enumeration/filter decisions, direct versus splash damage, aircraft/airfield association, destruction, and invalidation paths. RNG calls and state writes are correlated evidence, not a default explanation.
5. Loss/coverage markers and module patch identity. If any peer is missing data around the divergence, the result must say evidence is incomplete instead of selecting a culprit.

The house collects each peer's frozen ring buffer and manifests under one match ID, then aligns the peers and follows the earliest common-frame semantic divergence backward from the first CRC difference to its command, function, branch, and state writer. Reproduction requires triggered and non-triggered controls that vary one gameplay condition at a time. A root-cause verdict should require a repeatable reproduction and a counterfactual or fix that removes the divergence.

## Current limits

The existing #359 probes cover selected RNG, command, object lifecycle, damage, aircraft, and association paths; they are experiments and do not yet provide complete game-wide write coverage. Startup capture exists as an opt-in prototype. Automatic peer ZIP transport into the host, four physical machine validation, instrumentation overhead measurement, and general production coverage are not complete. The seed demo validates one deliberately introduced seed split only. No historical #352 EXE was supplied or verified in this turn, so #352 event semantics and code paths remain open.
