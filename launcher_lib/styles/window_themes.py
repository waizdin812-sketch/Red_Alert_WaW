# -*- coding: utf-8 -*-
"""窗口风格主题定义

提供多套 QSS 窗口主题，用于切换整体窗口外观风格。
每套主题包含：自定义标题栏样式 + 全局窗口样式。
"""

# 主题名称列表（与 comboBox_window_style 的选项顺序一致）
# 索引 0 = 系统默认（原生 Windows 窗口栏，禁用无边框）
# 索引 1~N = 自定义标题栏主题（启用无边框）
THEME_NAMES = [
    "系统默认（原生窗口栏）",
    "经典红警",
    "暗夜科技",
    "冰蓝极简",
    "暖金复古",
]

# ============================================================
# 自定义标题栏样式
# ============================================================

def get_titlebar_style(theme_index):
    """获取自定义标题栏的 QSS 样式"""
    styles = {
        0: '',              # 系统默认，无自定义标题栏
        1: _TITLEBAR_CLASSIC,
        2: _TITLEBAR_DARK,
        3: _TITLEBAR_ICE,
        4: _TITLEBAR_GOLD,
    }
    return styles.get(theme_index, _TITLEBAR_CLASSIC)


# 经典红警 - 深红色标题栏
_TITLEBAR_CLASSIC = """
#titleBar {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #1a0000, stop:0.5 #550000, stop:1 #1a0000);
    border-bottom: 2px solid #CC0000;
    min-height: 36px;
    max-height: 36px;
}
#titleLabel {
    color: #FFD700;
    font: bold 13pt "微软雅黑";
    padding-left: 10px;
}
#btnMinimize, #btnMaximize, #btnClose {
    background: transparent;
    border: none;
    color: #CCCCCC;
    font: bold 14pt "Segoe MDL2 Assets";
    min-width: 40px;
    max-width: 40px;
    min-height: 32px;
    max-height: 32px;
}
#btnMinimize:hover, #btnMaximize:hover {
    background-color: rgba(255, 255, 255, 40);
}
#btnClose:hover {
    background-color: #CC0000;
    color: #FFFFFF;
}
"""

# 暗夜科技 - 深灰色标题栏
_TITLEBAR_DARK = """
#titleBar {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #0d0d0d, stop:0.5 #1a1a2e, stop:1 #0d0d0d);
    border-bottom: 2px solid #00D4FF;
    min-height: 36px;
    max-height: 36px;
}
#titleLabel {
    color: #00D4FF;
    font: bold 13pt "微软雅黑";
    padding-left: 10px;
}
#btnMinimize, #btnMaximize, #btnClose {
    background: transparent;
    border: none;
    color: #00D4FF;
    font: bold 14pt "Segoe MDL2 Assets";
    min-width: 40px;
    max-width: 40px;
    min-height: 32px;
    max-height: 32px;
}
#btnMinimize:hover, #btnMaximize:hover {
    background-color: rgba(0, 212, 255, 40);
}
#btnClose:hover {
    background-color: #FF3333;
    color: #FFFFFF;
}
"""

# 冰蓝极简 - 浅蓝色标题栏
_TITLEBAR_ICE = """
#titleBar {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #e8f4f8, stop:0.5 #b8d4e3, stop:1 #e8f4f8);
    border-bottom: 2px solid #4A90D9;
    min-height: 36px;
    max-height: 36px;
}
#titleLabel {
    color: #2c3e50;
    font: bold 13pt "微软雅黑";
    padding-left: 10px;
}
#btnMinimize, #btnMaximize, #btnClose {
    background: transparent;
    border: none;
    color: #2c3e50;
    font: bold 14pt "Segoe MDL2 Assets";
    min-width: 40px;
    max-width: 40px;
    min-height: 32px;
    max-height: 32px;
}
#btnMinimize:hover, #btnMaximize:hover {
    background-color: rgba(74, 144, 217, 40);
}
#btnClose:hover {
    background-color: #e74c3c;
    color: #FFFFFF;
}
"""

# 暖金复古 - 金色标题栏
_TITLEBAR_GOLD = """
#titleBar {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #2c1810, stop:0.5 #4a2c17, stop:1 #2c1810);
    border-bottom: 2px solid #D4A574;
    min-height: 36px;
    max-height: 36px;
}
#titleLabel {
    color: #F5DEB3;
    font: bold 13pt "微软雅黑";
    padding-left: 10px;
}
#btnMinimize, #btnMaximize, #btnClose {
    background: transparent;
    border: none;
    color: #D4A574;
    font: bold 14pt "Segoe MDL2 Assets";
    min-width: 40px;
    max-width: 40px;
    min-height: 32px;
    max-height: 32px;
}
#btnMinimize:hover, #btnMaximize:hover {
    background-color: rgba(212, 165, 116, 40);
}
#btnClose:hover {
    background-color: #CC0000;
    color: #FFFFFF;
}
"""


# ============================================================
# 全局窗口 QSS 样式
# ============================================================

def get_window_qss(theme_index):
    """获取全局窗口的 QSS 样式"""
    styles = {
        0: '',              # 系统默认，不应用额外 QSS
        1: _WINDOW_CLASSIC,
        2: _WINDOW_DARK,
        3: _WINDOW_ICE,
        4: _WINDOW_GOLD,
    }
    return styles.get(theme_index, _WINDOW_CLASSIC)


# 经典红警 - 红黑配色
_WINDOW_CLASSIC = """
QToolTip {
    background-color: #550000;
    color: #FFD700;
    border: 1px solid #CC0000;
    font: 10pt "微软雅黑";
    padding: 4px;
}
QScrollBar:vertical {
    background: #1a0000;
    width: 10px;
    border-radius: 5px;
}
QScrollBar::handle:vertical {
    background: #CC0000;
    border-radius: 5px;
    min-height: 30px;
}
QScrollBar::handle:vertical:hover {
    background: #FF3333;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar:horizontal {
    background: #1a0000;
    height: 10px;
    border-radius: 5px;
}
QScrollBar::handle:horizontal {
    background: #CC0000;
    border-radius: 5px;
    min-width: 30px;
}
QScrollBar::handle:horizontal:hover {
    background: #FF3333;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}
"""

# 暗夜科技 - 深色赛博朋克风
_WINDOW_DARK = """
QToolTip {
    background-color: #1a1a2e;
    color: #00D4FF;
    border: 1px solid #00D4FF;
    font: 10pt "微软雅黑";
    padding: 4px;
}
QScrollBar:vertical {
    background: #0d0d0d;
    width: 10px;
    border-radius: 5px;
}
QScrollBar::handle:vertical {
    background: #00D4FF;
    border-radius: 5px;
    min-height: 30px;
}
QScrollBar::handle:vertical:hover {
    background: #33E0FF;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar:horizontal {
    background: #0d0d0d;
    height: 10px;
    border-radius: 5px;
}
QScrollBar::handle:horizontal {
    background: #00D4FF;
    border-radius: 5px;
    min-width: 30px;
}
QScrollBar::handle:horizontal:hover {
    background: #33E0FF;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}
"""

# 冰蓝极简 - 清爽浅色
_WINDOW_ICE = """
QToolTip {
    background-color: #e8f4f8;
    color: #2c3e50;
    border: 1px solid #4A90D9;
    font: 10pt "微软雅黑";
    padding: 4px;
}
QScrollBar:vertical {
    background: #e8f4f8;
    width: 10px;
    border-radius: 5px;
}
QScrollBar::handle:vertical {
    background: #4A90D9;
    border-radius: 5px;
    min-height: 30px;
}
QScrollBar::handle:vertical:hover {
    background: #6AAFEF;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar:horizontal {
    background: #e8f4f8;
    height: 10px;
    border-radius: 5px;
}
QScrollBar::handle:horizontal {
    background: #4A90D9;
    border-radius: 5px;
    min-width: 30px;
}
QScrollBar::handle:horizontal:hover {
    background: #6AAFEF;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}
"""

# 暖金复古 - 暖色调
_WINDOW_GOLD = """
QToolTip {
    background-color: #4a2c17;
    color: #F5DEB3;
    border: 1px solid #D4A574;
    font: 10pt "微软雅黑";
    padding: 4px;
}
QScrollBar:vertical {
    background: #2c1810;
    width: 10px;
    border-radius: 5px;
}
QScrollBar::handle:vertical {
    background: #D4A574;
    border-radius: 5px;
    min-height: 30px;
}
QScrollBar::handle:vertical:hover {
    background: #E8C49A;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar:horizontal {
    background: #2c1810;
    height: 10px;
    border-radius: 5px;
}
QScrollBar::handle:horizontal {
    background: #D4A574;
    border-radius: 5px;
    min-width: 30px;
}
QScrollBar::handle:horizontal:hover {
    background: #E8C49A;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}
"""
