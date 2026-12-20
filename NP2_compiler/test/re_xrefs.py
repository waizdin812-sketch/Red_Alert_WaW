import struct
from pathlib import Path
from capstone import *
from launcher_lib.core.patch.fix_rng import _layout
p=Path('NP2_compiler/base/gamemd.exe');d=p.read_bytes();pe,_,_,_,base,_,secs=_layout(d)
cs=Cs(CS_ARCH_X86,CS_MODE_32)
for name,vsize,va,rs,raw,_ in secs:
 data=d[raw:raw+rs]
 for ins in cs.disasm(data,base+va):
  if ins.mnemonic=='call' and ins.op_str.startswith('0x') and ins.op_str[2:].lower() in ('71af20','71ae50'):
   print(name,hex(ins.address),ins.op_str,'bytes',ins.bytes.hex())
