from .patch_io import replace_verified, transient_error
"""固定随机种子补丁。"""
import os, struct
from launcher_lib.utils import patch_randomset as _payload

NAME = 'fix_rng'

def _read_executable(path):
    with open(path, 'rb') as stream:
        return stream.read()

def _layout(data):
    if len(data) < 0x100 or data[:2] != b'MZ': raise ValueError('not a PE executable')
    pe = struct.unpack_from('<I', data, 0x3C)[0]
    if data[pe:pe + 4] != b'PE\0\0': raise ValueError('invalid PE signature')
    count = struct.unpack_from('<H', data, pe + 6)[0]; optional = pe + 24
    if struct.unpack_from('<H', data, optional)[0] != 0x10B: raise ValueError('only 32-bit PE files are supported')
    table = optional + struct.unpack_from('<H', data, pe + 20)[0]
    sections = []
    for i in range(count):
        off = table + i * 40
        sections.append((bytes(data[off:off + 8]).rstrip(b'\0'), *struct.unpack_from('<IIII', data, off + 8), off))
    return pe, count, table, struct.unpack_from('<II', data, optional + 32), struct.unpack_from('<I', data, optional + 28)[0], optional + 56, sections

def _align(value, alignment): return (value + alignment - 1) // alignment * alignment

def _va_offset(data, va):
    layout = _layout(data); rva = va - layout[4]
    for _name, vsize, vaddr, rsize, raw, _ in layout[6]:
        if vaddr <= rva < vaddr + rsize and raw + rva - vaddr < len(data): return raw + rva - vaddr
    raise ValueError(f'VA 0x{va:08X} is not backed by a PE section')

def is_applied(exe_path, strict=False):
    if not exe_path or not os.path.exists(exe_path): return False
    try:
        data = bytearray(_read_executable(exe_path)); layout = _layout(data); hook = _va_offset(data, _payload.HOOK_VA); actual = bytes(data[hook:hook + 5])
        if actual[:1] != b'\xE9': return False
        target = _payload.HOOK_VA + 5 + struct.unpack_from('<i', actual, 1)[0]
        for name, vsize, vaddr, rsize, raw, _ in layout[6]:
            if name == _payload.SECTION_NAME.rstrip(b'\0'):
                if target != layout[4] + vaddr:
                    return False
                expected = _payload.build_stub(target)
                return vsize == len(expected) and rsize >= vsize and raw+rsize <= len(data) and data[raw:raw+vsize] == expected
        return False
    except OSError:
        if strict: raise
        return False
    except (ValueError, struct.error): return False

def apply(exe_path):
    result = {'success': False, 'message': '', 'patches_applied': 0}; tmp_path = None
    if not exe_path or not os.path.exists(exe_path): result['message'] = f'游戏主程序不存在: {exe_path}'; return result
    try:
        data = bytearray(_read_executable(exe_path))
        if is_applied(exe_path): return {'success': True, 'message': '固定随机补丁已存在', 'patches_applied': 0}
        pe, count, table, alignments, image_base, image_size_offset, sections = _layout(data); section_alignment, file_alignment = alignments; hook = _va_offset(data, _payload.HOOK_VA)
        if any(s[0] == _payload.SECTION_NAME.rstrip(b'\0') for s in sections):
            return dict(success=False, message='固定随机补丁节损坏或入口冲突', patches_applied=0)
        if bytes(data[hook:hook + len(_payload.EXPECTED_HOOK)]) != _payload.EXPECTED_HOOK: result['message'] = '固定随机补丁 Hook 原始字节校验失败'; return result
        last = max(sections, key=lambda item: item[2]); new_rva = _align(last[2] + last[1], section_alignment); raw = _align(len(data), file_alignment); stub_va = image_base + new_rva; stub = _payload.build_stub(stub_va); raw_size = _align(len(stub), file_alignment); header = table + count * 40
        if header + 40 > min(item[4] for item in sections): result['message'] = 'PE 节表没有足够空间添加固定随机补丁节'; return result
        data.extend(b'\0' * (raw - len(data))); data.extend(stub + b'\0' * (raw_size - len(stub)))
        struct.pack_into('<8sIIIIIIHHI', data, header, _payload.SECTION_NAME, len(stub), new_rva, raw_size, raw, 0, 0, 0, 0, _payload.SECTION_CHARACTERISTICS); struct.pack_into('<H', data, pe + 6, count + 1); struct.pack_into('<I', data, image_size_offset, _align(new_rva + len(stub), section_alignment)); data[hook:hook + 5] = b'\xE9' + struct.pack('<i', stub_va - (_payload.HOOK_VA + 5))
        replace_verified(exe_path, data, is_applied); return {'success': True, 'message': '已写入固定随机补丁', 'patches_applied': 1}
    except Exception as exc:
        result['retryable'] = transient_error(exc)
        result['message'] = f'固定随机补丁失败: {exc}'; return result
