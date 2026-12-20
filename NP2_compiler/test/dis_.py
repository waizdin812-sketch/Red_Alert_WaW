from capstone import *
from launcher_lib.core.patch.fix_rng import _va_offset
d=open('NP2_compiler/base/gamemd.exe','rb').read()
for a in [0x4F7870,0x4F78A0,0x4F7800]:
 i=_va_offset(d,a);print(hex(a))
 for x in Cs(CS_ARCH_X86,CS_MODE_32).disasm(d[i:i+180],a):print(hex(x.address),x.mnemonic,x.op_str)
