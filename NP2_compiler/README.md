# NP2Compiler

NP2Compiler can run independently. It uses the NPSE 2.0 #359 game image stored in `base/gamemd.exe` and embedded in the executable. Choose patches, enter a 1–4 digit version number, then export a new `gamemd.exe`. The full patch list and INI examples are in [NP2Compiler 补丁交付总结](NP2Compiler_补丁交付总结.md).

Run the source interface from the project root with `python -m NP2_compiler.main`. The editor and exporter use the local [patch package](patch/) and the bundled base image. See [INI examples](patch/PATCHES.md). The compiler owns the default selections. The launcher starts the installed game directly and leaves existing EXE patches unchanged. To change a selection, export a new game image and use it in the desired installation. The launcher still passes `-SPAWN` through Syringe, so choose a game image compatible with that startup mode.

Patch regression tests live in `NP2_compiler/tests/`, with compiler integration tests in `NP2_compiler/test_*.py`. Development-only MIX and SHP resource tools reuse the project's file readers. The desktop compiler and EXE export work without the launcher package.

The compiler keeps fixes and gameplay additions in separate columns. “恢复默认勾选” restores the configured default list, while “取消勾选” clears the selection. Selecting AI traffic recovery automatically includes its AI behavior dependency. The legacy animation repair cannot be selected with either animation ownership patch. The game folder must keep the Bink video DLL required by your existing game setup.

### Rebuilding the AI behavior patch

The source exporter includes the generated `patch/ai_trigger_modify_payload.py`. Selecting “电脑玩家行为修复” enables tactical decisions, the native trigger weight adjustment, and defense and allied support together. No gameplay INI changes are needed. Export from the clean #359 base to upgrade an older AI section. The optional “AI 堵车恢复” switch still controls its separate long-duration recovery check.

After editing `patch/ai_trigger_modify.c` or either `patch/ai_strategy*.h` header, run the following from the project root in the build environment with a writable task-specific temporary directory set (`TEMP` on Windows or `TMPDIR` on Linux).

```sh
python -B NP2_compiler/tools/build_ai_trigger_modify.py
python -B -m pytest -p no:cacheprovider NP2_compiler/tests/test_ai_trigger_modify.py NP2_compiler/tests/test_ai_strategy.py NP2_compiler/tests/test_ai_traffic_jam.py
```

The Linux builder uses Clang with i386 support, GNU ld and pyelftools. The Windows builder uses the MSVC x86 tools and pefile. The hook tests use Unicorn. The game uses the embedded machine code and requires none of these build tools. Keep the generated payload with the corresponding sources. The version field alone does not distinguish different builds of 5903. Compare SHA-256 before multiplayer games.

Selecting “自定义升级语音” embeds `PromotedSound=EVA_Name` in the exported `gamemd.exe`. It uses no Ares DLL.

To build the desktop executable from source, place the NPSE #359 image at `NP2_compiler/base/gamemd.exe`, then run:

```powershell
conda run -n waw2 python -m PyInstaller --noconfirm NP2_compiler/NP2Compiler.spec
```
