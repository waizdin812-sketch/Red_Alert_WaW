# -*- coding: utf-8 -*-
"""留言板 Mixin

负责留言板页面的 UI 构建、消息发送、刷新、删除等逻辑。
留言板数据存储在 Supabase 的 bulletin_messages 表中。
"""
import datetime
from PyQt5 import QtCore, QtWidgets, QtGui
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QScrollArea,
    QLabel, QPushButton, QTextEdit, QFrame, QSizePolicy,
    QMessageBox
)

from launcher_lib.core.logger import log_info, log_error
from launcher_lib.core.supabase_client import (
    send_bulletin_message,
    query_bulletin_messages,
    delete_bulletin_message,
    approve_bulletin_message,
)

_translate = QtCore.QCoreApplication.translate

# 最多显示条数
MAX_BULLETIN_MESSAGES = 200


# ============================================================
# 后台线程：异步加载/发送/删除留言
# ============================================================

class BulletinLoadThread(QThread):
    """后台加载留言列表"""
    finished = pyqtSignal(list)   # 成功：消息列表
    error = pyqtSignal(str)       # 失败：错误信息

    def __init__(self, include_unapproved=False):
        super().__init__()
        self.include_unapproved = include_unapproved

    def run(self):
        try:
            msgs = query_bulletin_messages(
                limit=MAX_BULLETIN_MESSAGES,
                include_unapproved=self.include_unapproved,
            )
            self.finished.emit(msgs)
        except Exception as e:
            self.error.emit(str(e))


class BulletinSendThread(QThread):
    """后台发送留言"""
    finished = pyqtSignal(object)  # 成功：新消息 dict；失败：None
    error = pyqtSignal(str)

    def __init__(self, player_id, content):
        super().__init__()
        self.player_id = player_id
        self.content = content

    def run(self):
        try:
            result = send_bulletin_message(self.player_id, self.content)
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class BulletinDeleteThread(QThread):
    """后台删除留言"""
    finished = pyqtSignal(int, bool)  # (msg_id, 是否成功)

    def __init__(self, msg_id):
        super().__init__()
        self.msg_id = msg_id

    def run(self):
        try:
            ok = delete_bulletin_message(self.msg_id)
            self.finished.emit(self.msg_id, ok)
        except Exception as e:
            log_error(f'[bulletin_mixin.py] BulletinDeleteThread: 删除失败 - {e}')
        self.finished.emit(self.msg_id, False)


class BulletinApproveThread(QThread):
    finished = pyqtSignal(int, bool)

    def __init__(self, msg_id):
        super().__init__()
        self.msg_id = msg_id

    def run(self):
        try:
            self.finished.emit(self.msg_id, approve_bulletin_message(self.msg_id))
        except Exception as e:
            log_error(f'[bulletin_mixin.py] BulletinApproveThread: 审核失败 - {e}')
            self.finished.emit(self.msg_id, False)


# ============================================================
# 留言卡片 Widget
# ============================================================

class BulletinCard(QFrame):
    """单条留言卡片"""
    delete_requested = pyqtSignal(int)  # 信号：请求删除 msg_id
    approve_requested = pyqtSignal(int)

    def __init__(self, msg_data, my_player_id, is_inner, display_name='', parent=None):
        """
        :param msg_data: dict，含 id/player_id/content/created_at
        :param my_player_id: 当前登录玩家ID
        :param is_inner: 是否内测玩家
        :param display_name: 发送者的昵称（仅当前用户自己的消息才传入）
        """
        super().__init__(parent)
        self.msg_id = msg_data.get('id', -1)
        self.sender_id = msg_data.get('player_id', '未知')
        self.content = msg_data.get('content', '')
        self.created_at_raw = msg_data.get('created_at', '')
        self.my_player_id = my_player_id
        self.is_inner = is_inner
        self.display_name = display_name
        self.approved = bool(msg_data.get('approved', False))

        self._build_ui()

    def _format_time(self, raw):
        """将 ISO 时间字符串格式化为可读形式"""
        try:
            # Supabase 返回格式：2024-01-01T12:00:00.000000+00:00
            dt = datetime.datetime.fromisoformat(raw.replace('Z', '+00:00'))
            # 转为本地时间（UTC+8）
            dt_local = dt.astimezone(datetime.timezone(datetime.timedelta(hours=8)))
            return dt_local.strftime('%Y-%m-%d %H:%M')
        except Exception:
            return raw[:16] if raw else ''

    def _build_ui(self):
        self.setObjectName('BulletinCard')
        self.setStyleSheet("""
            BulletinCard {
                background-color: rgba(40, 10, 10, 200);
                border: 1px solid rgba(180, 50, 50, 150);
                border-radius: 6px;
                margin: 2px 4px;
            }
        """)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 8, 10, 8)
        outer.setSpacing(4)

        # --- 顶部：发送人 + 时间 + 删除按钮 ---
        top_row = QHBoxLayout()
        top_row.setSpacing(6)

        # 发送人：有昵称则显示「昵称（QQ号）」，否则只显示 QQ 号（不暴露后五位随机数）
        try:
            _qq = str(self.sender_id).split('_', 1)[0] if self.sender_id else '未知'
        except Exception:
            _qq = str(self.sender_id) if self.sender_id else '未知'
        if self.display_name:
            _sender_display = f'{self.display_name}（{_qq}）'
        else:
            _sender_display = _qq
        lbl_sender = QLabel(f'🎖 {_sender_display}')
        lbl_sender.setStyleSheet('color: #ffdd44; font: bold 11pt "微软雅黑";')
        top_row.addWidget(lbl_sender)

        top_row.addStretch()

        # 时间
        lbl_time = QLabel(self._format_time(self.created_at_raw))
        lbl_time.setStyleSheet('color: rgba(200,200,200,180); font: 9pt "微软雅黑";')
        top_row.addWidget(lbl_time)

        # 删除按钮（内测玩家可删所有，普通玩家只能删自己的）
        can_delete = self.is_inner or (self.sender_id == self.my_player_id)
        if can_delete:
            btn_del = QPushButton('✕')
            btn_del.setFixedSize(22, 22)
            btn_del.setToolTip('删除这条留言')
            btn_del.setStyleSheet("""
                QPushButton {
                    background-color: rgba(180,30,30,180);
                    color: white;
                    border-radius: 4px;
                    font: bold 10pt;
                }
                QPushButton:hover { background-color: rgba(220,50,50,220); }
                QPushButton:pressed { background-color: rgba(150,20,20,255); }
            """)
            btn_del.clicked.connect(lambda: self.delete_requested.emit(self.msg_id))
            top_row.addWidget(btn_del)

        if self.is_inner and not self.approved:
            btn_approve = QPushButton('通过')
            btn_approve.setFixedHeight(22)
            btn_approve.setToolTip('通过审核后所有玩家可见')
            btn_approve.clicked.connect(lambda: self.approve_requested.emit(self.msg_id))
            top_row.addWidget(btn_approve)

        outer.addLayout(top_row)

        # --- 分隔线 ---
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet('color: rgba(180,50,50,80);')
        outer.addWidget(line)

        # --- 内容 ---
        lbl_content = QLabel(self.content)
        lbl_content.setWordWrap(True)
        lbl_content.setStyleSheet('color: #ffffff; font: 11pt "微软雅黑"; padding: 2px 0;')
        lbl_content.setTextInteractionFlags(Qt.TextSelectableByMouse)
        outer.addWidget(lbl_content)


# ============================================================
# 留言板 Mixin
# ============================================================

class BulletinMixin:
    """留言板功能 Mixin，混入 Window 主类"""

    def _init_bulletin_page(self):
        """初始化留言板页面（在 _init_ui_components 之后调用）"""
        log_info('[bulletin_mixin.py] BulletinMixin._init_bulletin_page: 初始化留言板页面')
        self._bulletin_messages = []          # 当前已加载的消息列表
        self._bulletin_load_thread = None
        self._bulletin_send_thread = None
        self._bulletin_delete_threads = []    # 可能同时有多个删除线程

        # 构建留言板 UI（动态添加到 tabWidget）
        self._build_bulletin_tab()
        log_info('[bulletin_mixin.py] BulletinMixin._init_bulletin_page: 留言板页面初始化完成')

    def _init_bulletin_placeholder(self):
        """只创建固定索引的轻量占位页，实际留言板控件由 ensure 方法创建。"""
        self._bulletin_loaded = False
        self._bulletin_loading = False
        self._bulletin_messages = []
        self._bulletin_load_thread = None
        self._bulletin_send_thread = None
        self._bulletin_delete_threads = []
        self.tab_bulletin = QWidget()
        self.tab_bulletin.setObjectName('tab_bulletin_placeholder')
        layout = QVBoxLayout(self.tab_bulletin)
        placeholder = QLabel('留言板将在打开时加载')
        placeholder.setAlignment(Qt.AlignCenter)
        placeholder.setStyleSheet('color: #dddddd; font: 12pt "微软雅黑";')
        layout.addWidget(placeholder)
        self.ui.tabWidget.addTab(self.tab_bulletin, '留言板')
        self._bulletin_tab_index = self.ui.tabWidget.count() - 1

    def _ensure_bulletin_loaded(self, source='click'):
        """幂等创建留言板；失败时恢复状态，允许后续点击重试。"""
        if self._bulletin_loaded or self._bulletin_loading:
            return self._bulletin_loaded
        self._bulletin_loading = True
        try:
            index = self._bulletin_tab_index
            old_page = self.ui.tabWidget.widget(index)
            self._build_bulletin_tab(add_to_tab=False)
            self.ui.tabWidget.removeTab(index)
            self.ui.tabWidget.insertTab(index, self.tab_bulletin, '留言板')
            self._bulletin_tab_index = index
            old_page.deleteLater()
            self._bulletin_loaded = True
            log_info(f'[bulletin_mixin.py] 留言板懒加载完成 source={source}')
            return True
        except Exception as exc:
            log_error(f'[bulletin_mixin.py] 留言板懒加载失败 source={source}: {exc}')
            return False
        finally:
            self._bulletin_loading = False

    def _build_bulletin_tab(self, add_to_tab=True):
        """动态构建留言板 tab 并添加到 tabWidget"""
        # 创建 tab 容器
        self.tab_bulletin = QWidget()
        self.tab_bulletin.setObjectName('tab_bulletin')
        # 初始色（style_change 会在步骤11覆盖）
        # 使用 QPalette 而非 setStyleSheet，避免被 tabWidget 的 pane QSS 覆盖
        from PyQt5.QtGui import QPalette, QColor
        _init_palette = self.tab_bulletin.palette()
        _init_palette.setColor(QPalette.Window, QColor(85, 0, 0))
        self.tab_bulletin.setPalette(_init_palette)
        self.tab_bulletin.setAutoFillBackground(True)

        main_layout = QVBoxLayout(self.tab_bulletin)
        main_layout.setContentsMargins(12, 10, 12, 10)
        main_layout.setSpacing(8)

        # --- 标题栏 ---
        title_row = QHBoxLayout()
        lbl_title = QLabel('📋  玩家留言板')
        lbl_title.setStyleSheet('color: #ffdd44; font: bold 16pt "微软雅黑";')
        title_row.addWidget(lbl_title)
        title_row.addStretch()

        # 刷新按钮
        self._btn_bulletin_refresh = QPushButton('🔄 刷新')
        self._btn_bulletin_refresh.setFixedHeight(30)
        self._btn_bulletin_refresh.setStyleSheet(self._bulletin_btn_style())
        self._btn_bulletin_refresh.clicked.connect(self._bulletin_load)
        title_row.addWidget(self._btn_bulletin_refresh)
        main_layout.addLayout(title_row)

        # --- 消息滚动区域 ---
        self._bulletin_scroll = QScrollArea()
        self._bulletin_scroll.setWidgetResizable(True)
        self._bulletin_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._bulletin_scroll.setStyleSheet("""
            QScrollArea {
                background-color: rgba(20, 5, 5, 200);
                border: 1px solid rgba(150, 40, 40, 150);
                border-radius: 6px;
            }
            QScrollBar:vertical {
                background: rgba(40,10,10,180);
                width: 8px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background: rgba(180,50,50,200);
                border-radius: 4px;
                min-height: 20px;
            }
        """)

        self._bulletin_container = QWidget()
        self._bulletin_container.setStyleSheet('background: transparent;')
        self._bulletin_list_layout = QVBoxLayout(self._bulletin_container)
        self._bulletin_list_layout.setContentsMargins(4, 4, 4, 4)
        self._bulletin_list_layout.setSpacing(6)
        self._bulletin_list_layout.addStretch()  # 底部弹簧，让消息从上往下排列

        self._bulletin_scroll.setWidget(self._bulletin_container)
        main_layout.addWidget(self._bulletin_scroll, stretch=1)

        # --- 输入区域 ---
        input_frame = QFrame()
        input_frame.setStyleSheet("""
            QFrame {
                background-color: rgba(30, 8, 8, 200);
                border: 1px solid rgba(150, 40, 40, 150);
                border-radius: 6px;
            }
        """)
        input_layout = QHBoxLayout(input_frame)
        input_layout.setContentsMargins(8, 6, 8, 6)
        input_layout.setSpacing(8)

        self._bulletin_input = QTextEdit()
        self._bulletin_input.setPlaceholderText('在这里输入留言内容（最多200字）...')
        self._bulletin_input.setMaximumHeight(70)
        self._bulletin_input.setStyleSheet("""
            QTextEdit {
                background-color: rgba(50, 10, 10, 200);
                color: #ffffff;
                border: 1px solid rgba(180, 50, 50, 150);
                border-radius: 4px;
                font: 11pt "微软雅黑";
                padding: 4px;
            }
        """)
        input_layout.addWidget(self._bulletin_input, stretch=1)

        self._btn_bulletin_send = QPushButton('发送')
        self._btn_bulletin_send.setFixedSize(60, 60)
        self._btn_bulletin_send.setStyleSheet(self._bulletin_send_btn_style())
        self._btn_bulletin_send.clicked.connect(self._bulletin_send)
        input_layout.addWidget(self._btn_bulletin_send)

        main_layout.addWidget(input_frame)

        # 添加到 tabWidget（索引为当前 tab 数量，即追加到末尾）
        if add_to_tab:
            self.ui.tabWidget.addTab(self.tab_bulletin, '留言板')
            self._bulletin_tab_index = self.ui.tabWidget.count() - 1
            log_info(f'[bulletin_mixin.py] 留言板 tab 已添加，索引={self._bulletin_tab_index}')

        # 根据当前登录状态初始化输入区的可用性与提示文案
        try:
            self._bulletin_update_login_state()
        except Exception as _e:
            log_error(f'[bulletin_mixin.py] 初始化留言板登录状态失败: {_e}')

    @staticmethod
    def _bulletin_btn_style():
        return """
            QPushButton {
                background-color: rgba(150, 30, 30, 200);
                color: #ffdd44;
                border: 1px solid rgba(200, 60, 60, 180);
                border-radius: 4px;
                font: 10pt "微软雅黑";
                padding: 0 10px;
            }
            QPushButton:hover { background-color: rgba(200, 50, 50, 220); }
            QPushButton:pressed { background-color: rgba(120, 20, 20, 255); }
            QPushButton:disabled { background-color: rgba(80, 80, 80, 150); color: gray; }
        """

    @staticmethod
    def _bulletin_send_btn_style():
        return """
            QPushButton {
                background-color: rgba(180, 30, 30, 220);
                color: #ffdd44;
                border: 1px solid rgba(220, 70, 70, 200);
                border-radius: 6px;
                font: bold 12pt "微软雅黑";
            }
            QPushButton:hover { background-color: rgba(220, 50, 50, 240); }
            QPushButton:pressed { background-color: rgba(140, 20, 20, 255); }
            QPushButton:disabled { background-color: rgba(80, 80, 80, 150); color: gray; }
        """

    # ============================================================
    # 留言板操作方法
    # ============================================================

    def button_bulletin(self):
        """点击"留言板"按钮，切换到留言板 tab 并自动加载"""
        self.sound_play()
        if not self._ensure_bulletin_loaded(source='click'):
            return
        self.ui.tabWidget.setCurrentIndex(self._bulletin_tab_index)
        # 根据登录状态（是否有 user_code）更新输入区域可用性
        self._bulletin_update_login_state()
        # 如果还没加载过，自动触发一次加载
        if not self._bulletin_messages:
            self._bulletin_load()

    def _bulletin_get_user_code(self):
        """获取当前登录的用户码，未登录返回空字符串"""
        try:
            return (self.user_config.get('user_code', '') or '').strip()
        except Exception:
            return ''

    def _bulletin_update_login_state(self):
        """根据登录状态（user_code 是否存在）切换输入区的可用状态与占位提示"""
        user_code = self._bulletin_get_user_code()
        logged_in = bool(user_code)
        if hasattr(self, '_bulletin_input'):
            self._bulletin_input.setEnabled(logged_in)
            if logged_in:
                self._bulletin_input.setPlaceholderText('在这里输入留言内容（最多200字）...')
            else:
                self._bulletin_input.setPlaceholderText(
                    '⚠ 您尚未登录，请先前往「个人中心」注册或登录用户码后再发送留言。'
                )
        if hasattr(self, '_btn_bulletin_send'):
            self._btn_bulletin_send.setEnabled(logged_in)
            self._btn_bulletin_send.setToolTip(
                '' if logged_in else '请先前往个人中心注册/登录用户码'
            )

    def _bulletin_load(self):
        """异步加载留言列表"""
        if self._bulletin_load_thread and self._bulletin_load_thread.isRunning():
            return
        self._btn_bulletin_refresh.setEnabled(False)
        self._btn_bulletin_refresh.setText('加载中...')
        log_info('[bulletin_mixin.py] 开始加载留言列表')

        self._bulletin_load_thread = BulletinLoadThread(
            include_unapproved=bool(getattr(self, 'is_inner', False)))
        self._bulletin_load_thread.finished.connect(self._on_bulletin_loaded)
        self._bulletin_load_thread.error.connect(self._on_bulletin_load_error)
        self._bulletin_load_thread.start()

    def _on_bulletin_loaded(self, msgs):
        """留言加载完成回调"""
        self._btn_bulletin_refresh.setEnabled(True)
        self._btn_bulletin_refresh.setText('🔄 刷新')
        self._bulletin_messages = msgs
        self._render_bulletin_list(msgs)
        log_info(f'[bulletin_mixin.py] 留言加载完成，共 {len(msgs)} 条')

    def _on_bulletin_load_error(self, err):
        """留言加载失败回调"""
        self._btn_bulletin_refresh.setEnabled(True)
        self._btn_bulletin_refresh.setText('🔄 刷新')
        log_error(f'[bulletin_mixin.py] 留言加载失败: {err}')
        QMessageBox.warning(self, '留言板', f'加载留言失败，请检查网络连接。\n{err}')

    def _render_bulletin_list(self, msgs):
        """将消息列表渲染到滚动区域（最新的在最上方）"""
        # 清空现有卡片（保留底部弹簧）
        layout = self._bulletin_list_layout
        while layout.count() > 1:  # 保留最后一个 stretch
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # 以用户码作为当前玩家身份（用于判断是否能删除自己的留言）
        my_id = self._bulletin_get_user_code()
        is_inner = getattr(self, 'is_inner', False)
        self.include_unapproved = is_inner
        # 当前用户的昵称（仅自己的消息才显示昵称）
        try:
            my_display_name = (self.user_config.get('display_name', '') or '').strip()
        except Exception:
            my_display_name = ''

        for msg in msgs:
            sender = msg.get('player_id', '')
            # 只有自己发的消息才附带昵称
            dn = my_display_name if (sender and sender == my_id) else ''
            card = BulletinCard(msg, my_id, is_inner, display_name=dn)
            card.delete_requested.connect(self._bulletin_delete)
            card.approve_requested.connect(self._bulletin_approve)
            layout.insertWidget(layout.count() - 1, card)  # 插入到 stretch 之前

        # 滚动到顶部（最新消息）
        QtCore.QTimer.singleShot(50, lambda: self._bulletin_scroll.verticalScrollBar().setValue(0))

    def _bulletin_send(self):
        """发送留言"""
        # 先检查登录状态（必须有 user_code 才能发送）
        user_code = self._bulletin_get_user_code()
        if not user_code:
            QMessageBox.warning(
                self, '留言板',
                '您尚未登录，无法发送留言。\n\n请先前往「个人中心」注册或登录用户码后再试。'
            )
            # 顺便刷新一次输入区禁用状态
            self._bulletin_update_login_state()
            return

        content = self._bulletin_input.toPlainText().strip()
        if not content:
            QMessageBox.information(self, '留言板', '请输入留言内容。')
            return
        if len(content) > 200:
            QMessageBox.warning(self, '留言板', f'留言内容不能超过200字（当前 {len(content)} 字）。')
            return

        if self._bulletin_send_thread and self._bulletin_send_thread.isRunning():
            return

        self._btn_bulletin_send.setEnabled(False)
        self._btn_bulletin_send.setText('发送中')
        log_info(f'[bulletin_mixin.py] 发送留言，user_code={user_code}')

        # 以用户码作为发送者身份（存入 bulletin_messages 的 player_id 字段）
        self._bulletin_send_thread = BulletinSendThread(user_code, content)
        self._bulletin_send_thread.finished.connect(self._on_bulletin_sent)
        self._bulletin_send_thread.error.connect(self._on_bulletin_send_error)
        self._bulletin_send_thread.start()

    def _on_bulletin_sent(self, result):
        """留言发送成功回调"""
        self._btn_bulletin_send.setText('发送')
        # 发送完成后根据登录状态恢复按钮可用性（仍要求已登录）
        self._bulletin_update_login_state()
        if result:
            self._bulletin_input.clear()
            log_info('[bulletin_mixin.py] 留言发送成功，重新加载列表')
            # 发送成功后重新加载列表
            self._bulletin_load()
        else:
            QMessageBox.warning(self, '留言板', '留言发送失败，请检查网络连接。')

    def _on_bulletin_send_error(self, err):
        """留言发送失败回调"""
        self._btn_bulletin_send.setText('发送')
        # 恢复按钮可用性依赖登录状态
        self._bulletin_update_login_state()
        log_error(f'[bulletin_mixin.py] 留言发送失败: {err}')
        QMessageBox.warning(self, '留言板', f'留言发送失败。\n{err}')

    def _bulletin_delete(self, msg_id):
        """删除留言"""
        reply = QMessageBox.question(
            self, '确认删除', '确定要删除这条留言吗？',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        log_info(f'[bulletin_mixin.py] 删除留言 id={msg_id}')
        t = BulletinDeleteThread(msg_id)
        t.finished.connect(self._on_bulletin_deleted)
        self._bulletin_delete_threads.append(t)
        t.start()

    def _bulletin_approve(self, msg_id):
        if not getattr(self, 'is_inner', False):
            return
        if not hasattr(self, '_bulletin_approve_threads'):
            self._bulletin_approve_threads = []
        t = BulletinApproveThread(msg_id)
        t.finished.connect(self._on_bulletin_approved)
        self._bulletin_approve_threads.append(t)
        t.start()

    def _on_bulletin_approved(self, msg_id, ok):
        self._bulletin_approve_threads = [
            t for t in self._bulletin_approve_threads if t.isRunning()
        ]
        if ok:
            self._bulletin_load()
        else:
            QMessageBox.warning(self, '留言板', '审核失败，请检查网络连接。')

    def _on_bulletin_deleted(self, msg_id, ok):
        """删除完成回调"""
        # 清理已完成的线程
        self._bulletin_delete_threads = [
            t for t in self._bulletin_delete_threads if t.isRunning()
        ]
        if ok:
            log_info(f'[bulletin_mixin.py] 留言 id={msg_id} 删除成功，刷新列表')
            self._bulletin_load()
        else:
            QMessageBox.warning(self, '留言板', '删除失败，请检查网络连接。')
