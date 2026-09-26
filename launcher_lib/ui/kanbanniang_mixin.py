# -*- coding: utf-8 -*-
"""看板娘系统 Mixin

包含看板娘的显示、交互、气泡、右键菜单、签到、风格选择等功能。
"""
import os
import json
import random
import hashlib
import datetime
import logging
import traceback
import threading

from PyQt5 import QtCore, QtWidgets, QtGui
try:
    from PyQt5 import QtMultimedia
except ImportError:  # Optional multimedia backend is unavailable in headless CI.
    QtMultimedia = None
from PyQt5.QtCore import Qt, QUrl

from launcher_lib.ui.dialog import BubbleWidget
from launcher_lib.ui.kanbanniang_style import HeroCard
from launcher_lib.core.helpers import get_shp_image, get_rgba_frame
from launcher_lib.core.config import KBN_TIPS_INTERVAL_MS
from launcher_lib.styles.style import (
    kanbanniang_rightkey_button_style,
    kanbanniang_rightkey_frame_style,
)
from launcher_lib.core.logger import (
    log_info,
    log_error,
    log_warning,
    log_method_call,
)

_translate = QtCore.QCoreApplication.translate


class _KbnHoverHintLabel(QtWidgets.QLabel):
    """Opaque rounded hint label with a paint-level fade animation."""

    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self._opacity = 0.0

    def get_opacity(self):
        return self._opacity

    def set_opacity(self, value):
        self._opacity = max(0.0, min(1.0, float(value)))
        self.update()

    opacity = QtCore.pyqtProperty(float, get_opacity, set_opacity)

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        painter.setOpacity(self._opacity)
        rect = self.rect().adjusted(0, 0, -1, -1)
        painter.setBrush(QtGui.QColor('#ffffff'))
        painter.setPen(QtGui.QPen(QtGui.QColor('#707070'), 1))
        painter.drawRoundedRect(rect, 4, 4)
        painter.setPen(QtGui.QColor('#000000'))
        painter.setFont(QtGui.QFont('Microsoft YaHei', 9))
        painter.drawText(rect.adjusted(8, 4, -8, -4), Qt.AlignLeft | Qt.AlignVCenter, self.text())
        painter.end()


class KanbanniangMixin:
    """看板娘系统相关方法的 Mixin"""

    def _init_kbn_hover_hint(self):
        """Create the cursor-following hint for the character menu."""
        old_hint = getattr(self, 'kbn_hover_hint', None)
        if old_hint is not None:
            old_hint.close()
        parent = self if self.kbn_windowset else None
        self.kbn_hover_hint = _KbnHoverHintLabel('右键点击打开菜单', parent)
        self.kbn_hover_hint.setObjectName('kbnHoverHint')
        self.kbn_hover_hint.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.kbn_hover_hint.setAttribute(Qt.WA_ShowWithoutActivating)
        self.kbn_hover_hint.setAttribute(Qt.WA_TranslucentBackground)
        if not self.kbn_windowset:
            self.kbn_hover_hint.setWindowFlags(
                Qt.Tool | Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus)
        self.kbn_hover_hint.setStyleSheet(
            'QLabel#kbnHoverHint {'
            ' color: transparent; background-color: transparent;'
            ' border: none; border-radius: 0px;'
            ' padding: 4px 8px; font: 9pt "Microsoft YaHei"; }')
        self._kbn_hover_hint_fade = QtCore.QPropertyAnimation(self.kbn_hover_hint, b'opacity', self)
        self._kbn_hover_hint_fade.setDuration(650)
        self._kbn_hover_hint_fade.setEasingCurve(QtCore.QEasingCurve.OutCubic)
        self._kbn_hover_hint_fade.setStartValue(0.0)
        self._kbn_hover_hint_fade.setEndValue(1.0)
        self.kbn_hover_hint.adjustSize()
        # Clip the native label window to the rounded rectangle. This keeps
        # the white background opaque while removing the square outer corners.
        mask = QtGui.QBitmap(self.kbn_hover_hint.size())
        mask.fill(Qt.color0)
        painter = QtGui.QPainter(mask)
        painter.setBrush(Qt.color1)
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(self.kbn_hover_hint.rect(), 4, 4)
        painter.end()
        self.kbn_hover_hint.setMask(mask)
        self.kbn_hover_hint.hide()

    def _show_kbn_hover_hint(self, event):
        hint = getattr(self, 'kbn_hover_hint', None)
        label = getattr(self, 'kbn_label', None)
        if (hint is None or label is None or not getattr(self, 'kbn_show', 1)
                or not label.isVisible()):
            return
        offset = QtCore.QPoint(12, 12)
        if self.kbn_windowset:
            position = self.kbn_label.mapTo(self, event.pos()) + offset
            position.setX(min(position.x(), max(0, self.width() - hint.width())))
            position.setY(min(position.y(), max(0, self.height() - hint.height())))
        else:
            position = event.globalPos() + offset
        hint.move(position)
        if not hint.isVisible():
            self._kbn_hover_hint_fade.stop()
            self._kbn_hover_hint_fade_target = hint
            hint.opacity = 0.0
            hint.show()
            hint.raise_()
            # Let the transparent first frame be painted before starting the
            # fade; otherwise Qt can coalesce show() and the animation start.
            QtCore.QTimer.singleShot(0, self._start_kbn_hover_hint_fade)

    def _start_kbn_hover_hint_fade(self):
        hint = getattr(self, '_kbn_hover_hint_fade_target', None)
        if hint is not None and hint.isVisible():
            self._kbn_hover_hint_fade.start()

    def _hide_kbn_hover_hint(self, event=None):
        hint = getattr(self, 'kbn_hover_hint', None)
        if hint is not None:
            hint.hide()

    def _kanbanniang_mouse_move(self, event):
        self._show_kbn_hover_hint(event)
        self.kanbanniang_function(event)

    def focusInEvent(self, event):
        log_info('[kanbanniang_mixin.py] KanbanniangMixin.focusInEvent: 窗口获得焦点，提升气泡层级')
        super().focusInEvent(event)
        if getattr(self, '_kanbanniang_initialized', False):
            self.kbn_bubble.raise_()

    def resizeEvent(self, event):
        log_info('[kanbanniang_mixin.py] KanbanniangMixin.resizeEvent: 窗口大小改变，重新定位看板娘')
        super().resizeEvent(event)
        # MIX 加载完成前看板娘控件尚未创建，窗口首次显示/调整大小时直接跳过定位。
        if not getattr(self, '_kanbanniang_initialized', False):
            return
        if self.kbn_windowset:
            self.kbnx = 0 # 初始设置位置在左下角
            self.kbny = self.size().height() - self.kbn_height
            self.kbn_label.move(self.kbnx, self.kbny)
            # 如果气泡正在显示，重新定位
            if self.kbn_bubble.isVisibleBubble():
                cw, ch = self.size().width(), self.size().height()
                self.kbn_bubble.showBubble(self.kbnx, self.kbny, self.kbn_width, self.kbn_height, cw, ch)
                log_info('[kanbanniang_mixin.py] KanbanniangMixin.resizeEvent: 气泡位置已更新')
        log_info('[kanbanniang_mixin.py] KanbanniangMixin.resizeEvent: 看板娘位置调整完成')

    def _ensure_kbn_loaded(self, kbn_type, hero_name, animation_key=None):
        """确保指定看板娘的数据已加载（懒加载核心方法）
        
        如果animation_key为None，则加载该英雄的所有动画；
        否则只加载指定的动画。同时确保头像也已加载。
        """
        log_info(f'[kanbanniang_mixin.py] KanbanniangMixin._ensure_kbn_loaded: 开始加载看板娘数据 - 类型:{kbn_type} 英雄:{hero_name} 动画:{animation_key}')
        # kbn 目录不存在（首次下载前）时直接跳过，避免崩溃
        # 注意：默认值为 False，防止 _kbn_ready 尚未赋值时误判为就绪
        if not getattr(self, '_kbn_ready', False):
            log_warning('[kanbanniang_mixin.py] _ensure_kbn_loaded: kbn 目录未就绪，跳过加载')
            return
        # kbn_json 为 None（JSON 文件不存在）时也跳过，避免崩溃
        if not self.kbn_json:
            log_warning('[kanbanniang_mixin.py] _ensure_kbn_loaded: kbn_json 为空，跳过加载')
            return
        basepath = os.path.join(self.paths.kbn_base_dir, kbn_type) + '/'
        kbn_json_data = self.kbn_json[kbn_type]
        
        # 确保hero的字典结构存在
        if hero_name not in self.kbn_image_paths[kbn_type]:
            self.kbn_image_paths[kbn_type][hero_name] = {}
            log_info(f'[kanbanniang_mixin.py] KanbanniangMixin._ensure_kbn_loaded: 创建英雄字典结构 - {hero_name}')
        
        # 加载动画帧
        if animation_key is not None:
            # 只加载指定动画
            if animation_key not in self.kbn_image_paths[kbn_type][hero_name]:
                log_info(f'[kanbanniang_mixin.py] KanbanniangMixin._ensure_kbn_loaded: 加载指定动画帧 - {animation_key}')
                frames = get_rgba_frame(os.path.join(basepath, hero_name, animation_key))
                if not frames:  # None 或空列表（视频文件缺失/损坏）
                    log_warning(f'[kanbanniang_mixin.py] _ensure_kbn_loaded: 动画帧加载失败（文件缺失或损坏）- {animation_key}，跳过')
                    return
                self.kbn_image_paths[kbn_type][hero_name][animation_key] = frames
                log_info(f'[kanbanniang_mixin.py] KanbanniangMixin._ensure_kbn_loaded: 动画帧加载完成 - 共{len(frames)}帧')
        else:
            # 加载该英雄的所有动画
            if hero_name in kbn_json_data:
                for subkey in kbn_json_data[hero_name]:
                    if subkey not in self.kbn_image_paths[kbn_type][hero_name]:
                        log_info(f'[kanbanniang_mixin.py] KanbanniangMixin._ensure_kbn_loaded: 加载动画帧 - {subkey}')
                        frames = get_rgba_frame(os.path.join(basepath, hero_name, subkey))
                        if not frames:  # None 或空列表（视频文件缺失/损坏）
                            log_warning(f'[kanbanniang_mixin.py] _ensure_kbn_loaded: 动画帧加载失败（文件缺失或损坏）- {subkey}，跳过')
                            continue
                        self.kbn_image_paths[kbn_type][hero_name][subkey] = frames
        
        # 确保头像已加载
        if hero_name not in self.kbn_avatar_image_paths[kbn_type]:
            log_info(f'[kanbanniang_mixin.py] KanbanniangMixin._ensure_kbn_loaded: 加载头像 - {hero_name}')
            if self.allheros_info and hero_name in self.allheros_info:
                iconname = self.allheros_info[hero_name]['cameo']
                self.kbn_avatar_image_paths[kbn_type][hero_name] = get_shp_image(self.mix95, iconname, self.mix_cameo, self.mix_cameomd)
            else:
                # mix 文件未就绪（首次下载前）或英雄不在 allheros_info 中，头像暂时置空
                log_warning(f'[kanbanniang_mixin.py] _ensure_kbn_loaded: allheros_info 中不含 {hero_name}，头像跳过加载')
                self.kbn_avatar_image_paths[kbn_type][hero_name] = None
        
        log_info('[kanbanniang_mixin.py] KanbanniangMixin._ensure_kbn_loaded: 看板娘数据加载完成')

    def _build_pixmap_cache(self):
        """为当前选中的看板娘动画预构建 QPixmap 缓存，避免每帧重复创建"""
        log_info('[kanbanniang_mixin.py] KanbanniangMixin._build_pixmap_cache: 开始构建QPixmap缓存')
        frames = self.kbn_image_paths.get(self.kbn_selected[0], {}).get(self.kbn_selected[2], {}).get(self.kbn_selected[1])
        self._pixmap_cache = []
        if not frames:  # None 或空列表（视频文件缺失/损坏）
            log_warning('[kanbanniang_mixin.py] _build_pixmap_cache: 帧数据为空，使用空 pixmap 占位')
            self._pixmap_cache = [QtGui.QPixmap()]
            return
        for i, frame in enumerate(frames):
            h, w, ch = frame.shape
            # 使用 .copy() 确保 QImage 拥有独立的数据副本，numpy 数组可安全释放
            qimg = QtGui.QImage(frame.data, w, h, ch * w, QtGui.QImage.Format_RGBA8888).copy()
            self._pixmap_cache.append(QtGui.QPixmap.fromImage(qimg))
        if not self._pixmap_cache:  # 所有帧转换后仍为空
            self._pixmap_cache = [QtGui.QPixmap()]
        log_info(f'[kanbanniang_mixin.py] KanbanniangMixin._build_pixmap_cache: 已缓存 {len(self._pixmap_cache)} 帧看板娘 QPixmap')

    def change_kbn_image(self):
        # ---- 越界/空缓存守护：切换看板娘的瞬间，timer 回调可能比 _build_pixmap_cache 先到 ----
        # 一旦缓存被重建、kbn_total_frames 为 0 或索引越界，直接跳过本次渲染，等下一拍即可。
        total = getattr(self, 'kbn_total_frames', 0) or 0
        cache = getattr(self, '_pixmap_cache', None)
        if total <= 0 or not cache:
            return

        # 切换索引
        self.current_kbn_index += 1
        self.current_kbn_index %= total

        # 再次防御：索引不应越过缓存长度（缓存可能略小于 total，极少出现但要兜底）
        if self.current_kbn_index >= len(cache):
            self.current_kbn_index = 0

        # 直接从缓存取 QPixmap，无需每帧重新创建
        pixmap = cache[self.current_kbn_index]

        self.kbn_label.setPixmap(pixmap)
        # 仅在尺寸确实变化时才调用 setGeometry（避免无意义的布局重算）
        if not pixmap.isNull():
            new_width = int(self.kbn_height * pixmap.width() / pixmap.height())
            if new_width != int(self.kbn_width):
                self.kbn_width = new_width
                self.kbn_label.setGeometry(self.kbnx, self.kbny, self.kbn_width, self.kbn_height)

    def kanbanniang_wheel(self, event):
        delta = event.angleDelta().y()

        kbn_original_height = self.kbn_height
        if delta > 0:
            self.kbn_height += 50
        else:
            self.kbn_height -= 50

        # ✅ 先限制范围
        self.kbn_height = max(200, min(1200, self.kbn_height))

        # ✅ 等比例计算宽度
        scale = self.kbn_height / kbn_original_height
        self.kbn_width = int(self.kbn_width * scale)

        # ✅ 更新位置（保持脚不动）
        self.kbny = self.available_height - self.kbn_height

        # ✅ 一次性更新 geometry
        self.kbn_label.setGeometry(self.kbnx, self.kbny, self.kbn_width, self.kbn_height)

        # 更新气泡位置
        if self.kbn_bubble.isVisibleBubble():
            cw, ch = self._get_container_size()
            self.kbn_bubble.showBubble(self.kbnx, self.kbny, self.kbn_width, self.kbn_height, cw, ch)

    def kanbanniang_start_position(self, event):
        log_info('[kanbanniang_mixin.py] KanbanniangMixin.kanbanniang_start_position: 看板娘鼠标按下事件')
        M = event.button()
        if self.kbn_windowset:
            x = int(event.windowPos().x())
            y = int(event.windowPos().y())
        else:
            x = int(event.globalPos().x())
            y = int(event.globalPos().y())
        self.mouse_start_type = M
        if M == 4: # 鼠标滚轮按下
            log_info('[kanbanniang_mixin.py] KanbanniangMixin.kanbanniang_start_position: 鼠标滚轮按下，开始拖动')
            self.mouse_start_x = x
            self.mouse_start_y = y
        elif M == 1: # 鼠标左键
            log_info('[kanbanniang_mixin.py] KanbanniangMixin.kanbanniang_start_position: 鼠标左键点击，显示气泡')
            # 选择一个气泡并显示
            self._show_bubble()
            if self.kbn_frame.isVisible():
                self.kbn_frame.hide()
                log_info('[kanbanniang_mixin.py] KanbanniangMixin.kanbanniang_start_position: 隐藏右键菜单')
            # 开始倒计时
            self.timer.start()
            # 音乐播放
            sound_name = self.paths.sound_file(self.ui_state)
            con = QtMultimedia.QMediaContent(QUrl.fromLocalFile(sound_name))
            self.sound_player.setMedia(con)
            self.sound_player.setVolume(50.0)
            self.sound_play()
        elif M == 2: # 鼠标右键
            self._hide_kbn_hover_hint()
            log_info(f'[kanbanniang_mixin.py] KanbanniangMixin.kanbanniang_start_position: 鼠标右键点击，显示菜单 - 位置({x},{y})')
            self.kbn_frame.setGeometry(QtCore.QRect(x, y, 160, 148))
            self.kbn_frame.show()
            log_info('[kanbanniang_mixin.py] KanbanniangMixin.kanbanniang_start_position: 右键菜单已显示')

    # def _on_kbn_double_click(self, event):
    #     """双击看板娘：弹出 AI 对话框（定位在看板娘旁边）—— 暂时注释"""
    #     pass

    def kanbanniang_function(self, event):
        # Mouse tracking also emits move events before a press and after release.
        # Only move the character while its middle button drag is active.
        if (getattr(self, 'mouse_start_type', Qt.NoButton) == Qt.MiddleButton
                and event.buttons() & Qt.MiddleButton):
            if self.kbn_windowset:
                x = event.windowPos().x()
                y = event.windowPos().y()

                delta_x = x - self.mouse_start_x
                delta_y = y - self.mouse_start_y
                # 看板娘位置偏移
                if not (self.kbnx + delta_x < 0 or self.kbnx + delta_x + self.kbn_width > self.size().width()):
                    self.kbnx += delta_x
                if not (self.kbny + delta_y < 0 or self.kbny + delta_y + self.kbn_height > self.size().height()):
                    self.kbny += delta_y
                # 拖动时更新气泡位置
                if self.kbn_bubble.isVisibleBubble():
                    cw, ch = self._get_container_size()
                    self.kbn_bubble.showBubble(self.kbnx, self.kbny, self.kbn_width, self.kbn_height, cw, ch)
                self.mouse_start_x = x
                self.mouse_start_y = y
                self.kbn_label.move(self.kbnx, self.kbny)
            else: #  整个桌面内部拖动
                x = event.globalPos().x()
                y = event.globalPos().y()
                delta_x = x - self.mouse_start_x
                delta_y = y - self.mouse_start_y
                # 看板娘位置偏移
                if not (self.kbnx + delta_x < 0 or self.kbnx + delta_x + self.kbn_width > self.available_width):
                    self.kbnx += delta_x
                if not (self.kbny + delta_y < 0 or self.kbny + delta_y + self.kbn_height > self.available_height):
                    self.kbny += delta_y
                # 拖动时更新气泡位置
                if self.kbn_bubble.isVisibleBubble():
                    cw, ch = self._get_container_size()
                    self.kbn_bubble.showBubble(self.kbnx, self.kbny, self.kbn_width, self.kbn_height, cw, ch)
                self.mouse_start_x = x
                self.mouse_start_y = y
                self.kbn_label.move(self.kbnx, self.kbny)

    # ============================================================
    # 看板娘解锁系统
    # ============================================================

    def _sync_battle_stats(self):
        """从本地 game_info.dat 同步战绩统计到 user_config

        使用本地 dat 文件而非服务器数据，避免同名玩家或改名导致统计错误。
        按 start_game_time 去重，防止重复记录虚高统计。
        """
        try:
            dat_path = getattr(self.paths, 'game_info_dat', 'game_info.dat')
            from launcher_lib.core.helpers import DatReader
            reader = DatReader()
            data = reader.load_dat(dat_path)
            if not data:
                return
        except Exception:
            return
        # 按 start_game_time 去重（dat 文件可能因历史原因存在重复记录）
        seen = set()
        deduped = []
        for d in data:
            st = d.get('start_game_time', '')
            if st and st not in seen:
                seen.add(st)
                deduped.append(d)
        local_games = len(deduped)
        local_wins = sum(1 for d in deduped if d.get('victory_label', False))
        # The DAT file is intentionally capped (currently 10 records). Never
        # let that local cap overwrite larger cloud aggregates.
        cached_games = int(self.user_config.get('total_battle_games', 0) or 0)
        cached_wins = int(self.user_config.get('total_battle_wins', 0) or 0)
        total_games = max(local_games, cached_games)
        total_wins = max(local_wins, cached_wins)
        max_score = 0
        for d in deduped:
            for key in d.get('gameover_player_info') or {}:
                score = d['gameover_player_info'][key].get('score', 0)
                if score > max_score:
                    max_score = score
                break
        self.user_config.update_battle_stats(
            max_score=max_score,
            total_wins=total_wins,
            total_games=total_games,
        )
        # 同步写入该用户码的本地缓存
        _uc = self.user_config.get('user_code', '')
        if _uc:
            self.user_config.update_user_profile_cache(
                _uc,
                max_battle_score=max_score,
                total_battle_wins=total_wins,
                total_battle_games=total_games,
            )

    def _upload_progress_to_cloud(self):
        """将当前签到天数和战绩统计异步上传到云端（仅当用户码已设置时执行）"""
        user_code = self.user_config.get('user_code', '')
        if not user_code:
            return
        stats = self.user_config.get_battle_stats()
        sign_days = self.sign_in_days  # 直接用内存中最新的签到天数
        # 将今日日期作为 last_sign_date 一并上传（与 check_and_sign_in_cloud 保持一致）
        import datetime as _dt
        today_str = _dt.date.today().isoformat()

        def _do_upload():
            try:
                from launcher_lib.core.supabase_client import upload_user_progress
                ok = upload_user_progress(
                    user_code=user_code,
                    sign_in_days=sign_days,
                    total_games=stats['total_games'],
                    total_wins=stats['total_wins'],
                    max_score=stats['max_score'],
                    last_sign_date=today_str,
                )
                if ok:
                    # 上传成功，清除 pending_upload 标记
                    self.user_config.clear_pending_upload(user_code)
                    self.user_config.save_if_dirty()
                else:
                    log_error(f'[kanbanniang_mixin.py] _upload_progress_to_cloud: 上传失败，数据已保留本地，下次启动将自动补传')
            except Exception as e:
                log_error(f'[kanbanniang_mixin.py] _upload_progress_to_cloud: 上传异常 - {e}，数据已保留本地，下次启动将自动补传')

        import threading
        threading.Thread(target=_do_upload, daemon=True).start()

    def _check_unlock_condition(self, condition):
        """检查单个解锁条件是否满足

        条件类型（condition['type']）：
          - sign_days:    签到天数 >= value
          - battle_score: 历史最高单局评分 >= value
          - battle_wins:  累计胜场数 >= value
          - battle_games: 累计对局数 >= value
        """
        ctype = condition.get('type', '')
        value = condition.get('value', 0)
        if ctype == 'sign_days':
            return self.sign_in_days >= value
        elif ctype == 'battle_score':
            return self.user_config.get('max_battle_score', 0) >= value
        elif ctype == 'battle_wins':
            return self.user_config.get('total_battle_wins', 0) >= value
        elif ctype == 'battle_games':
            return self.user_config.get('total_battle_games', 0) >= value
        return False

    def _is_animation_unlocked(self, kbn_type, hero_name, animation_key, lock_info):
        """判断某个动画是否已解锁

        解锁规则：
          1. lock_info['locked'] == False → 默认解锁
          2. 已在 user_config 中记录为已解锁
          3. 所有 unlock_conditions 均满足
        """
        if not lock_info.get('locked', False):
            return True
        if self.user_config.is_kbn_unlocked(kbn_type, hero_name, animation_key):
            return True
        conditions = lock_info.get('unlock_conditions', [])
        if conditions and all(self._check_unlock_condition(c) for c in conditions):
            # 条件满足，持久化解锁状态
            self.user_config.set_kbn_unlocked(kbn_type, hero_name, animation_key)
            self.user_config.save_if_dirty()
            return True
        return False

    def _get_lock_desc(self, lock_info):
        """获取锁定说明文字（用于按钮显示）"""
        conditions = lock_info.get('unlock_conditions', [])
        if not conditions:
            return '未解锁'
        # 取第一个条件的 desc
        return conditions[0].get('desc', '未解锁')

    def _check_and_unlock_animations(self):
        """检查所有锁定动画，将新达成条件的动画解锁并刷新UI"""
        if not self.kbn_json:
            return
        newly_unlocked = []
        for kbn_type in self.kbn_types:
            for hero_name in self.kbn_json[kbn_type]:
                for animation_key, lock_info in self.kbn_json[kbn_type][hero_name].items():
                    if not lock_info.get('locked', False):
                        continue
                    if self.user_config.is_kbn_unlocked(kbn_type, hero_name, animation_key):
                        continue
                    conditions = lock_info.get('unlock_conditions', [])
                    if conditions and all(self._check_unlock_condition(c) for c in conditions):
                        self.user_config.set_kbn_unlocked(kbn_type, hero_name, animation_key)
                        newly_unlocked.append((kbn_type, hero_name, animation_key, lock_info))
        if newly_unlocked:
            self.user_config.save_if_dirty()
            # 刷新风格选择窗口中对应按钮的状态
            style_win = self.kanbanniang_style_window
            for kbn_type, hero_name, animation_key, lock_info in newly_unlocked:
                card = style_win.get_card(kbn_type, hero_name)
                if card and animation_key in card.anim_buttons:
                    btn = card.anim_buttons[animation_key]
                    # 重新设置按钮为可用状态
                    from launcher_lib.ui.kanbanniang_style import _ANIM_BTN_NORMAL
                    btn.setProperty('locked', False)
                    btn.setStyleSheet(_ANIM_BTN_NORMAL)
                    btn.setCursor(QtCore.Qt.PointingHandCursor)
                    btn.clicked.connect(
                        lambda checked, k=animation_key, t=kbn_type, h=hero_name:
                            self.kanbanniang_style_select(t, h, k)
                    )
                    from launcher_lib.ui.kanbanniang_style import _ANIM_BTN_HOVER
                    btn.enterEvent = lambda e, b=btn: card._on_btn_enter(b)
                    btn.leaveEvent = lambda e, b=btn: card._on_btn_leave(b)
            # 弹出提示
            names = []
            for kbn_type, hero_name, animation_key, lock_info in newly_unlocked:
                if self.allheros_info and hero_name in self.allheros_info:
                    display = self.allheros_info[hero_name].get('name', hero_name)
                else:
                    display = hero_name
                names.append(display)
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.information(
                self, '🎉 新动画解锁',
                f'恭喜！以下角色的新动画已解锁：\n' + '\n'.join(f'  · {n}' for n in names)
            )
            # 刷新个人中心奖励显示（若已打开）
            record_win = getattr(self, '_record_system_window', None)
            if record_win is not None:
                try:
                    record_win._refresh_rewards_ui()
                except Exception:
                    pass

    def kanbanniang_style_select(self, kbn_type, hero_name, animation_key):
        """卡片式风格选择的回调：用户点击了某个动画按钮"""
        log_info(f'[kanbanniang_mixin.py] KanbanniangMixin.kanbanniang_style_select: 风格选择回调 - 类型:{kbn_type} 英雄:{hero_name} 动画:{animation_key}')
        
        # 目前已经选了同一个
        if (animation_key == self.kbn_temp_selected[1]
                and kbn_type == self.kbn_temp_selected[0]
                and hero_name == self.kbn_temp_selected[2]):
            log_info('[kanbanniang_mixin.py] KanbanniangMixin.kanbanniang_style_select: 选择相同动画，跳过')
            return

        style_win = self.kanbanniang_style_window

        # 旧选中的卡片清除高亮
        old_card = style_win.get_card(self.kbn_temp_selected[0], self.kbn_temp_selected[2])
        if old_card:
            old_card.clearSelection()
            old_card.setActive(False)
            log_info(f'[kanbanniang_mixin.py] KanbanniangMixin.kanbanniang_style_select: 清除旧选择高亮 - {self.kbn_temp_selected[2]}')

        # 新选中的卡片设置高亮
        new_card = style_win.get_card(kbn_type, hero_name)
        if new_card:
            new_card.setAnimSelected(animation_key)
            new_card.setActive(True)
            log_info(f'[kanbanniang_mixin.py] KanbanniangMixin.kanbanniang_style_select: 设置新选择高亮 - {hero_name}')

        # 更新临时选中状态
        self.kbn_temp_selected[0] = kbn_type
        self.kbn_temp_selected[1] = animation_key
        self.kbn_temp_selected[2] = hero_name
        log_info(f'[kanbanniang_mixin.py] KanbanniangMixin.kanbanniang_style_select: 临时选中状态更新 - {self.kbn_temp_selected}')

        # 说明：此处不再预加载视频帧。
        # 原因：单击卡片仅表示"高亮选中"，真正应用是在 ok_function 里。
        # 单击就调 _ensure_kbn_loaded 会同步解码 cv2 视频，主线程阻塞 100ms~2s，
        # 用户疯狂点击时会累积阻塞并叠加状态竞态，可能导致闪退。
        # ok_function 内部本身还会调用一次 _ensure_kbn_loaded，不会漏加载。

    def kanbanniang_signin(self):
        try:
            t = datetime.date.today()
            year = t.year
            month = t.month
            day = t.day
            lists = self.have_signed.split(' ')
            syear = int(lists[0])
            smonth = int(lists[1])
            sday = int(lists[2])
            signed = int(lists[3])

            # ---- 本地判断：今日已签到 ----
            if syear == year and smonth == month and sday == day and signed == 1:
                # 已签到：直接更新按钮状态（不弹窗）
                if self._record_system_window is not None:
                    self._record_system_window.set_signed_today()
                return

            # ---- 本地判断：今日未签到 or 新的一天 ----
            is_new_day = (year > syear or (year == syear and month > smonth)
                          or (year == syear and month == smonth and day > sday))
            is_today_unsigned = (syear == year and smonth == month and sday == day and signed == 0)
            if not (is_today_unsigned or is_new_day):
                return

            # ---- 云端去重：有用户码时先查云端，防止重装启动器后重复签到 ----
            user_code = self.user_config.get('user_code', '')
            # Cloud requests run off the UI thread; re-enter this method with
            # the result once the worker completes.
            if user_code and not getattr(self, '_signin_cloud_result', None) and not getattr(self, '_signin_in_progress', False):
                self._signin_in_progress = True
                win = self._record_system_window
                if win is not None and hasattr(win, '_signin_btn'):
                    win._signin_btn.setEnabled(False)
                from PyQt5.QtCore import QObject, pyqtSignal as _pyqtSignal
                class _SigninWorker(QObject):
                    done = _pyqtSignal(str)
                worker = _SigninWorker()
                self._signin_worker = worker
                def _run():
                    try:
                        from launcher_lib.core.supabase_client import check_and_sign_in_cloud
                        result = check_and_sign_in_cloud(user_code)
                    except Exception:
                        result = 'network_error'
                    worker.done.emit(result)
                def _done(result):
                    self._signin_cloud_result = result
                    self._signin_in_progress = False
                    self.kanbanniang_signin()
                    self._signin_cloud_result = None
                    if result == 'network_error' and win is not None and hasattr(win, '_signin_btn'):
                        win._signin_btn.setEnabled(True)
                worker.done.connect(_done)
                import threading
                threading.Thread(target=_run, daemon=True).start()
                return
            cloud_new_days = None  # 云端签到后返回的新天数（用于本地同步）
            if user_code:
                try:
                    cloud_result = getattr(self, '_signin_cloud_result', None)
                    if cloud_result is None:
                        from launcher_lib.core.supabase_client import check_and_sign_in_cloud
                        cloud_result = check_and_sign_in_cloud(user_code)
                    if cloud_result == 'already_signed':
                        # 云端已签到，同步本地状态，更新按钮（不弹窗）
                        self.have_signed = f'{year} {month} {day} {1}'
                        self.update_basefile()
                        # 同时从云端拉取最新 sign_in_days，确保本地天数与云端一致
                        try:
                            from launcher_lib.core.supabase_client import download_user_progress
                            _prog = download_user_progress(user_code)
                            if _prog is not None:
                                _cloud_days = _prog.get('sign_in_days', self.sign_in_days)
                                if _cloud_days != self.sign_in_days:
                                    self.sign_in_days = _cloud_days
                                    self.user_config.set('sign_in_days', _cloud_days)
                                    self.user_config.save_if_dirty()
                        except Exception as _pe:
                            log_warning(f'[kanbanniang_mixin.py] kanbanniang_signin: already_signed 同步天数失败 - {_pe}')
                        if self._record_system_window is not None:
                            self._record_system_window.update_sign_in_days(self.sign_in_days)
                            self._record_system_window.set_signed_today()
                        return
                    elif cloud_result == 'network_error':
                        # 网络失败：保守处理，不签到，通过气泡提示
                        log_warning('[kanbanniang_mixin.py] kanbanniang_signin: 云端签到验证失败，跳过本次签到')
                        self._show_kbn_tip('网络连接失败，签到暂时不可用，请稍后重试。')
                        return
                    elif cloud_result.startswith('signed:'):
                        # 云端已记录，解析云端返回的新天数，用于本地同步
                        try:
                            cloud_new_days = int(cloud_result.split(':', 1)[1])
                        except Exception:
                            cloud_new_days = None
                    # 继续本地逻辑
                except Exception as _e:
                    log_error(f'[kanbanniang_mixin.py] kanbanniang_signin: 云端签到异常 - {_e}')
                    self._show_kbn_tip('网络连接失败，签到暂时不可用，请稍后重试。')
                    return

            # ---- 本地签到逻辑 ----
            # 优先使用云端返回的新天数（保证本地与云端一致），否则本地 +1
            if cloud_new_days is not None:
                self.sign_in_days = cloud_new_days
            else:
                self.sign_in_days += 1
            self.have_signed = f'{year} {month} {day} {1}'
            self.update_basefile()
            # 同步写入该用户码的本地缓存
            _uc = self.user_config.get('user_code', '')
            if _uc:
                self.user_config.update_user_profile_cache(_uc, sign_in_days=self.sign_in_days)
                self.user_config.save_if_dirty()
            # 同步更新个人中心（仅当已创建时才同步，避免触发懒加载）
            if self._record_system_window is not None:
                self._record_system_window.update_sign_in_days(self.sign_in_days)
                self._record_system_window.set_signed_today()
            # 签到后检查是否有新解锁的动画
            self._check_and_unlock_animations()
            # 签到后同步云端进度（含最新 sign_in_days，用于同步战绩统计等其他字段）
            self._upload_progress_to_cloud()
        except Exception as e:
            log_error(f'[kanbanniang_mixin.py] kanbanniang_signin: 签到异常 - {e}')
            logging.critical(traceback.format_exc())

    def _sync_signin_button_state(self, win):
        """根据本地签到状态同步个人中心签到按钮显示。"""
        try:
            _lists = self.have_signed.split(' ')
            _t = datetime.date.today()
            if (int(_lists[0]) == _t.year and int(_lists[1]) == _t.month
                    and int(_lists[2]) == _t.day and int(_lists[3]) == 1):
                win.set_signed_today()
            else:
                if hasattr(win, '_signin_btn'):
                    win._signin_btn.setText("打卡签到")
                    win._signin_btn.setEnabled(True)
                    win._signin_btn.setStyleSheet("")
        except Exception:
            pass

    def _async_sync_personal_center(self, win):
        """后台同步云端进度与云端战绩，完成后刷新个人中心 UI（不阻塞界面）。"""
        _uc = self.user_config.get('user_code', '')

        def _refresh_signin_ui():
            # 云端进度同步完成后，用最新值刷新签到天数与按钮状态
            try:
                if win is not None:
                    win.update_sign_in_days(self.sign_in_days)
                    self._sync_signin_button_state(win)
                    # Cloud progress is applied asynchronously; refresh the
                    # aggregate battle statistics after the values are stored.
                    if hasattr(win, 'update_stats'):
                        win.update_stats()
            except Exception as e:
                log_warning(f'[kanbanniang_mixin.py] _async_sync_personal_center: 刷新签到UI失败 - {e}')

        # 异步同步进度，完成后刷新签到 UI
        self._sync_progress_from_cloud_async(on_done=_refresh_signin_ui)

        # 异步拉取云端战绩（在 playerinfo_system 内跨线程回到主线程合并）
        if False and _uc and hasattr(win, 'reload_cloud_records_async'):
            try:
                win.reload_cloud_records_async()
            except Exception as e:
                log_warning(f'[kanbanniang_mixin.py] _async_sync_personal_center: 异步拉取云端战绩失败 - {e}')

        # 异步同步头像（原有逻辑）
        if _uc:
            try:
                self._sync_avatar_from_cloud_async(_uc)
            except Exception as e:
                log_warning(f'[kanbanniang_mixin.py] _async_sync_personal_center: 异步同步头像失败 - {e}')

    def _sync_progress_from_cloud_on_open(self):
        """首次打开个人中心时，从云端同步进度到内存（阻塞式，在UI线程执行，但有超时保护）。

        - 存在云端记录 → 以云端为准覆盖本地（sign_in_days/total_games/total_wins/max_score）
        - 不存在 → 云端写入默认0，本地保持不变
        - 网络失败 → 静默跳过，使用本地值
        """
        user_code = self.user_config.get('user_code', '')
        if not user_code:
            return
        try:
            from launcher_lib.core.supabase_client import get_or_init_user_progress
            progress = get_or_init_user_progress(user_code)
            if progress is None:
                log_warning('[kanbanniang_mixin.py] _sync_progress_from_cloud_on_open: 网络失败，使用本地值')
                return
            # 以云端为准覆盖本地
            cloud_days = progress.get('sign_in_days', 0)
            cloud_games = progress.get('total_games', 0)
            cloud_wins = progress.get('total_wins', 0)
            cloud_score = progress.get('max_score', 0)
            cloud_last_sign = progress.get('last_sign_date') or ''
            self.sign_in_days = cloud_days
            self.user_config.set('sign_in_days', cloud_days)
            self.user_config.set('total_battle_games', cloud_games)
            self.user_config.set('total_battle_wins', cloud_wins)
            self.user_config.set('max_battle_score', cloud_score)
            # 根据云端 last_sign_date 同步本地 have_signed，
            # 解决换电脑后本地无签到记录但云端已签到的问题
            if cloud_last_sign:
                try:
                    import datetime as _dt
                    _parts = cloud_last_sign.split('-')  # 'YYYY-MM-DD'
                    _cy, _cm, _cd = int(_parts[0]), int(_parts[1]), int(_parts[2])
                    _today = _dt.date.today()
                    _signed_flag = 1 if (_cy == _today.year and _cm == _today.month and _cd == _today.day) else 0
                    self.have_signed = f'{_cy} {_cm} {_cd} {_signed_flag}'
                    _hs_key = f'have_signed_{user_code}' if user_code else 'have_signed'
                    self.user_config.set(_hs_key, self.have_signed)
                except Exception as _he:
                    log_warning(f'[kanbanniang_mixin.py] _sync_progress_from_cloud_on_open: 同步 have_signed 失败 - {_he}')
            self.user_config.save_if_dirty()
            log_info(f'[kanbanniang_mixin.py] _sync_progress_from_cloud_on_open: 云端进度同步完成 '
                     f'sign_days={cloud_days} games={cloud_games} wins={cloud_wins} score={cloud_score} last_sign={cloud_last_sign}')
        except Exception as e:
            log_error(f'[kanbanniang_mixin.py] _sync_progress_from_cloud_on_open: 同步失败 - {e}')

        # 异步拉取云端头像（不阻塞UI）
        self._sync_avatar_from_cloud_async(user_code)

    def _sync_progress_from_cloud_async(self, on_done=None):
        """异步从云端同步进度到内存，完成后回到主线程执行 on_done 回调。

        用于打开个人中心时避免 UI 线程被网络请求阻塞：
        - 打开时先用本地数据渲染界面
        - 后台拉取云端进度（get_or_init_user_progress）
        - 完成后通过信号回到主线程应用结果并刷新 UI

        跨线程回调采用 QObject + pyqtSignal 模式（QTimer.singleShot 在子线程不可靠）。

        Args:
            on_done: 同步完成后在主线程执行的回调（可选）
        """
        from PyQt5.QtCore import QObject, pyqtSignal as _pyqtSignal
        import threading as _thr

        user_code = self.user_config.get('user_code', '')
        outer = self

        if not user_code:
            if on_done:
                from PyQt5.QtCore import QTimer
                QTimer.singleShot(0, on_done)
            return

        class _SyncWorker(QObject):
            done = _pyqtSignal(object)  # progress dict 或 None

            def run(self):
                progress = None
                try:
                    from launcher_lib.core.supabase_client import (
                        get_or_init_user_progress, download_battle_records_slim,
                    )
                    progress = get_or_init_user_progress(user_code)
                    # Repair stale progress rows that were previously written
                    # from the local 10-record DAT cap.
                    records = download_battle_records_slim(user_code)
                    if progress is not None and records:
                        cloud_games = int(progress.get('total_games', 0) or 0)
                        cloud_wins = int(progress.get('total_wins', 0) or 0)
                        record_games = len(records)
                        record_wins = sum(1 for r in records if r.get('v', False))
                        progress = dict(progress)
                        progress['total_games'] = max(cloud_games, record_games)
                        progress['total_wins'] = max(cloud_wins, record_wins)
                    if progress is not None:
                        progress['_slim_records'] = records or []
                except Exception as e:
                    log_error(f'[kanbanniang_mixin.py] _sync_progress_from_cloud_async: 拉取云端进度异常 - {e}')
                    progress = None
                self.done.emit(progress)

        def _apply(progress):
            if progress is None:
                log_warning('[kanbanniang_mixin.py] _sync_progress_from_cloud_async: 网络失败，使用本地值')
            else:
                try:
                    cloud_days = progress.get('sign_in_days', 0)
                    cloud_games = progress.get('total_games', 0)
                    cloud_wins = progress.get('total_wins', 0)
                    cloud_score = progress.get('max_score', 0)
                    record_win = getattr(outer, 'record_system_window', None)
                    if record_win is not None:
                        record_win._cloud_slim_stats_records = progress.get('_slim_records') or []
                    cloud_last_sign = progress.get('last_sign_date') or ''
                    outer.sign_in_days = cloud_days
                    outer.user_config.set('sign_in_days', cloud_days)
                    outer.user_config.set('total_battle_games', cloud_games)
                    outer.user_config.set('total_battle_wins', cloud_wins)
                    outer.user_config.set('max_battle_score', cloud_score)
                    if cloud_last_sign:
                        try:
                            import datetime as _dt
                            _parts = cloud_last_sign.split('-')  # 'YYYY-MM-DD'
                            _cy, _cm, _cd = int(_parts[0]), int(_parts[1]), int(_parts[2])
                            _today = _dt.date.today()
                            _signed_flag = 1 if (_cy == _today.year and _cm == _today.month and _cd == _today.day) else 0
                            outer.have_signed = f'{_cy} {_cm} {_cd} {_signed_flag}'
                            _hs_key = f'have_signed_{user_code}' if user_code else 'have_signed'
                            outer.user_config.set(_hs_key, outer.have_signed)
                        except Exception as _he:
                            log_warning(f'[kanbanniang_mixin.py] _sync_progress_from_cloud_async: 同步 have_signed 失败 - {_he}')
                    outer.user_config.save_if_dirty()
                    log_info(f'[kanbanniang_mixin.py] _sync_progress_from_cloud_async: 云端进度同步完成 '
                             f'sign_days={cloud_days} games={cloud_games} wins={cloud_wins} score={cloud_score} last_sign={cloud_last_sign}')
                except Exception as e:
                    log_error(f'[kanbanniang_mixin.py] _sync_progress_from_cloud_async: 应用云端进度失败 - {e}')
            if on_done:
                try:
                    on_done()
                except Exception as e:
                    log_error(f'[kanbanniang_mixin.py] _sync_progress_from_cloud_async: on_done 回调失败 - {e}')

        worker = _SyncWorker()
        worker.done.connect(_apply)
        _thr.Thread(target=worker.run, daemon=True).start()

    def _sync_avatar_from_cloud_async(self, user_code: str, force: bool = False):
        """异步从云端拉取头像，并刷新个人中心显示

        Args:
            user_code: 用户码
            force: 是否强制拉取（忽略本地缓存）。
                   False（默认）: 本地已有头像则跳过，避免每次打开个人中心都联网。
                   True: 不看本地缓存，直接从云端拉取并覆盖本地。
                         注册/登录成功时必须使用 force=True，避免跨账号显示旧头像。
        """
        import threading
        def _do_sync():
            try:
                # 非强制模式：优先读该用户码的本地缓存头像
                if not force:
                    cached = self.user_config.get_user_profile_cache(user_code)
                    if cached and cached.get('avatar_jpeg', ''):
                        # 本地缓存有头像，直接应用到 avatar_jpeg（当前用户）
                        cur_code = self.user_config.get('user_code', '')
                        if cur_code == user_code:
                            old_b64 = self.user_config.get('avatar_jpeg', '')
                            if old_b64 != cached['avatar_jpeg']:
                                self.user_config.set('avatar_jpeg', cached['avatar_jpeg'])
                                self.user_config.save_if_dirty()
                        return
                from launcher_lib.core.supabase_client import download_user_avatar
                cloud_b64 = download_user_avatar(user_code)
                changed = False
                if cloud_b64:
                    # 云端有头像：覆盖本地
                    old_b64 = self.user_config.get('avatar_jpeg', '')
                    if old_b64 != cloud_b64:
                        self.user_config.set('avatar_jpeg', cloud_b64)
                        self.user_config.save_if_dirty()
                        changed = True
                        log_info('[kanbanniang_mixin.py] _sync_avatar_from_cloud_async: 云端头像已同步到本地')
                    else:
                        log_info('[kanbanniang_mixin.py] _sync_avatar_from_cloud_async: 云端头像与本地一致，无需更新')
                    # 同步写入该用户码的本地缓存
                    self.user_config.update_user_profile_cache(user_code, avatar_jpeg=cloud_b64)
                    self.user_config.save_if_dirty()
                else:
                    # 云端没有头像：强制模式下清空本地残留（避免显示上一个账号的头像）
                    if force:
                        old_b64 = self.user_config.get('avatar_jpeg', '')
                        if old_b64:
                            self.user_config.set('avatar_jpeg', '')
                            self.user_config.save_if_dirty()
                            changed = True
                            log_info('[kanbanniang_mixin.py] _sync_avatar_from_cloud_async: 云端无头像，已清空本地缓存')
                        # 同步清空该用户码缓存中的头像
                        self.user_config.update_user_profile_cache(user_code, avatar_jpeg='')
                        self.user_config.save_if_dirty()
                # 刷新个人中心头像显示（需在UI线程执行）
                if changed:
                    win = getattr(self, '_record_system_window', None)
                    if win is not None and hasattr(win, '_load_avatar'):
                        # 用 QTimer.singleShot 把回调投递到 UI 线程，
                        # 比 QMetaObject.invokeMethod 按字符串名调用更稳妥
                        #（invokeMethod 要求目标方法必须用 @pyqtSlot 注册到 QMetaObject，
                        # 而 _load_avatar 是普通 Python 方法，会报 "No such method"）。
                        from PyQt5.QtCore import QTimer
                        QTimer.singleShot(0, win._load_avatar)
            except Exception as e:
                log_error(f'[kanbanniang_mixin.py] _sync_avatar_from_cloud_async: 同步失败 - {e}')
        t = threading.Thread(target=_do_sync, daemon=True)
        t.start()

    def _ensure_user_code(self):
        """确保用户码已设置。

        优先级：
          1. user_config 中已有 user_code → 直接使用
          2. 弹窗让用户输入 QQ 号，生成 QQ号_XXXXX 格式的用户码（内测用户与普通用户流程完全一致）

        用户码一旦生成就保存到 user_config，后续不再重复弹窗。
        """
        existing = self.user_config.get('user_code', '')
        if existing:
            return  # 已有用户码，无需处理

        # 弹窗创建用户码（内测用户与普通用户完全相同）
        self._show_user_code_dialog()

    def _show_user_code_dialog(self):
        """弹出用户码创建/找回对话框。

        - 首次使用：输入 QQ 号 → 生成 QQ号_XXXXX → 注册到服务器
        - 已有用户码但想找回：输入已有用户码 → 从服务器拉取进度
        """
        from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout,
                                     QLabel, QLineEdit, QPushButton,
                                     QMessageBox, QTabWidget, QWidget)
        from PyQt5.QtCore import QObject, pyqtSignal
        import random
        import threading

        # 辅助信号类：用于子线程安全地将结果投递到主线程
        class _WorkerSignals(QObject):
            register_done = pyqtSignal(bool, str)      # (ok, new_code)
            register_exists = pyqtSignal(str, str)     # (existing_code, qq) — 云端已有该QQ的用户码
            recover_done = pyqtSignal(bool, object, str)  # (exists, progress_or_None, code)
            find_done = pyqtSignal(bool, str, str)     # (ok, user_code, qq) — 通过QQ号找回

        dialog = QDialog(self)
        dialog.setWindowTitle('用户码注册/登录')
        dialog.setMinimumWidth(420)
        dialog.setMinimumHeight(520)
        dialog.setStyleSheet("""
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #0d0d1a, stop:0.4 #1a0a0a, stop:1 #0d0d1a);
            }
            QLabel {
                color: #e8e8f0;
                font: 11pt "Microsoft YaHei";
                background: transparent;
            }
            QLabel#title {
                color: #ff6b6b;
                font: bold 14pt "Microsoft YaHei";
            }
            QLabel#hint {
                color: #888888;
                font: 9pt "Microsoft YaHei";
            }
            QLineEdit {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(50,15,15,0.92), stop:1 rgba(30,8,8,0.92));
                color: #f0e8e0;
                border: 1px solid rgba(180,50,50,0.45);
                border-radius: 8px;
                padding: 8px 12px;
                font: 11pt "Microsoft YaHei";
                selection-background-color: rgba(180,30,30,0.70);
            }
            QLineEdit:focus {
                border: 1px solid rgba(255,100,100,0.70);
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(60,18,18,0.96), stop:1 rgba(35,10,10,0.96));
            }
            QPushButton {
                font: 12pt "Microsoft YaHei";
                color: #e8e8f0;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(255,255,255,0.10), stop:1 rgba(255,255,255,0.04));
                border: 1px solid rgba(255,255,255,0.18);
                border-radius: 8px;
                padding: 8px 20px;
            }
            QPushButton:hover {
                color: #FFFFFF;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(220,50,50,0.75), stop:1 rgba(160,20,20,0.75));
                border: 1px solid rgba(255,100,100,0.55);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(180,20,20,0.9), stop:1 rgba(120,10,10,0.9));
                border: 1px solid rgba(255,80,80,0.7);
                padding-top: 10px;
                padding-bottom: 6px;
            }
            QPushButton:disabled {
                color: #555566;
                background: rgba(255,255,255,0.03);
                border: 1px solid rgba(255,255,255,0.06);
            }
            QPushButton#secondary {
                color: #a0a0b0;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(255,255,255,0.06), stop:1 rgba(255,255,255,0.02));
                border: 1px solid rgba(255,255,255,0.12);
            }
            QPushButton#secondary:hover {
                color: #e8e8f0;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(255,255,255,0.12), stop:1 rgba(255,255,255,0.05));
                border: 1px solid rgba(255,255,255,0.25);
            }
        """)

        main_layout = QVBoxLayout(dialog)
        main_layout.setSpacing(12)
        main_layout.setContentsMargins(20, 20, 20, 20)

        title = QLabel('🔑 设置用户码')
        title.setObjectName('title')
        main_layout.addWidget(title)

        # ---- 当前登录状态 label ----
        _current_code = self.user_config.get('user_code', '')
        if _current_code and '_' in _current_code:
            _qq_display = _current_code
            _status_text = f'✅ 当前已登录，账号：{_qq_display}'
            _status_color = '#66ff99'
        else:
            _status_text = '⚪ 当前未登录'
            _status_color = '#aaaaaa'
        login_status_label = QLabel(_status_text)
        login_status_label.setStyleSheet(
            f'color: {_status_color}; font: bold 10pt "Microsoft YaHei"; '
            f'background: qlineargradient(x1:0, y1:0, x2:0, y2:1,'
            f'stop:0 rgba(20,5,5,0.60), stop:1 rgba(10,2,2,0.60));'
            f'border: 1px solid rgba(255,100,100,0.12); border-radius: 6px; padding: 6px 10px;'
        )
        login_status_label.setWordWrap(True)
        main_layout.addWidget(login_status_label)

        tabs = QTabWidget(dialog)
        tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid rgba(255,100,100,0.18);
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(20,5,5,0.50), stop:1 rgba(10,2,2,0.50));
                border-radius: 6px;
            }
            QTabBar::tab {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(255,255,255,0.06), stop:1 rgba(255,255,255,0.02));
                color: #888;
                padding: 6px 16px;
                border: 1px solid rgba(255,255,255,0.08);
                border-bottom: none;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(220,50,50,0.60), stop:1 rgba(140,20,20,0.60));
                color: white;
                border: 1px solid rgba(255,100,100,0.40);
                border-bottom: none;
            }
            QTabBar::tab:hover:!selected {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(255,255,255,0.10), stop:1 rgba(255,255,255,0.04));
                color: #ccc;
            }
        """)

        # ---- Tab1：创建新用户码 ----
        tab_create = QWidget()
        layout_create = QVBoxLayout(tab_create)
        layout_create.setSpacing(10)
        layout_create.setContentsMargins(12, 12, 12, 12)

        hint1 = QLabel('首次使用？输入您的 QQ 号，系统将为您生成专属用户码。\n用户码格式：QQ号_XXXXX（五位随机数字）\n\n⚠️ 请务必记住您的用户码，这是找回个人进度的唯一凭证！')
        hint1.setObjectName('hint')
        hint1.setWordWrap(True)
        layout_create.addWidget(hint1)

        layout_create.addWidget(QLabel('您的 QQ 号：'))
        qq_input = QLineEdit()
        qq_input.setPlaceholderText('请输入 QQ 号（纯数字）')
        layout_create.addWidget(qq_input)

        layout_create.addWidget(QLabel('您的昵称：'))
        nickname_input = QLineEdit()
        nickname_input.setPlaceholderText('请输入昵称（英文字母+数字+下划线+中划线，1~16位）')
        layout_create.addWidget(nickname_input)
        nickname_hint = QLabel('⚠️ 昵称只能包含英文字母、数字和下划线，注册后暂不可修改')
        nickname_hint.setObjectName('hint')
        nickname_hint.setWordWrap(True)
        layout_create.addWidget(nickname_hint)

        # ---- 邮箱验证码（发送到 QQ号@qq.com，10分钟有效）----
        layout_create.addWidget(QLabel('邮箱验证码：'))
        verify_row = QHBoxLayout()
        verify_row.setSpacing(8)
        verify_code_input = QLineEdit()
        verify_code_input.setPlaceholderText('6位数字，发送到 QQ号@qq.com')
        verify_code_input.setMaxLength(6)
        btn_send_code = QPushButton('获取验证码')
        btn_send_code.setObjectName('secondary')
        btn_send_code.setFixedWidth(110)
        btn_send_code.setEnabled(False)  # 默认禁用，QQ号合法后才启用
        verify_row.addWidget(verify_code_input)
        verify_row.addWidget(btn_send_code)
        layout_create.addLayout(verify_row)
        verify_hint = QLabel('⚠️ 验证码将发送到您 QQ 对应的邮箱，请登录 QQ 邮箱查收（10 分钟内有效）')
        verify_hint.setObjectName('hint')
        verify_hint.setWordWrap(True)
        layout_create.addWidget(verify_hint)

        result_label = QLabel('')
        result_label.setObjectName('hint')
        result_label.setWordWrap(True)
        layout_create.addWidget(result_label)

        btn_create = QPushButton('注册用户码')
        btn_create.setEnabled(False)  # 默认禁用，QQ号+昵称+验证码都填才启用
        layout_create.addWidget(btn_create)

        # 验证码记录：{qq: (code, expire_timestamp)}；以及倒计时定时器
        _verify_records = {}
        from PyQt5.QtCore import QTimer
        _countdown_timer = QTimer(dialog)
        _countdown_state = {'remain': 0}

        # 动态检查：QQ号、昵称、6位验证码都填写才启用注册按钮；QQ号合法才启用获取验证码
        import re as _re
        def _check_create_inputs():
            qq_ok = qq_input.text().strip().isdigit() and len(qq_input.text().strip()) >= 5
            nick = nickname_input.text().strip()
            nick_ok = bool(_re.match(r'^[A-Za-z0-9_-]{1,16}$', nick))
            code_ok = bool(_re.match(r'^\d{6}$', verify_code_input.text().strip()))
            btn_create.setEnabled(qq_ok and nick_ok and code_ok)
            # 获取验证码按钮：QQ号合法且当前没在倒计时中才启用
            if _countdown_state['remain'] <= 0:
                btn_send_code.setEnabled(qq_ok)
        qq_input.textChanged.connect(_check_create_inputs)
        nickname_input.textChanged.connect(_check_create_inputs)
        verify_code_input.textChanged.connect(_check_create_inputs)

        tabs.addTab(tab_create, '注册用户码')

        # ---- Tab2：登录用户码 ----
        tab_recover = QWidget()
        layout_recover = QVBoxLayout(tab_recover)
        layout_recover.setSpacing(10)
        layout_recover.setContentsMargins(12, 12, 12, 12)

        hint2 = QLabel('已有用户码？直接输入您的用户码，从服务器恢复个人进度。\n（适用于重装启动器、换电脑，或之前已注册过用户码的情况）')
        hint2.setObjectName('hint')
        hint2.setWordWrap(True)
        layout_recover.addWidget(hint2)

        layout_recover.addWidget(QLabel('您的用户码：'))
        code_input = QLineEdit()
        code_input.setPlaceholderText('格式：QQ号_XXXXX，例如 123456789_12345')
        layout_recover.addWidget(code_input)

        recover_result_label = QLabel('')
        recover_result_label.setObjectName('hint')
        recover_result_label.setWordWrap(True)
        layout_recover.addWidget(recover_result_label)

        btn_recover = QPushButton('登录并同步进度')
        layout_recover.addWidget(btn_recover)

        tabs.addTab(tab_recover, '登录用户码')

        main_layout.addWidget(tabs)

        _signals = _WorkerSignals()

        # ---- 辅助：从 lst 文件或云端名单中查找指定 QQ 号对应的用户码 ----
        def _find_inner_code_by_qq(qq: str):
            """若 qq 是内测成员，返回用户码（QQ号_XXXXX），否则返回 None。

            查找顺序：
              1. 本地 inner_member_lst 文件（已认证过的用户）
              2. 内存中的 test_list（从云端下载的内测名单，新用户也能命中）
            """
            def _parse_code_from_line(line: str):
                """从一行 'QQ号_XXXXX#密码' 或 'QQ号_XXXXX' 中提取用户码，
                若该行对应的 QQ 号与目标 qq 匹配则返回用户码，否则返回 None"""
                line = line.strip()
                if not line:
                    return None
                code_part = line.split('#')[0].strip()
                if '_' in code_part:
                    lst_qq = code_part.split('_')[0]
                    if lst_qq == qq:
                        return code_part
                return None

            # 1. 先查本地文件
            try:
                with open(self.paths.inner_member_lst, 'r', encoding='utf-8') as f:
                    for line in f:
                        result = _parse_code_from_line(line)
                        if result:
                            return result
            except Exception:
                pass

            # 2. 再查内存中的云端名单（新用户本地文件不存在时也能命中）
            test_list = getattr(self, 'test_list', None) or []
            for line in test_list:
                result = _parse_code_from_line(line)
                if result:
                    return result

            return None

        # ---- 按鈕逻辑：获取邮箱验证码 ----
        def _tick_countdown():
            _countdown_state['remain'] -= 1
            if _countdown_state['remain'] <= 0:
                _countdown_timer.stop()
                btn_send_code.setText('获取验证码')
                # 只有当 QQ 号合法时才重新启用按钮
                qq_txt = qq_input.text().strip()
                btn_send_code.setEnabled(qq_txt.isdigit() and len(qq_txt) >= 5)
            else:
                btn_send_code.setText(f'{_countdown_state["remain"]}s 后重试')
        _countdown_timer.timeout.connect(_tick_countdown)

        def _start_countdown(seconds=60):
            _countdown_state['remain'] = seconds
            btn_send_code.setEnabled(False)
            btn_send_code.setText(f'{seconds}s 后重试')
            _countdown_timer.start(1000)

        # 子线程发送邮件完成后的信号
        from PyQt5.QtCore import pyqtSignal as _pyqtSignal, QObject as _QObject
        class _SendCodeSignals(_QObject):
            done = _pyqtSignal(bool, str, str)  # (ok, qq, err_msg)
        _send_signals = _SendCodeSignals()

        def _on_send_code_done(ok, qq, err_msg):
            if ok:
                result_label.setStyleSheet('color: #66ff99;')
                result_label.setText(
                    f'✅ 验证码已发送到 {qq}@qq.com，请登录 QQ 邮箱查收。\n'
                    f'⚠️ 验证码 10 分钟内有效，请勿泄露给他人。'
                )
            else:
                result_label.setStyleSheet('color: #ff8888;')
                result_label.setText(f'❌ 邮件发送失败：{err_msg}\n请稍后重试或检查网络。')
                # 失败则立即结束倒计时，允许用户重试
                _countdown_state['remain'] = 0
                _countdown_timer.stop()
                btn_send_code.setText('获取验证码')
                qq_txt = qq_input.text().strip()
                btn_send_code.setEnabled(qq_txt.isdigit() and len(qq_txt) >= 5)
        _send_signals.done.connect(_on_send_code_done)

        def on_send_verify_code():
            qq = qq_input.text().strip()
            if not qq.isdigit() or len(qq) < 5:
                result_label.setStyleSheet('color: #ff8888;')
                result_label.setText('❌ 请先输入正确的 QQ 号（纯数字，至少5位）')
                return

            # 先查云端是否已被注册（避免用户收完验证码才被告知已被占用）
            result_label.setStyleSheet('color: #aaaaaa;')
            result_label.setText('⏳ 正在校验 QQ 号并发送验证码，请稍候...')
            _start_countdown(60)

            # 检查是否已有有效验证码（避免用户重复获取后输错旧码）
            import random as _random
            import time as _time
            existing_record = _verify_records.get(qq)
            if existing_record:
                _existing_code, _existing_expire = existing_record
                if _time.time() < _existing_expire:
                    result_label.setStyleSheet('color: #ffcc66;')
                    result_label.setText(
                        f'⚠️ 当前已有一个有效验证码未过期，重新获取将覆盖旧码。\n'
                        f'请确认之前发送的验证码是否已失效再重新获取。'
                    )
            code = f'{_random.randint(0, 999999):06d}'
            expire_at = _time.time() + 600  # 10 分钟
            _verify_records[qq] = (code, expire_at)

            def _do_send():
                try:
                    # 先查云端是否已被注册
                    from launcher_lib.core.supabase_client import _make_request
                    existing = _make_request(
                        'GET', '/rest/v1/user_profiles',
                        params=f'qq_number=eq.{qq}&select=user_code&limit=1'
                    )
                    if existing:
                        existing_code = existing[0].get('user_code', '')
                        _signals.register_exists.emit(existing_code, qq)
                        _send_signals.done.emit(False, qq, '该 QQ 号已被注册，请前往【登录用户码】Tab')
                        return

                    # 发送邮件
                    from smtplib import SMTP
                    from email.mime.text import MIMEText
                    from email.header import Header
                    to_addr = f'{qq}@qq.com'
                    subject = '【世界战火制作组】用户码注册验证码'
                    body = (
                        f'您好！\n\n'
                        f'您正在注册《红色警戒2：世界战火》用户码，\n'
                        f'您的邮箱验证码是：\n\n'
                        f'    {code}\n\n'
                        f'该验证码 10 分钟内有效，请勿泄露给他人。\n'
                        f'若非本人操作，请忽略此邮件。\n\n'
                        f'——世界战火制作组'
                    )
                    mail_host = self.paths.mail_host
                    mail_user = self.paths.mail_user
                    mail_pass = self.paths.mail_pass
                    email_sender = self.paths.email_sender

                    send_ok = False
                    last_err = ''
                    for ec in ['utf-8', 'gbk']:
                        try:
                            msg = MIMEText(body, 'plain', ec)
                            msg['Subject'] = Header(subject, ec)
                            msg['From'] = email_sender
                            msg['To'] = to_addr
                            smtp = SMTP()
                            smtp.connect(mail_host, 25)
                            smtp.login(mail_user, mail_pass)
                            smtp.sendmail(email_sender, [to_addr], msg.as_string())
                            smtp.quit()
                            send_ok = True
                            break
                        except Exception as e:
                            last_err = str(e)
                            continue
                    _send_signals.done.emit(send_ok, qq, last_err if not send_ok else '')
                except Exception as ex:
                    _send_signals.done.emit(False, qq, str(ex))

            threading.Thread(target=_do_send, daemon=True).start()

        btn_send_code.clicked.connect(on_send_verify_code)

        # ---- 按鈕逻辑：注册用户码 ----
        def on_create():
            qq = qq_input.text().strip()
            if not qq.isdigit() or len(qq) < 5:
                result_label.setStyleSheet('color: #ff8888;')
                result_label.setText('❌ QQ 号格式不正确，请输入纯数字（至少5位）')
                return
            import re as _re2
            nickname = nickname_input.text().strip()
            if not _re2.match(r'^[A-Za-z0-9_-]{1,16}$', nickname):
                result_label.setStyleSheet('color: #ff8888;')
                result_label.setText('❌ 昵称格式不正确，只能包含英文字母、数字、下划线和中划线（1~16位）')
                return

            # 邮箱验证码校验
            input_code = verify_code_input.text().strip()
            if not _re2.match(r'^\d{6}$', input_code):
                result_label.setStyleSheet('color: #ff8888;')
                result_label.setText('❌ 请输入 6 位数字验证码')
                return
            record = _verify_records.get(qq)
            if not record:
                result_label.setStyleSheet('color: #ff8888;')
                result_label.setText('❌ 请先点击【获取验证码】发送验证码到您的 QQ 邮箱')
                return
            import time as _time2
            real_code, expire_at = record
            if _time2.time() > expire_at:
                result_label.setStyleSheet('color: #ff8888;')
                result_label.setText('❌ 验证码已过期（超过10分钟），请重新获取')
                _verify_records.pop(qq, None)
                return
            if input_code != real_code:
                result_label.setStyleSheet('color: #ff8888;')
                result_label.setText('❌ 验证码不正确，请检查邮箱后重新输入')
                return
            # 校验通过后消费掉（防止同一验证码被重复使用）
            _verify_records.pop(qq, None)

            # 检查本机用户码数量限制（最多1个）
            _known = list(self.user_config.get('known_user_codes', []) or [])
            # 判断该QQ号是否已在已知列表中（前缀匹配）
            _qq_already_known = any(c.split('_')[0] == qq for c in _known if '_' in c)
            if not _qq_already_known and len(_known) >= 1:
                result_label.setStyleSheet('color: #ff8888;')
                result_label.setText(
                    '❌ 本机已有一个用户码，无法再注册新用户码。\n'
                    '如需使用其他账号，请先在【注销用户码】Tab 中注销当前账号。'
                )
                return

            # 检查是否是内测用户：若在 lst 中，直接使用 lst 里的用户码
            inner_code = _find_inner_code_by_qq(qq)
            if inner_code:
                new_code = inner_code
                result_label.setText(f'⏳ 检测到内测用户，正在验证用户码 {new_code}，请稍候...')
            else:
                suffix = str(random.randint(10000, 99999))
                new_code = f'{qq}_{suffix}'
                result_label.setText(f'⏳ 正在检查并注册用户码，请稍候...')
            btn_create.setEnabled(False)

            # 在主线程中提前读取昵称，避免子线程直接访问 Qt widget
            _nick = nickname_input.text().strip()

            def _do_register():
                from launcher_lib.core.supabase_client import (
                    register_user_code, _make_request
                )
                # 先查云端是否已有该 QQ 号对应的用户码（前缀匹配）
                existing_records = _make_request(
                    'GET', '/rest/v1/user_profiles',
                    params=f'qq_number=eq.{qq}&select=user_code&limit=1'
                )
                if existing_records:
                    # 云端已有该 QQ 的用户码，不需要创建
                    existing_code = existing_records[0].get('user_code', '')
                    _signals.register_exists.emit(existing_code, qq)
                    return
                ok = register_user_code(new_code, qq, display_name=_nick)
                _signals.register_done.emit(ok, new_code)

            threading.Thread(target=_do_register, daemon=True).start()

        def _on_register_done(ok, new_code):
            btn_create.setEnabled(True)
            if ok:
                self.user_config.set('user_code', new_code)
                # 保存昵称到本地
                _nickname = nickname_input.text().strip()
                self.user_config.set('display_name', _nickname)
                # 写入该用户码的本地缓存（新注册，头像/战绩均为空/0）
                self.user_config.set_user_profile_cache(new_code, {
                    'display_name': _nickname,
                    'avatar_jpeg': '',
                    'sign_in_days': 0,
                    'max_battle_score': 0,
                    'total_battle_wins': 0,
                    'total_battle_games': 0,
                })
                # 记录到 known_user_codes（最多1个）
                _known = list(self.user_config.get('known_user_codes', []) or [])
                if new_code not in _known:
                    _known = [new_code]
                    self.user_config.set('known_user_codes', _known)
                self.user_config.save_if_dirty()
                # 单人窗口可能已在启动器启动时预加载，注册后立即同步昵称。
                try:
                    self.get_player_id()
                    singleplayer = getattr(self, '_singleplayer_window', None)
                    if singleplayer is not None and hasattr(singleplayer, 'update_player_name'):
                        singleplayer.update_player_name(self.player_id)
                except Exception as _e:
                    log_error(f'[kanbanniang_mixin.py] 注册后刷新单人游戏昵称失败 - {_e}')
                # 异步上传昵称到云端（register_user_code 已在注册时携带，此处作为兜底）
                import threading as _threading
                def _upload_dn():
                    try:
                        from launcher_lib.core.supabase_client import upload_user_display_name
                        upload_user_display_name(new_code, _nickname)
                    except Exception as _ex:
                        log_error(f'[kanbanniang_mixin.py] 注册后上传昵称失败 - {_ex}')
                _threading.Thread(target=_upload_dn, daemon=True).start()
                result_label.setText(
                    f'✅ 用户码创建成功！\n\n'
                    f'您的用户码：{new_code}\n\n'
                    f'⚠️ 请立即截图保存，这是找回进度的唯一凭证！'
                )
                # 更新顶部登录状态
                _qq_disp = new_code
                login_status_label.setText(f'✅ 当前已登录，账号：{_qq_disp}')
                login_status_label.setStyleSheet(
                    'color: #66ff99; font: bold 10pt "Microsoft YaHei"; '
                    'background: qlineargradient(x1:0, y1:0, x2:0, y2:1,'
                    'stop:0 rgba(20,5,5,0.60), stop:1 rgba(10,2,2,0.60));'
                    'border: 1px solid rgba(255,100,100,0.12); border-radius: 6px; padding: 6px 10px;'
                )
                log_info(f'[kanbanniang_mixin.py] _show_user_code_dialog: 用户码创建成功 {new_code}')
                # 切换账号：重置云端同步标志，确保打开个人中心时重新从云端拉取新账号的数据
                self._record_system_signal_connected = False
                # 切换账号：若个人中心窗口已存在，清空旧账号的云端战绩并重新加载
                try:
                    win = getattr(self, '_record_system_window', None)
                    if win is not None and hasattr(win, 'reload_for_user_code'):
                        win.reload_for_user_code(new_code)
                    # 刷新个人中心昵称显示
                    if win is not None and hasattr(win, 'update_display_name'):
                        win.update_display_name(_nickname)
                except Exception as _e:
                    log_error(f'[kanbanniang_mixin.py] _show_user_code_dialog: 注册后刷新个人中心失败 - {_e}')
                # 注册成功：硬拉取一次云端头像                # 注册成功：硬拉取一次云端头像（新注册用户云端通常没有，主要是清掉本地残留的旧头像缓存）
                try:
                    self._sync_avatar_from_cloud_async(new_code, force=True)
                except Exception as _e:
                    log_error(f'[kanbanniang_mixin.py] _show_user_code_dialog: 注册后同步头像失败 - {_e}')
                # 注册成功：刷新留言板的登录状态（启用输入区与发送按钮）
                try:
                    if hasattr(self, '_bulletin_update_login_state'):
                        self._bulletin_update_login_state()
                except Exception as _e:
                    log_error(f'[kanbanniang_mixin.py] _show_user_code_dialog: 注册后刷新留言板状态失败 - {_e}')
                # 注册成功后关闭注册窗口，返回用户此前所在的页面。
                dialog.accept()
            else:
                result_label.setText('❌ 注册失败，可能网络不佳，请稍后重试。\n进度将暂时保存在本地。')

        def _on_register_exists(existing_code, qq):
            """云端已有该 QQ 号的用户码，弹窗提示后跳转到"登录用户码" Tab（不自动填入用户码）"""
            btn_create.setEnabled(True)
            result_label.setText('')
            QMessageBox.information(
                dialog,
                '用户码已存在',
                f'该 QQ 号已有用户码，无需重复注册。\n\n'
                f'请在【登录用户码】Tab 中输入您的用户码，\n'
                f'即可恢复个人进度。\n\n'
                f'（如果忘记了用户码，请使用【找回用户码】Tab）'
            )
            # 跳转到"登录用户码" Tab，但不自动填入用户码（防止他人通过QQ号查询）
            tabs.setCurrentIndex(1)

        _signals.register_done.connect(_on_register_done)
        _signals.register_exists.connect(_on_register_exists)

        def on_recover():
            code = code_input.text().strip()
            import re
            if not re.match(r'^\d+_\d{5}$', code):
                recover_result_label.setText('❌ 用户码格式不正确，应为 QQ号_XXXXX（五位数字）')
                return

            # 检查本机用户码数量限制（最多1个）
            _known = list(self.user_config.get('known_user_codes', []) or [])
            if code not in _known and len(_known) >= 1:
                recover_result_label.setText(
                    '❌ 本机已有一个用户码，无法再登录新用户码。\n'
                    '如需使用其他账号，请先在【注销用户码】Tab 中注销当前账号。'
                )
                return

            recover_result_label.setText('⏳ 正在验证用户码，请稍候...')
            btn_recover.setEnabled(False)

            def _do_recover():
                from launcher_lib.core.supabase_client import (
                    check_user_code_exists, download_user_progress
                )
                exists = check_user_code_exists(code)
                # 网络操作全部在子线程完成，避免阻塞主线程
                progress = download_user_progress(code) if exists else None
                _signals.recover_done.emit(exists, progress, code)

            threading.Thread(target=_do_recover, daemon=True).start()

        def _on_recover_done(exists, progress, code):
            btn_recover.setEnabled(True)
            if not exists:
                recover_result_label.setText('❌ 用户码不存在，请检查是否输入正确。')
                return
            # 拉取进度，以云端为准直接覆盖本地缓存
            progress_synced = False
            if progress:
                progress_synced = True
                cloud_days = progress.get('sign_in_days', 0)
                self.sign_in_days = cloud_days
                self.user_config.set('sign_in_days', cloud_days)
                self.user_config.update_battle_stats(
                    max_score=progress.get('max_score', 0),
                    total_wins=progress.get('total_wins', 0),
                    total_games=progress.get('total_games', 0),
                )
                # 同步写入该用户码的本地缓存（战绩部分）
                self.user_config.update_user_profile_cache(
                    code,
                    sign_in_days=progress.get('sign_in_days', 0),
                    max_battle_score=progress.get('max_score', 0),
                    total_battle_wins=progress.get('total_wins', 0),
                    total_battle_games=progress.get('total_games', 0),
                )
            self.user_config.set('user_code', code)
            # 切换用户码后，读取该用户码对应的本地签到状态（每个用户码独立存储）
            import datetime as _dt2
            _t = _dt2.date.today()
            _new_hs_key = f'have_signed_{code}'
            _new_hs_val = self.user_config.get(_new_hs_key, '')
            self.have_signed = _new_hs_val if _new_hs_val else f'{_t.year} {_t.month} {_t.day} 0'
            log_info(f'[kanbanniang_mixin.py] 切换用户码后读取本地签到状态: {code} have_signed={self.have_signed}')
            # 记录到 known_user_codes（最多1个）
            _known = list(self.user_config.get('known_user_codes', []) or [])
            if code not in _known:
                _known = [code]
                self.user_config.set('known_user_codes', _known)
            # 检查本地是否已有该用户码的 profile 缓存（昵称+头像）
            _cached_profile = self.user_config.get_user_profile_cache(code)
            _has_cached_profile = bool(_cached_profile and _cached_profile.get('display_name', ''))
            if _has_cached_profile:
                # 本地有缓存：直接读取，不联网
                _dn = _cached_profile.get('display_name', '')
                self.user_config.set('display_name', _dn)
                self.user_config.set('avatar_jpeg', _cached_profile.get('avatar_jpeg', ''))
                self.user_config.save_if_dirty()
                log_info(f'[kanbanniang_mixin.py] 登录后从本地缓存读取昵称: {_dn}')
            else:
                # 本地无缓存：异步一次性拉取昵称+头像，写入缓存
                import threading as _threading
                def _fetch_profile():
                    try:
                        from launcher_lib.core.supabase_client import download_user_profile
                        profile = download_user_profile(code)
                        cloud_dn = profile.get('display_name', '')
                        cloud_avatar = profile.get('avatar_jpeg', '')
                        if cloud_dn:
                            self.user_config.set('display_name', cloud_dn)
                        self.user_config.set('avatar_jpeg', cloud_avatar)
                        # 写入本地缓存
                        self.user_config.update_user_profile_cache(
                            code,
                            display_name=cloud_dn,
                            avatar_jpeg=cloud_avatar,
                        )
                        self.user_config.save_if_dirty()
                        log_info(f'[kanbanniang_mixin.py] 登录后从云端拉取 profile: 昵称={cloud_dn}')
                        # 刷新个人中心昵称和头像显示
                        try:
                            win = getattr(self, '_record_system_window', None)
                            if win is not None:
                                from PyQt5.QtCore import QTimer
                                if cloud_dn and hasattr(win, 'update_display_name'):
                                    QTimer.singleShot(0, lambda: win.update_display_name(cloud_dn))
                                if hasattr(win, '_load_avatar'):
                                    QTimer.singleShot(0, win._load_avatar)
                        except Exception:
                            pass
                    except Exception as _ex:
                        log_error(f'[kanbanniang_mixin.py] 登录后拉取 profile 失败 - {_ex}')
                _threading.Thread(target=_fetch_profile, daemon=True).start()
            self.user_config.save_if_dirty()
            log_info(f'[kanbanniang_mixin.py] _show_user_code_dialog: 用户码登录成功 {code}')
            # 重置云端同步标志，确保打开个人中心时重新从云端拉取新账号的数据
            self._record_system_signal_connected = False
            # 切换账号：若个人中心窗口已存在，清空旧账号的云端战绩并重新加载
            try:
                win = getattr(self, '_record_system_window', None)
                if win is not None and hasattr(win, 'reload_for_user_code'):
                    win.reload_for_user_code(code)
                # 刷新个人中心昵称显示（先用本地缓存，云端拉取后会再次刷新）
                if win is not None and hasattr(win, 'update_display_name'):
                    _dn = self.user_config.get('display_name', '')
                    win.update_display_name(_dn)
            except Exception as _e:
                log_error(f'[kanbanniang_mixin.py] _show_user_code_dialog: 登录后刷新个人中心失败 - {_e}')
            # 登录成功：头像处理——有本地缓存则直接用，无缓存则已在_fetch_profile中处理
            if _has_cached_profile:
                # 有缓存，刷新头像显示
                try:
                    win = getattr(self, '_record_system_window', None)
                    if win is not None and hasattr(win, '_load_avatar'):
                        from PyQt5.QtCore import QTimer
                        QTimer.singleShot(0, win._load_avatar)
                except Exception as _e:
                    log_error(f'[kanbanniang_mixin.py] _show_user_code_dialog: 刷新头像失败 - {_e}')
            # 登录成功：刷新留言板的登录状态（启用输入区与发送按钮）
            try:
                if hasattr(self, '_bulletin_update_login_state'):
                    self._bulletin_update_login_state()
            except Exception as _e:
                log_error(f'[kanbanniang_mixin.py] _show_user_code_dialog: 登录后刷新留言板状态失败 - {_e}')
            # 更新顶部登录状态
            _qq_disp = code
            login_status_label.setText(f'✅ 当前已登录，账号：{_qq_disp}')
            login_status_label.setStyleSheet(
                'color: #66ff99; font: bold 10pt "Microsoft YaHei"; '
                'background: qlineargradient(x1:0, y1:0, x2:0, y2:1,'
                'stop:0 rgba(20,5,5,0.60), stop:1 rgba(10,2,2,0.60));'
                'border: 1px solid rgba(255,100,100,0.12); border-radius: 6px; padding: 6px 10px;'
            )
            if progress_synced:
                recover_result_label.setText('✅ 登录成功！进度已同步，可关闭此窗口。')
                recover_result_label.setStyleSheet('color: #66ff99;')
            else:
                recover_result_label.setText(
                    '⚠️ 登录成功但云端进度同步失败（可能网络不佳）。\n'
                    '已使用本地缓存数据，联网后云端进度会自动同步。'
                )
                recover_result_label.setStyleSheet('color: #ffcc66;')
            # 登录成功后关闭登录窗口，返回用户此前所在的页面。
            dialog.accept()

        _signals.recover_done.connect(_on_recover_done)

        # ---- Tab3：通过 QQ 号找回用户码（发送邮件到 QQ 邮箱） ----
        tab_find = QWidget()
        layout_find = QVBoxLayout(tab_find)
        layout_find.setSpacing(10)
        layout_find.setContentsMargins(12, 12, 12, 12)

        hint3 = QLabel('忘记用户码了？输入您注册时使用的 QQ 号，\n系统将把您的用户码发送到您的 QQ 邮箱（QQ号@qq.com）。')
        hint3.setObjectName('hint')
        hint3.setWordWrap(True)
        layout_find.addWidget(hint3)

        layout_find.addWidget(QLabel('您的 QQ 号：'))
        find_qq_input = QLineEdit()
        find_qq_input.setPlaceholderText('请输入注册时使用的 QQ 号（纯数字）')
        layout_find.addWidget(find_qq_input)

        find_result_label = QLabel('')
        find_result_label.setObjectName('hint')
        find_result_label.setWordWrap(True)
        layout_find.addWidget(find_result_label)

        btn_find = QPushButton('发送用户码到 QQ 邮箱')
        layout_find.addWidget(btn_find)

        tabs.addTab(tab_find, '找回用户码')

        def on_find():
            qq = find_qq_input.text().strip()
            if not qq.isdigit() or len(qq) < 5:
                find_result_label.setText('❌ QQ 号格式不正确，请输入纯数字（至少5位）')
                return
            find_result_label.setText('⏳ 正在查询并发送邮件，请稍候...')
            btn_find.setEnabled(False)

            def _do_find():
                try:
                    from launcher_lib.core.supabase_client import _make_request
                    from smtplib import SMTP
                    from email.mime.text import MIMEText
                    from email.header import Header

                    # 查云端该 QQ 号对应的用户码
                    records = _make_request(
                        'GET', '/rest/v1/user_profiles',
                        params=f'qq_number=eq.{qq}&select=user_code&limit=1'
                    )
                    if not records:
                        _signals.find_done.emit(False, '', qq)
                        return

                    user_code = records[0].get('user_code', '')
                    if not user_code:
                        _signals.find_done.emit(False, '', qq)
                        return

                    # 发送邮件到 QQ 邮箱
                    to_addr = f'{qq}@qq.com'
                    subject = '【世界战火制作组】您的用户码'
                    body = (
                        f'您好！\n\n'
                        f'您在《红色警戒2：世界战火》中注册的用户码为：\n\n'
                        f'    {user_code}\n\n'
                        f'请妥善保管，切勿泄露给他人。\n\n'
                        f'——世界战火制作组'
                    )
                    mail_host = self.paths.mail_host
                    mail_user = self.paths.mail_user
                    mail_pass = self.paths.mail_pass
                    email_sender = self.paths.email_sender

                    send_ok = False
                    for ec in ['utf-8', 'gbk']:
                        try:
                            msg = MIMEText(body, 'plain', ec)
                            msg['Subject'] = Header(subject, ec)
                            msg['From'] = email_sender
                            msg['To'] = to_addr
                            smtp = SMTP()
                            smtp.connect(mail_host, 25)
                            smtp.login(mail_user, mail_pass)
                            smtp.sendmail(email_sender, [to_addr], msg.as_string())
                            smtp.quit()
                            send_ok = True
                            break
                        except Exception as e:
                            log_error(f'[kanbanniang_mixin.py] on_find: 发送邮件失败({ec}) {e}')

                    _signals.find_done.emit(send_ok, user_code, qq)
                except Exception as e:
                    log_error(f'[kanbanniang_mixin.py] on_find: 查询或发送异常 {e}')
                    _signals.find_done.emit(False, '', qq)

            import threading as _threading
            _threading.Thread(target=_do_find, daemon=True).start()

        def _on_find_done(ok, user_code, qq):
            btn_find.setEnabled(True)
            if not ok:
                if not user_code:
                    find_result_label.setText(
                        f'❌ 未找到该 QQ 号对应的用户码。\n'
            f'请确认 QQ 号是否正确，或切换到【注册用户码】Tab 重新注册。'
                    )
                else:
                    find_result_label.setText(
                        f'⚠️ 查询成功，但邮件发送失败（可能网络不佳）。\n'
                        f'建议：\n'
                        f'  1. 稍后重新点击【发送用户码到 QQ 邮箱】重试\n'
                        f'  2. 检查您的 QQ 邮箱是否开启了反垃圾邮件功能\n'
                        f'  3. 如果多次失败，可联系管理员人工找回'
                    )
            else:
                find_result_label.setText(
                    f'✅ 已将用户码发送到您的 QQ 邮箱：{qq}@qq.com\n\n'
            f'请登录 QQ 邮箱查收，收到后切换到【登录用户码】Tab 输入即可。\n'
                    f'（若未收到，请检查垃圾邮件箱）'
                )
                log_info(f'[kanbanniang_mixin.py] _show_user_code_dialog: 用户码已发送到 {qq}@qq.com')

        _signals.find_done.connect(_on_find_done)

        btn_create.clicked.connect(on_create)
        btn_recover.clicked.connect(on_recover)
        btn_find.clicked.connect(on_find)

        # ---- Tab4：注销用户码 ----
        tab_logout = QWidget()
        layout_logout = QVBoxLayout(tab_logout)
        layout_logout.setSpacing(10)
        layout_logout.setContentsMargins(12, 12, 12, 12)

        _cur_code_for_logout = self.user_config.get('user_code', '')
        if _cur_code_for_logout:
            hint_logout = QLabel(
                f'⚠️ 注销将永久删除以下所有数据，且无法恢复：\n\n'
                f'  • 本地缓存（昵称、头像、战绩统计）\n'
                f'  • 本地战绩文件（game_info.dat）\n\n'
                f'当前账号：{_cur_code_for_logout}\n\n'
                f'注销后可重新注册或登录其他用户码。'
            )
        else:
            hint_logout = QLabel('当前本机没有已登录的用户码，无需注销。')
        hint_logout.setObjectName('hint')
        hint_logout.setWordWrap(True)
        layout_logout.addWidget(hint_logout)

        logout_result_label = QLabel('')
        logout_result_label.setObjectName('hint')
        logout_result_label.setWordWrap(True)
        layout_logout.addWidget(logout_result_label)

        btn_logout = QPushButton('⚠️ 确认注销用户码')
        btn_logout.setStyleSheet(
            'QPushButton {'
            ' background: qlineargradient(x1:0, y1:0, x2:0, y2:1,'
            '   stop:0 rgba(180,30,30,0.70), stop:1 rgba(100,10,10,0.70));'
            ' color: #ffcccc; border: 1px solid rgba(255,80,80,0.35);'
            ' border-radius: 8px; padding: 8px 20px;'
            ' font: bold 11pt "Microsoft YaHei"; }'
            'QPushButton:hover {'
            ' background: qlineargradient(x1:0, y1:0, x2:0, y2:1,'
            '   stop:0 rgba(220,40,40,0.85), stop:1 rgba(140,15,15,0.85));'
            ' border: 1px solid rgba(255,100,100,0.60); color: #ffffff; }'
            'QPushButton:pressed {'
            ' background: rgba(100,10,10,0.95); border: 1px solid rgba(255,60,60,0.70);'
            ' padding-top: 10px; padding-bottom: 6px; }'
            'QPushButton:disabled {'
            ' background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.06);'
            ' color: #555566; }'
        )
        btn_logout.setEnabled(bool(_cur_code_for_logout))
        layout_logout.addWidget(btn_logout)
        layout_logout.addStretch()

        tabs.addTab(tab_logout, '注销用户码')

        def on_logout():
            _code_to_logout = self.user_config.get('user_code', '')
            if not _code_to_logout:
                logout_result_label.setText('❌ 当前没有已登录的用户码。')
                return
            # 二次确认
            confirm = QMessageBox.warning(
                dialog,
                '⚠️ 确认注销',
                f'您确定要注销用户码 {_code_to_logout} 吗？\n\n'
                f'此操作将永久删除本地缓存和战绩文件（game_info.dat），且无法恢复！',
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if confirm != QMessageBox.Yes:
                return

            btn_logout.setEnabled(False)
            logout_result_label.setText('⏳ 正在删除云端数据，请稍候...')

            # 用 QObject + pyqtSignal 在子线程完成后安全回调主线程
            # QTimer.singleShot 在子线程中调用不可靠，必须通过信号跨线程
            from PyQt5.QtCore import QObject, pyqtSignal as _pyqtSignal
            import threading as _thr

            class _LogoutWorker(QObject):
                done = _pyqtSignal(bool, str)

                def run(self):
                    try:
                        from launcher_lib.core.supabase_client import delete_user_all_data
                        ok = delete_user_all_data(_code_to_logout)
                    except Exception as _ex:
                        log_error(f'[kanbanniang_mixin.py] on_logout: 删除云端数据异常 - {_ex}')
                        ok = False
                    self.done.emit(ok, _code_to_logout)

            _worker = _LogoutWorker()
            _worker.done.connect(_on_logout_done)
            _thr.Thread(target=_worker.run, daemon=True).start()

        def _on_logout_done(cloud_ok, code):
            # 1. 清除本地 user_config 中所有与该用户码相关的数据
            self.user_config.clear_user_code_data(code)
            # 2. 删除本地战绩 DAT 文件
            import os as _os
            _dat_path = 'game_info.dat'
            try:
                if _os.path.exists(_dat_path):
                    _os.remove(_dat_path)
                    log_info(f'[kanbanniang_mixin.py] on_logout: 已删除本地战绩文件 {_dat_path}')
            except Exception as _ex:
                log_error(f'[kanbanniang_mixin.py] on_logout: 删除战绩文件失败 - {_ex}')
            # 3. 重置内存中的签到状态
            import datetime as _dt3
            _t3 = _dt3.date.today()
            self.have_signed = f'{_t3.year} {_t3.month} {_t3.day} 0'
            # 4. 关闭个人中心窗口（如果已打开）
            try:
                win = getattr(self, '_record_system_window', None)
                if win is not None:
                    win.close()
                    self._record_system_window = None
            except Exception:
                pass
            # 5. 重置云端同步标志
            self._record_system_signal_connected = False
            # 6. 刷新留言板登录状态
            try:
                if hasattr(self, '_bulletin_update_login_state'):
                    self._bulletin_update_login_state()
            except Exception:
                pass
            # 7. 更新对话框顶部状态
            login_status_label.setText('⚪ 当前未登录')
            login_status_label.setStyleSheet(
                'color: #aaaaaa; font: bold 10pt "Microsoft YaHei"; '
                'background: qlineargradient(x1:0, y1:0, x2:0, y2:1,'
                'stop:0 rgba(20,5,5,0.60), stop:1 rgba(10,2,2,0.60));'
                'border: 1px solid rgba(255,100,100,0.12); border-radius: 6px; padding: 6px 10px;'
            )
            if cloud_ok:
                logout_result_label.setText(
                    '✅ 注销成功！云端数据已删除，本地数据已全部清除。\n'
                    '您现在可以重新注册或登录其他用户码。'
                )
            else:
                logout_result_label.setText(
                    '⚠️ 本地数据已清除，但云端删除失败（可能网络不佳）。\n'
                    '云端数据可能仍然保留，建议稍后在联网状态下重新登录后再注销。\n'
                    '您现在可以重新注册或登录其他用户码。'
                )
                logout_result_label.setStyleSheet('color: #ffcc66;')
                log_info(f'[kanbanniang_mixin.py] on_logout: 注销完成 {code} cloud_ok={cloud_ok}')
                return

        btn_logout.clicked.connect(on_logout)

        dialog.exec_()

    def _open_character_select(self):
        """打开角色更换窗口"""
        try:
            self.kbn_frame.hide()
            # 必须首次安装完成（mix/csf 就绪）才能打开风格选择，否则英雄名只能显示英文ID
            # 只要 rulesmd_value 为空 或 allheros_info 为空，都尝试热加载
            if self.rulesmd_value is None or not self.allheros_info:
                try:
                    log_info('[kanbanniang_mixin.py] _open_character_select: 检测到 mix 数据未就绪，尝试热加载')
                    self._init_mix_data()
                    log_info(f'[kanbanniang_mixin.py] _open_character_select: mix 热加载完成，allheros_info 共 {len(self.allheros_info) if self.allheros_info else 0} 条')
                except Exception as _me:
                    log_error(f'[kanbanniang_mixin.py] _open_character_select: mix 热加载失败 - {_me}')
            if self.rulesmd_value is None:
                self._show_kbn_tip('请先完成首次安装，风格选择功能即可使用~')
                return
            # kbn 视频目录也必须就绪
            if not getattr(self, '_kbn_ready', False):
                self._show_kbn_tip('请先完成首次安装，风格选择功能即可使用~')
                return
            # 强制每次打开都重建卡片，保证 csf 文本和头像一定是最新的
            # （开销不大，避免"卡片已建但数据未同步"的时序问题）
            try:
                log_info('[kanbanniang_mixin.py] _open_character_select: 强制重建风格卡片')
                self._rebuild_style_cards()
            except Exception as _e:
                log_error(f'[kanbanniang_mixin.py] _open_character_select: 创建风格卡片失败 - {_e}')
            self.kanbanniang_style_window.show()
        except Exception as e:
            log_error(f'[kanbanniang_mixin.py] _open_character_select: 打开角色更换窗口异常 - {e}')
            logging.critical(traceback.format_exc())

    def _open_waw_database(self):
        """打开WAW数据库窗口"""
        try:
            self.kbn_frame.hide()
            # mix 未就绪（首次下载前）时，用气泡提示引导用户完成首次下载，不弹模态对话框
            win = self.waw_database_window
            if win is None:
                self._show_kbn_tip('请先完成首次安装，数据库功能即可使用~')
                return
            win.show()
        except Exception as e:
            log_error(f'[kanbanniang_mixin.py] _open_waw_database: 打开WAW数据库异常 - {e}')
            logging.critical(traceback.format_exc())

    def _open_waw_global_data(self):
        """打开WAW总体数据窗口"""
        try:
            self.kbn_frame.hide()
            # 将已缓存的战绩数据加载进窗口
            if hasattr(self, 'waw_global_data_window'):
                data = getattr(self, 'global_battle_data', [])
                self.waw_global_data_window.load_data(data)
                self.waw_global_data_window.show()
                self.waw_global_data_window.raise_()
        except Exception as e:
            log_error(f'[kanbanniang_mixin.py] _open_waw_global_data: 打开WAW总体数据异常 - {e}')
            logging.critical(traceback.format_exc())

    def _get_container_size(self):
        """获取容器（窗口或屏幕）的宽高"""
        if self.kbn_windowset:
            return self.size().width(), self.size().height()
        else:
            return self.available_width, self.available_height

    def _show_bubble(self):
        """选择一句话并显示气泡（统一入口）"""
        label = getattr(self, 'kbn_label', None)
        if (not getattr(self, 'kbn_show', 1) or label is None
                or not label.isVisible() or not self.kbn_txt_data):
            return  # 语料为空时不弹气泡
        self.kanbanniang_get_one_sentence()
        cw, ch = self._get_container_size()
        self.kbn_bubble.showBubble(self.kbnx, self.kbny, self.kbn_width, self.kbn_height, cw, ch)
        self.timer.start()

    def _show_kbn_tip(self, text):
        """显示指定文字的看板娘气泡提示（非模态，不打断用户操作）"""
        try:
            label = getattr(self, 'kbn_label', None)
            if (not getattr(self, 'kbn_show', 1) or label is None
                    or not label.isVisible()):
                return
            self.kbn_bubble.setText(text)
            cw, ch = self._get_container_size()
            self.kbn_bubble.showBubble(self.kbnx, self.kbny, self.kbn_width, self.kbn_height, cw, ch)
            self.timer.start()
        except Exception:
            pass  # 气泡未就绪时静默跳过

    def kanbanniang_get_one_sentence(self):
        if not self.kbn_txt_data:
            log_warning('[kanbanniang_mixin.py] kanbanniang_get_one_sentence: kbn_txt_data 为空，跳过气泡显示')
            return
        index = random.randint(0, len(self.kbn_txt_data) - 1)
        sentence = self.kbn_txt_data[index]
        if '#' in sentence:
            sentence, image_path = sentence.split('#')
        else:
            image_path = None
        baselen = 30
        times = int(len(sentence) / baselen)
        if times > 0 and not len(sentence) % baselen == 0:
            new_sentence = ''
            for k in range(times):
                if k == times - 1 and len(sentence) % baselen == 0:
                    break
                new_sentence += sentence[k * baselen:(k + 1) * baselen]
                new_sentence += '@'
            new_sentence += sentence[(k + 1) * baselen:]
            sentence = new_sentence
        sentence = sentence.split('@')
        sentence = [f'<p>{s}</p>' for s in sentence]
        sentence = ''.join(sentence)
        if image_path is None:
            self.kbn_bubble.setText(sentence)
        else:
            self.kbn_bubble.setText(f'{sentence} <p></p> <img src="{image_path}" align="top">')

    def kanbanniang_qipao_eject(self):
        """定时弹出气泡（当子窗口打开时自动跳过，避免遮挡用户操作）"""
        if not self.tips_show:
            return
        # 个人中心、WAW数据库、风格选择窗口打开时不弹出气泡
        # 使用私有变量检查，避免触发懒加载创建
        if (self._record_system_window is not None and self._record_system_window.isVisible()):
            return
        if (self._waw_database_window is not None and self._waw_database_window.isVisible()):
            return
        if (hasattr(self, 'kanbanniang_style_window') and self.kanbanniang_style_window.isVisible()):
            return
        self._show_bubble()
    
    def kanbanniang_start_timer(self):
        self.timer2.start()

    def _show_kbn_operation_help(self):
        """Show a compact mouse-operation guide from the context menu."""
        dialog = QtWidgets.QDialog(self if self.kbn_windowset else None)
        dialog.setWindowTitle('看板娘操作说明')
        dialog.setWindowIcon(QtGui.QIcon('logo_trans.png'))
        dialog.setWindowFlags(
            Qt.Dialog | Qt.WindowTitleHint | Qt.WindowCloseButtonHint)
        dialog.setModal(False)
        dialog.setAttribute(Qt.WA_DeleteOnClose)
        layout = QtWidgets.QVBoxLayout(dialog)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(8)
        guide = QtWidgets.QLabel(
            '鼠标左键：触发互动\n'
            '鼠标右键：打开操作菜单\n'
            '按住鼠标滚轮拖动：移动看板娘\n'
            '滚动鼠标滚轮：缩放看板娘大小')
        guide.setWordWrap(True)
        guide.setStyleSheet('font-size: 10pt; color: #000000;')
        layout.addWidget(guide)
        dialog.setMinimumWidth(270)
        dialog.adjustSize()
        dialog.show()
        self._kbn_operation_help_dialog = dialog

    def kanbanniang_rightkey_list_init(self):
        log_info('[kanbanniang_mixin.py] KanbanniangMixin.kanbanniang_rightkey_list_init: 开始初始化看板娘右键菜单')
        button_style = kanbanniang_rightkey_button_style
        self.kbn_frame = QtWidgets.QFrame(self)
        if not self.kbn_windowset:
            self.kbn_frame.setWindowFlags(QtCore.Qt.FramelessWindowHint | QtCore.Qt.Tool)
        self.kbn_frame.setGeometry(QtCore.QRect(400, 470, 160, 148))
        self.kbn_frame.setStyleSheet(kanbanniang_rightkey_frame_style)
        self.kbn_frame.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.kbn_frame.setFrameShadow(QtWidgets.QFrame.Raised)
        self.kbn_frame.setObjectName("frame")
        self.kbn_horizontalLayout = QtWidgets.QHBoxLayout(self.kbn_frame)
        self.kbn_horizontalLayout.setContentsMargins(6, 6, 6, 6)
        self.kbn_horizontalLayout.setObjectName("kbn_horizontalLayout")
        self.kbn_verticalLayout = QtWidgets.QVBoxLayout()
        self.kbn_verticalLayout.setSpacing(4)
        self.kbn_verticalLayout.setObjectName("kbn_verticalLayout")
        self.kbn_help_button = QtWidgets.QPushButton(self.kbn_frame)
        self.kbn_help_button.setStyleSheet(button_style)
        self.kbn_help_button.setObjectName("customButton")
        self.kbn_help_button.setMinimumHeight(40)
        self.kbn_help_button.setText(_translate("MainWindow", "操作说明"))
        self.kbn_help_button.clicked.connect(self._show_kbn_operation_help)
        self.kbn_verticalLayout.addWidget(self.kbn_help_button)
        self.kbn_pushButton_2 = QtWidgets.QPushButton(self.kbn_frame)
        self.kbn_pushButton_2.setStyleSheet(button_style)
        self.kbn_pushButton_2.setObjectName("customButton")
        self.kbn_pushButton_2.setMinimumHeight(40)
        self.kbn_verticalLayout.addWidget(self.kbn_pushButton_2)
        self.kbn_pushButton_5 = QtWidgets.QPushButton(self.kbn_frame)
        self.kbn_pushButton_5.setStyleSheet(button_style)
        self.kbn_pushButton_5.setObjectName("customButton")
        self.kbn_pushButton_5.setMinimumHeight(40)
        self.kbn_verticalLayout.addWidget(self.kbn_pushButton_5)
        self.kbn_horizontalLayout.addLayout(self.kbn_verticalLayout)
        self.kbn_pushButton_2.setText(_translate("MainWindow", "角色更换"))
        self.kbn_pushButton_5.setText(_translate("MainWindow", "关闭"))
        log_info('[kanbanniang_mixin.py] KanbanniangMixin.kanbanniang_rightkey_list_init: 右键菜单UI创建完成')

        # ============================================================
        # 看板娘风格选择界面 — 卡片式可折叠角色选择器
        # ============================================================
        style_win = self.kanbanniang_style_window

        if not self.kbn_json:
            # kbn_json 尚未就绪（新用户首次启动，JSON 还未下载），跳过角色卡片创建
            # 等待 _reinit_kbn_after_download 触发后再补充创建
            log_warning('[kanbanniang_mixin.py] kanbanniang_rightkey_list_init: kbn_json 为空，跳过角色卡片创建，等待首次下载完成后重建')
            self._kbn_style_cards_built = False
        else:
            self._kbn_style_cards_built = True
            for kbn_type in self.kbn_types:
                for hero_name in self.kbn_json[kbn_type]:
                    hero_lock_info = self.kbn_json[kbn_type][hero_name]

                    # 创建角色卡片
                    card = HeroCard(kbn_type, hero_name)

                    # 将英文ID替换为中文名显示
                    if (self.allheros_info and hero_name in self.allheros_info
                            and self.allheros_info[hero_name].get('name')):
                        card.name_label.setText(self.allheros_info[hero_name]['name'])

                    # 设置头像：若头像尚未加载（懒加载），先触发加载再显示
                    if hero_name not in self.kbn_avatar_image_paths[kbn_type]:
                        # 只加载头像，不加载动画帧（animation_key=None 且只补充头像部分）
                        if (self.allheros_info and hero_name in self.allheros_info
                                and self.allheros_info[hero_name].get('cameo')):
                            try:
                                iconname = self.allheros_info[hero_name]['cameo']
                                _img = get_shp_image(
                                    self.mix95, iconname, self.mix_cameo, self.mix_cameomd
                                )
                                # 只有成功拿到图像数据才存入缓存，避免 None 被缓存后引发 .shape 崩溃
                                if _img is not None:
                                    self.kbn_avatar_image_paths[kbn_type][hero_name] = _img
                            except Exception as _e:
                                log_warning(f'[kanbanniang_mixin.py] kanbanniang_rightkey_list_init: 加载头像失败 - {hero_name}: {_e}')

                    if hero_name in self.kbn_avatar_image_paths[kbn_type]:
                        pngdata = self.kbn_avatar_image_paths[kbn_type][hero_name]
                        if pngdata is None:
                            log_warning(f'[kanbanniang_mixin.py] kanbanniang_rightkey_list_init: 头像数据为 None，跳过 - {hero_name}')
                        else:
                            h, w, ch = pngdata.shape
                            avatar_pixmap = QtGui.QPixmap.fromImage(
                                QtGui.QImage(pngdata.data, w, h, ch * w, QtGui.QImage.Format_RGB888)
                            )
                            avatar_pixmap = avatar_pixmap.scaled(
                                56, 56, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation
                            )
                            card.setAvatar(avatar_pixmap)

                    # 添加动画选项
                    animate_num = 1
                    for animation_key in hero_lock_info:
                        lock_info = hero_lock_info[animation_key]
                        is_unlocked = self._is_animation_unlocked(kbn_type, hero_name, animation_key, lock_info)

                        if not is_unlocked:
                            lock_text = self._get_lock_desc(lock_info)
                            card.addAnimation(animation_key, f"动画{animate_num}", locked=True, lock_text=lock_text)
                        else:
                            card.addAnimation(animation_key, f"动画{animate_num}", locked=False)

                        animate_num += 1

                    # 连接动画点击信号
                    card.animationClicked.connect(self.kanbanniang_style_select)
                    # 连接动画双击信号
                    card.animationDoubleClicked.connect(self.kanbanniang_style_window.animationDoubleClicked.emit)

                    # 添加到对应的容器布局
                    if kbn_type == 'heros':
                        style_win.ui.heros_layout.addWidget(card)
                    else:
                        style_win.ui.others_layout.addWidget(card)

                    # 注册到字典中
                    style_win.hero_cards[(kbn_type, hero_name)] = card

            # 默认选中的看板娘高亮显示
            sel_card = style_win.get_card(self.kbn_selected[0], self.kbn_selected[2])
            if sel_card:
                sel_card.setAnimSelected(self.kbn_selected[1])
                sel_card.setActive(True)
                sel_card.setExpanded(True)  # 默认展开当前选中的角色
        
    def kanbanniang_close(self):
        self.kbn_frame.close()
        self._hide_kbn_hover_hint()
        self.kbn_label.close()
        self.kbn_bubble.closeBubble()
        # 小贴士依附于看板娘显示；关闭看板娘时同步关闭气泡并持久化状态。
        self.tips_show = 0
        self.user_config.set('tips_show', self.tips_show)
        self.timer.stop()
        self.timer2.stop()
        self.kbn_timer.stop()  # 停止动画定时器，节省CPU
        # 同步更新 kbn_show 状态和设置页面按钮文字，避免与运行设置页面不同步
        self.kbn_show = 0
        self.user_config.set('kbn_show', self.kbn_show)
        self.user_config.save()
        try:
            from PyQt5.QtCore import QCoreApplication
            _translate = QCoreApplication.translate
            self.ui.pushButton_60.setText(_translate("MainWindow", "开启看板娘"))
            self.ui.pushButton_61.setText(_translate("MainWindow", "打开小贴士"))
        except Exception:
            pass

    def button60(self):
        try:
            if not getattr(self, '_kanbanniang_initialized', False):
                if not self._ensure_mix_data_ready():
                    self._show_kbn_tip('游戏数据正在加载，请稍后再试~')
                    return
                self._init_kanbanniang()
                self._kanbanniang_initialized = True
            text = self.ui.pushButton_60.text()
            if text == '开启看板娘':
                new_text = '关闭看板娘'
                self.kbn_show = 1
                self.kbn_label.show()
                self.kbn_timer.start(160)  # 恢复动画定时器
                logging.info('开启看板娘')
            else:
                new_text = '开启看板娘'
                self.player.pause()
                self.kbn_show = 0
                self._hide_kbn_hover_hint()
                self.kbn_label.close()
                self.tips_show = 0
                self.kbn_bubble.closeBubble()
                self.kbn_timer.stop()  # 停止动画定时器，节省CPU
                logging.info('关闭看板娘')
            self.user_config.set('kbn_show', self.kbn_show)
            self.user_config.set('tips_show', self.tips_show)
            self.user_config.save()
            self.ui.pushButton_60.setText(_translate("MainWindow", new_text))
            if not self.kbn_show:
                self.ui.pushButton_61.setText(_translate("MainWindow", "打开小贴士"))
        except Exception as e:
            logging.error('kbn state error')
            logging.critical(repr(e))
            from launcher_lib.core.helpers import error_msg
            error_msg(e)
    
    def button61(self):
        try:
            if not getattr(self, '_kanbanniang_initialized', False):
                if not self._ensure_mix_data_ready():
                    self._show_kbn_tip('游戏数据正在加载，请稍后再试~')
                    return
                self._init_kanbanniang()
                self._kanbanniang_initialized = True
            text = self.ui.pushButton_61.text()
            if text == '打开小贴士':
                new_text = '关闭小贴士'
                # 小贴士依附于看板娘显示；若看板娘已关闭，先自动开启。
                if not self.kbn_show:
                    self.button60()
                self.tips_show = 1
                self._show_bubble()
                logging.info('开启小贴士')
            else:
                new_text = '打开小贴士'
                self.tips_show = 0
                self.kbn_bubble.closeBubble()
                logging.info('关闭小贴士')
            self.user_config.set('tips_show', self.tips_show)
            self.user_config.save()
            self.ui.pushButton_61.setText(_translate("MainWindow", new_text))
        except Exception as e:
            logging.error('tips state error')
            logging.critical(repr(e))
            from launcher_lib.core.helpers import error_msg
            error_msg(e)
        pass

    def button62(self):
        """切换看板娘显示模式：窗口内 ↔ 桌面上
        
        由于两种模式的 windowFlags 不同，需要销毁旧的 kbn_label 和 kbn_bubble，
        然后根据新模式重新创建。
        """
        try:
            from PyQt5.QtWidgets import QMessageBox
            if not getattr(self, '_kanbanniang_initialized', False):
                if not self._ensure_mix_data_ready():
                    self._show_kbn_tip('游戏数据正在加载，请稍后再试~')
                    return
                self._init_kanbanniang()
                self._kanbanniang_initialized = True

            # 切换模式值
            old_mode = self.kbn_windowset
            new_mode = 0 if old_mode else 1

            # 确认提示
            mode_name = "窗口内模式" if new_mode else "桌面模式"
            reply = QMessageBox.question(
                self, "切换看板娘显示模式",
                f"确定要切换到「{mode_name}」吗？\n\n"
                f"窗口内模式：看板娘显示在启动器窗口内部\n"
                f"桌面模式：看板娘显示在桌面上，可以在任意位置拖动\n\n"
                f"切换后需要重启启动器才能生效。",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply != QMessageBox.Yes:
                return

            # 更新模式值
            self.kbn_windowset = new_mode

            # 更新按钮文本
            if new_mode:
                self.ui.pushButton_62.setText(_translate("MainWindow", "桌面模式"))
            else:
                self.ui.pushButton_62.setText(_translate("MainWindow", "窗口内模式"))

            # 保存到统一配置文件
            self.user_config.set('kbn_windowset', self.kbn_windowset)
            self.user_config.save()

            logging.info(f'看板娘显示模式已切换为: {mode_name}')

            QMessageBox.information(
                self, "切换成功",
                f"已切换到「{mode_name}」，请重启启动器使设置生效。"
            )

        except Exception as e:
            logging.error('kbn mode switch error')
            logging.critical(repr(e))
            from launcher_lib.core.helpers import error_msg
            error_msg(e)

    # ============================================================
    # 看板娘 JSON 远程更新 & 视频后台下载
    # ============================================================

    def _download_kbn_json(self):
        """从远程下载最新的 kbn_data JSON，覆盖本地缓存文件。
        
        异步执行（在后台线程中运行），不阻塞主线程。
        下载完成后自动更新 self.kbn_json（如果当前仍在初始化阶段则忽略）。
        同时通过 _kbn_json_ready_event 通知等待方（视频下载器）JSON 已就绪。
        """
        url = self.paths.kbn_json_url
        local_path = self.paths.kbn_json
        # 用于通知视频下载器：JSON 已就绪（无论成功/失败/使用本地缓存，都会 set）
        self._kbn_json_ready_event = threading.Event()

        def _do_download():
            import urllib.request
            log_info(f'[kanbanniang_mixin.py] _download_kbn_json: 后台开始下载远程JSON -> {url}')
            try:
                os.makedirs(os.path.dirname(local_path), exist_ok=True)
                req = urllib.request.Request(url, headers={'User-Agent': 'WAWLauncher/1.0'})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    data = resp.read()
                # 校验：与本地文件内容一致则跳过写入和重载
                if os.path.exists(local_path):
                    with open(local_path, 'rb') as f:
                        local_data = f.read()
                    if local_data == data:
                        log_info(f'[kanbanniang_mixin.py] _download_kbn_json: 远程JSON与本地一致，无需更新')
                        # 本地已有缓存且一致，确保 kbn_json 已加载
                        if self.kbn_json is None and os.path.exists(local_path):
                            try:
                                import json as _json
                                with open(local_path, 'r', encoding='utf-8') as f:
                                    self.kbn_json = _json.load(f)
                                log_info('[kanbanniang_mixin.py] _download_kbn_json: 从本地缓存加载 kbn_json')
                            except Exception as _e:
                                log_warning(f'[kanbanniang_mixin.py] _download_kbn_json: 加载本地缓存失败: {_e}')
                        return
                # 写入本地缓存
                with open(local_path, 'wb') as f:
                    f.write(data)
                log_info(f'[kanbanniang_mixin.py] _download_kbn_json: 远程JSON下载成功，已写入 {local_path}')
                # 重新加载到内存，使本次启动立即生效
                try:
                    import json as _json
                    new_kbn_json = _json.loads(data.decode('utf-8'))
                    self.kbn_json = new_kbn_json
                    log_info(f'[kanbanniang_mixin.py] _download_kbn_json: kbn_json 已热更新，本次启动即生效')
                except Exception as parse_e:
                    log_warning(f'[kanbanniang_mixin.py] _download_kbn_json: 解析远程JSON失败，保留本地缓存版本。原因: {parse_e}')
            except Exception as e:
                log_warning(f'[kanbanniang_mixin.py] _download_kbn_json: 下载失败，将继续使用本地缓存。原因: {e}')
                # 下载失败时尝试加载本地缓存
                if self.kbn_json is None and os.path.exists(local_path):
                    try:
                        import json as _json
                        with open(local_path, 'r', encoding='utf-8') as f:
                            self.kbn_json = _json.load(f)
                        log_info('[kanbanniang_mixin.py] _download_kbn_json: 网络失败，已从本地缓存加载 kbn_json')
                    except Exception as _e:
                        log_warning(f'[kanbanniang_mixin.py] _download_kbn_json: 加载本地缓存也失败: {_e}')
            finally:
                # 无论成功/失败，都通知等待方 JSON 处理完毕
                self._kbn_json_ready_event.set()

        t = threading.Thread(target=_do_download, name='KbnJsonDownloader', daemon=True)
        t.start()

    def _start_kbn_video_downloader(self):
        """启动后台线程，检查并下载缺失/损坏的看板娘视频文件。
        
        只下载：
          1. locked=False（默认解锁）的动画
          2. 用户已解锁（user_config 中记录）的动画
        下载完成后校验 MD5，不一致则重新下载。
        如果 kbn_json 尚未就绪（新用户首次启动），会等待 JSON 下载完成后再执行。
        """
        def _worker():
            import urllib.request
            log_info('[kanbanniang_mixin.py] KbnVideoDownloader: 后台视频检查线程启动')
            # 等待 JSON 下载完成（最多等待 30 秒），新用户首次启动时 kbn_json 可能为 None
            json_event = getattr(self, '_kbn_json_ready_event', None)
            if json_event is not None:
                log_info('[kanbanniang_mixin.py] KbnVideoDownloader: 等待 kbn_json 就绪...')
                json_event.wait(timeout=30)
            kbn_json = self.kbn_json
            if not kbn_json:
                log_warning('[kanbanniang_mixin.py] KbnVideoDownloader: kbn_json 仍为空（网络不可用或JSON解析失败），跳过视频下载')
                return
            # 确保 kbn 根目录存在（新用户首次下载前目录不存在）
            kbn_base_dir = self.paths.kbn_base_dir
            if not os.path.exists(kbn_base_dir):
                log_info(f'[kanbanniang_mixin.py] KbnVideoDownloader: kbn 根目录不存在，自动创建: {kbn_base_dir}')
                os.makedirs(kbn_base_dir, exist_ok=True)

            for kbn_type in self.kbn_types:
                type_data = kbn_json.get(kbn_type, {})
                for hero_name, anims in type_data.items():
                    for animation_key, info in anims.items():
                        # 判断是否需要下载
                        is_default_unlocked = not info.get('locked', False)
                        is_user_unlocked = self.user_config.is_kbn_unlocked(
                            kbn_type, hero_name, animation_key
                        )
                        if not is_default_unlocked and not is_user_unlocked:
                            continue  # 仍处于锁定状态，跳过

                        # 本地目录
                        anim_dir = os.path.join(
                            self.paths.kbn_base_dir, kbn_type, hero_name, animation_key
                        )
                        os.makedirs(anim_dir, exist_ok=True)

                        for vid_type in ('rgb', 'mask'):
                            url = info.get(f'{vid_type}_url')
                            expected_md5 = info.get(f'{vid_type}_md5')
                            if not url:
                                continue
                            local_file = os.path.join(anim_dir, f'{vid_type}.mp4')
                            # 检查文件是否存在且 MD5 正确
                            if os.path.exists(local_file):
                                if expected_md5:
                                    actual_md5 = self._calc_file_md5(local_file)
                                    if actual_md5.lower() == expected_md5.lower():
                                        log_info(f'[KbnVideoDownloader] 已存在且MD5正确，跳过: {local_file}')
                                        continue
                                    else:
                                        log_warning(f'[KbnVideoDownloader] MD5不匹配，重新下载: {local_file}')
                                else:
                                    log_info(f'[KbnVideoDownloader] 已存在（无MD5校验），跳过: {local_file}')
                                    continue
                            # 下载
                            log_info(f'[KbnVideoDownloader] 开始下载: {url} -> {local_file}')
                            try:
                                req = urllib.request.Request(
                                    url, headers={'User-Agent': 'WAWLauncher/1.0'}
                                )
                                with urllib.request.urlopen(req, timeout=60) as resp:
                                    with open(local_file, 'wb') as f:
                                        while True:
                                            chunk = resp.read(1024 * 1024)
                                            if not chunk:
                                                break
                                            f.write(chunk)
                                log_info(f'[KbnVideoDownloader] 下载完成: {local_file}')
                                # 校验 MD5
                                if expected_md5:
                                    actual_md5 = self._calc_file_md5(local_file)
                                    if actual_md5.lower() != expected_md5.lower():
                                        log_warning(f'[KbnVideoDownloader] 下载后MD5校验失败，删除文件: {local_file}')
                                        os.remove(local_file)
                                    else:
                                        log_info(f'[KbnVideoDownloader] MD5校验通过: {local_file}')
                            except Exception as e:
                                log_warning(f'[KbnVideoDownloader] 下载失败: {url}，原因: {e}')
                                # 删除可能的不完整文件
                                if os.path.exists(local_file):
                                    try:
                                        os.remove(local_file)
                                    except Exception:
                                        pass

            log_info('[kanbanniang_mixin.py] KbnVideoDownloader: 后台视频检查线程结束')
            # 如果 kbn 之前未就绪（首次下载），在主线程中重新初始化看板娘动画
            # 注意：默认值必须为 False，防止 _kbn_ready 未赋值时误判为已就绪
            if not getattr(self, '_kbn_ready', False):
                log_info('[kanbanniang_mixin.py] KbnVideoDownloader: 检测到 kbn 首次下载完成，触发主线程重新初始化看板娘')
                QtCore.QTimer.singleShot(0, self._reinit_kbn_after_download)

        t = threading.Thread(target=_worker, name='KbnVideoDownloader', daemon=True)
        t.start()
        log_info('[kanbanniang_mixin.py] _start_kbn_video_downloader: 后台下载线程已启动')

    @staticmethod
    def _calc_file_md5(file_path):
        """计算文件 MD5（分块读取，支持大文件）"""
        h = hashlib.md5()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(8 * 1024 * 1024), b''):
                h.update(chunk)
        return h.hexdigest()

    @staticmethod
    def _download_file(url, local_path, timeout=60):
        """下载 url 到 local_path，成功返回 True；失败删除残留文件并返回 False。"""
        import urllib.request
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'WAWLauncher/1.0'})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                with open(local_path, 'wb') as f:
                    while True:
                        chunk = resp.read(1024 * 1024)
                        if not chunk:
                            break
                        f.write(chunk)
            return True
        except Exception as e:
            log_warning(f'[kanbanniang_mixin.py] _download_file: 下载失败 {url} - {e}')
            if os.path.exists(local_path):
                try:
                    os.remove(local_path)
                except Exception:
                    pass
            return False

    def _start_kbn_tips_downloader(self):
        """启动后台线程，下载看板娘小贴士文字文件及其中引用的图片。

        首次启动时 ./src/country/kanbanniang.txt 不存在，需从云端下载；
        txt 每行以 `#` 分隔小贴士文本与图片相对路径（如 ./image/kbn/tips/xxx.jpeg），
        图片同样需要下载，否则小贴士气泡无法正常展示。
        下载完成后在主线程重载文字数据，并视看板娘是否已显示决定是否立即弹出一条小贴士。
        """
        def _worker():
            try:
                tips_txt = self.paths.kbn_text
                txt_dir = os.path.dirname(tips_txt)
                if txt_dir:
                    os.makedirs(txt_dir, exist_ok=True)

                # 1. 文字文件不存在时下载
                if not os.path.exists(tips_txt):
                    url = self.paths.kbn_tips_url
                    log_info(f'[kanbanniang_mixin.py] KbnTipsDownloader: 小贴士文字文件不存在，开始下载: {url}')
                    if not self._download_file(url, tips_txt):
                        log_warning('[kanbanniang_mixin.py] KbnTipsDownloader: 小贴士文字文件下载失败')
                        return
                    log_info(f'[kanbanniang_mixin.py] KbnTipsDownloader: 小贴士文字文件下载完成: {tips_txt}')

                # 2. 解析文字文件，收集图片相对路径
                raw = self.read_file(tips_txt, single=False) or []
                image_paths = []
                for line in raw:
                    if '#' in line:
                        _img = line.split('#', 1)[1].strip()
                        if _img:
                            image_paths.append(_img)

                # 3. 下载缺失的图片
                base_url = self.paths.kbn_tips_image_base_url
                for img_path in image_paths:
                    local_path = os.path.normpath(img_path)
                    if os.path.exists(local_path):
                        continue
                    img_dir = os.path.dirname(local_path)
                    if img_dir:
                        os.makedirs(img_dir, exist_ok=True)
                    img_name = os.path.basename(local_path)
                    img_url = base_url + img_name
                    log_info(f'[kanbanniang_mixin.py] KbnTipsDownloader: 小贴士图片不存在，开始下载: {img_url}')
                    self._download_file(img_url, local_path)

                log_info('[kanbanniang_mixin.py] KbnTipsDownloader: 小贴士素材下载检查完成')
                # 4. 主线程重载文字并视情况显示小贴士
                QtCore.QTimer.singleShot(0, self._on_kbn_tips_downloaded)
            except Exception as e:
                log_error(f'[kanbanniang_mixin.py] KbnTipsDownloader: 下载线程异常 - {e}')

        t = threading.Thread(target=_worker, name='KbnTipsDownloader', daemon=True)
        t.start()
        log_info('[kanbanniang_mixin.py] _start_kbn_tips_downloader: 后台下载线程已启动')

    def _on_kbn_tips_downloaded(self):
        """小贴士素材下载完成后，在主线程重载文字数据并视情况弹出一条。"""
        try:
            raw = self.read_file(self.kbn_text_path, single=False)
            if raw:
                self.kbn_txt_data = [d.strip('\n') for d in raw if d.strip()]
                log_info(f'[kanbanniang_mixin.py] _on_kbn_tips_downloaded: 已加载看板娘文字数据，共 {len(self.kbn_txt_data)} 条')
            self._maybe_show_tips_after_ready()
        except Exception as e:
            log_error(f'[kanbanniang_mixin.py] _on_kbn_tips_downloaded: 回调异常 - {e}')

    def _maybe_show_tips_after_ready(self):
        """看板娘已显示且小贴士文字就绪时，若用户开启小贴士则立即弹出一条。"""
        if not self.tips_show:
            return
        if not self.kbn_txt_data:
            return
        if not getattr(self, '_kbn_ready', False):
            return
        label = getattr(self, 'kbn_label', None)
        if label is None or not label.isVisible():
            return
        if getattr(self, 'kbn_bubble', None) is None:
            return
        self._show_bubble()

    def _reinit_kbn_after_download(self):
        """kbn 视频首次下载完成后，在主线程中重新初始化看板娘动画（仅当之前未就绪时触发）"""
        log_info('[kanbanniang_mixin.py] _reinit_kbn_after_download: 开始重新初始化看板娘动画', force=True)
        kbn_base_dir = self.paths.kbn_base_dir
        if not os.path.exists(kbn_base_dir):
            log_warning('[kanbanniang_mixin.py] _reinit_kbn_after_download: kbn 目录仍不存在，跳过')
            return
        # 若 mix 数据尚未加载（首次安装后），先热加载，确保 allheros_info / mix95 / mix_cameo 就绪
        if self.rulesmd_value is None:
            log_info('[kanbanniang_mixin.py] _reinit_kbn_after_download: rulesmd_value 为空，尝试热加载 mix 数据')
            try:
                self._init_mix_data()
                log_info('[kanbanniang_mixin.py] _reinit_kbn_after_download: mix 数据热加载完成')
            except Exception as _me:
                log_error(f'[kanbanniang_mixin.py] _reinit_kbn_after_download: mix 数据热加载失败 - {_me}')
            # 热加载 mix 后必须重新注入 cameo_pal，否则 helpers 模块的全局 pal 仍是 None，
            # 会导致 get_shp_image 全部返回 None（头像渲染不出来）
            try:
                from launcher_lib.core.helpers import set_context as _set_ctx
                _cameo_pal = self.cameo_pal
                if _cameo_pal is not None:
                    _set_ctx(cameo_pal=_cameo_pal)
                    log_info('[kanbanniang_mixin.py] _reinit_kbn_after_download: cameo_pal 调色板已重新注入 helpers 模块', force=True)
                else:
                    log_warning('[kanbanniang_mixin.py] _reinit_kbn_after_download: cameo_pal 仍为空')
            except Exception as _pe:
                log_error(f'[kanbanniang_mixin.py] _reinit_kbn_after_download: 注入 cameo_pal 失败 - {_pe}')
        # 重置图片缓存
        self.kbn_image_paths = {'heros': {}}
        self.kbn_avatar_image_paths = {'heros': {}}
        self._kbn_ready = True
        # 重新加载当前选中的动画帧
        selected_type = self.kbn_selected[0]
        selected_hero = self.kbn_selected[2]
        selected_anim = self.kbn_selected[1]
        try:
            self._ensure_kbn_loaded(selected_type, selected_hero, selected_anim)
            _frames = self.kbn_image_paths.get(selected_type, {}).get(selected_hero, {}).get(selected_anim)
            if not _frames:  # 视频文件仍缺失（下载不完整）
                log_warning('[kanbanniang_mixin.py] _reinit_kbn_after_download: 帧数据仍为空（视频文件可能下载不完整），跳过重新初始化')
                self._kbn_ready = False
                return
            self.kbn_total_frames = len(_frames)
            self.kbn_path = _frames[0]
            self._pixmap_cache = []
            self._build_pixmap_cache()
            pixmap = self._pixmap_cache[0]
            if not pixmap.isNull():
                self.kbn_width = int(self.kbn_height * pixmap.width() / pixmap.height())
                self.kbn_label.setPixmap(pixmap)
                self.kbn_label.setGeometry(self.kbnx, self.kbny, self.kbn_width, self.kbn_height)
            # 看板娘 label 显示（初始化时因无图片未 show，下载完成后补充显示）
            if self.kbn_show and not self.kbn_label.isVisible():
                self.kbn_label.show()
            # 启动动画定时器
            if not self.kbn_timer.isActive():
                self.kbn_timer.start(160)
            # 解冻三个看板娘控制按钮
            self.ui.pushButton_60.setDisabled(False)
            self.ui.pushButton_61.setDisabled(False)
            self.ui.pushButton_62.setDisabled(False)
            log_info('[kanbanniang_mixin.py] _reinit_kbn_after_download: 已解冻看板娘控制按钮')
            # 重新加载文字数据（首次下载后文字文件才存在）
            if not self.kbn_txt_data:
                _raw = self.read_file(self.kbn_text_path, single=False)
                if _raw:
                    self.kbn_txt_data = [d.strip('\n') for d in _raw]
                    log_info(f'[kanbanniang_mixin.py] _reinit_kbn_after_download: 已加载看板娘文字数据，共 {len(self.kbn_txt_data)} 条')
            # 看板娘已显示，若小贴士素材也已就绪，则立即弹出一条（下载完成后无需重启即可看到）
            try:
                self._maybe_show_tips_after_ready()
            except Exception as _te:
                log_error(f'[kanbanniang_mixin.py] _reinit_kbn_after_download: 弹出小贴士失败 - {_te}')
            # 若风格选择卡片尚未建立（kbn_json 首次下载完成），现在补充创建
            if not getattr(self, '_kbn_style_cards_built', False):
                log_info('[kanbanniang_mixin.py] _reinit_kbn_after_download: 补充创建风格选择卡片')
                try:
                    self._rebuild_style_cards()
                except Exception as _ce:
                    log_error(f'[kanbanniang_mixin.py] _reinit_kbn_after_download: 重建风格卡片失败 - {_ce}')
            log_info('[kanbanniang_mixin.py] _reinit_kbn_after_download: 看板娘动画重新初始化完成', force=True)
        except Exception as e:
            log_error(f'[kanbanniang_mixin.py] _reinit_kbn_after_download: 重新初始化失败 - {e}')
            self._kbn_ready = False

    def _rebuild_style_cards(self):
        """在 kbn_json 首次下载完成后，补充创建风格选择界面的角色卡片（仅当初始化时 kbn_json 为空时调用）"""
        if not self.kbn_json:
            log_warning('[kanbanniang_mixin.py] _rebuild_style_cards: kbn_json 仍为空，跳过')
            return
        # 若 allheros_info 为空（首次安装后热加载场景），先补充加载 mix 数据
        if not self.allheros_info:
            log_info('[kanbanniang_mixin.py] _rebuild_style_cards: allheros_info 为空，尝试热加载 mix 数据')
            try:
                self._init_mix_data()
                log_info(f'[kanbanniang_mixin.py] _rebuild_style_cards: mix 热加载完成，allheros_info 共 {len(self.allheros_info) if self.allheros_info else 0} 条')
            except Exception as _me:
                log_error(f'[kanbanniang_mixin.py] _rebuild_style_cards: mix 热加载失败 - {_me}')
        # 热加载 mix 数据后，必须重新注入 cameo_pal 调色板到 helpers 模块的全局 pal；
        # 否则 get_shp_image 会因 pal is None 直接返回 None，导致头像全部无法渲染。
        # 首次启动时 set_context(cameo_pal=...) 在 mixfile 不存在分支下 pal 依然为 None。
        try:
            from launcher_lib.core.helpers import set_context as _set_ctx
            _cameo_pal = self.cameo_pal  # 触发懒加载（此时 ra2.mix / cache.mix 应已就绪）
            if _cameo_pal is not None:
                _set_ctx(cameo_pal=_cameo_pal)
                log_info('[kanbanniang_mixin.py] _rebuild_style_cards: cameo_pal 调色板已重新注入 helpers 模块', force=True)
            else:
                log_warning('[kanbanniang_mixin.py] _rebuild_style_cards: cameo_pal 仍为空，头像可能无法渲染')
        except Exception as _pe:
            log_error(f'[kanbanniang_mixin.py] _rebuild_style_cards: 注入 cameo_pal 失败 - {_pe}')
        # 调试日志：输出 allheros_info 的详细情况
        log_info(f'[kanbanniang_mixin.py] _rebuild_style_cards: [DEBUG] allheros_info 类型={type(self.allheros_info).__name__}, 长度={len(self.allheros_info) if self.allheros_info else 0}', force=True)
        log_info(f'[kanbanniang_mixin.py] _rebuild_style_cards: [DEBUG] rulesmd_value 是否为空={self.rulesmd_value is None}, csf_value 是否为空={getattr(self, "csf_value", None) is None}', force=True)
        if self.allheros_info:
            _sample_keys = list(self.allheros_info.keys())[:5]
            log_info(f'[kanbanniang_mixin.py] _rebuild_style_cards: [DEBUG] allheros_info 前5个key: {_sample_keys}', force=True)
            for _k in _sample_keys:
                _v = self.allheros_info.get(_k, {})
                log_info(f'[kanbanniang_mixin.py] _rebuild_style_cards: [DEBUG]   {_k} -> name={_v.get("name")!r}, cameo={_v.get("cameo")!r}', force=True)
        # 输出 kbn_json 里的英雄ID，方便对比
        _kbn_heroes = []
        for _t in self.kbn_types:
            if _t in self.kbn_json:
                _kbn_heroes.extend(list(self.kbn_json[_t].keys())[:5])
        log_info(f'[kanbanniang_mixin.py] _rebuild_style_cards: [DEBUG] kbn_json 前几个英雄ID: {_kbn_heroes}', force=True)
        # 检查 kbn_json 英雄ID 是否能在 allheros_info 中命中
        if self.allheros_info and _kbn_heroes:
            _hit = [h for h in _kbn_heroes if h in self.allheros_info]
            _miss = [h for h in _kbn_heroes if h not in self.allheros_info]
            log_info(f'[kanbanniang_mixin.py] _rebuild_style_cards: [DEBUG] 命中 allheros_info: {_hit}', force=True)
            log_info(f'[kanbanniang_mixin.py] _rebuild_style_cards: [DEBUG] 未命中 allheros_info: {_miss}', force=True)
        style_win = self.kanbanniang_style_window
        # 清空旧卡片（防止重复添加）
        style_win.hero_cards.clear()
        for kbn_type in self.kbn_types:
            layout = style_win.ui.heros_layout if kbn_type == 'heros' else style_win.ui.others_layout
            while layout.count():
                item = layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
        for kbn_type in self.kbn_types:
            for hero_name in self.kbn_json[kbn_type]:
                hero_lock_info = self.kbn_json[kbn_type][hero_name]
                card = HeroCard(kbn_type, hero_name)
                if (self.allheros_info and hero_name in self.allheros_info
                        and self.allheros_info[hero_name].get('name')):
                    card.name_label.setText(self.allheros_info[hero_name]['name'])
                # 头像：若缓存中没有，先从 mix 加载
                if hero_name not in self.kbn_avatar_image_paths.get(kbn_type, {}):
                    if (self.allheros_info and hero_name in self.allheros_info
                            and self.allheros_info[hero_name].get('cameo')):
                        try:
                            iconname = self.allheros_info[hero_name]['cameo']
                            _img = get_shp_image(
                                self.mix95, iconname, self.mix_cameo, self.mix_cameomd
                            )
                            if _img is not None:
                                self.kbn_avatar_image_paths[kbn_type][hero_name] = _img
                        except Exception as _e:
                            log_warning(f'[kanbanniang_mixin.py] _rebuild_style_cards: 加载头像失败 - {hero_name}: {_e}')
                if hero_name in self.kbn_avatar_image_paths.get(kbn_type, {}):
                    pngdata = self.kbn_avatar_image_paths[kbn_type][hero_name]
                    if pngdata is not None:
                        h, w, ch = pngdata.shape
                        avatar_pixmap = QtGui.QPixmap.fromImage(
                            QtGui.QImage(pngdata.data, w, h, ch * w, QtGui.QImage.Format_RGB888)
                        )
                        avatar_pixmap = avatar_pixmap.scaled(
                            56, 56, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation
                        )
                        card.setAvatar(avatar_pixmap)
                # 动画选项
                animate_num = 1
                for animation_key in hero_lock_info:
                    lock_info = hero_lock_info[animation_key]
                    is_unlocked = self._is_animation_unlocked(kbn_type, hero_name, animation_key, lock_info)
                    if not is_unlocked:
                        lock_text = self._get_lock_desc(lock_info)
                        card.addAnimation(animation_key, f"动画{animate_num}", locked=True, lock_text=lock_text)
                    else:
                        card.addAnimation(animation_key, f"动画{animate_num}", locked=False)
                    animate_num += 1
                card.animationClicked.connect(self.kanbanniang_style_select)
                card.animationDoubleClicked.connect(self.kanbanniang_style_window.animationDoubleClicked.emit)
                if kbn_type == 'heros':
                    style_win.ui.heros_layout.addWidget(card)
                else:
                    style_win.ui.others_layout.addWidget(card)
                style_win.hero_cards[(kbn_type, hero_name)] = card
        # 高亮当前选中
        sel_card = style_win.get_card(self.kbn_selected[0], self.kbn_selected[2])
        if sel_card:
            sel_card.setAnimSelected(self.kbn_selected[1])
            sel_card.setActive(True)
            sel_card.setExpanded(True)
        self._kbn_style_cards_built = True
        log_info('[kanbanniang_mixin.py] _rebuild_style_cards: 风格选择卡片重建完成')

    def _init_kanbanniang(self):
        """初始化看板娘系统（图片、气泡、定时器等）"""
        log_info('[kanbanniang_mixin.py] KanbanniangMixin._init_kanbanniang: 开始初始化看板娘系统', force=True)

        # 读取所有类型的看板娘
        self.kbn_types = ['heros']
        self.kbn_image_paths = {'heros': {}}
        self.kbn_avatar_image_paths = {'heros': {}}

        # 尝试从远程下载最新的 JSON 配置（失败时使用本地缓存）
        self._download_kbn_json()

        # 看板娘鼠标右键功能
        self.kbn_json_path = self.paths.kbn_json
        if os.path.exists(self.kbn_json_path):
            log_info('[kanbanniang_mixin.py] KanbanniangMixin._init_kanbanniang: 读取看板娘JSON配置')
            with open(self.kbn_json_path, 'r', encoding='utf-8') as f:
                self.kbn_json = json.load(f)
            log_info(f'[kanbanniang_mixin.py] KanbanniangMixin._init_kanbanniang: 已加载{len(self.kbn_json)}个看板娘类型')
            # 后台异步清理 kbn_unlocked 中的废弃条目，不阻塞主线程
            _kbn_json_snapshot = self.kbn_json
            _user_config_ref = self.user_config
            def _cleanup_stale_unlocked():
                _user_config_ref.cleanup_kbn_unlocked(_kbn_json_snapshot)
            threading.Thread(target=_cleanup_stale_unlocked, daemon=True).start()
        else:
            log_error('[kanbanniang_mixin.py] KanbanniangMixin._init_kanbanniang: 看板娘JSON文件不存在')
            self.kbn_json = None
        
        # 同步战绩统计到 user_config（用于解锁条件判断）
        self._sync_battle_stats()

        # 懒加载模式：只加载当前选中的看板娘，其余在切换时按需加载
        # 先从统一配置中读取选中信息
        self.kbn_lst_path = self.paths.kbn_lst  # 保留兼容引用
        self.kbn_selected = self.user_config.get_kbn_selected()
        self.kbn_show = self.user_config.get('kbn_show', 1)
        self.tips_show = self.user_config.get('tips_show', 1)
        self.kbn_windowset = self.user_config.get('kbn_windowset', 1)

        # 只加载当前选中的看板娘动画帧和头像（其余懒加载）
        selected_type = self.kbn_selected[0]
        selected_hero = self.kbn_selected[2]
        selected_anim = self.kbn_selected[1]

        # ---- 验证旧版 kbn.lst 数据是否在新版中有效 ----
        # 如果 kbn_json 不存在则跳过验证（网络未下载时容错）
        _kbn_valid = True
        if self.kbn_json is not None:
            try:
                if selected_type not in self.kbn_json:
                    log_warning(f'[kanbanniang_mixin.py] _init_kanbanniang: kbn_type "{selected_type}" 在新版中不存在，将重置为默认值')
                    _kbn_valid = False
                elif selected_hero not in self.kbn_json[selected_type]:
                    log_warning(f'[kanbanniang_mixin.py] _init_kanbanniang: kbn_hero "{selected_hero}" 在新版中不存在，将重置为默认值')
                    _kbn_valid = False
                elif selected_anim not in self.kbn_json[selected_type][selected_hero]:
                    log_warning(f'[kanbanniang_mixin.py] _init_kanbanniang: kbn_animation "{selected_anim}" 在新版中不存在，将重置为默认值')
                    _kbn_valid = False
                elif selected_hero not in self.allheros_info:
                    log_warning(f'[kanbanniang_mixin.py] _init_kanbanniang: kbn_hero "{selected_hero}" 在 allheros_info 中不存在，将重置为默认值')
                    _kbn_valid = False
            except Exception as _e:
                log_error(f'[kanbanniang_mixin.py] _init_kanbanniang: 验证看板娘配置时出错 - {_e}，将重置为默认值')
                _kbn_valid = False

        if not _kbn_valid:
            # 删除旧的 kbn.lst 文件
            kbn_lst_file = self.paths.kbn_lst
            if os.path.exists(kbn_lst_file):
                try:
                    os.remove(kbn_lst_file)
                    log_info(f'[kanbanniang_mixin.py] _init_kanbanniang: 已删除无效的旧版 kbn.lst: {kbn_lst_file}')
                except Exception as _e:
                    log_error(f'[kanbanniang_mixin.py] _init_kanbanniang: 删除 kbn.lst 失败 - {_e}')
            # 重置 user_config 中的看板娘配置为默认值
            self.user_config.set('kbn_type', 'heros')
            self.user_config.set('kbn_animation', 'AgAABTUe7oR5ZJUQ7WRMdJYF6pDkc3BO')
            self.user_config.set('kbn_hero', 'tany')
            self.user_config.save_if_dirty()
            # 重新读取
            self.kbn_selected = self.user_config.get_kbn_selected()
            selected_type = self.kbn_selected[0]
            selected_hero = self.kbn_selected[2]
            selected_anim = self.kbn_selected[1]
            log_info(f'[kanbanniang_mixin.py] _init_kanbanniang: 已重置看板娘配置为默认值: {self.kbn_selected}')

        # 检查 kbn 目录是否存在（首次下载前可能不存在）
        kbn_base_dir = self.paths.kbn_base_dir
        self._kbn_ready = os.path.exists(kbn_base_dir)
        if not self._kbn_ready:
            log_warning(f'[kanbanniang_mixin.py] _init_kanbanniang: kbn 目录不存在 ({kbn_base_dir})，看板娘动画暂不可用，等待首次下载完成')

        if self._kbn_ready:
            self._ensure_kbn_loaded(selected_type, selected_hero, selected_anim)
        # 头像懒加载：不在初始化时全量预加载，在风格选择界面打开时按需加载
        # （_ensure_kbn_loaded 已包含当前选中英雄的头像加载逻辑）

        # 读取看板娘文字内容
        self.kbn_text_path = self.paths.kbn_text
        _raw_kbn_txt = self.read_file(self.kbn_text_path, single=False)
        if _raw_kbn_txt is None:
            log_warning(f'[kanbanniang_mixin.py] _init_kanbanniang: 看板娘文字文件不存在或读取失败 ({self.kbn_text_path})，使用空列表')
            _raw_kbn_txt = []
        self.kbn_txt_data = [d.strip('\n') for d in _raw_kbn_txt]

        # 设置看板娘（kbn_lst已在上方懒加载阶段读取完毕）
        self.kbn_temp_selected = self.kbn_selected.copy()
        self.kbn_hero_name = self.kbn_selected[2]
        self.kbn_hero_index = self.kbn_selected[1]
        self.current_kbn_index = 0 # 当前的帧索引 从0开始播放
        self.mouse_start_type = Qt.NoButton

        self.kbn_scale_factor = 1.5
        if not self.kbn_windowset:
            self.kbn_scale_factor = self.available_height * 2 / 3 / 450
        self.kbn_height = int(self.kbn_scale_factor * 450)
        self.kbn_width = int(self.kbn_scale_factor * 1.5)

        if self._kbn_ready:
            _frames = self.kbn_image_paths.get(self.kbn_selected[0], {}).get(self.kbn_hero_name, {}).get(self.kbn_hero_index)
            if _frames:  # 帧数据正常
                self.kbn_total_frames = len(_frames)
                self.kbn_path = _frames[self.current_kbn_index]
            else:  # 视频文件缺失（目录存在但mp4未下载完）
                log_warning('[kanbanniang_mixin.py] _init_kanbanniang: 帧数据为空（视频文件缺失），降级为未就绪状态')
                self._kbn_ready = False
                self.kbn_total_frames = 1
                self.kbn_path = None
            # 预构建 QPixmap 缓存（一次性转换，后续直接使用缓存）
            self._pixmap_cache = []
            self._build_pixmap_cache()
            # 直接使用缓存中的第一帧，避免重复创建 pixmap
            pixmap = self._pixmap_cache[0]
            if not pixmap.isNull():
                self.kbn_width = int(self.kbn_height * pixmap.width() / pixmap.height())
        else:
            # kbn 目录不存在时，使用空 pixmap 占位，动画定时器不启动
            self.kbn_total_frames = 1
            self.kbn_path = None
            self._pixmap_cache = [QtGui.QPixmap()]
            pixmap = QtGui.QPixmap()

        self.kbn_label = QtWidgets.QLabel(self)
        if self.kbn_windowset:
            self.kbny = self.size().height() - self.kbn_height
        else:
            self.kbn_label.setAttribute(Qt.WA_TranslucentBackground)
            self.kbn_label.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool)
            self.kbny = self.available_height - self.kbn_height
        self.kbnx = 0
        
        self.kbn_label.setText("")
        if not pixmap.isNull():
            self.kbn_label.setPixmap(pixmap)
        self.kbn_label.setScaledContents(True)
        self.kbn_label.setObjectName("kbn_label")
        self.kbn_label.raise_()
        self.kbn_label.setGeometry(self.kbnx, self.kbny, self.kbn_width, self.kbn_height)
        self._init_kbn_hover_hint()
        self.kbn_label.setMouseTracking(True)
        self.kbn_label.mousePressEvent = self.kanbanniang_start_position
        self.kbn_label.mouseMoveEvent = self._kanbanniang_mouse_move
        self.kbn_label.enterEvent = self._show_kbn_hover_hint
        self.kbn_label.leaveEvent = self._hide_kbn_hover_hint
        self.kbn_label.wheelEvent = self.kanbanniang_wheel
        # self.kbn_label.mouseDoubleClickEvent = self._on_kbn_double_click  # 暂时注释
        if not self.kbn_windowset:
            self.kbn_label.show()

        self.kbn_timer = QtCore.QTimer(self)
        self.kbn_timer.timeout.connect(self.change_kbn_image)
        if self._kbn_ready:
            self.kbn_timer.start(160)  # 约6.25FPS的帧动画
        # kbn 未就绪时不启动动画定时器，等待下载完成后重新初始化

        if not self.kbn_show:
            self.kbn_label.close()
            self.kbn_timer.stop()  # 看板娘关闭时不需要跑动画定时器
            self.ui.pushButton_60.setText(_translate("MainWindow", "开启看板娘"))

        # 设置看板娘气泡控件（自绘圆角矩形 + 三角尾巴 + 淡入淡出动画）
        self.kbn_bubble = BubbleWidget(self, self.kbn_windowset)
        self.kbn_bubble.hide()  # 一开始默认隐藏

        if not self.tips_show:
            self.ui.pushButton_61.setText(_translate("MainWindow", "打开小贴士"))

        # 初始化看板娘显示模式按钮文本
        if self.kbn_windowset:
            self.ui.pushButton_62.setText(_translate("MainWindow", "桌面模式"))
        else:
            self.ui.pushButton_62.setText(_translate("MainWindow", "窗口内模式"))

        # kbn 未就绪时冻结三个看板娘控制按钮，等待下载完成后解冻
        if not self._kbn_ready:
            self.ui.pushButton_60.setDisabled(True)
            self.ui.pushButton_61.setDisabled(True)
            self.ui.pushButton_62.setDisabled(True)
            # 未就绪时默认是窗口内模式，按钮应显示

        # 设置气泡的显示倒计时（超时后淡出隐藏）
        self.timer = QtCore.QTimer(self)
        self.timer.setInterval(5000)  # 设置定时器为5秒
        self.timer.timeout.connect(self.kbn_bubble.hideBubble)  # 定时器超时则淡出气泡

        # 设置气泡和气泡尾巴的弹出间隔
        self.timer2 = QtCore.QTimer(self)
        self.timer2.setInterval(KBN_TIPS_INTERVAL_MS)
        self.timer2.timeout.connect(self.kanbanniang_qipao_eject)

        # 刚开启启动器时的短暂时延，控制timer2的启动
        self.timer3 = QtCore.QTimer(self)
        self.timer3.setSingleShot(True)  # 只触发一次即可
        self.timer3.setInterval(1000)  # 1秒后启动气泡定时弹出
        self.timer3.timeout.connect(self.kanbanniang_start_timer)
        self.timer3.start()

        t = datetime.date.today()
        year = t.year
        month = t.month
        day = t.day
        # sign_in_days 以云端为权威，本地 user_config 仅作缓存（打开个人中心时会从云端覆盖）
        # have_signed 按用户码区分存储，避免多用户码之间互相污染
        _uc_init = self.user_config.get('user_code', '') or ''
        _hs_key = f'have_signed_{_uc_init}' if _uc_init else 'have_signed'
        _hs_val = self.user_config.get(_hs_key, '')
        if _hs_val:
            self.have_signed = _hs_val
        else:
            self.have_signed = f'{year} {month} {day} 0'
        # sign_in_days 先用 user_config 缓存值（云端拉取前的临时值），打开个人中心时会被云端覆盖
        self.sign_in_days = self.user_config.get('sign_in_days', 0)
        self.kanbanniang_rightkey_list_init()
        self.kbn_frame.hide()
        self.kbn_pushButton_2.clicked.connect(self._open_character_select)
        self.kbn_pushButton_5.clicked.connect(self.kanbanniang_close)
        # 个人中心/WAW数据库/WAW总体数据已迁移至主界面指挥中心，不再连接
        # 个人中心的信号连接延迟到首次打开时执行（懒加载兼容）
        self._record_system_signal_connected = False

        # 启动后台线程，检查并下载缺失/损坏的看板娘视频文件
        self._start_kbn_video_downloader()

        # 启动后台线程，检查并下载小贴士文字文件及图片（首次启动时不存在）
        self._start_kbn_tips_downloader()

    def update_basefile(self):
        # 只保存今日签到状态到 user_config（签到天数由云端管理，不再写本地）
        # 按用户码区分存储，避免多用户码之间互相污染
        _uc = self.user_config.get('user_code', '') or ''
        _key = f'have_signed_{_uc}' if _uc else 'have_signed'
        self.user_config.set(_key, self.have_signed)
        self.user_config.save()
