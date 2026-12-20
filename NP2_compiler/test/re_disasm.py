from capstone import *
from launcher_lib.core.patch.fix_rng import _va_offset
from pathlib import Path
p=Path('NP2_compiler/base/gamemd.exe');d=p.read_bytes()
for a in [0x71AED0,0x71AF00,0x71AF4D,0x71AF80,0x71B000,0x51F6E0,0x51F6E5,0x4C2BFA]:
 off=_va_offset(d,a);print('\n===',hex(a),'===')
 start=max(off-32,0);va=a-(off-start)
 for ins in Cs(CS_ARCH_X86,CS_MODE_32).disasm(d[start:off+128],va): print(hex(ins.address),ins.mnemonic,ins.op_str)
