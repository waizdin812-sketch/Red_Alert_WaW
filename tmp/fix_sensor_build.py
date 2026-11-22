from pathlib import Path
p=Path('launcher_lib/core/patch/sensor_separation.c');s=p.read_text();s=s.replace('__attribute__((thiscall))','__thiscall').replace('extern \"C\"','extern "C"');p.write_text(s)
