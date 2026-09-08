# -*- coding: utf-8 -*-
"""Westwood HVA 动画文件解析。

从 basereader.py 的 MixReader._parse_hva 中抽取出的纯解析函数，
只接收原始字节，不依赖 MixReader。
"""

import struct


def parse_hva(hva_data: bytes):
    """解析 HVA (Hierarchical Voxel Animation) 文件。

    HVA 文件包含 VXL 模型的动画变换矩阵，定义每个 limb 在每一帧的位置和旋转。

    文件结构:
      - signature[16]: 文件标识
      - frame_count[4]: 帧数
      - section_count[4]: 段数（对应 VXL 的 limb 数量）
      - section_names[section_count * 16]: 段名称
      - matrices[frame_count * section_count * 48]: 3x4 变换矩阵 (12 个 float)

    返回
    ----
    dict | None
        {
            'frame_count': int,
            'section_count': int,
            'matrices': [  # matrices[frame][section] = 3x4 矩阵
                [[float*4]*3, ...],
                ...
            ]
        }
    """
    if hva_data is None or len(hva_data) < 24:
        return None

    offset = 16  # 跳过 signature
    frame_count = struct.unpack_from('<I', hva_data, offset)[0]; offset += 4
    section_count = struct.unpack_from('<I', hva_data, offset)[0]; offset += 4

    if frame_count == 0 or section_count == 0:
        return None

    offset += section_count * 16  # 跳过 section names

    matrices = []
    for f_idx in range(frame_count):
        frame_matrices = []
        for s_idx in range(section_count):
            if offset + 48 > len(hva_data):
                return None
            vals = struct.unpack_from('<12f', hva_data, offset)
            mat = [
                [vals[0], vals[1], vals[2], vals[3]],
                [vals[4], vals[5], vals[6], vals[7]],
                [vals[8], vals[9], vals[10], vals[11]],
            ]
            frame_matrices.append(mat)
            offset += 48
        matrices.append(frame_matrices)

    return {
        'frame_count': frame_count,
        'section_count': section_count,
        'matrices': matrices,
    }
