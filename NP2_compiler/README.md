# NP2Compiler

NP2Compiler can run independently. It uses the NPSE 2.0 #359 game image stored in `base/gamemd.exe` and embedded in the executable. Choose patches, enter a 1–4 digit version number, then export a new `gamemd.exe`. The full patch list and INI examples are in [NP2Compiler 补丁交付总结](NP2Compiler_补丁交付总结.md).

The compiler keeps fixes and gameplay additions in separate columns. “恢复默认勾选” restores the configured default list, while “取消勾选” clears the selection. Selecting AI traffic recovery automatically includes its AI behavior dependency. The legacy animation repair cannot be selected with either animation ownership patch. The game folder must keep the Bink video DLL required by your existing game setup.

Selecting “Ares 自定义升级语音” also exports `Ares-promoted-sound.dll`. Back up the existing Ares DLL, rename the exported file to `Ares.dll`, and place it beside the game executable so Syringe loads it. Set `PromotedSound=EVA_Name` in a unit or building type section. This Ares component also includes the Ares-side `MoveSoundWhenIdle` handling. Do not select “防空武器地下目标修复” together with this add-on because both use the same game hook location.

To build the desktop executable from source, place the NPSE #359 image at `NP2_compiler/base/gamemd.exe`, then run:

```powershell
conda run -n waw2 python -m PyInstaller --noconfirm NP2_compiler/NP2Compiler.spec
```
