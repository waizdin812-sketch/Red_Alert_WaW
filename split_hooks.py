#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
split_hooks.py —— 通过改写 .syhks00 段，裁剪 Syringe 注入 DLL 的 hook 数量。

原理：
  Syringe 遍历 DLL 的 .syhks00 段（每条 hook 16 字节），
  遇到 addr=0 的条目就停止安装。
  （证据：CnCNet-Spawner_C.dll 的段里有 169 条，最后 1 条是全零哨兵，
   日志报 "168 hooks added"。）

用途：
  二分定位"是哪一个 hook 导致崩溃"。把 DLL 裁剪成只保留前 N 条 hook 的副本，
  逐步缩小范围。

用法：
  python3 split_hooks.py <输入DLL> <输出DLL> --keep 200
  python3 split_hooks.py Ares_np2.dll Ares_np2_keep200.dll --keep 200

注意：
  本脚本只做"前缀裁剪"（保留前 N 条），不能缩小 DLL 文件体积，
  因为 hook 的代码和数据仍然留在 .text/.rdata 段里。
"""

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
                        help='保留前 N 条 hook（第 N 条位置写入哨兵）')
    args = parser.parse_args()

    with open(args.src, 'rb') as f:
        data = bytearray(f.read())

    sections = get_sections(data)
    if '.syhks00' not in sections:
        print('错误：未找到 .syhks00 段，该 DLL 不是 Syringe 插件')
        sys.exit(1)

    va, vsz, roff, rsz = sections['.syhks00']
    total = vsz // 16
    print(f'.syhks00 段：VA=0x{va:08X} VSZ=0x{vsz:X} 共 {total} 条 hook')

    if args.keep < 0 or args.keep > total:
        print(f'错误：--keep 必须在 0 ~ {total} 之间')
        sys.exit(1)

    # 在第 args.keep 条（0-indexed）位置写入全零哨兵
    sentinel_off = roff + args.keep * 16
    # 先统计当前从 0 到 keep 之间已有的有效条目
    valid_before = 0
    for i in range(args.keep):
        off = roff + i * 16
        addr = struct.unpack_from('<I', data, off)[0]
        if addr != 0:
            valid_before += 1

    # 把哨兵写入（整条 16 字节清零）
    for k in range(16):
        data[sentinel_off + k] = 0

    with open(args.dst, 'wb') as f:
        f.write(data)

    print(f'已在第 {args.keep} 条（0-indexed）写入全零哨兵')
    print(f'实际保留前 {args.keep} 条 hook（其中有效 {valid_before} 条）')
    print(f'输出：{args.dst}（文件大小 {len(data)} 字节，与源一致）')


if __name__ == '__main__':
    main()
