# -*- coding: utf-8 -*-
"""Westwood CSF（字符串表）文件解析。

从 basereader.py 的 MixReader.findcsf 中抽取出的纯解析函数，
只接收原始字节，返回 label -> {text, extra} 的 dict，不依赖 MixReader。
"""

import io
import struct


# 定义小端序下的标识符（Bytes类型，直接比对原始二进制）
ID_CSF_TAG = b' FSC'   # 对应 0x43534620 的小端序排列
ID_LABEL_TAG = b' LBL'  # 对应 'LBL '
ID_STR_TAG = b' RTS'    # 对应 'STR '
ID_STRW_TAG = b'WRTS'   # 对应 'STRW'


def parse_csf(data: bytes):
    """解析 CSF 字节数据，返回 {label_name: {'text': str, 'extra': bytes}}。

    解析失败返回 None。
    """
    labels = {}

    f = io.BytesIO(data)
    # 1. 读取 Header (24 字节)
    header_data = f.read(24)
    if len(header_data) < 24:
        return None

    # 使用 < (小端序) 解析
    # 格式: 4s (标识符), I (flags1), I (count1), I (count2), I (zero), I (flags2)
    header = struct.unpack('<4sIIIII', header_data)

    # 校验 ID
    if header[0] != ID_CSF_TAG:
        raise ValueError(f"无效的 CSF 标识符: {header[0]}")

    label_count = header[2]
    for _k in range(label_count):
        # 2. 读取 Label 标识
        lbl_tag = f.read(4)
        if lbl_tag != ID_LABEL_TAG:
            continue

        # 3. 读取 Label 属性
        label_flags = struct.unpack('<I', f.read(4))[0]

        # 读取 Label 名称 (长度 + 内容)
        name_len = struct.unpack('<I', f.read(4))[0]
        # 根据 C++ 逻辑：to_lower_copy，这里转为小写
        label_name = f.read(name_len).decode('ascii')
        label_name = label_name.lower()
        if label_flags & 1:
            # 4. 读取 String 标识 (STR 或 STRW)
            str_tag = f.read(4)

            # 读取 Value (WString 类型: 长度 + 内容)
            val_len = struct.unpack('<I', f.read(4))[0]
            val_data = f.read(val_len * 2)

            # 解密：逐字节取反 (NOT)
            # 在 Python 中对 0-255 的字节取反等同于与 0xFF 异或
            decrypted_val = bytearray(b ^ 0xFF for b in val_data)
            value = decrypted_val.decode('utf-16-le')

            extra_value = ""
            # 如果是 STRW，则后面还有一个额外的 String
            if str_tag == ID_STRW_TAG:
                ex_len = struct.unpack('<I', f.read(4))[0]
                extra_value = f.read(ex_len)

            labels[label_name] = {
                "text": value,
                "extra": extra_value
            }
        else:
            # 对应 C++: set_value(name, wstring(), string())
            labels[label_name] = {"text": "", "extra": ""}
    return labels
