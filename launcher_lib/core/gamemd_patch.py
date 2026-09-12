# -*- coding: utf-8 -*-
"""gamemd.exe 跳过菜单补丁模块

严格依据文档《gamemd_357_vs_357_jump_diff.md》中的二进制差异，
仅实现以下两项修改，且不修改 NPSE 版本号：

- 修改1：文件偏移 0x001536A0 取消 JMP 跳板，改为读取全局状态变量
- 修改4：文件偏移 0x00334CB0 附近重写局部对象初始化与函数结尾

补丁字节从实际 gamemd_357.exe / gamemd_357_jump.exe 的差异中提取，
适用于包含 NPSE 补丁的 357/359 等版本。打补丁前会逐项校验原版字节，
不匹配则拒绝修改，避免打坏 exe。
"""
import importlib.util
import logging
import os
import struct
import tempfile


_RNG_SCRIPT = os.path.abspath(os.path.join(
    os.path.dirname(__file__), '..', '..', 'Ares', 'small_Ares',
    'TASK', 'randomset', 'patch_randomset.py'))


def _randomset_builder():
    spec = importlib.util.spec_from_file_location('_waw_randomset_patch', _RNG_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f'cannot load deterministic RNG patch builder: {_RNG_SCRIPT}')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _pe_layout(data):
    if len(data) < 0x100 or data[:2] != b'MZ':
        raise ValueError('not a PE executable')
    pe = struct.unpack_from('<I', data, 0x3C)[0]
    if data[pe:pe + 4] != b'PE\0\0':
        raise ValueError('invalid PE signature')
    section_count = struct.unpack_from('<H', data, pe + 6)[0]
    optional_size = struct.unpack_from('<H', data, pe + 20)[0]
    optional = pe + 24
    magic = struct.unpack_from('<H', data, optional)[0]
    if magic != 0x10B:
        raise ValueError('only 32-bit PE files are supported')
    section_table = optional + optional_size
    section_alignment = struct.unpack_from('<I', data, optional + 32)[0]
    file_alignment = struct.unpack_from('<I', data, optional + 36)[0]
    image_base = struct.unpack_from('<I', data, optional + 28)[0]
    size_of_image_offset = optional + 56
    sections = []
    for index in range(section_count):
        offset = section_table + index * 40
        name = bytes(data[offset:offset + 8]).rstrip(b'\0')
        virtual_size, virtual_address, raw_size, raw_pointer = struct.unpack_from('<IIII', data, offset + 8)
        sections.append((name, virtual_size, virtual_address, raw_size, raw_pointer, offset))
    return (pe, section_count, section_table, section_alignment, file_alignment,
            image_base, size_of_image_offset, sections)


def _align(value, alignment):
    return (value + alignment - 1) // alignment * alignment


def _va_to_file_offset(data, va):
    layout = _pe_layout(data)
    image_base = layout[5]
    sections = layout[7]
    rva = va - image_base
    for _name, virtual_size, virtual_address, raw_size, raw_pointer, _offset in sections:
        span = max(virtual_size, raw_size)
        if virtual_address <= rva < virtual_address + span:
            return raw_pointer + (rva - virtual_address)
    raise ValueError(f'VA 0x{va:08X} is not backed by a PE section')


def is_deterministic_rng_version(exe_path):
    """Return whether the executable contains the deterministic RNG hook."""
    if not exe_path or not os.path.exists(exe_path):
        return False
    try:
        with open(exe_path, 'rb') as stream:
            data = bytearray(stream.read())
        patch = _randomset_builder()
        layout = _pe_layout(data)
        hook_offset = _va_to_file_offset(data, patch.HOOK_VA)
        actual = bytes(data[hook_offset:hook_offset + 5])
        if actual[:1] != b'\xE9':
            return False
        target = patch.HOOK_VA + 5 + struct.unpack_from('<i', actual, 1)[0]
        section_name = patch.SECTION_NAME.rstrip(b'\0')
        target_rva = target - layout[5]
        for name, virtual_size, virtual_address, raw_size, raw_pointer, _ in layout[7]:
            if name != section_name:
                continue
            section_end = virtual_address + max(virtual_size, raw_size)
            if not (virtual_address <= target_rva < section_end):
                return False
            marker_end = min(len(data), raw_pointer + raw_size)
            return b'RSRNGSTAT' in data[raw_pointer:marker_end]
        return False
    except (OSError, ValueError, ImportError, struct.error):
        return False


def apply_deterministic_rng_patch(exe_path):
    """Append the RNG stub section and hook InitRandom in a PE atomically."""
    result = {'success': False, 'message': '', 'patches_applied': 0}
    if not exe_path or not os.path.exists(exe_path):
        result['message'] = f'游戏主程序不存在: {exe_path}'
        return result
    try:
        data = bytearray(open(exe_path, 'rb').read())
        patch = _randomset_builder()
        layout = _pe_layout(data)
        hook_offset = _va_to_file_offset(data, patch.HOOK_VA)
        actual = bytes(data[hook_offset:hook_offset + len(patch.EXPECTED_HOOK)])
        if is_deterministic_rng_version(exe_path):
            result.update(success=True, message='固定随机补丁已存在', patches_applied=0)
            return result
        if actual != patch.EXPECTED_HOOK:
            result['message'] = (
                f'固定随机补丁校验失败 (0x{patch.HOOK_VA:08X}): '
                f'期望 {patch.EXPECTED_HOOK.hex()}，实际 {actual.hex()}')
            return result
        pe, section_count, section_table, section_alignment, file_alignment, image_base, size_image_offset, sections = layout
        last = max(sections, key=lambda item: item[2])
        new_va = _align(last[2] + last[1], section_alignment)
        raw_pointer = _align(len(data), file_alignment)
        stub_va = image_base + new_va
        stub = patch.build_stub(stub_va)
        raw_size = _align(len(stub), file_alignment)
        section_header = section_table + section_count * 40
        first_raw = min(item[4] for item in sections)
        if section_header + 40 > first_raw:
            result['message'] = 'PE 节表没有足够空间添加固定随机补丁节'
            return result
        if raw_pointer > len(data):
            data.extend(b'\0' * (raw_pointer - len(data)))
        data.extend(stub)
        data.extend(b'\0' * (raw_size - len(stub)))
        struct.pack_into('<8sIIIIIIHHI', data, section_header,
                         patch.SECTION_NAME, len(stub), new_va, raw_size,
                         raw_pointer, 0, 0, 0, 0, patch.SECTION_CHARACTERISTICS)
        struct.pack_into('<H', data, pe + 6, section_count + 1)
        struct.pack_into('<I', data, size_image_offset, _align(new_va + len(stub), section_alignment))
        rel32 = stub_va - (patch.HOOK_VA + 5)
        data[hook_offset:hook_offset + 5] = b'\xE9' + struct.pack('<i', rel32)
        tmp_path = exe_path + '.patch_tmp'
        with open(tmp_path, 'wb') as stream:
            stream.write(data)
        os.replace(tmp_path, exe_path)
        result.update(success=True, message='已写入固定随机补丁', patches_applied=1)
        return result
    except Exception as exc:
        try:
            if 'tmp_path' in locals() and os.path.exists(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass
        result['message'] = f'固定随机补丁失败: {exc}'
        return result


# 与单人游戏窗口消息框一致的视觉样式。
_MESSAGE_BOX_STYLE = """
    QMessageBox { background-color: #2b0b0b; }
    QMessageBox QLabel {
        color: #FFD400;
        font-family: "Microsoft YaHei";
        font-size: 13pt;
        min-width: 520px;
    }
    QMessageBox QPushButton {
        color: #2b0b0b;
        background-color: #FFFFFF;
        border: 1px solid #800000;
        border-radius: 4px;
        font-family: "Microsoft YaHei";
        font-size: 11pt;
        min-width: 90px;
        min-height: 32px;
    }
    QMessageBox QPushButton:hover { background-color: #FFF4CC; }
    QMessageBox QPushButton:pressed { background-color: #E6E6E6; }
"""

_MESSAGE_BOX_BUTTON_STYLE = """
    QPushButton {
        color: #2b0b0b;
        background-color: #FFFFFF;
        border: 1px solid #800000;
        border-radius: 4px;
        font-family: "Microsoft YaHei";
        font-size: 11pt;
        min-width: 90px;
        min-height: 32px;
    }
    QPushButton:hover { background-color: #FFF4CC; }
    QPushButton:pressed { background-color: #E6E6E6; }
"""


def _style_message_box(message_box):
    """应用单人游戏弹窗样式，并防止全局 QSS 覆盖按钮样式。"""
    message_box.setStyleSheet(_MESSAGE_BOX_STYLE)
    for button in message_box.buttons():
        button.setAutoFillBackground(True)
        button.setStyleSheet(_MESSAGE_BOX_BUTTON_STYLE)


def _show_message_box(parent_widget, icon, title, text):
    """显示使用单人游戏统一样式的通知消息框。"""
    from PyQt5.QtWidgets import QMessageBox

    box = QMessageBox(parent_widget)
    box.setIcon(icon)
    box.setWindowTitle(title)
    box.setText(text)
    box.setStandardButtons(QMessageBox.Ok)
    _style_message_box(box)
    return box.exec_()


# 跳过菜单补丁（仅修改1 + 修改4）
# 格式：(文件偏移, 原版字节, jump 版字节)
_SKIP_PATCHES = [
    # 修改1：0x001536A0 取消 JMP 跳板，改为 MOV EAX, [0x00A8B238]
    (0x001536A0, bytes.fromhex('e91b1a64'), bytes.fromhex('a138b2a8')),
    # 修改4a：0x00334CB0 LEA 偏移 2C -> 80
    (0x00334CB0, bytes.fromhex('2c'), bytes.fromhex('80')),
    # 修改4b：0x00334CB4 重写局部对象初始化流程（39 字节）
    (0x00334CB4,
     bytes.fromhex('6a00e8e5ccccff893d0492ba00') + b'\x90' * 26,
     bytes.fromhex('899c248c000000e89061d0ff8d4c2428c744242868167e00e8afcecfff893d0492ba0033c04090')),
    # 修改4c：0x00334CDB 将 XOR EAX,EAX; INC EAX 替换为 NOP
    (0x00334CDB, bytes.fromhex('33c040'), bytes.fromhex('909090')),
]

# 判断是否已打补丁的关键位置：0x001536A0 前 4 字节
_JUMP_MARKER_OFFSET = 0x001536A0
_JUMP_MARKER = bytes.fromhex('a138b2a8')


def is_jump_version(exe_path):
    """判断 gamemd.exe 是否已经是跳过菜单（jump）版本。

    参数:
        exe_path: gamemd.exe 的完整路径

    返回:
        bool: True 表示已是 jump 版本
    """
    if not exe_path or not os.path.exists(exe_path):
        return False
    try:
        with open(exe_path, 'rb') as f:
            f.seek(_JUMP_MARKER_OFFSET)
            data = f.read(len(_JUMP_MARKER))
        return data == _JUMP_MARKER
    except Exception:
        return False


def apply_skip_patch(exe_path):
    """对 gamemd.exe 应用跳过菜单补丁（仅修改1+修改4），原地覆盖保存。

    参数:
        exe_path: gamemd.exe 的完整路径

    返回:
        dict: {'success': bool, 'message': str, 'patches_applied': int}
    """
    result = {'success': False, 'message': '', 'patches_applied': 0}

    if not exe_path or not os.path.exists(exe_path):
        result['message'] = f'游戏主程序不存在: {exe_path}'
        return result

    try:
        with open(exe_path, 'rb') as f:
            data = bytearray(f.read())
    except Exception as e:
        result['message'] = f'读取游戏主程序失败: {e}'
        return result

    # 已是 jump 版本则直接返回成功，避免重复写入
    if data[_JUMP_MARKER_OFFSET:_JUMP_MARKER_OFFSET + len(_JUMP_MARKER)] == _JUMP_MARKER:
        result['success'] = True
        result['patches_applied'] = 0
        result['message'] = '游戏主程序已是跳过菜单版本，无需重复打补丁。'
        return result

    applied = 0
    for offset, expected_old, new_bytes in _SKIP_PATCHES:
        if offset + len(expected_old) > len(data):
            result['message'] = f'补丁位置 0x{offset:08X} 超出文件范围，无法安全打补丁。'
            return result

        actual = bytes(data[offset:offset + len(expected_old)])
        if actual == new_bytes:
            # 已经是目标状态，跳过
            applied += 1
            continue
        if actual != expected_old:
            result['message'] = (
                f'补丁验证失败（偏移 0x{offset:08X}）：\n'
                f'  期望原版字节: {expected_old.hex()}\n'
                f'  实际文件字节: {actual.hex()}\n'
                f'该游戏版本与预期不符，已中止，未修改任何内容。'
            )
            return result

        data[offset:offset + len(new_bytes)] = new_bytes
        applied += 1

    # 原子写入：先写临时文件再替换，避免写入中断导致 exe 损坏
    tmp_path = exe_path + '.patch_tmp'
    try:
        with open(tmp_path, 'wb') as f:
            f.write(data)
        os.replace(tmp_path, exe_path)
    except Exception as e:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass
        result['message'] = f'写入游戏主程序失败: {e}'
        return result

    result['success'] = True
    result['patches_applied'] = applied
    result['message'] = f'已成功为游戏主程序打上跳过菜单补丁（共 {applied} 处修改）。'
    return result


def ensure_jump_patched(exe_path, user_config, parent_widget=None):
    """确保 gamemd.exe 已打上跳过菜单补丁（含弹窗交互）。

    流程：
      1. 若 user_config 中 np2_jump 为 True，直接放行；
      2. 若实际已是 jump 版本但配置未同步，纠正配置后放行；
      3. 否则弹窗询问用户是否打补丁：
         - 同意 -> 应用补丁，成功后写回 np2_jump=True 并保存，返回 True
         - 取消/失败 -> 返回 False

    参数:
        exe_path: gamemd.exe 的完整路径
        user_config: UserConfig 实例
        parent_widget: 弹窗父控件（可为 None）

    返回:
        bool: True 表示可以继续启动游戏，False 表示用户取消或补丁失败
    """
    from PyQt5.QtWidgets import QMessageBox

    if user_config.get('np2_jump', False):
        return True

    # 配置与实际不一致时，以实际文件为准并纠正配置
    if is_jump_version(exe_path):
        user_config.set('np2_jump', True)
        user_config.save_if_dirty()
        return True

    box = QMessageBox(parent_widget)
    box.setIcon(QMessageBox.Warning)
    box.setWindowTitle('需要补丁')
    box.setText(
        '检测到当前游戏引擎尚未打过「跳过菜单」补丁，\n'
        '不打补丁将无法正常进入游戏。\n\n'
        '是否立即为 gamemd.exe 打上补丁？'
    )
    box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
    box.button(QMessageBox.Yes).setText('同意补丁')
    box.button(QMessageBox.No).setText('取消')
    _style_message_box(box)
    if box.exec_() != QMessageBox.Yes:
        return False

    result = apply_skip_patch(exe_path)
    if not result['success']:
        _show_message_box(
            parent_widget, QMessageBox.Critical, '补丁失败', result['message'])
        return False

    user_config.set('np2_jump', True)
    user_config.save_if_dirty()
    _show_message_box(
        parent_widget, QMessageBox.Information, '补丁完成', result['message'])
    return True


def ensure_game_patches(exe_path, user_config, parent_widget=None):
    """Check and, with one confirmation, persist both gamemd patches."""
    from PyQt5.QtWidgets import QMessageBox
    jump_ok = is_jump_version(exe_path)
    rng_ok = is_deterministic_rng_version(exe_path)
    if jump_ok and rng_ok:
        user_config.set('np2_jump', True)
        user_config.set('deterministic_rng', True)
        user_config.save_if_dirty()
        return True
    missing = []
    if not jump_ok:
        missing.append('跳过菜单')
    if not rng_ok:
        missing.append('固定随机')
    box = QMessageBox(parent_widget)
    box.setIcon(QMessageBox.Warning)
    box.setWindowTitle('需要补丁')
    box.setText('检测到 gamemd.exe 缺少以下磁盘补丁：%s\n\n是否立即写入？' % '、'.join(missing))
    box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
    box.button(QMessageBox.Yes).setText('同意补丁')
    box.button(QMessageBox.No).setText('取消')
    _style_message_box(box)
    if box.exec_() != QMessageBox.Yes:
        return False
    results = []
    if not jump_ok:
        results.append(('跳过菜单', apply_skip_patch(exe_path)))
    if not rng_ok:
        results.append(('固定随机', apply_deterministic_rng_patch(exe_path)))
    failed = [(name, result) for name, result in results if not result['success']]
    if failed:
        _show_message_box(parent_widget, QMessageBox.Critical, '补丁失败', '\n'.join(
            '%s：%s' % (name, result['message']) for name, result in failed))
        return False
    if not is_jump_version(exe_path) or not is_deterministic_rng_version(exe_path):
        _show_message_box(parent_widget, QMessageBox.Critical, '补丁失败', '补丁写入后校验未通过。')
        return False
    user_config.set('np2_jump', True)
    user_config.set('deterministic_rng', True)
    user_config.save_if_dirty()
    _show_message_box(parent_widget, QMessageBox.Information, '补丁完成', '\n'.join(
        result['message'] for _, result in results))
    return True


# Keep the historical API used by both game windows, but route it through the
# combined on-disk verification so either missing feature is repaired.
def ensure_jump_patched(exe_path, user_config, parent_widget=None):
    return ensure_game_patches(exe_path, user_config, parent_widget)


def ensure_game_patches(exe_path, user_config, parent_widget=None):
    """Silently enforce both required on-disk patches before game launch."""
    jump_ok = is_jump_version(exe_path)
    rng_ok = is_deterministic_rng_version(exe_path)
    if jump_ok and rng_ok:
        logging.info('[GamePatch] gamemd.exe patches complete: skip-menu=yes deterministic-rng=yes')
        user_config.set('np2_jump', True)
        user_config.set('deterministic_rng', True)
        user_config.save_if_dirty()
        return True

    logging.info('[GamePatch] gamemd.exe patches missing: skip-menu=%s deterministic-rng=%s; installing silently',
                 jump_ok, rng_ok)
    results = []
    if not jump_ok:
        results.append(('skip-menu', apply_skip_patch(exe_path)))
    if not rng_ok:
        results.append(('deterministic-rng', apply_deterministic_rng_patch(exe_path)))
    failed = [(name, result) for name, result in results if not result['success']]
    if failed:
        logging.error('[GamePatch] patch installation failed: %s',
                      '; '.join('%s: %s' % (name, result['message']) for name, result in failed))
        return False
    if not is_jump_version(exe_path) or not is_deterministic_rng_version(exe_path):
        logging.error('[GamePatch] patch installation completed but verification failed')
        return False
    user_config.set('np2_jump', True)
    user_config.set('deterministic_rng', True)
    user_config.save_if_dirty()
    logging.info('[GamePatch] silent patch installation complete: skip-menu=yes deterministic-rng=yes')
    return True


def ensure_jump_patched(exe_path, user_config, parent_widget=None):
    return ensure_game_patches(exe_path, user_config, parent_widget)
