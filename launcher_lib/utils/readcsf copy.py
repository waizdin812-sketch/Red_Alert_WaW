import struct

import struct


ID_CSF_TAG   = b' FSC'  # 对应 0x43534620 的小端序排列
ID_LABEL_TAG = b' LBL'  # 对应 'LBL '
ID_STR_TAG   = b' RTS'  # 对应 'STR '
ID_STRW_TAG  = b'WRTS'  # 对应 'STRW'

def write_csf(file_path, data):
    with open(file_path, 'wb') as f:
        # 1. 写入 Header
        # id(4), flags1(4), count1(4), count2(4), zero(4), flags2(4)
        count = len(data)
        # b'CSF ' 在小端序下会被打包成正确的字节顺序
        header = struct.pack('<4sIIIII', ID_CSF_TAG, 3, count, count, 0, 0)
        f.write(header)
        
        # 2. 写入每一个 Label
        for name, content in data.items():
            # 2. 写入 LBL 标识
            # 这里必须写入 b'LBL ' (注意空格在末尾)
            f.write(ID_LABEL_TAG)
            
            # 3. Flags
            has_text = 1 if content['text'] else 0
            f.write(struct.pack('<I', has_text))
            
            # 4. Label Name (String)
            name_bytes = name.encode('ascii')
            f.write(struct.pack('<I', len(name_bytes)))
            f.write(name_bytes)
            
            if has_text:
                # 5. String 标识
                # 如果有 extra，就是 STRW，否则 STR 
                # 注意：STR 后面必须跟一个空格 b'STR '
                str_tag = b'STRW' if content.get('extra') else b'STR '
                f.write(str_tag)
                
                # 6. Value (WString)
                val_str = content['text']
                val_bytes = val_str.encode('utf-16-le')
                # 取反加密
                encrypted_val = bytes(b ^ 0xFF for b in val_bytes)
                # 注意：写入的长度是字符数(val_len)，内容是取反后的字节
                f.write(struct.pack('<I', len(val_str)))
                f.write(encrypted_val)
                
                # 7. Extra Value (String)
                if content.get('extra'):
                    ex_str = content['extra']
                    ex_bytes = ex_str.encode('ascii')
                    encrypted_ex = bytes(b ^ 0xFF for b in ex_bytes)
                    f.write(struct.pack('<I', len(ex_str)))
                    f.write(encrypted_ex)

# --- 使用示例 ---
# 假设你修改了数据，或者新建了数据
# new_data = {'name:aban10': {'text': '汽車', 'extra': ''}}
# write_csf('new_ra2md.csf', new_data)

def read_csf(file_path):
    # 定义小端序下的标识符（Bytes类型，直接比对原始二进制）
    

    labels = {}

    with open(file_path, 'rb') as f:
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

        for _ in range(label_count):
            # 2. 读取 Label 标识
            lbl_tag = f.read(4)
            if lbl_tag != ID_LABEL_TAG:
                continue
            
            # 3. 读取 Label 属性
            # C++ 逻辑：read_int (num_str), read_int (flags), read_string (name)
            # num_strings = struct.unpack('<I', f.read(4))[0]
            label_flags = struct.unpack('<I', f.read(4))[0]
            
            # 读取 Label 名称 (长度 + 内容)
            name_len = struct.unpack('<I', f.read(4))[0]
            # 根据 C++ 逻辑：to_lower_copy，这里转为小写
            label_name = f.read(name_len).decode('ascii').lower()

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
                if str_tag == b'STRW':
                    ex_len = struct.unpack('<I', f.read(4))[0]
                    ex_data = f.read(ex_len)
                    decrypted_ex = bytearray(b ^ 0xFF for b in ex_data)
                    extra_value = decrypted_ex.decode('ascii')
                
                labels[label_name] = {
                    "text": value,
                    "extra": extra_value
                }
            else:
                # 对应 C++: set_value(name, wstring(), string())
                labels[label_name] = {"text": "", "extra": ""}
                
    return labels

data = read_csf('ra2md.csf')
# for name, content in list(data.items()): # 打印前10个
#     if 'name' in name:
#         a = 3
#     print(f"[{name}] = {content['text']}")

new_key = 'name:abancc' 
data[new_key] = {'text': '汽車', 'extra': ''}

# 3. 将合并后的数据写入新文件
write_csf('new_ra2md.csf', data)

data = read_csf('new_ra2md.csf')
for name, content in list(data.items()): # 打印前10个
    if not 'name' in name:
        continue
    print(f"[{name}] = {content['text']}")