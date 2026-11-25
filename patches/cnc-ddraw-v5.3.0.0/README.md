# cnc-ddraw 5.3.0.0 windowed mouse-focus patch

The current game-root renderer is documented in [cnc-ddraw-ra2](../cnc-ddraw-ra2/README.md).
This historical patch targets file version 5.3.0.0, based on the upstream `v5.3.0.0` tag at commit
`eeffc910d12db06e7ddf6dbaf9f566ab94610743`.

When Yuri's Revenge switches its DirectDraw display mode into a window, the
original code only re-locks the cursor if it was already locked or the game is
fullscreen. This patch locks it after the windowed mode switch when the game
window is the foreground window. It also handles windowed `WM_ACTIVATE` so an
activation locks the cursor and deactivation unlocks it. Foreground checks
prevent capturing the cursor while the game is in the background.

## Rebuild

1. Check out the upstream `v5.3.0.0` tag.
2. Apply `windowed-mouse-focus.patch` from this directory.
3. Open `cnc-ddraw.sln` with Visual Studio and build `Release | x86`.
4. Replace the game-root `ddraw.dll` with the resulting build.

The patch was built with Visual Studio 2022 using the v143 toolset and Windows
10 SDK. Runtime launch through `Syringe.exe "gamemd.exe" -SPAWN` created the
Yuri's Revenge window successfully. The user confirmed the windowed-mode mouse
focus behavior was resolved. The generated DLL remains ignored by `.gitignore`;
this source patch is the tracked, reviewable change.
