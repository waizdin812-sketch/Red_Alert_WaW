# -*- coding: utf-8 -*-
"""Westwood 压缩算法：decode40 / decode80。

从 basereader.py 的 MixReader.decode40 / decode80 中抽取出的纯函数，
不依赖任何外部库。
"""


def decode40(src: bytes, dst: bytearray):
    """解码 Format 40（差分 RLE）压缩数据，结果写入 dst（原地修改）。"""
    s = 0
    d = 0
    size = len(dst)

    while s < len(src) and d < size:
        cmd = src[s]
        s += 1

        if cmd == 0:
            if s + 2 > len(src):
                break
            count = src[s] | (src[s + 1] << 8)
            s += 2
            d += count

        elif cmd < 0x80:
            count = cmd
            dst[d:d + count] = src[s:s + count]
            s += count
            d += count

        elif cmd < 0xC0:
            count = cmd & 0x3F
            value = src[s]
            s += 1
            dst[d:d + count] = bytes([value]) * count
            d += count

        else:
            count = cmd & 0x3F
            d += count


def decode80(src: bytes, dst: bytearray):
    """解码 Format 80（LZ 变体）压缩数据，结果写入 dst（原地修改）。"""
    s = 0
    d = 0
    size = len(dst)

    while s < len(src) and d < size:
        cmd = src[s]
        s += 1

        if cmd == 0x80:
            if s + 2 > len(src):
                break
            count = src[s] | (src[s + 1] << 8)
            s += 2
            dst[d:d + count] = src[s:s + count]
            s += count
            d += count

        elif cmd < 0x80:
            count = cmd
            dst[d:d + count] = src[s:s + count]
            s += count
            d += count

        else:
            count = cmd & 0x7F
            d += count
