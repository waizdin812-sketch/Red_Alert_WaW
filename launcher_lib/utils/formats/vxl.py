# -*- coding: utf-8 -*-
"""Westwood VXL 体素文件解析。

从 basereader.py 的 MixReader._parse_vxl 中抽取出的纯解析函数，
只接收原始字节，不依赖 MixReader。
"""

import struct


def parse_vxl(vxl_data: bytes):
    """解析 VXL (Voxel Animation) 文件。

    VXL 是 Westwood 的体素模型格式，用于红警2/尤里的复仇中的3D单位模型。

    文件结构:
      Header (34 bytes):
        - filetype[16]: 文件标识 "Voxel Animation"
        - unknown[4]: 未知字段 (通常为 1)
        - num_limbs[4]: 肢体数量
        - num_limbs2[4]: 肢体数量 (重复)
        - body_size[4]: Body 区域总字节数
        - start_palette_remap[1]: 调色板重映射起始索引
        - end_palette_remap[1]: 调色板重映射结束索引
      Palette (768 bytes): 256 色 RGB 调色板 (每色 3 字节)
      Limb Headers (28 bytes each)
      Limb Bodies (body_size bytes): 体素数据
      Limb Tailers (92 bytes each, 在文件末尾)

    返回
    ----
    dict | None
        {
            'filetype': str,
            'num_limbs': int,
            'body_size': int,
            'start_palette_remap': int,
            'end_palette_remap': int,
            'palette': [(r,g,b), ...],
            'limbs': [
                {
                    'name': str,
                    'limb_number': int,
                    'x_size': int, 'y_size': int, 'z_size': int,
                    'scale': float,
                    'norm_type': int,
                    'transform': [float*12],
                    'min_bounds': [float*3],
                    'max_bounds': [float*3],
                    'voxels': {(x, y): [{'z': int, 'color': int, 'normal': int}, ...], ...}
                },
                ...
            ]
        }
    """
    if len(vxl_data) < 34:
        return None

    filetype = vxl_data[0:16].split(b'\x00')[0].decode('ascii', errors='replace')
    if filetype != 'Voxel Animation':
        return None

    num_limbs = struct.unpack_from('<I', vxl_data, 20)[0]
    body_size = struct.unpack_from('<I', vxl_data, 28)[0]
    start_palette_remap = vxl_data[32]
    end_palette_remap = vxl_data[33]

    pal_offset = 34
    if len(vxl_data) < pal_offset + 768:
        return None

    palette = []
    for i in range(256):
        r = vxl_data[pal_offset + i * 3]
        g = vxl_data[pal_offset + i * 3 + 1]
        b = vxl_data[pal_offset + i * 3 + 2]
        palette.append((r, g, b))

    lh_offset = pal_offset + 768
    if len(vxl_data) < lh_offset + num_limbs * 28:
        return None

    limb_headers = []
    for i in range(num_limbs):
        off = lh_offset + i * 28
        name = vxl_data[off:off + 16].split(b'\x00')[0].decode('ascii', errors='replace')
        limb_number = struct.unpack_from('<I', vxl_data, off + 16)[0]
        limb_headers.append({'name': name, 'limb_number': limb_number})

    body_offset = lh_offset + num_limbs * 28

    tailer_size = 92
    tailer_start = len(vxl_data) - num_limbs * tailer_size
    if tailer_start < body_offset:
        return None

    limbs = []
    for i in range(num_limbs):
        t_off = tailer_start + i * tailer_size

        span_start_off = struct.unpack_from('<I', vxl_data, t_off)[0]
        span_end_off = struct.unpack_from('<I', vxl_data, t_off + 4)[0]
        span_data_off = struct.unpack_from('<I', vxl_data, t_off + 8)[0]
        scale = struct.unpack_from('<f', vxl_data, t_off + 12)[0]
        transform = list(struct.unpack_from('<12f', vxl_data, t_off + 16))
        min_bounds = list(struct.unpack_from('<3f', vxl_data, t_off + 64))
        max_bounds = list(struct.unpack_from('<3f', vxl_data, t_off + 76))
        x_size = vxl_data[t_off + 88]
        y_size = vxl_data[t_off + 89]
        z_size = vxl_data[t_off + 90]
        norm_type = vxl_data[t_off + 91]

        n_spans = x_size * y_size
        ss_abs = body_offset + span_start_off
        se_abs = body_offset + span_end_off
        sd_abs = body_offset + span_data_off

        voxels = {}
        for j in range(n_spans):
            s_start = struct.unpack_from('<i', vxl_data, ss_abs + j * 4)[0]
            s_end = struct.unpack_from('<i', vxl_data, se_abs + j * 4)[0]
            if s_start == -1:
                continue

            col_x = j % x_size
            col_y = j // x_size
            col_voxels = []

            pos = sd_abs + s_start
            end_pos = sd_abs + s_end
            z = 0

            while pos <= end_pos:
                z_skip = vxl_data[pos]; pos += 1
                num_voxels = vxl_data[pos]; pos += 1
                z += z_skip

                for v in range(num_voxels):
                    color_index = vxl_data[pos]; pos += 1
                    normal_index = vxl_data[pos]; pos += 1
                    col_voxels.append({'z': z, 'color': color_index, 'normal': normal_index})
                    z += 1

                pos += 1  # numVoxels2（冗余校验字段，跳过）

            if col_voxels:
                voxels[(col_x, col_y)] = col_voxels

        limbs.append({
            'name': limb_headers[i]['name'],
            'limb_number': limb_headers[i]['limb_number'],
            'x_size': x_size,
            'y_size': y_size,
            'z_size': z_size,
            'scale': scale,
            'norm_type': norm_type,
            'transform': transform,
            'min_bounds': min_bounds,
            'max_bounds': max_bounds,
            'voxels': voxels,
        })

    return {
        'filetype': filetype,
        'num_limbs': num_limbs,
        'body_size': body_size,
        'start_palette_remap': start_palette_remap,
        'end_palette_remap': end_palette_remap,
        'palette': palette,
        'limbs': limbs,
    }
