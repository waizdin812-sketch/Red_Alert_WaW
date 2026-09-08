# -*- coding: utf-8 -*-
"""Westwood 调色板（PAL / VPL）加载工具。

从 basereader.py 拆分出来的纯函数，仅依赖标准库，无 PyQt / numpy / cv2 依赖。
"""

import struct


def load_pal(path):
    """加载 PAL 调色板文件，返回长度 768 的扁平列表 [r,g,b,r,g,b,...]。

    PAL 文件格式：256 色 RGB，每色 3 字节，6-bit 深度（只使用低 6 位）。
    根据 ra2ff.txt 文档：转换为 8-bit 时应左移 2 位（<< 2）。
    """
    with open(path, "rb") as f:
        data = f.read()

    if len(data) != 768:
        raise ValueError("Invalid palette")

    pal = []

    for v in data:
        pal.append((v & 63) << 2)

    return pal


def load_vpl_from_bytes(data):
    """从字节数据解析 VPL 文件（与 load_vpl 逻辑相同，但接受 bytes 而非路径）"""
    if len(data) < 784:
        raise ValueError(f'Invalid VPL data: expected at least 784 bytes, got {len(data)}')
    remap_start, remap_end, num_sections, _unknown = struct.unpack_from('<4I', data, 0)
    pal_offset = 16
    palette = []
    for i in range(256):
        r = data[pal_offset + i * 3]
        g = data[pal_offset + i * 3 + 1]
        b = data[pal_offset + i * 3 + 2]
        palette.append((r, g, b))
    normal_table = []
    table_offset = pal_offset + 768
    for s in range(num_sections):
        section = []
        for c in range(256):
            idx = table_offset + s * 256 + c
            section.append(data[idx] if idx < len(data) else c)
        normal_table.append(section)
    return {
        'palette': palette,
        'normal_table': normal_table,
        'num_sections': num_sections,
        'remap_start': remap_start,
        'remap_end': remap_end,
    }


def load_vpl(path):
    """加载 VPL (Voxel Palette Light) 文件，返回调色板和法线查找表。

    VPL 文件格式（总计 8976 字节）：
    - 头部 16 字节：
        - uint32 remap_start (通常 16)
        - uint32 remap_end   (通常 31)
        - uint32 num_sections (通常 32，法线查找表的 section 数量)
        - uint32 unknown     (填充/保留字段)
    - 调色板 768 字节：256 色 RGB（每色 3 字节，8-bit 直接值 0-255）
      注意：与 .pal 文件不同，VPL 的调色板是 8-bit 格式，无需转换
    - 法线查找表 8192 字节：32 sections × 256 bytes
      normal_table[section][color_index] → new_color_index
      用于根据光照方向调整体素颜色（模拟光照明暗）

    RA2 VXL 渲染的正确流程：
    1. 用 VPL 调色板（8-bit）作为基础调色板：color_index → RGB
    2. VPL 的法线查找表用于光照：根据体素的 normal_index 和光照方向，
       选择 section，将 color_index 映射到同色系但不同亮度的 new_color_index
    3. 最终用调色板查找 new_color_index 得到光照后的 RGB

    返回:
      dict: {
          'palette': [(r,g,b), ...],  # 256 色，8-bit (0-255)
          'normal_table': [[int*256]*32],  # 32 个 section，每个 256 字节的查找表
          'num_sections': int,  # section 数量（通常为 32）
          'remap_start': int,   # 阵营色起始索引
          'remap_end': int,     # 阵营色结束索引
      }
    """
    with open(path, "rb") as f:
        data = f.read()

    if len(data) < 784:  # 16 头部 + 768 调色板
        raise ValueError(f"Invalid VPL file: expected at least 784 bytes, got {len(data)}")

    # 解析 16 字节头部
    remap_start, remap_end, num_sections, _unknown = struct.unpack_from('<4I', data, 0)

    # 调色板从偏移 16 开始，8-bit RGB 直接值（不需要 6-bit 转换）
    pal_offset = 16
    palette = []
    for i in range(256):
        r = data[pal_offset + i * 3]
        g = data[pal_offset + i * 3 + 1]
        b = data[pal_offset + i * 3 + 2]
        palette.append((r, g, b))

    # 法线查找表从偏移 784 开始（16 + 768 = 784）
    normal_table = []
    table_offset = pal_offset + 768  # 784
    for s in range(num_sections):
        section = []
        for c in range(256):
            idx = table_offset + s * 256 + c
            if idx < len(data):
                section.append(data[idx])
            else:
                section.append(c)  # 兜底：不变
        normal_table.append(section)

    return {
        'palette': palette,
        'normal_table': normal_table,
        'num_sections': num_sections,
        'remap_start': remap_start,
        'remap_end': remap_end,
    }
