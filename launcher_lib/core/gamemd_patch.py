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
import os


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
