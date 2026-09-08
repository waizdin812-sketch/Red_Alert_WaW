# -*- coding: utf-8 -*-
"""Westwood SHP 精灵文件解析。

从 basereader.py 的 MixReader.findshp / find_shplist 中抽取出的纯解析函数，
只接收原始字节，不依赖 MixReader。
"""

import struct


# ============================================================
# 旧格式 SHP 解析（图标类，decode80/decode40 压缩）
# ============================================================

def parse_shp_oldformat(shp: bytes, decode40_fn, decode80_fn):
    """解析旧格式 SHP 文件（图标类，8字节帧索引）。

    参数
    ----
    shp : bytes
        SHP 文件原始字节。
    decode40_fn : callable
        decode40(src, dst) 函数引用（由调用方传入，避免循环依赖）。
    decode80_fn : callable
        decode80(src, dst) 函数引用。

    返回
    ----
    dict | None
        {'width': int, 'height': int, 'frames': [bytes, ...]}
        解析失败返回 None。
    """
    if len(shp) < 10:
        return None

    def _read_u16(b, o=0):
        return struct.unpack_from('<H', b, o)[0]

    def _read_u32(b, o=0):
        return struct.unpack_from('<I', b, o)[0]

    if _read_u16(shp, 0) == 0:
        cx = _read_u16(shp, 2)
        cy = _read_u16(shp, 4)
        c_images = _read_u16(shp, 6)
    else:
        c_images = _read_u16(shp, 0)
        cx = _read_u16(shp, 6)
        cy = _read_u16(shp, 8)

    index_offset = 28
    index = []

    for i in range(c_images):
        o = index_offset + i * 8
        if o + 8 > len(shp):
            break
        v = _read_u32(shp, o)
        offset = v & 0x0FFFFFFF
        fmt = (v >> 28) & 0xF
        ref = _read_u32(shp, o + 4)
        index.append((offset, ref, fmt))

    frames = []
    size = cx * cy

    for i in range(c_images):
        offset, ref, fmt = index[i]

        if i + 1 < len(index):
            next_offset = index[i + 1][0]
        else:
            next_offset = len(shp)

        if offset >= len(shp):
            continue
        if next_offset > len(shp):
            next_offset = len(shp)

        frame_data = shp[offset:]
        img = bytearray(size)

        if fmt == 1:
            decode80_fn(frame_data, img)
        elif fmt == 2:
            ref_frame = None
            for j in range(i):
                if index[j][0] == ref:
                    ref_frame = frames[j]
                    break
            if ref_frame is not None:
                img[:] = ref_frame
            decode40_fn(frame_data, img)
        else:
            img[:len(frame_data)] = frame_data[:size]

        frames.append(bytes(img))

    return {
        'width': cx,
        'height': cy,
        'frames': frames,
    }


# ============================================================
# 新格式 SHP 解析（步兵序列 / 多帧动画，RLE 压缩）
# ============================================================

def _decode_rle_ra2(data: bytes, offset: int, width: int, height: int):
    """解码 RA2 魔改 RLE 压缩的帧数据。

    与标准 RLE 的区别:
      1. 按行编码，每行开头有 row_length (u16 LE) 表示该行总字节数（含自身 2 字节）
      2. RLE 规则: 0x00 后跟 count 表示 count 个透明(0)像素，其他字节为调色板索引
      3. 行末尾的 0 可省略，不足 width 的部分用 0 补齐
    """
    pixels = []
    pos = offset

    for _ in range(height):
        line_buffer = []
        row_length = struct.unpack_from('<H', data, pos)[0]
        current_byte_index = 2

        while current_byte_index < row_length:
            control_byte = data[pos + current_byte_index]
            current_byte_index += 1

            if control_byte == 0x00:
                if current_byte_index < row_length:
                    transparent_count = data[pos + current_byte_index]
                    current_byte_index += 1
                    line_buffer.extend([0] * transparent_count)
                else:
                    break
            else:
                line_buffer.append(control_byte)

        for col_idx in range(width):
            pixels.append(line_buffer[col_idx] if col_idx < len(line_buffer) else 0)

        pos += row_length

    return pixels


def parse_shp_newformat(shp_data: bytes):
    """解析新格式 SHP 文件（步兵序列 / 多帧动画）。

    新格式 SHP 文件结构:
      画布帧 (8 字节): [reserved:2][canvas_w:2][canvas_h:2][num_frames:2]
      动画帧索引 (每帧 24 字节):
        [x:2][y:2][w:2][h:2][flags:1][reserved1:3][color:4][reserved2:4][offset:4]
      数据帧 (变长像素数据)

    返回
    ----
    dict | None
        {
            'canvas_width': int,
            'canvas_height': int,
            'frames': [
                {'x': int, 'y': int, 'width': int, 'height': int, 'pixels': bytes} | None,
                ...
            ]
        }
    """
    if len(shp_data) < 8:
        return None

    reserved, canvas_w, canvas_h, num_frames = struct.unpack_from('<4H', shp_data, 0)

    index_start = 8
    expected_index_end = index_start + num_frames * 24
    if expected_index_end > len(shp_data):
        return None

    frame_infos = []
    for i in range(num_frames):
        base = index_start + i * 24
        x, y, w, h = struct.unpack_from('<4H', shp_data, base)
        flags = shp_data[base + 8]
        offset = struct.unpack_from('<I', shp_data, base + 20)[0]
        frame_infos.append({'x': x, 'y': y, 'w': w, 'h': h, 'flags': flags, 'offset': offset})

    frames = []
    for frame in frame_infos:
        x, y, w, h = frame['x'], frame['y'], frame['w'], frame['h']
        flags = frame['flags']
        offset = frame['offset']

        if offset == 0 or w == 0 or h == 0:
            frames.append(None)
            continue

        try:
            pixel_count = w * h
            is_rle = (flags & 0x02) != 0

            if not is_rle:
                pixels = list(shp_data[offset:offset + pixel_count])
                if len(pixels) < pixel_count:
                    pixels.extend([0] * (pixel_count - len(pixels)))
            else:
                pixels = _decode_rle_ra2(shp_data, offset, w, h)

            frames.append({
                'x': x, 'y': y,
                'width': w, 'height': h,
                'pixels': bytes(pixels),
            })
        except Exception:
            frames.append(None)

    return {
        'canvas_width': canvas_w,
        'canvas_height': canvas_h,
        'frames': frames,
    }
