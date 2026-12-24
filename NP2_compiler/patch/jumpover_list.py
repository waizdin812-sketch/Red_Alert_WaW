from .patch_io import replace_verified, transient_error
"""gamemd.exe 跳过菜单补丁。"""
import os

NAME = 'jump'
_SKIP_PATCHES = [(0x001536A0, bytes.fromhex('e91b1a64'), bytes.fromhex('a138b2a8')), (0x00334CB0, b'\x2c', b'\x80'), (0x00334CB4, bytes.fromhex('6a00e8e5ccccff893d0492ba00') + b'\x90' * 26, bytes.fromhex('899c248c000000e89061d0ff8d4c2428c744242868167e00e8afcecfff893d0492ba0033c04090')), (0x00334CDB, bytes.fromhex('33c040'), bytes.fromhex('909090'))]
_MARKER_OFFSET, _MARKER = 0x001536A0, bytes.fromhex('a138b2a8')
_JUMP_MARKER_OFFSET, _JUMP_MARKER = _MARKER_OFFSET, _MARKER

def is_applied(exe_path, strict=False):
    if not exe_path or not os.path.exists(exe_path): return False
    try:
        with open(exe_path, 'rb') as stream:
            for offset, _, replacement in _SKIP_PATCHES:
                stream.seek(offset)
                if stream.read(len(replacement)) != replacement:
                    return False
            return True
    except OSError:
        if strict: raise
        return False

def apply(exe_path):
    result = {'success': False, 'message': '', 'patches_applied': 0}
    if not exe_path or not os.path.exists(exe_path): result['message'] = f'游戏主程序不存在: {exe_path}'; return result
    tmp_path = None
    try:
        with open(exe_path, 'rb') as stream: data = bytearray(stream.read())
        if is_applied(exe_path): return {'success': True, 'message': '游戏主程序已是跳过菜单版本，无需重复打补丁。', 'patches_applied': 0}
        for offset, expected, replacement in _SKIP_PATCHES:
            actual = bytes(data[offset:offset + len(expected)])
            if actual == replacement: continue
            if actual != expected:
                result['message'] = f'补丁验证失败（偏移 0x{offset:08X}）：期望 {expected.hex()}，实际 {actual.hex()}'; return result
            data[offset:offset + len(replacement)] = replacement
        replace_verified(exe_path, data, is_applied)
        result.update(success=True, patches_applied=len(_SKIP_PATCHES), message='已成功写入跳过菜单补丁。'); return result
    except Exception as exc:
        result['retryable'] = transient_error(exc)
        result['message'] = f'跳过菜单补丁失败: {exc}'; return result
