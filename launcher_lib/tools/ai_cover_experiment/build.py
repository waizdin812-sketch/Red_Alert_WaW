"""Build freestanding x86 controller using the installed Visual Studio tools."""
import subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
vswhere=Path('C:/Program Files (x86)/Microsoft Visual Studio/Installer/vswhere.exe')
vs=Path(subprocess.check_output([str(vswhere),'-latest','-property','installationPath'],text=True).strip())
vc=sorted((vs/'VC/Tools/MSVC').iterdir())[-1]/'bin/Hostx64/x86'
obj=here/'cover.obj'
subprocess.run([str(vc/'cl.exe'),'/nologo','/TP','/c','/O2','/GS-','/Zl','/Fo'+str(obj),str(here/'cover.c')],check=True)
subprocess.run([str(vc/'link.exe'),'/nologo','/dll','/noentry','/nodefaultlib','/machine:x86','/base:0x10000000','/dynamicbase:no','/export:hook','/export:stats,DATA','/export:regroup_stats,DATA','/export:target_stats,DATA','/export:kite_stats,DATA','/out:'+str(here/'cover.dll'),str(obj)],check=True)
for name in ['cover.obj','cover.lib','cover.exp']:(here/name).unlink(missing_ok=True)
