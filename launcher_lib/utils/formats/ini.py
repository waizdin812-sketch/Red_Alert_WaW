# -*- coding: utf-8 -*-
"""Westwood INI 文件解析。

从 basereader.py 的 MixReader.findini 中抽取出的纯解析函数，
只接收原始字节，返回解析后的 dict，不依赖 MixReader。
"""


def parse_ini(data: bytes):
    """解析 INI 格式字节数据为嵌套 dict。

    返回形如：
        {
            'section': {'key': 'value', ...},
            ...
        }
    键名、节名、值均转为小写；以 ``;`` 开头的行视为注释，行内 ``;`` 之后视为注释。
    """
    info = data.decode("utf-8", errors="ignore")

    result = {}
    current_section = None

    for line in info.splitlines():
        line = line.strip()

        if not line:
            continue

        if line.startswith(";"):
            continue

        if ";" in line:
            line = line.split(";", 1)[0].strip()

        if not line:
            continue

        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip()
            section = section.lower()
            result[section] = {}
            current_section = result[section]
            continue

        if "=" in line and current_section is not None:
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip()
            k = k.lower()
            v = v.lower()
            current_section[k] = v

    return result
