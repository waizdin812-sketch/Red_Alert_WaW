from capstone import *
from launcher_lib.core.patch.fix_rng import _va_offset
d=open('NP2_compiler/base/gamemd.exe','rb').read();
for a in [0x469460,0x469480,0x4694a0,0x71abc0,0x6b7100,0x472140]:
 off=_va_offset(d,a);print('===',hex(a));
 for ins in Cs(CS_ARCH_X86,CS_MODE_32).disasm(d[off:off+170],a):print(hex(ins.address),ins.mnemonic,ins.op_str)
