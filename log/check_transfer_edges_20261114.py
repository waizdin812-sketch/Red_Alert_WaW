import pefile,capstone,struct
p=pefile.PE('gamemd.exe');d=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
targets=set(range(0x649f48,0x649f63))
for s in p.sections:
 if not s.Characteristics&0x20000000:continue
 data=s.get_data();base=0x400000+s.VirtualAddress
 for opcode,size,operand in [(b'\xe9',5,1),(b'\xe8',5,1)]+[(bytes([0x0f,c]),6,2) for c in range(0x80,0x90)]:
  cursor=0
  while True:
   k=data.find(opcode,cursor)
   if k<0:break
   cursor=k+1
   if k+size>len(data):continue
   t=base+k+size+struct.unpack_from('<i',data,k+operand)[0]
   if t in targets:print(hex(base+k),hex(t),data[k:k+size].hex())
print('exact windows')
for a,b in [(0x649f38,0x649f75)]:
 for i in d.disasm(p.get_data(a-0x400000,b-a),a):print(hex(i.address),i.bytes.hex(),i.mnemonic,i.op_str)
