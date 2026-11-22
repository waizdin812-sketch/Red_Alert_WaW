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
