#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""split_hooks.py - 通过改写 .syhks00 段裁剪 Syringe 注入 DLL 的 hook 数量。"""

import struct
import sys
import argparse


def get_sections(data):
    pe = struct.unpack_from('<I', data, 0x3C)[0]
    num = struct.unpack_from('<H', data, pe + 6)[0]
    opt_size = struct.unpack_from('<H', data, pe + 20)[0]
    sec_start = pe + 24 + opt_size
    sections = {}
    for i in range(num):
        off = sec_start + i * 40
        name = data[off:off + 8].rstrip(b'\x00').decode('ascii', 'replace')
        vsz = struct.unpack_from('<I', data, off + 8)[0]
        va = struct.unpack_from('<I', data, off + 12)[0]
        rsz = struct.unpack_from('<I', data, off + 16)[0]
        roff = struct.unpack_from('<I', data, off + 20)[0]
        sections[name] = (va, vsz, roff, rsz)
    return sections


def main():
    parser = argparse.ArgumentParser(description='裁剪 Syringe hook 表')
    parser.add_argument('src', help='输入 DLL 路径')
    parser.add_argument('dst', help='输出 DLL 路径')
    parser.add_argument('--keep', type=int, required=True,
                        help='只保留前 N 条 hook')
    args = parser.parse_args()

    with open(args.src, 'rb') as f:
        data = bytearray(f.read())

    sections = get_sections(data)
    if '.syhks00' not in sections:
        print('错误：未找到 .syhks00 段，该 DLL 不是 Syringe 插件')
        sys.exit(1)

    va, vsz, roff, rsz = sections['.syhks00']
    total = vsz // 16
    print('.syhks00 段：VA=0x%08X VSZ=0x%X 共 %d 条 hook' % (va, vsz, total))

    if args.keep < 0 or args.keep > total:
        print('错误：--keep 必须在 0 ~ %d 之间' % total)
        sys.exit(1)

    for i in range(args.keep, total):
        off = roff + i * 16
        for k in range(16):
            data[off + k] = 0

    with open(args.dst, 'wb') as f:
        f.write(data)

    print('已把第 %d ~ %d 条 hook 全部清零' % (args.keep, total - 1))
    print('实际只保留前 %d 条 hook' % args.keep)
    print('输出：%s（文件大小 %d 字节，与源一致）' % (args.dst, len(data)))


if __name__ == '__main__':
    main()
