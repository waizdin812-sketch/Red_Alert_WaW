from pathlib import Path
import struct,capstone
b=Path('gamemd.exe').read_bytes(); pe=struct.unpack_from('<I',b,0x3c)[0]; n=struct.unpack_from('<H',b,pe+6)[0]; os=struct.unpack_from('<H',b,pe+20)[0]; base=struct.unpack_from('<I',b,pe+24+28)[0]; st=pe+24+os; secs=[]
for i in range(n):
 o=st+40*i; va,vs,rs,ro=struct.unpack_from('<IIII',b,o+8); secs.append((va,rs,ro))
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32);md.detail=True
keys={0x81bc73:'Shield',0x81bc81:'Shield2',0x81bc6e:'ForceShield',0x81bc7c:'ForceShield2',0x81bbe0:'Ammo',0x81aae8:'Reload',0x843a50:'EmptyReload',0x844138:'ManualReload'}
for va,rs,ro in secs:
 for ins in md.disasm(b[ro:ro+rs],base+va):
  vals=[op.imm for op in ins.operands if op.type==2]
  hit=[keys[k] for k in keys if k in vals]
  if hit: print(hex(ins.address),ins.mnemonic,ins.op_str,hit)
