# NP2Compiler

NP2Compiler can run independently. It uses the NPSE 2.0 #359 game image stored in `base/gamemd.exe` and embedded in the executable. Choose patches, enter a 1–4 digit version number, then export a new `gamemd.exe`. The full patch list and INI examples are in [NP2Compiler 补丁交付总结](NP2Compiler_补丁交付总结.md).

The compiler keeps fixes and gameplay additions in separate columns. “恢复默认勾选” restores the configured default list, while “取消勾选” clears the selection. Selecting AI traffic recovery automatically includes its AI behavior dependency. The legacy animation repair cannot be selected with either animation ownership patch. The game folder must keep the Bink video DLL required by your existing game setup.

Selecting “自定义升级语音” embeds `PromotedSound=EVA_Name` in the exported `gamemd.exe`. It uses no Ares DLL.

To build the desktop executable from source, place the NPSE #359 image at `NP2_compiler/base/gamemd.exe`, then run:

```powershell
conda run -n waw2 python -m PyInstaller --noconfirm NP2_compiler/NP2Compiler.spec
```
