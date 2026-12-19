# Fixed Spawn Display Diagnostic

This diagnostic build reuses the fixed single-player `spawn.ini` and
`spawnmap.ini` resources used by `FixedSpawnLauncher`. It starts the local
`Syringe.exe` directly with `"gamemd.exe" -SPAWN -LOG`.

Build on Windows from a checkout that has the fixed test `spawn.ini` and
`spawnmap.ini` in its root and the configured Visual Studio 2022 C++ tools:

```powershell
python tools/fixed_spawn_launcher/build.py
```

Place `FixedSpawnLauncher_Diagnostic.exe` beside `Syringe.exe`, `gamemd.exe`,
`CnCNet-Spawner-NP2.dll`, `ddraw.ini`, and the game's other files. Double-click
it and let the test game run. When finished, close the game normally. The
launcher opens a `DisplayModeDiagnostic_...` folder beside the game containing
`diagnostic.log` and copies of available `ddraw.ini`, `RA2MD.INI`, spawn files,
`syringe.log`, `DEBUG.txt`, `except.txt`, and `ddraw.log`. Zip that folder to
return the results.

The log records display mode transitions, foreground-window changes, game
window bounds/styles, process lifetimes, adapter/display names, and process
integrity levels. It does not change `ddraw.ini` or modify game binaries.
