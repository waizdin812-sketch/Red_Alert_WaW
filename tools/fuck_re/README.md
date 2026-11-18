# Fuck_RE.dll

This is the standalone, observation-only diagnostic core.  Build it as a
32-bit Windows DLL and load it after the game has been started by Syringe.
The DLL does not patch simulation return values or call game methods.

`.temp/RE_Object.txt` is an allow-list.  The launcher should validate names
against `RulesMD.ini` before starting the game; invalid names are ignored.
The ring contains 8192 entries, enough for more than five seconds at 60 FPS.
`FuckRE_ReportMismatch` appends the retained window to `DEBUG.txt`.

The core exports a frame recorder and relation recorder.  The optional
`Fuck_RE_GameHooks.cpp` adapter is built against the audited 32-bit YRpp tree;
it samples `TechnoClass::Array` at the existing after-render observation point
and records the selected object's target plus all reverse `Target` links.  It
never writes a game field or changes a return value.  The adapter must be
loaded only with the matching game executable because its hook address is
version-specific.

The core intentionally does not guess what constitutes a RE.  The existing
audited network/RE hook must call `FuckRE_ReportMismatch(frame, reason)` when
the engine declares the mismatch.  This keeps a diagnostic failure from
turning into a simulation change; if the callback is absent, the five-second
ring still exists but no dump is produced.
