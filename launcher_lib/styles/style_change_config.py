# -*- coding: utf-8 -*-
"""
style_change() 方法中 ui_state 3~17 的样式配置数据。
将原本内联在 WAWlauncher_1.32.py 中的大量重复CSS提取为数据驱动的配置。
"""

from launcher_lib.styles.style import SCALE_FACTOR

# ============================================================
# 通用样式生成函数
# ============================================================

def _gradient_button_style(button_name, bg_normal, bg_hover, bg_pressed,
                           font_str=None, color='rgb(0, 0, 0)',
                           extra_props='', border_radius=''):
    """生成渐变类按钮样式（ui_state 5~12 使用）"""
    if font_str is None:
        font_str = f'font: {18*SCALE_FACTOR}pt bold "微软雅黑";'
    return (
        "\n"
        "\n"
        f"#{button_name}" + "{\n"
        f"    background-color: {bg_normal};\n"
        f"    {font_str}\n"
        f"    color: {color};\n"
        f"    {border_radius}\n"
        f"    {extra_props}\n"
        "}\n"
        "\n"
        "/**鼠标停留在按钮上的样式**/\n"
        f"#{button_name}" + "::hover{    \n"
        f"    background-color: {bg_hover};\n"
        "}\n"
        "\n"
        "/**鼠标按压下去的样式**/\n"
        f"#{button_name}" + "::pressed,QPushButton::checked{\n"
        f"    background-color: {bg_pressed};\n"
        "}\n"
        "\n"
        "/**按钮失能情况下样式**/\n"
        f"#{button_name}" + "::disabled{\n"
        "    background-color: #dcdde1;\n"
        "    border-color: #dcdde1;\n"
        "}"
    )


def _border_image_button_style_no_down(button_name, style_num, fontcolor):
    """生成 border-image 类按钮样式（pressed 时使用原图，无 _down.png）
       用于 ui_state 3"""
    return (
        "\n"
        "\n"
        f"#{button_name}" + "{\n"
        f"    border-image: url(./image/button_style{style_num}.png);\n"
        f"    font: {18*SCALE_FACTOR}pt solid;\n"
        "    border-radius: 10px;\n"
        f"    color: {fontcolor};\n"
        "}\n"
        "\n"
        "/**鼠标停留在按钮上的样式**/\n"
        f"#{button_name}" + "::hover{    \n"
        f"    border-image: url(./image/button_style{style_num}_light.png);\n"
        "}\n"
        "\n"
        "/**鼠标按压下去的样式**/\n"
        f"#{button_name}" + "::pressed,QPushButton::checked{\n"
        f"    border-image: url(./image/button_style{style_num}.png);\n"
        "}\n"
        "\n"
        "/**按钮失能情况下样式**/\n"
        f"#{button_name}" + "::disabled{\n"
        "    background-color: #dcdde1;\n"
        "    border-color: #dcdde1;\n"
        "}"
    )


def _border_image_button_style_with_down(button_name, style_num, fontcolor):
    """生成 border-image 类按钮样式（pressed 时使用 _down.png）
       用于 ui_state 4, 13~17"""
    return (
        "\n"
        "\n"
        f"#{button_name}" + "{\n"
        f"    border-image: url(./image/button_style{style_num}.png);\n"
        f"    font: {18*SCALE_FACTOR}pt solid;\n"
        "    border-radius: 10px;\n"
        f"    color: {fontcolor};\n"
        "}\n"
        "\n"
        "/**鼠标停留在按钮上的样式**/\n"
        f"#{button_name}" + "::hover{    \n"
        f"    border-image: url(./image/button_style{style_num}_light.png);\n"
        "}\n"
        "\n"
        "/**鼠标按压下去的样式**/\n"
        f"#{button_name}" + "::pressed,QPushButton::checked{\n"
        f"    border-image: url(./image/button_style{style_num}_down.png);\n"
        "}\n"
        "\n"
        "/**按钮失能情况下样式**/\n"
        f"#{button_name}" + "::disabled{\n"
        "    background-color: #dcdde1;\n"
        "    border-color: #dcdde1;\n"
        "}"
    )


def _pushButton_50_style(color_normal, color_hover=None, color_pressed=None):
    """生成 pushButton_50 的样式"""
    if color_hover is None:
        color_hover = 'rgb(255, 255, 255)'
    if color_pressed is None:
        color_pressed = 'rgb(255, 255, 255)'
    return (
        "#pushButton_50{\n"
        f"    font: {14*SCALE_FACTOR}pt \"微软雅黑\";\n"
        f"    color: {color_normal};\n"
        "    background-color: rgba(255, 255, 255, 0);\n"
        "}\n"
        "\n"
        "/**鼠标停留在按钮上的样式**/\n"
        "#pushButton_50::hover{    \n"
        f"    color: {color_hover};\n"
        "}\n"
        "\n"
        "/**鼠标按压下去的样式**/\n"
        "#pushButton_50::pressed,QPushButton::checked{\n"
        f"    color: {color_pressed};\n"
        "}\n"
        "\n"
        "/**按钮失能情况下样式**/\n"
        "#pushButton_50::disabled{\n"
        "    background-color: #dcdde1;\n"
        "    border-color: #dcdde1;\n"
        "}"
    )


def _update_window_button_style_with_down(button_name, style_num, fontcolor):
    """生成更新窗口的 border-image 按钮样式（带 _down.png）"""
    return (
        "\n"
        "\n"
        f"#{button_name}" + "{\n"
        f"    border-image: url(./image/button_style{style_num}.png);\n"
        f"    font: {12*SCALE_FACTOR}pt solid;\n"
        "    border-radius: 10px;\n"
        f"    color: {fontcolor};\n"
        "}\n"
        "\n"
        "/**鼠标停留在按钮上的样式**/\n"
        f"#{button_name}::hover" + "{    \n"
        f"    border-image: url(./image/button_style{style_num}_light.png);\n"
        "}\n"
        "\n"
        "/**鼠标按压下去的样式**/\n"
        f"#{button_name}::pressed,QPushButton::checked" + "{\n"
        f"    border-image: url(./image/button_style{style_num}_down.png);\n"
        "}\n"
        "\n"
        "/**按钮失能情况下样式**/\n"
        f"#{button_name}::disabled" + "{\n"
        "    background-color: #dcdde1;\n"
        "    border-color: #dcdde1;\n"
        "}"
    )


def _update_window_button_style_with_down_1px(button_name, style_num, fontcolor):
    """生成更新窗口的 border-image 按钮样式（带 _down.png, border-radius: 1px）"""
    return (
        "\n"
        "\n"
        f"#{button_name}" + "{\n"
        f"    border-image: url(./image/button_style{style_num}.png);\n"
        f"    font: {12*SCALE_FACTOR}pt solid;\n"
        "    border-radius: 1px;\n"
        f"    color: {fontcolor};\n"
        "}\n"
        "\n"
        "/**鼠标停留在按钮上的样式**/\n"
        f"#{button_name}::hover" + "{    \n"
        f"    border-image: url(./image/button_style{style_num}_light.png);\n"
        "}\n"
        "\n"
        "/**鼠标按压下去的样式**/\n"
        f"#{button_name}::pressed,QPushButton::checked" + "{\n"
        f"    border-image: url(./image/button_style{style_num}_down.png);\n"
        "}\n"
        "\n"
        "/**按钮失能情况下样式**/\n"
        f"#{button_name}::disabled" + "{\n"
        "    background-color: #dcdde1;\n"
        "    border-color: #dcdde1;\n"
        "}"
    )


# ============================================================
# ui_state 3: 樱花风格 (border-image, 无 _down.png)
# ============================================================
def get_ui_state_3_styles():
    """返回 ui_state==3 的所有按钮样式"""
    style_num = 4
    fontcolor = 'rgb(250, 92, 103)'
    buttons = {}
    for btn in ['pushButton_3', 'pushButton_4', 'pushButton', 'pushButton_5',
                'pushButton_12', 'pushButton_6', 'pushButton_7', 'pushButton_63',
                'pushButton_singleplayer']:
        buttons[btn] = _border_image_button_style_no_down(btn, style_num, fontcolor)
    buttons['frame_5'] = f"#frame_5 {{border-image: url(image/logo_style4.png);}}"
    buttons['pushButton_50'] = _pushButton_50_style('rgb(66, 23, 66)')
    return {
        'image_path': 'image/logo_style4.png',
        'color': 'rgb(232, 177, 184)',
        'color2': 'rgb(200, 133, 155)',
        'color3': 'rgb(200, 133, 155)',
        'buttons': buttons,
    }


# ============================================================
# ui_state 4: 古风 (border-image, 无 _down.png, pressed=原图)
# ============================================================
def get_ui_state_4_styles():
    """返回 ui_state==4 的所有按钮样式"""
    style_num = 5
    fontcolor = 'rgb(250, 255,203)'
    buttons = {}
    for btn in ['pushButton_3', 'pushButton_4', 'pushButton', 'pushButton_5',
                'pushButton_12', 'pushButton_6', 'pushButton_7', 'pushButton_63',
                'pushButton_singleplayer']:
        # ui_state 4 的 pressed 也是用原图（无 _down.png）
        buttons[btn] = _border_image_button_style_no_down(btn, style_num, fontcolor)
    buttons['frame_5'] = f"#frame_5 {{border-image: url(image/logo_style5.png);}}"
    # ui_state 4 使用 state_0 的 button_50 样式
    buttons['pushButton_50'] = None  # 标记使用 style_change_ui_state_0_button_50_style
    return {
        'image_path': 'image/logo_style5.png',
        'color': 'rgb(118,77,57)',
        'color2': 'rgb(100, 50, 0)',
        'color3': 'rgb(118,77,57)',
        'fontcolor': 'rgb(250, 255,203)',
        'buttons': buttons,
    }


# ============================================================
# ui_state 5: 超时空军团长 (qconicalgradient)
# ============================================================
_STATE_5_BG_NORMAL = "qconicalgradient(cx:0, cy:0, angle:135, stop:0 rgba(150, 109, 60, 69), stop:0.375 rgba(150, 109, 60, 69), stop:0.45 rgba(150, 109, 60, 208), stop:0.477581 rgba(150, 109, 60, 130), stop:0.517045 rgba(150, 109, 60, 145), stop:0.518717 rgba(150, 109, 60, 130), stop:0.55 rgba(150, 109, 60, 255), stop:0.57754 rgba(150, 109, 60, 130), stop:0.625 rgba(150, 109, 60, 69), stop:1 rgba(150, 109, 60, 69))"
_STATE_5_BG_HOVER = "qconicalgradient(cx:0, cy:0, angle:135, stop:0 rgba(179, 144, 37, 69), stop:0.0625 rgba(179, 144, 37, 69), stop:0.375 rgba(179, 144, 37, 69), stop:0.45 rgba(179, 144, 37, 208), stop:0.477581 rgba(179, 144, 37, 130), stop:0.517045 rgba(179, 144, 37, 145), stop:0.518717 rgba(179, 144, 37, 130), stop:0.55 rgba(179, 144, 37, 255), stop:0.57754 rgba(179, 144, 37, 130), stop:0.625 rgba(179, 144, 37, 69), stop:1 rgba(179, 144, 37, 69))"

def get_ui_state_5_styles():
    buttons = {}
    for btn in ['pushButton_3', 'pushButton_4', 'pushButton', 'pushButton_5',
                'pushButton_12', 'pushButton_6', 'pushButton_7', 'pushButton_63',
                'pushButton_singleplayer']:
        buttons[btn] = _gradient_button_style(
            btn, _STATE_5_BG_NORMAL, _STATE_5_BG_HOVER, _STATE_5_BG_HOVER,
            font_str=f'font: {18*SCALE_FACTOR}pt solid;',
            color='rgb(43, 31, 17)', border_radius='border-radius: 20px;')
    buttons['frame_5'] = "#frame_5 {border-image: url(image/logo_style5.bmp);}"
    buttons['pushButton_50'] = _pushButton_50_style('rgb(255, 255, 255)', 'rgb(32, 32, 32)', 'rgb(32, 32, 32)')
    return {
        'image_path': 'image/logo_style5.bmp',
        'color': 'rgb(140,84,36)',
        'color2': 'rgb(174,110,54)',
        'color3': 'rgb(174,110,54)',
        'buttons': buttons,
    }


# ============================================================
# ui_state 6: 辐射工兵 (qradialgradient)
# ============================================================
_STATE_6_BG_NORMAL = "qradialgradient(spread:repeat, cx:0.5, cy:0.505227, radius:0.292, fx:0.5, fy:0.5, stop:0 rgba(32, 247, 28, 147), stop:0.5 rgba(34, 175, 25, 227), stop:1 rgba(32, 239, 21, 193))"
_STATE_6_BG_HOVER = "qradialgradient(spread:repeat, cx:0.5, cy:0.505227, radius:0.292, fx:0.5, fy:0.5, stop:0 rgba(32, 182, 28, 147), stop:0.5 rgba(34, 175, 25, 227), stop:1 rgba(32, 239, 21, 193))"

def get_ui_state_6_styles():
    buttons = {}
    for btn in ['pushButton_3', 'pushButton_4', 'pushButton', 'pushButton_5',
                'pushButton_12', 'pushButton_6', 'pushButton_7', 'pushButton_63',
                'pushButton_singleplayer']:
        buttons[btn] = _gradient_button_style(
            btn, _STATE_6_BG_NORMAL, _STATE_6_BG_HOVER, _STATE_6_BG_HOVER,
            font_str=f'font: {18*SCALE_FACTOR}pt soild "?0?2?0?8?0?2?0?2?0?8?0?6";',
            color='rgb(0, 0, 0)', border_radius='border-radius: 25px;')
    buttons['frame_5'] = "#frame_5 {border-image: url(image/logo_style6.bmp);}"
    buttons['pushButton_50'] = _pushButton_50_style('rgb(255, 255, 255)', 'rgb(32, 32, 32)', 'rgb(32, 32, 32)')
    return {
        'image_path': 'image/logo_style6.bmp',
        'color': 'rgb(0,200,0)',
        'color2': 'rgb(0,200,0)',
        'color3': 'rgb(0,200,0)',
        'buttons': buttons,
    }


# ============================================================
# ui_state 7: 自行火箭炮 (qlineargradient)
# ============================================================
_STATE_7_BG_NORMAL = "qlineargradient(spread:pad, x1:0.136364, y1:0.222, x2:1, y2:0, stop:0.113636 rgba(100, 96, 118, 255), stop:1 rgba(255, 255, 255, 255))"
_STATE_7_BG_HOVER = "qlineargradient(spread:pad, x1:0.136364, y1:0.222, x2:1, y2:0, stop:0.113636 rgba(93, 93, 150, 255), stop:1 rgba(255, 255, 255, 255))"

def get_ui_state_7_styles():
    buttons = {}
    for btn in ['pushButton_3', 'pushButton_4', 'pushButton', 'pushButton_5',
                'pushButton_12', 'pushButton_6', 'pushButton_7', 'pushButton_63',
                'pushButton_singleplayer']:
        buttons[btn] = _gradient_button_style(
            btn, _STATE_7_BG_NORMAL, _STATE_7_BG_HOVER, _STATE_7_BG_HOVER,
            font_str=f'font: {18*SCALE_FACTOR}pt soild "微软雅黑";',
            color='rgb(0, 0, 0)')
    buttons['frame_5'] = "#frame_5 {border-image: url(image/logo_style7.jpg);}"
    buttons['pushButton_50'] = _pushButton_50_style('rgb(32, 32, 32)')
    return {
        'image_path': 'image/logo_style7.jpg',
        'color': 'rgb(107,95,118)',
        'color2': 'rgb(127,105,123)',
        'color3': 'rgb(127,105,123)',
        'buttons': buttons,
    }


# ============================================================
# ui_state 8: 白色死神 (qlineargradient)
# ============================================================
_STATE_8_BG_NORMAL = "qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, stop:0 rgba(255, 255, 255, 255), stop:0.1 rgba(255, 255, 255, 255), stop:0.221591 rgba(255, 176, 176, 167), stop:0.369318 rgba(221, 204, 236, 92), stop:0.4 rgba(255, 125, 125, 51), stop:0.5 rgba(179, 216, 247, 205), stop:0.52 rgba(255, 207, 216, 205), stop:0.676136 rgba(255, 180, 180, 84), stop:0.892045 rgba(255, 255, 255, 0))"
_STATE_8_BG_HOVER = "qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, stop:0 rgba(186, 171, 171, 255), stop:0.1 rgba(255, 255, 255, 255), stop:0.221591 rgba(255, 176, 176, 167), stop:0.369318 rgba(221, 204, 236, 92), stop:0.4 rgba(255, 125, 125, 51), stop:0.5 rgba(241, 248, 238, 205), stop:0.52 rgba(255, 207, 216, 205), stop:0.676136 rgba(255, 180, 180, 84), stop:0.892045 rgba(255, 255, 255, 0))"

def get_ui_state_8_styles():
    buttons = {}
    extra = "border-width: 5px;\n    border-color: rgb(255,255,255);\n    border-style: ridge;\n    border-radius: 5px 10px;"
    for btn in ['pushButton_3', 'pushButton_4', 'pushButton', 'pushButton_5',
                'pushButton_12', 'pushButton_6', 'pushButton_7', 'pushButton_63',
                'pushButton_singleplayer']:
        buttons[btn] = _gradient_button_style(
            btn, _STATE_8_BG_NORMAL, _STATE_8_BG_HOVER, _STATE_8_BG_HOVER,
            font_str=f'font: {18*SCALE_FACTOR}pt bold "微软雅黑";',
            color='rgb(122, 122, 122)', extra_props=extra)
    buttons['frame_5'] = "#frame_5 {border-image: url(image/logo_style8.jpg);}"
    buttons['pushButton_50'] = _pushButton_50_style('rgb(32, 32, 32)')
    return {
        'image_path': 'image/logo_style8.jpg',
        'color': 'rgb(177,177,177)',
        'color2': 'rgb(190,190,190)',
        'color3': 'rgb(190,190,190)',
        'buttons': buttons,
    }


# ============================================================
# ui_state 9: 威龙战机 (qconicalgradient)
# ============================================================
_STATE_9_BG_NORMAL = "qconicalgradient(cx:0, cy:0, angle:135, stop:0 rgba(118, 196, 216, 69), stop:0.0625 rgba(118, 196, 216, 69), stop:0.340909 rgba(118, 196, 216, 130), stop:0.375 rgba(118, 196, 216, 69), stop:0.414773 rgba(118, 196, 216, 130), stop:0.55 rgba(118, 196, 216, 255), stop:0.625 rgba(118, 196, 216, 69), stop:0.676136 rgba(118, 196, 216, 130), stop:0.806818 rgba(118, 196, 216, 145), stop:1 rgba(118, 196, 216, 69))"
_STATE_9_BG_HOVER = "qconicalgradient(cx:0, cy:0, angle:135, stop:0 rgba(207, 196, 216, 69), stop:0.0625 rgba(207, 196, 216, 69), stop:0.340909 rgba(207, 196, 216, 130), stop:0.375 rgba(207, 196, 216, 69), stop:0.414773 rgba(207, 196, 216, 130), stop:0.55 rgba(207, 196, 216, 255), stop:0.625 rgba(207, 196, 216, 69), stop:0.676136 rgba(207, 196, 216, 130), stop:0.806818 rgba(207, 196, 216, 145), stop:1 rgba(207, 196, 216, 69))"

def get_ui_state_9_styles():
    buttons = {}
    extra = "border: 3px solid rgb(65,144,165);\n    border-style: ridge;"
    for btn in ['pushButton_3', 'pushButton_4', 'pushButton', 'pushButton_5',
                'pushButton_12', 'pushButton_6', 'pushButton_7', 'pushButton_63',
                'pushButton_singleplayer']:
        buttons[btn] = _gradient_button_style(
            btn, _STATE_9_BG_NORMAL, _STATE_9_BG_HOVER, _STATE_9_BG_HOVER,
            font_str=f'font: {18*SCALE_FACTOR}pt bold "微软雅黑";',
            color='rgb(55, 55, 55)', extra_props=extra)
    buttons['frame_5'] = "#frame_5 {border-image: url(image/logo_style9.jpg);}"
    buttons['pushButton_50'] = _pushButton_50_style('rgb(32, 32, 32)', 'rgb(55, 55, 55)', 'rgb(55, 55, 55)')
    return {
        'image_path': 'image/logo_style9.jpg',
        'color': 'rgb(105,174,215)',
        'color2': 'rgb(125,190,230)',
        'color3': 'rgb(125,190,230)',
        'buttons': buttons,
    }


# ============================================================
# ui_state 10: 喀秋莎火箭炮 (qlineargradient)
# ============================================================
_STATE_10_BG_NORMAL = "qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, stop:0 rgba(0, 171, 153, 255), stop:0.166 rgba(0, 171, 153, 255), stop:0.198864 rgba(171, 151, 0, 255), stop:0.333 rgba(0, 171, 16, 255), stop:0.426136 rgba(0, 171, 153, 255), stop:0.517045 rgba(0, 171, 74, 255), stop:0.642045 rgba(0, 171, 67, 255), stop:0.666 rgba(0, 171, 153, 255), stop:0.738636 rgba(105, 175, 38, 255), stop:0.833 rgba(0, 171, 153, 255), stop:0.840909 rgba(76, 171, 0, 255), stop:0.948864 rgba(50, 127, 64, 255), stop:0.954545 rgba(105, 175, 38, 255), stop:0.988636 rgba(105, 175, 38, 255), stop:1 rgba(255, 0, 0, 255))"
_STATE_10_BG_HOVER = "qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, stop:0 rgba(84, 171, 153, 255), stop:0.166 rgba(84, 171, 153, 255), stop:0.198864 rgba(84, 151, 0, 255), stop:0.333 rgba(84, 171, 16, 255), stop:0.426136 rgba(84, 171, 153, 255), stop:0.517045 rgba(84, 171, 74, 255), stop:0.642045 rgba(84, 171, 67, 255), stop:0.666 rgba(84, 171, 153, 255), stop:0.738636 rgba(84, 175, 38, 255), stop:0.833 rgba(84, 171, 153, 255), stop:0.840909 rgba(84, 171, 0, 255), stop:0.948864 rgba(84, 127, 64, 255), stop:0.954545 rgba(84, 175, 38, 255), stop:0.988636 rgba(84, 175, 38, 255), stop:1 rgba(84, 0, 0, 255))"

def get_ui_state_10_styles():
    buttons = {}
    extra = "border-radius: 10px;\n    border: 10px solid rgb(64,196,103);\n    border-style: double;"
    for btn in ['pushButton_3', 'pushButton', 'pushButton_4', 'pushButton_5',
                'pushButton_12', 'pushButton_6', 'pushButton_7', 'pushButton_63',
                'pushButton_singleplayer']:
        buttons[btn] = _gradient_button_style(
            btn, _STATE_10_BG_NORMAL, _STATE_10_BG_HOVER, _STATE_10_BG_HOVER,
            font_str=f'font: {18*SCALE_FACTOR}pt bold "微软雅黑";',
            color='rgb(55, 55, 55)', extra_props=extra)
    buttons['frame_5'] = "#frame_5 {border-image: url(image/logo_style10.png);}"
    buttons['pushButton_50'] = _pushButton_50_style('rgb(32, 32, 32)', 'rgb(55, 55, 55)', 'rgb(55, 55, 55)')
    return {
        'image_path': 'image/logo_style10.png',
        'color': 'rgb(14,146,63)',
        'color2': 'rgb(34,166,73)',
        'color3': 'rgb(34,166,73)',
        'buttons': buttons,
    }


# ============================================================
# ui_state 11: 玛丽娜 (qlineargradient)
# ============================================================
_STATE_11_BG_NORMAL = "qlineargradient(spread:repeat, x1:0, y1:0, x2:1, y2:0, stop:0 rgba(244, 207, 188, 243), stop:0.17 rgba(244, 207, 188, 255), stop:0.18 rgba(255, 255, 255, 255), stop:0.20339 rgba(255, 255, 255, 255), stop:0.210212 rgba(255, 255, 255, 255), stop:0.220212 rgba(255, 0, 43, 255), stop:0.237288 rgba(255, 255, 255, 255), stop:0.248588 rgba(255, 255, 255, 255), stop:0.259887 rgba(255, 255, 255, 255), stop:0.279897 rgba(244, 207, 188, 255), stop:0.289897 rgba(255, 255, 255, 255), stop:0.32 rgba(255, 255, 255, 255), stop:0.33 rgba(255, 222, 170, 255), stop:1 rgba(244, 207, 188, 255))"
_STATE_11_BG_HOVER = "qlineargradient(spread:repeat, x1:0, y1:0, x2:1, y2:0, stop:0 rgba(244, 207, 188, 243), stop:0.17 rgba(244, 207, 188, 255), stop:0.18 rgba(255, 255, 255, 255), stop:0.20339 rgba(255, 255, 255, 255), stop:0.210212 rgba(255, 255, 255, 255), stop:0.220212 rgba(255, 0, 43, 255), stop:0.237288 rgba(255, 255, 255, 255), stop:0.248588 rgba(255, 255, 255, 255), stop:0.259887 rgba(255, 255, 255, 255), stop:0.279897 rgba(244, 207, 188, 255), stop:0.289897 rgba(255, 255, 255, 255), stop:0.32 rgba(255, 255, 255, 255), stop:0.33 rgba(255, 222, 170, 255), stop:1 rgba(255, 110, 110, 255))"

def get_ui_state_11_styles():
    buttons = {}
    extra = "border-top-right-radius: 10px;\n    border-bottom-right-radius: 15px;\n    border: 1px solid #F4CFBC;\n    border-style: solid solid double dashed;"
    for btn in ['pushButton_3', 'pushButton', 'pushButton_4', 'pushButton_5',
                'pushButton_12', 'pushButton_6', 'pushButton_7', 'pushButton_63',
                'pushButton_singleplayer']:
        buttons[btn] = _gradient_button_style(
            btn, _STATE_11_BG_NORMAL, _STATE_11_BG_HOVER, _STATE_11_BG_HOVER,
            font_str=f'font: {18*SCALE_FACTOR}pt bold "微软雅黑";',
            color='rgb(55, 55, 55)', extra_props=extra)
    buttons['frame_5'] = "#frame_5 {border-image: url(image/logo_style11.png);}"
    buttons['pushButton_50'] = _pushButton_50_style('rgb(32, 32, 32)', 'rgb(55, 55, 55)', 'rgb(55, 55, 55)')
    return {
        'image_path': 'image/logo_style11.png',
        'color': '#F4CFBC',
        'color2': '#E3AC97',
        'color3': '#E3AC97',
        'buttons': buttons,
    }


# ============================================================
# ui_state 12: 格瓦拉 (qlineargradient)
# ============================================================
_STATE_12_BG_NORMAL = "qlineargradient(spread:pad, x1:0.250701, y1:0.677, x2:1, y2:0, stop:0.169492 rgba(134, 79, 84, 255), stop:0.734463 rgba(197, 23, 56, 255))"
_STATE_12_BG_HOVER = "qlineargradient(spread:pad, x1:0.250701, y1:0.677, x2:1, y2:0, stop:0.169492 rgba(134, 79, 84, 255), stop:0.734463 rgba(241, 23, 23, 255))"

def get_ui_state_12_styles():
    buttons = {}
    for btn in ['pushButton_3', 'pushButton', 'pushButton_4', 'pushButton_5',
                'pushButton_12', 'pushButton_6', 'pushButton_7', 'pushButton_63',
                'pushButton_singleplayer']:
        buttons[btn] = _gradient_button_style(
            btn, _STATE_12_BG_NORMAL, _STATE_12_BG_HOVER, _STATE_12_BG_HOVER,
            font_str=f'font: {18*SCALE_FACTOR}pt bold "宋体";',
            color='rgb(205, 138, 111)')
    buttons['frame_5'] = "#frame_5 {border-image: url(image/logo_style12.jpg);}"
    buttons['pushButton_50'] = _pushButton_50_style('rgb(247, 53, 86)', 'rgb(177, 23, 56)', 'rgb(177, 23, 56)')
    return {
        'image_path': 'image/logo_style12.png',
        'color': 'rgb(177, 23, 56)',
        'color2': 'rgb(197, 23, 56)',
        'color3': 'rgb(197, 23, 56)',
        'buttons': buttons,
    }


# ============================================================
# ui_state 13~17: border-image 带 _down.png 的风格
# ============================================================
def _get_border_image_state_styles(style_num, image_path, color, color2, color3,
                                   fontcolor, btn50_color, btn50_hover=None, btn50_pressed=None,
                                   image_ext=None, btn7_style_num=None,
                                   frame_5_image_path=None):
    """通用的 border-image 带 _down.png 风格生成器
    
    Args:
        frame_5_image_path: frame_5 使用的图片路径，默认与 image_path 相同
    """
    buttons = {}
    for btn in ['pushButton_3', 'pushButton', 'pushButton_4', 'pushButton_5',
                'pushButton_12', 'pushButton_6', 'pushButton_63',
                'pushButton_singleplayer']:
        buttons[btn] = _border_image_button_style_with_down(btn, style_num, fontcolor)
    # pushButton_7 可能使用不同的 style_num（如 ui_state 14 的 button_style14_2）
    btn7_sn = btn7_style_num if btn7_style_num else style_num
    buttons['pushButton_7'] = _border_image_button_style_with_down('pushButton_7', btn7_sn, fontcolor)
    _frame_5_path = frame_5_image_path if frame_5_image_path else image_path
    buttons['frame_5'] = f"#frame_5 {{border-image: url({_frame_5_path});}}"
    buttons['pushButton_50'] = _pushButton_50_style(btn50_color, btn50_hover, btn50_pressed)
    return {
        'image_path': image_path,
        'color': color,
        'color2': color2,
        'color3': color3,
        'fontcolor': fontcolor,
        'buttons': buttons,
    }


def get_ui_state_13_styles():
    return _get_border_image_state_styles(
        style_num=13, image_path='image/logo_style13.jpg',
        color='#A1ACD6', color2='#7886B7', color3='#7886B7',
        fontcolor='rgb(250, 255,203)',
        btn50_color='#A1ACD6', btn50_hover='rgb(222, 222, 222)', btn50_pressed='rgb(255, 255, 255)')


def get_ui_state_14_styles():
    return _get_border_image_state_styles(
        style_num=14, image_path='image/logo_style14.jpg',
        color='#B6A89B', color2='#735948', color3='#735948',
        fontcolor='rgb(111, 111,111)',
        btn50_color='#A1ACD6', btn50_hover='rgb(222, 222, 222)', btn50_pressed='rgb(255, 255, 255)',
        btn7_style_num='14_2')


def get_ui_state_15_styles():
    return _get_border_image_state_styles(
        style_num=15, image_path='image/logo_style15.jpg',
        color='rgb(222, 63, 63)', color2='rgb(222, 63, 63)', color3='rgb(222, 63, 63)',
        fontcolor='rgb(255, 200, 200)',
        btn50_color='rgb(226, 23, 23)', btn50_hover='rgb(200, 0, 0)', btn50_pressed='rgb(255, 255, 255)')


def get_ui_state_16_styles():
    """ui_state 16 的 pushButton_50 使用 style_change_single_button_50_style"""
    styles = _get_border_image_state_styles(
        style_num=16, image_path='image/logo_style16.jpg',
        color='rgb(211, 23, 23)', color2='rgb(211, 23, 23)', color3='rgb(211, 23, 23)',
        fontcolor='rgb(0, 0, 0)',
        btn50_color='rgb(226, 166, 166)', btn50_hover='rgb(200, 166, 166)', btn50_pressed='rgb(255, 255, 255)',
        frame_5_image_path='image/logo_style16.png')
    styles['buttons']['pushButton_50'] = None  # 标记使用 style_change_single_button_50_style
    return styles


def get_ui_state_17_styles():
    """ui_state 17 的 pushButton_50 使用 style_change_single_button_50_style"""
    styles = _get_border_image_state_styles(
        style_num=17, image_path='image/logo_style17.jpg',
        color='#002A57', color2='#002A57', color3='#002A57',
        fontcolor='rgb(255, 255, 255)',
        btn50_color='rgb(226, 166, 166)', btn50_hover='rgb(200, 166, 166)', btn50_pressed='rgb(255, 255, 255)',
        frame_5_image_path='image/logo_style17.png')
    styles['buttons']['pushButton_50'] = None  # 标记使用 style_change_single_button_50_style
    return styles


# ============================================================
# 更新窗口样式（ui_state 15~17 有独立的更新窗口样式）
# ============================================================
def get_update_window_styles(style_num, fontcolor):
    """返回更新窗口的按钮样式字典"""
    buttons = {}
    for btn in ['pushButton', 'pushButton_2', 'pushButton_3', 'pushButton_4']:
        buttons[btn] = _update_window_button_style_with_down(btn, style_num, fontcolor)
    buttons['pushButton_5'] = _update_window_button_style_with_down_1px('pushButton_5', style_num, fontcolor)
    return buttons


# ============================================================
# 样式获取器映射表
# ============================================================
UI_STATE_STYLE_GETTERS = {
    3: get_ui_state_3_styles,
    4: get_ui_state_4_styles,
    5: get_ui_state_5_styles,
    6: get_ui_state_6_styles,
    7: get_ui_state_7_styles,
    8: get_ui_state_8_styles,
    9: get_ui_state_9_styles,
    10: get_ui_state_10_styles,
    11: get_ui_state_11_styles,
    12: get_ui_state_12_styles,
    13: get_ui_state_13_styles,
    14: get_ui_state_14_styles,
    15: get_ui_state_15_styles,
    16: get_ui_state_16_styles,
    17: get_ui_state_17_styles,
}
