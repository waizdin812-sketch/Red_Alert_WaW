"""Compare the EXE CRC table with IEEE CRC32 and emit filename vectors."""
import hashlib, json, struct, zlib
from pathlib import Path

def inspect(path):
    data=path.read_bytes()
    pe=struct.unpack_from('<I',data,60)[0]
    count=struct.unpack_from('<H',data,pe+6)[0]
    opt_size=struct.unpack_from('<H',data,pe+20)[0]
    base=struct.unpack_from('<I',data,pe+24+28)[0]
    rva=0x81f7b4-base
    table=None
    for i in range(count):
        off=pe+24+opt_size+40*i
        size,va,raw_size,raw=struct.unpack_from('<IIII',data,off+8)
        if va<=rva and rva+1024<=va+raw_size:
            table=struct.unpack_from('<256I',data,raw+rva-va)
    if table is None: raise ValueError('CRC table not file-backed')
    expected=[]
    for byte in range(256):
        value=byte
        for _ in range(8): value=(value>>1)^(0xedb88320 if value&1 else 0)
        expected.append(value)
    vectors=[]
    for name in ['A','AB','ABC','ABCD','rulesmd.ini','artmd.ini','ra2md.csf']:
        padded=name.upper().encode('ascii'); remainder=len(padded)%4
        if remainder: padded+=bytes([remainder])+bytes([padded[-remainder]])*(3-remainder)
        state=0xffffffff
        for byte in padded: state=(state>>8)^table[(state^byte)&255]
        value=state^0xffffffff
        vectors.append({'name':name,'padded_hex':padded.hex(),'exe_table_result':hex(value),'zlib_result':hex(zlib.crc32(padded))})
    return {'sha256':hashlib.sha256(data).hexdigest(),'table_va':'0x81f7b4',
            'all_256_entries_match_ieee':list(table)==expected,'vectors':vectors,
            'scope':'Static table and assembly-derived padding; no EXE execution.'}

if __name__=='__main__':
    root=Path(__file__).resolve().parents[2]
    result=inspect(root/'gamemd_359.exe')
    target=root/'zizouqi/evidence/hash-vectors.json'
    target.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
