"""Fixed EXE359 comparator bridge; first mismatch metadata, no API calls."""
import struct


def trampoline(address, metadata):
    def d(value): return struct.pack('<I',value)
    def rel(op,target):
        return op+struct.pack('<i',target-address-len(code)-len(op)-4)
    code=bytearray(b'\x3b\xd6')  # original cmp edx,esi
    code+=rel(b'\x0f\x84',0x64C6F8)
    code+=b'\x9c\x60'
    code+=b'\x83\x3d'+d(metadata)+b'\x00'
    skip=len(code);code+=b'\x0f\x85'+bytes(4)
    code+=b'\x89\x15'+d(metadata+8)+b'\x89\x35'+d(metadata+12)
    code+=b'\x8d\x0c\x40\x81\xc1'+d(0x8B4204)
    code+=b'\x89\x0d'+d(metadata+16)
    code+=b'\xa1'+d(0xA8ED84)+b'\xa3'+d(metadata+4)
    code+=b'\x8b\x41\x03\xa3'+d(metadata+20)
    for source,offset in ((2,24),(0,28),(13,32)):
        code+=b'\x0f\xb6\x41'+bytes([source])+b'\xa3'+d(metadata+offset)
    code+=b'\x0f\xb6\x05'+d(0xB04880)+b'\xa3'+d(metadata+36)
    code+=b'\xc7\x05'+d(metadata)+d(1)  # commit last
    struct.pack_into('<i',code,skip+2,len(code)-skip-6)
    code+=b'\x61\x9d'
    code+=rel(b'\xe9',0x64CC61)
    return bytes(code)
