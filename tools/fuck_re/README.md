# Fuck_RE.dll

This is the standalone, observation-only diagnostic core.  Build it as a
32-bit Windows DLL and load it after the game has been started by Syringe.
The DLL does not patch simulation return values or call game methods.

`.temp/RE_Object.txt` is an allow-list.  The core accepts configured IDs and
the game adapter additionally validates them through the parsed game rules.
On a SYNC mismatch, `FuckRE_ReportMismatch` appends records from the previous
10 seconds to `DEBUG.txt`. The fixed 65536-row ring is bounded, so unusually
high record volume can shorten the retained time span.
Press Ctrl+L in game to append the same recent window manually. The dump also
states whether the configured ID list is empty/invalid or no matching unit
snapshots have been recorded yet.

Snapshot rows include the in-process object address and its Techno array index,
the owning player's display name or AI country, the current and queued mission,
an eight-way facing label, target address/type (or `none`), and the game frame.
`tick` remains the DLL's monotonic millisecond timestamp. Addresses are only
meaningful for the current game process and may change between runs.
Tracked units are sampled every main-loop pass, but a snapshot row is appended
only when the unit's position, owner, target, mission, or facing changes.
Standalone frame-only rows are disabled. Consecutive position-only changes
update one in-memory row: `frame=155260-155273 pos=13952,22144,624->13952,22144,728`.
Metadata changes start a new row. Movement segments are capped at approximately
one wall-clock second; intermediate coordinates are deliberately omitted.
Ctrl+L includes the current unfinished segment. Unchanged stationary units
do not produce periodic rows.
Compression happens in the memory ring itself, before any file export. Moving
samples update their existing slot rather than allocating one slot per frame.
The physical ring remains bounded at 65536 rows; its effective history capacity
increases through deduplication, without allocating a larger per-frame log.
Reverse `locked_by` relations are scanned even when the tracked unit is still.
`source`/`source_type` identify the attacker; `target`/`target_type` identify
the tracked victim. Repeated observations merge into bounded frame ranges in
memory, independently for each attacker. These indicate a target reference,
not proof that a shot hit or damage occurred.

The core exports a frame recorder and relation recorder.  The optional
`Fuck_RE_GameHooks.cpp` adapter is built against the audited 32-bit YRpp tree;
it samples `TechnoClass::Array` at the existing after-render observation point
and records the selected object's target plus all reverse `Target` links.  It
never writes a game field or changes a return value.  The adapter must be
loaded only with the matching game executable because its hook address is
version-specific.

The adapter calls `FuckRE_ReportMismatch(frame, reason)` from the engine's
two SYNC CRC mismatch entry points. Syringe discovers DLLs in its working
directory and recognizes the adapter's `.syhks00` hook section; keep
`Fuck_RE.dll` beside `Syringe.exe`, the game executable, and `.temp/RE_Object.txt`.
