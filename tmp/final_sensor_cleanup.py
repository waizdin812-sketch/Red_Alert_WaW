from pathlib import Path
p=Path('launcher_lib/core/patch/sensor_separation.c');s=p.read_text();s=s.replace('typedef unsigned char B;', '#ifndef _MSC_VER
#define __thiscall __attribute__((thiscall))
#define WAW_EXPORT
#else
#define WAW_EXPORT extern "C" __declspec(dllexport)
#endif
typedef unsigned char B;').replace('extern "C" __declspec(dllexport) void load_config','WAW_EXPORT void load_config').replace('extern "C" __declspec(dllexport) int detect','WAW_EXPORT int detect');p.write_text(s,encoding='utf-8')
p=Path('tmp/pdfs/build_manual.py');s=p.read_text(encoding='utf-8');s=s.replace("('body',10,17,","('body',10,16,");p.write_text(s,encoding='utf-8')
