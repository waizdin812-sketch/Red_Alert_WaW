# -*- coding: utf-8 -*-
"""看板娘风格选择界面 — 卡片式可折叠角色选择器

替代原来的扁平化 GridLayout，采用：
- 分类标题（WAW英雄系列 / 其他系列）
- 每个角色一张可折叠卡片（头像 + 名字 + 展开箭头）
- 展开后显示该角色的动画选项（带锁定/解锁状态）
"""

from PyQt5 import QtCore, QtGui, QtWidgets
from launcher_lib.styles.style import SCALE_FACTOR as SF
SF = SF if SF > 0 else 1.0


# ============================================================
# 样式常量
# ============================================================

# 整体窗口背景
_WINDOW_BG = "#f0f2f5"

# 分类标题
_CATEGORY_TITLE_STYLE = (
    f"color: #2f3640;"
    f"font: bold {int(18 * SF)}pt '微软雅黑';"
    f"padding: 8px 4px 4px 4px;"
)

# 角色卡片（未选中）
_CARD_NORMAL = (
    "background-color: #ffffff;"
    "border: 2px solid #dcdde1;"
    "border-radius: 12px;"
)

# 角色卡片（有选中动画）
_CARD_ACTIVE = (
    "background-color: #fff8f0;"
    "border: 2px solid #e17055;"
    "border-radius: 12px;"
)

# 角色卡片 hover
_CARD_HOVER_BORDER = "#b2bec3"

# 角色名字
_HERO_NAME_STYLE = (
    f"font: bold {int(13 * SF)}pt '微软雅黑';"
    "color: #2d3436;"
    "background: transparent;"
    "border: none;"
)

# 展开箭头
_ARROW_STYLE = (
    f"font: bold {int(14 * SF)}pt '微软雅黑';"
    "color: #636e72;"
    "background: transparent;"
    "border: none;"
)

# 动画按钮（可用 - 未选中）
_ANIM_BTN_NORMAL = (
    f"font: {int(11 * SF)}pt '微软雅黑';"
    "color: #2d3436;"
    "background-color: #dfe6e9;"
    "border: 2px solid #b2bec3;"
    "border-radius: 8px;"
    "padding: 6px 14px;"
)

# 动画按钮（可用 - hover）
_ANIM_BTN_HOVER = (
    f"font: {int(11 * SF)}pt '微软雅黑';"
    "color: #ffffff;"
    "background-color: #74b9ff;"
    "border: 2px solid #0984e3;"
    "border-radius: 8px;"
    "padding: 6px 14px;"
)

# 动画按钮（选中）
_ANIM_BTN_SELECTED = (
    f"font: bold {int(11 * SF)}pt '微软雅黑';"
    "color: #ffffff;"
    "background-color: #e17055;"
    "border: 2px solid #d63031;"
    "border-radius: 8px;"
    "padding: 6px 14px;"
)

# 动画按钮（锁定）
_ANIM_BTN_LOCKED = (
    f"font: {int(11 * SF)}pt '微软雅黑';"
    "color: #b2bec3;"
    "background-color: #f5f5f5;"
    "border: 2px dashed #dcdde1;"
    "border-radius: 8px;"
    "padding: 6px 14px;"
)

# 底部按钮
_BOTTOM_BTN_STYLE = (
    "QPushButton {"
    f"  font: {int(13 * SF)}pt '微软雅黑';"
    "  color: #2f3640;"
    "  background-color: #ffffff;"
    "  border: 2px solid #dcdde1;"
    "  border-radius: 12px;"
    "  padding: 8px 28px;"
    "}"
    "QPushButton:hover {"
    "  color: #ffffff;"
    "  background-color: #e17055;"
    "  border-color: #d63031;"
    "}"
    "QPushButton:pressed {"
    "  background-color: #d63031;"
    "}"
)

_BOTTOM_BTN_CANCEL_STYLE = (
    "QPushButton {"
    f"  font: {int(13 * SF)}pt '微软雅黑';"
    "  color: #636e72;"
    "  background-color: #ffffff;"
    "  border: 2px solid #dcdde1;"
    "  border-radius: 12px;"
    "  padding: 8px 28px;"
    "}"
    "QPushButton:hover {"
    "  color: #ffffff;"
    "  background-color: #636e72;"
    "  border-color: #2d3436;"
    "}"
    "QPushButton:pressed {"
    "  background-color: #2d3436;"
    "}"
)

# 自定义选择按钮
_CUSTOM_BTN_STYLE = (
    "QPushButton {"
    f"  font: {int(12 * SF)}pt '微软雅黑';"
    "  color: #2f3640;"
    "  background-color: #ffffff;"
    "  border: 2px solid #dcdde1;"
    "  border-radius: 10px;"
    "  padding: 6px 20px;"
    "}"
    "QPushButton:hover {"
    "  color: #ffffff;"
    "  background-color: #0984e3;"
    "  border-color: #0984e3;"
    "}"
    "QPushButton:pressed {"
    "  background-color: #0652DD;"
    "}"
    "QPushButton:disabled {"
    "  color: #b2bec3;"
    "  background-color: #dfe6e9;"
    "  border-color: #dcdde1;"
    "}"
)


# ============================================================
# 角色卡片控件
# ============================================================

class HeroCard(QtWidgets.QFrame):
    """单个角色的可折叠卡片
    
    结构：
    ┌─────────────────────────────────┐
    │ [头像]  英雄名称           ▼    │  ← 头部（点击展开/折叠）
    ├─────────────────────────────────┤
    │ [动画1] [动画2] [🔒签到3天]     │  ← 动画面板（可折叠）
    └─────────────────────────────────┘
    """

    # 信号：点击了某个动画按钮 (kbn_type, hero_name, animation_key)
    animationClicked = QtCore.pyqtSignal(str, str, str)
    # 信号：双击了某个动画按钮 (kbn_type, hero_name, animation_key)
    animationDoubleClicked = QtCore.pyqtSignal(str, str, str)

    def __init__(self, kbn_type, hero_name, parent=None):
        super().__init__(parent)
        self.kbn_type = kbn_type
        self.hero_name = hero_name
        self._expanded = False
        self._is_active = False  # 是否包含当前选中的动画

        # 存储动画按钮的引用 {animation_key: QPushButton}
        self.anim_buttons = {}

        self.setStyleSheet(_CARD_NORMAL)
        self.setCursor(QtCore.Qt.PointingHandCursor)

        # ---- 主布局 ----
        self._main_layout = QtWidgets.QVBoxLayout(self)
        self._main_layout.setContentsMargins(10, 8, 10, 8)
        self._main_layout.setSpacing(0)

        # ---- 头部区域 ----
        self._header = QtWidgets.QWidget()
        header_layout = QtWidgets.QHBoxLayout(self._header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(10)

        # ---- 头像 ----
        self.avatar_label = QtWidgets.QLabel()
        self.avatar_label.setFixedSize(60, 60)
        self.avatar_label.setStyleSheet(
            "border: 2px solid #dcdde1; border-radius: 8px; background: transparent;"
        )
        self.avatar_label.setScaledContents(True)
        header_layout.addWidget(self.avatar_label)

        # 英雄名（固定宽度，超长省略）
        from launcher_lib.core.kbn_catalog import CHARACTERS
        self.name_label = QtWidgets.QLabel(CHARACTERS.get(hero_name, hero_name))
        self.name_label.setStyleSheet(_HERO_NAME_STYLE)
        self.name_label.setFixedWidth(130)
        self.name_label.setWordWrap(False)
        self.name_label.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        header_layout.addWidget(self.name_label)

        # 展开/折叠箭头
        self.arrow_label = QtWidgets.QLabel("▶")
        self.arrow_label.setStyleSheet(_ARROW_STYLE)
        self.arrow_label.setFixedWidth(24)
        self.arrow_label.setAlignment(QtCore.Qt.AlignCenter)
        header_layout.addWidget(self.arrow_label)

        self._main_layout.addWidget(self._header)

        # 固定卡片整体宽度，保证列对齐
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)

        # ---- 动画面板（默认隐藏）----
        self._anim_panel = QtWidgets.QWidget()
        self._anim_panel.setStyleSheet("background: transparent; border: none;")
        self._anim_layout = FlowLayout(self._anim_panel, margin=4, hspacing=8, vspacing=8)
        self._anim_panel.setVisible(True)
        self.arrow_label.hide()
        header_layout.addWidget(self._anim_panel, 1)

    def setAvatar(self, pixmap):
        """设置头像"""
        self.avatar_label.setPixmap(pixmap)

    def addAnimation(self, animation_key, display_text, locked=False, lock_text=""):
        """添加一个动画选项按钮"""
        if animation_key != 'idle_breath':
            return
        display_text = '动画包1'
        btn = QtWidgets.QPushButton()
        btn.setFixedHeight(36)
        btn.setMinimumWidth(90)
        btn.setCursor(QtCore.Qt.PointingHandCursor)

        btn.setProperty('animation_key', animation_key)
        btn.setProperty('locked', locked)

        if locked:
            btn.setText(f"🔒 {lock_text}" if lock_text else f"🔒 {display_text}")
            btn.setStyleSheet(_ANIM_BTN_LOCKED)
            btn.setCursor(QtCore.Qt.ForbiddenCursor)
        else:
            btn.setText(display_text)
            btn.setStyleSheet(_ANIM_BTN_NORMAL)
            btn.clicked.connect(
                lambda checked, k=animation_key: self.animationClicked.emit(
                    self.kbn_type, self.hero_name, k
                )
            )
            # 添加双击事件处理
            btn.mouseDoubleClickEvent = lambda event, k=animation_key: self._on_btn_double_click(k)
            # hover 效果通过 enterEvent/leaveEvent 实现
            btn.enterEvent = lambda e, b=btn: self._on_btn_enter(b)
            btn.leaveEvent = lambda e, b=btn: self._on_btn_leave(b)

        self.anim_buttons[animation_key] = btn
        self._anim_layout.addWidget(btn)

    def _on_btn_double_click(self, animation_key):
        """动画按钮双击事件：自动切换风格并关闭窗口"""
        # 发送动画双击信号
        self.animationDoubleClicked.emit(self.kbn_type, self.hero_name, animation_key)

    def setAnimSelected(self, animation_key):
        """设置某个动画为选中状态"""
        animation_key = 'idle_breath'
        for key, btn in self.anim_buttons.items():
            if btn.property('locked'):
                continue
            if key == animation_key:
                btn.setStyleSheet(_ANIM_BTN_SELECTED)
                btn.setProperty('_selected', True)
            else:
                btn.setStyleSheet(_ANIM_BTN_NORMAL)
                btn.setProperty('_selected', False)

    def clearSelection(self):
        """清除所有动画的选中状态"""
        for key, btn in self.anim_buttons.items():
            if btn.property('locked'):
                continue
            btn.setStyleSheet(_ANIM_BTN_NORMAL)
            btn.setProperty('_selected', False)

    def setActive(self, active):
        """设置卡片是否处于激活状态（包含选中动画）"""
        self._is_active = active
        self.setStyleSheet(_CARD_ACTIVE if active else _CARD_NORMAL)

    def toggleExpand(self):
        """切换展开/折叠"""
        self._expanded = not self._expanded
        self._anim_panel.setVisible(True)
        self.arrow_label.setText("▼" if self._expanded else "▶")

    def setExpanded(self, expanded):
        """设置展开状态"""
        self._expanded = expanded
        self._anim_panel.setVisible(True)
        self.arrow_label.setText("▼" if expanded else "▶")

    def mousePressEvent(self, event):
        """点击卡片头部区域切换展开/折叠"""
        if event.button() == QtCore.Qt.LeftButton:
            # 只有点击头部区域才切换
            header_rect = self._header.geometry()
            if event.pos().y() <= header_rect.bottom() + 8:
                self.toggleExpand()
        super().mousePressEvent(event)

    def _on_btn_enter(self, btn):
        if not btn.property('_selected'):
            btn.setStyleSheet(_ANIM_BTN_HOVER)

    def _on_btn_leave(self, btn):
        if not btn.property('_selected'):
            btn.setStyleSheet(_ANIM_BTN_NORMAL)


# ============================================================
# FlowLayout — 自适应流式布局（动画按钮自动换行）
# ============================================================

class FlowLayout(QtWidgets.QLayout):
    """流式布局：子控件从左到右排列，超出宽度自动换行"""

    def __init__(self, parent=None, margin=0, hspacing=6, vspacing=6):
        super().__init__(parent)
        if parent is not None:
            self.setContentsMargins(margin, margin, margin, margin)
        self._hspacing = hspacing
        self._vspacing = vspacing
        self._items = []

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index):
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def expandingDirections(self):
        return QtCore.Qt.Orientations(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._do_layout(QtCore.QRect(0, 0, width, 0), test_only=True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._do_layout(rect, test_only=False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QtCore.QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        m = self.contentsMargins()
        size += QtCore.QSize(m.left() + m.right(), m.top() + m.bottom())
        return size

    def _do_layout(self, rect, test_only):
        m = self.contentsMargins()
        effective = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        x = effective.x()
        y = effective.y()
        line_height = 0

        for item in self._items:
            wid = item.widget()
            space_x = self._hspacing
            space_y = self._vspacing
            next_x = x + item.sizeHint().width() + space_x
            if next_x - space_x > effective.right() and line_height > 0:
                x = effective.x()
                y = y + line_height + space_y
                next_x = x + item.sizeHint().width() + space_x
                line_height = 0
            if not test_only:
                item.setGeometry(QtCore.QRect(QtCore.QPoint(x, y), item.sizeHint()))
            x = next_x
            line_height = max(line_height, item.sizeHint().height())

        return y + line_height - rect.y() + m.bottom()


# ============================================================
# _CardGridLayout — 固定列数网格布局（卡片等宽列对齐）
# ============================================================

class _CardGridLayout:
    """固定列数的网格布局包装器
    
    将卡片按固定列数排列，每列等宽，实现整齐的列对齐效果。
    使用 QGridLayout 实现，通过 addWidget 接口与外部代码兼容。
    """

    def __init__(self, parent, cols=3, hspacing=12, vspacing=12):
        self._parent = parent
        self._cols = cols
        self._grid = QtWidgets.QGridLayout(parent)
        self._grid.setContentsMargins(4, 4, 4, 4)
        self._grid.setHorizontalSpacing(hspacing)
        self._grid.setVerticalSpacing(vspacing)
        # 每列等比例拉伸
        for c in range(cols):
            self._grid.setColumnStretch(c, 1)
        self._count = 0

    def addWidget(self, widget):
        row = self._count // self._cols
        col = self._count % self._cols
        self._grid.addWidget(widget, row, col)
        self._count += 1

    def count(self):
        """返回已添加的 widget 数量（代理到内部 QGridLayout）"""
        return self._grid.count()

    def takeAt(self, index):
        """取出指定索引的 layout item（代理到内部 QGridLayout）"""
        item = self._grid.takeAt(index)
        if item is not None:
            self._count = max(0, self._count - 1)
        return item

    def clear(self):
        """清空所有 widget 并重置计数"""
        while self._grid.count():
            item = self._grid.takeAt(0)
            if item and item.widget():
                item.widget().deleteLater()
        self._count = 0


# ============================================================
# 主界面 UI
# ============================================================

class Ui_Dialog(object):
    """看板娘风格选择界面的 UI 定义
    
    结构：
    ┌──────────────────────────────────────┐
    │  QScrollArea                         │
    │  ┌────────────────────────────────┐  │
    │  │ 分类标题: WAW英雄系列          │  │
    │  │ [角色卡片1] [角色卡片2] ...    │  │
    │  │                                │  │
    │  │ 分类标题: 其他系列             │  │
    │  │ [角色卡片A] [角色卡片B] ...    │  │
    │  │                                │  │
    │  │ 自定义                         │  │
    │  │ [选择] 按钮                    │  │
    │  │                                │  │
    │  │        [确定]  [取消]          │  │
    │  └────────────────────────────────┘  │
    └──────────────────────────────────────┘
    """

    def setupUi(self, Dialog):
        Dialog.setObjectName("Dialog")
        Dialog.resize(960, 700)
        icon = QtGui.QIcon()
        icon.addPixmap(QtGui.QPixmap("../logo_trans.png"), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        Dialog.setWindowIcon(icon)
        Dialog.setStyleSheet(f"background-color: {_WINDOW_BG};")

        # ---- 主布局 ----
        self.main_layout = QtWidgets.QVBoxLayout(Dialog)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        # ---- 滚动区域 ----
        self.scrollArea = QtWidgets.QScrollArea(Dialog)
        self.scrollArea.setWidgetResizable(True)
        self.scrollArea.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.scrollArea.setStyleSheet(
            "QScrollArea { border: none; background: transparent; }"
            "QScrollBar:vertical {"
            "  background: #f0f2f5; width: 8px; border-radius: 4px;"
            "}"
            "QScrollBar::handle:vertical {"
            "  background: #b2bec3; border-radius: 4px; min-height: 30px;"
            "}"
            "QScrollBar::handle:vertical:hover {"
            "  background: #636e72;"
            "}"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {"
            "  height: 0px;"
            "}"
        )

        self.scrollContent = QtWidgets.QWidget()
        self.scrollContent.setStyleSheet("background: transparent;")
        self.content_layout = QtWidgets.QVBoxLayout(self.scrollContent)
        self.content_layout.setContentsMargins(16, 12, 16, 12)
        self.content_layout.setSpacing(8)

        # ---- 分类标题: WAW英雄系列 ----
        self.label_heros = QtWidgets.QLabel("WAW英雄系列")
        self.label_heros.setStyleSheet(_CATEGORY_TITLE_STYLE)
        self.content_layout.addWidget(self.label_heros)

        # 英雄卡片容器（改用 QGridLayout 实现等宽列对齐）
        self.heros_container = QtWidgets.QWidget()
        self.heros_container.setStyleSheet("background: transparent;")
        self.heros_layout = _CardGridLayout(self.heros_container, cols=1, hspacing=12, vspacing=12)
        self.content_layout.addWidget(self.heros_container)

        # ---- 分类标题: 其他系列 ----
        self.label_others = QtWidgets.QLabel("其他系列")
        self.label_others.setStyleSheet(_CATEGORY_TITLE_STYLE)
        self.content_layout.addWidget(self.label_others)

        # 其他卡片容器（改用 QGridLayout 实现等宽列对齐）
        self.others_container = QtWidgets.QWidget()
        self.others_container.setStyleSheet("background: transparent;")
        self.others_layout = _CardGridLayout(self.others_container, cols=1, hspacing=12, vspacing=12)
        self.label_others.hide()
        self.others_container.hide()
        self.content_layout.addWidget(self.others_container)

        # ---- 弹性空间 ----
        self.content_layout.addStretch(1)

        # ---- 底部按钮区域 ----
        btn_layout = QtWidgets.QHBoxLayout()
        btn_layout.setContentsMargins(0, 12, 0, 4)
        btn_layout.addStretch(1)

        self.pushButton = QtWidgets.QPushButton("确定")
        self.pushButton.setStyleSheet(_BOTTOM_BTN_STYLE)
        self.pushButton.setFixedWidth(140)
        btn_layout.addWidget(self.pushButton)

        btn_layout.addSpacing(12)

        self.pushButton_3 = QtWidgets.QPushButton("取消")
        self.pushButton_3.setStyleSheet(_BOTTOM_BTN_CANCEL_STYLE)
        self.pushButton_3.setFixedWidth(140)
        btn_layout.addWidget(self.pushButton_3)

        btn_layout.addStretch(1)
        self.content_layout.addLayout(btn_layout)

        self.scrollArea.setWidget(self.scrollContent)
        self.main_layout.addWidget(self.scrollArea)

        self.retranslateUi(Dialog)
        QtCore.QMetaObject.connectSlotsByName(Dialog)

    def retranslateUi(self, Dialog):
        _translate = QtCore.QCoreApplication.translate
        Dialog.setWindowTitle(_translate("Dialog", "看板娘风格选择"))
        self.label_heros.setText(_translate("Dialog", "WAW英雄系列"))
        self.label_others.setText(_translate("Dialog", "其他系列"))
        self.pushButton.setText(_translate("Dialog", "确定"))
        self.pushButton_3.setText(_translate("Dialog", "取消"))
