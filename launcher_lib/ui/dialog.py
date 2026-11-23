from PyQt5.QtCore import Qt
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtWidgets import QDialog
import math

from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale

def set_context_dialog(window_obj=None, scale_factor=None):
    """Set module-level context objects used by helper functions."""
    global window, SCALE_FACTOR
    if window_obj is not None:
        window = window_obj
    if scale_factor is not None:
        SCALE_FACTOR = scale_factor


class BubbleWidget(QtWidgets.QWidget):
    """自绘气泡控件：圆角矩形 + 三角尾巴 + 淡入淡出动画，替代原来的 QLabel + OverlayWidget 组合"""

    def __init__(self, parent=None, windowset=True):
        super().__init__(parent)
        self._windowset = windowset

        if not self._windowset:
            self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool)
            self.setAttribute(Qt.WA_TranslucentBackground)

        # ---------- 外观参数 ----------
        self._bg_color = QtGui.QColor('#fcfcfd')
        self._text_color = QtGui.QColor('#2f3640')
        self._border_color = QtGui.QColor('#aeb5bf')
        self._border_width = 1
        self._radius = 14
        self._padding = 12
        self._tail_size = 14          # 三角尾巴的宽度
        self._tail_on_right = False   # 尾巴朝向：False=朝左（看板娘在左边），True=朝右

        # ---------- 文字 ----------
        self._text = ''
        self._font = QtGui.QFont('微软雅黑', 13)
        self._metrics = None
        self._container_size = None
        self._content_scale = 1.0
        self._image_path = None       # 可选的图片路径
        self._cached_doc = None       # 缓存的 QTextDocument，避免 paintEvent 中重复创建
        self._cached_path = None      # 缓存的气泡绘制路径，避免 paintEvent 中重复计算
        self._cached_path_size = (0, 0)  # 缓存路径对应的控件尺寸
        self._cached_tail_dir = None  # 缓存路径对应的尾巴方向

        # ---------- 淡入淡出动画 ----------
        self.setWindowOpacity(0.0) if not self._windowset else None
        self._opacity = 0.0
        self._fade_in_anim = QtCore.QPropertyAnimation(self, b"bubbleOpacity")
        self._fade_in_anim.setDuration(300)
        self._fade_in_anim.setStartValue(0.0)
        self._fade_in_anim.setEndValue(1.0)
        self._fade_in_anim.setEasingCurve(QtCore.QEasingCurve.OutCubic)

        self._fade_out_anim = QtCore.QPropertyAnimation(self, b"bubbleOpacity")
        self._fade_out_anim.setDuration(200)
        self._fade_out_anim.setStartValue(1.0)
        self._fade_out_anim.setEndValue(0.0)
        self._fade_out_anim.setEasingCurve(QtCore.QEasingCurve.InCubic)
        self._fade_out_anim.finished.connect(self._on_fade_out_done)

        self._visible_flag = False  # 逻辑可见状态
        if parent is not None:
            parent.installEventFilter(self)

    def eventFilter(self, watched, event):
        if (watched is self.parentWidget() and self.isVisible()
                and event.type() in (QtCore.QEvent.Move, QtCore.QEvent.Resize)):
            self._refresh_visual_metrics()
            self._container_size = (watched.width(), watched.height()) if self._windowset else None
            self._recalc_size()
            if self._windowset:
                self.move(max(0, min(self.x(), watched.width() - self.width())),
                          max(0, min(self.y(), watched.height() - self.height())))
        return super().eventFilter(watched, event)

    # ---- Qt 自定义属性，用于 QPropertyAnimation ----
    def _get_bubble_opacity(self):
        return self._opacity

    def _set_bubble_opacity(self, val):
        self._opacity = val
        if not self._windowset:
            self.setWindowOpacity(val)
        self.update()

    bubbleOpacity = QtCore.pyqtProperty(float, _get_bubble_opacity, _set_bubble_opacity)

    # ---- 公开接口 ----

    def setText(self, text, image_path=None):
        """设置气泡文字（支持富文本），可选附带图片"""
        self._text = text
        self._image_path = image_path
        self._cached_doc = None
        self._refresh_visual_metrics()
        self._recalc_size()
        self.update()

    def showBubble(self, kbnx, kbny, kbn_width, kbn_height, container_width, container_height):
        """在看板娘旁边显示气泡，自动计算位置和尾巴方向
        
        参数:
            kbnx, kbny: 看板娘左上角坐标
            kbn_width, kbn_height: 看板娘尺寸
            container_width, container_height: 容器（窗口或屏幕）尺寸
        """
        self._container_size = (container_width, container_height)
        self._refresh_visual_metrics()
        self._recalc_size()
        bw, bh = self.width(), self.height()

        # 默认气泡在看板娘右侧
        bx = kbnx + kbn_width
        self._tail_on_right = False  # 尾巴朝左指向看板娘

        # 如果右侧放不下，放到左侧
        if bx + bw > container_width:
            bx = kbnx - bw
            self._tail_on_right = True  # 尾巴朝右指向看板娘

        # 垂直位置：对齐看板娘上部 1/8 处
        by = int(kbny + kbn_height / 8)
        # 如果超出下边界
        if by + bh > container_height:
            by = int(container_height - bh - 10)

        bx = max(0, min(bx, container_width - bw))
        by = max(0, min(by, container_height - bh))
        self.move(int(bx), int(by))
        self._visible_flag = True

        # 停止可能正在进行的动画
        self._fade_out_anim.stop()
        self._fade_in_anim.stop()

        self.show()
        self.raise_()
        self._fade_in_anim.setStartValue(self._opacity)
        self._fade_in_anim.setEndValue(1.0)
        self._fade_in_anim.start()

    def hideBubble(self):
        """淡出隐藏气泡"""
        if not self._visible_flag:
            return
        self._visible_flag = False
        self._fade_in_anim.stop()
        self._fade_out_anim.stop()
        self._fade_out_anim.setStartValue(self._opacity)
        self._fade_out_anim.setEndValue(0.0)
        self._fade_out_anim.start()

    def closeBubble(self):
        """立即关闭气泡（无动画）"""
        self._visible_flag = False
        self._fade_in_anim.stop()
        self._fade_out_anim.stop()
        self._opacity = 0.0
        self.hide()

    def isVisibleBubble(self):
        """返回气泡的逻辑可见状态"""
        return self._visible_flag

    # ---- 内部方法 ----

    def _refresh_visual_metrics(self):
        owner = self.parentWidget() if self._windowset else self
        screen = owner.screen() if owner is not None else self.screen()
        if screen is not None:
            height = screen.availableGeometry().height()
            if self._windowset and owner is not None:
                height = min(height, owner.height())
            self.apply_visual_metrics(ThemeMetrics(VisualScale(
                height, self.logicalDpiY(),
                screen.devicePixelRatio())))

    def apply_visual_metrics(self, metrics):
        if self._metrics == metrics and self._cached_doc is not None:
            return
        self._metrics = metrics
        for name, baseline in (('_border_width', 1), ('_radius', 14),
                               ('_padding', 12), ('_tail_size', 14)):
            setattr(self, name, metrics.scaled_size(baseline))
        self._font.setPointSizeF(metrics.scaled_font(13))
        self._cached_doc = None
        self._cached_path = None
        self._recalc_size()
        self.update()

    def _build_document(self):
        metrics = self._metrics or ThemeMetrics(VisualScale(1600 / 1.5))
        doc = QtGui.QTextDocument()
        doc.setDefaultFont(self._font)
        doc.setHtml(self._text)
        # Always transform the original HTML, including explicit rich-text sizes.
        block = doc.begin()
        while block.isValid():
            iterator = block.begin()
            while not iterator.atEnd():
                fragment = iterator.fragment()
                if fragment.isValid():
                    fmt = fragment.charFormat()
                    if fmt.isImageFormat():
                        fmt = fmt.toImageFormat()
                        image = doc.resource(QtGui.QTextDocument.ImageResource,
                                             QtCore.QUrl(fmt.name()))
                        if image is None or not hasattr(image, 'width'):
                            url = QtCore.QUrl(fmt.name())
                            image = QtGui.QImage(url.toLocalFile() if url.isLocalFile()
                                                 else fmt.name())
                            if not image.isNull():
                                doc.addResource(QtGui.QTextDocument.ImageResource,
                                                url, image)
                        width, height = fmt.width(), fmt.height()
                        if image is not None and hasattr(image, 'width'):
                            width = width or image.width()
                            height = height or image.height()
                        if width > 0 and height > 0:
                            factor = min(metrics.scale.scale_factor * 0.8,
                                         metrics.scaled_size(240) / width)
                            fmt.setWidth(width * factor)
                            fmt.setHeight(height * factor)
                    elif fmt.fontPointSize() > 0:
                        fmt.setFontPointSize(metrics.scaled_font(fmt.fontPointSize() * 0.85))
                    cursor = QtGui.QTextCursor(doc)
                    cursor.setPosition(fragment.position())
                    cursor.setPosition(fragment.position() + fragment.length(),
                                       QtGui.QTextCursor.KeepAnchor)
                    cursor.setCharFormat(fmt)
                iterator += 1
            block = block.next()
        doc.setDocumentMargin(metrics.scaled_spacing(4))
        doc.setTextWidth(metrics.scaled_size(260))
        return doc

    def _recalc_size(self):
        """根据文字内容重新计算控件大小"""
        doc = self._cached_doc
        if doc is None:
            doc = self._build_document()
            self._cached_doc = doc

        text_w = math.ceil(doc.idealWidth())
        text_h = math.ceil(doc.size().height())
        self._content_scale = 1.0
        if self._container_size:
            cw, ch = self._container_size
            extra_w = self._padding * 2 + self._tail_size + self._border_width * 2
            extra_h = self._padding * 2 + self._border_width * 2
            self._content_scale = min(1.0,
                max(1, int(cw * 0.7) - extra_w) / max(1, text_w),
                max(1, int(ch * 0.7) - extra_h) / max(1, text_h))
            text_w = math.ceil(text_w * self._content_scale)
            text_h = math.ceil(text_h * self._content_scale)

        # 加上内边距和尾巴空间
        total_w = text_w + self._padding * 2 + self._tail_size + self._border_width * 2
        total_h = text_h + self._padding * 2 + self._border_width * 2

        self.setFixedSize(int(total_w), int(total_h))

    def _build_bubble_path(self, w, h):
        """Draw the body and curved tail as one continuous outline."""
        tail = self._tail_size
        bw = self._border_width

        # 计算气泡矩形区域（为尾巴留出空间）
        if self._tail_on_right:
            rect = QtCore.QRectF(bw, bw, w - tail - bw * 2, h - bw * 2)
        else:
            rect = QtCore.QRectF(tail + bw, bw, w - tail - bw * 2, h - bw * 2)

        # Build the left-facing outline once, then mirror it for the other side.
        left, right, top, bottom = tail + bw, w - bw, bw, h - bw
        r = min(self._radius, (right - left) / 2, (bottom - top) / 4)
        cy = (top + bottom) / 2
        half_tail = min(tail * 0.7, (bottom - top - 2 * r) / 2)
        path = QtGui.QPainterPath()
        path.moveTo(left + r, top)
        path.lineTo(right - r, top)
        path.quadTo(right, top, right, top + r)
        path.lineTo(right, bottom - r)
        path.quadTo(right, bottom, right - r, bottom)
        path.lineTo(left + r, bottom)
        path.quadTo(left, bottom, left, bottom - r)
        path.lineTo(left, cy + half_tail)
        path.cubicTo(left, cy + half_tail * 0.35,
                     left - tail * 0.55, cy + half_tail * 0.5,
                     left - tail, cy + half_tail * 0.25)
        path.cubicTo(left - tail * 0.4, cy,
                     left, cy - half_tail * 0.35, left, cy - half_tail)
        path.lineTo(left, top + r)
        path.quadTo(left, top, left + r, top)
        path.closeSubpath()
        if self._tail_on_right:
            transform = QtGui.QTransform(-1, 0, 0, 1, w, 0)
            path = transform.map(path)
        combined = path

        self._cached_path = combined
        self._cached_path_rect = rect
        self._cached_path_size = (w, h)
        self._cached_tail_dir = self._tail_on_right
        return combined, rect

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)

        if self._windowset:
            painter.setOpacity(self._opacity)

        w, h = self.width(), self.height()

        # 使用缓存的路径（仅在尺寸或尾巴方向变化时重建）
        if (self._cached_path is None
                or self._cached_path_size != (w, h)
                or self._cached_tail_dir != self._tail_on_right):
            path, rect = self._build_bubble_path(w, h)
        else:
            path = self._cached_path
            rect = self._cached_path_rect

        # 填充背景
        painter.setBrush(QtGui.QBrush(self._bg_color))
        pen = QtGui.QPen(self._border_color, self._border_width)
        pen.setJoinStyle(Qt.RoundJoin)
        painter.setPen(pen)
        painter.drawPath(path)

        # ---------- 绘制文字（使用缓存的 QTextDocument）----------
        text_rect = rect.adjusted(self._padding, self._padding, -self._padding, -self._padding)
        doc = self._cached_doc
        if doc is not None:
            painter.translate(text_rect.topLeft())
            painter.scale(self._content_scale, self._content_scale)
            doc.drawContents(painter)

        painter.end()

    def _on_fade_out_done(self):
        """淡出动画完成后真正隐藏"""
        if not self._visible_flag:
            self.hide()


class ResolutionSetting(QDialog):
    def __init__(self):
        from launcher_lib.ui import resolution_setting
        super().__init__()
        self.ui = resolution_setting.Ui_Dialog()
        self.ui.setupUi(self)
        self.ui.label_2.setAttribute(
            QtCore.Qt.WA_TransparentForMouseEvents)  # 没啥用
        # self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)



class KanbanniangStyle(QDialog):
    """看板娘风格选择窗口 — 卡片式可折叠角色选择器"""

    # 双击动画按钮信号
    animationDoubleClicked = QtCore.pyqtSignal(str, str, str)

    def __init__(self, embedded_page=None):
        from launcher_lib.ui import kanbanniang_style
        super().__init__()
        self._embedded_page = embedded_page
        self.ui = kanbanniang_style.Ui_Dialog()
        self.ui.setupUi(self)

        # 角色卡片引用字典: {(kbn_type, hero_name): HeroCard}
        self.hero_cards = {}

        self.ui.pushButton.clicked.connect(self.ok_function)
        self.ui.pushButton_3.clicked.connect(self.no_function)

        # 回车 = OK
        self.ui.pushButton.setDefault(True)

        # 连接双击信号
        self.animationDoubleClicked.connect(self.on_animation_double_clicked)

    def eventFilter(self, obj, event):
        # 移除错误的鼠标点击事件处理，避免点击任何地方都触发ok_function
        # 只处理特定的事件类型，而不是所有鼠标点击
        return super().eventFilter(obj, event)

    def get_card(self, kbn_type, hero_name):
        """获取指定角色的卡片控件"""
        return self.hero_cards.get((kbn_type, hero_name))

    def on_animation_clicked(self, kbn_type, hero_name, animation_key):
        """动画按钮被点击时的回调（由 kanbanniang_mixin 连接）"""
        # 由 mixin 中的 kanbanniang_style_select 处理
        pass

    def on_animation_double_clicked(self, kbn_type, hero_name, animation_key):
        """动画按钮双击事件：自动应用并关闭窗口"""
        # 更新临时选中状态
        window.kbn_temp_selected = [kbn_type, animation_key, hero_name]
        # 直接应用更改并关闭窗口
        self.ok_function()

    # =========================
    # OK
    # =========================
    def ok_function(self):
        # ---- 重入锁：防止用户疯狂双击/快速切换时，ok_function 被并行多次调用 ----
        # 双击事件与"单击后按确定"最终都会走到这里，所以只需在此处加一道锁即可覆盖两条路径。
        if getattr(window, '_kbn_switching', False):
            return
        window._kbn_switching = True

        selection = window.kbn_temp_selected.copy()
        selection[1] = 'idle_breath'
        self.ui.pushButton.setEnabled(False)
        self.ui.pushButton.setText('正在加载…')
        self._leave_selector()
        window.kbn_label.setToolTip('正在加载看板娘动画包…')

        def finished(success):
            try:
                if success:
                    self._leave_selector()
                    window.kbn_frame.hide()
                    window.user_config.set_kbn_selected(
                        selection[0], selection[1], selection[2])
                    window.user_config.save()
            finally:
                window._kbn_switching = False
                self.ui.pushButton.setEnabled(True)
                self.ui.pushButton.setText('确定')
                window.kbn_label.setToolTip('' if success else '动画包加载失败，已尝试回退待机动画，请检查日志')

        # Continue displaying the old animation while the new one decodes.
        try:
            window._request_kbn_animation(selection, finished)
        except Exception:
            window._kbn_switching = False
            self.ui.pushButton.setEnabled(True)
            self.ui.pushButton.setText('确定')
            raise

    # =========================
    # Cancel
    # =========================
    def no_function(self):
        if getattr(window, '_kbn_switching', False):
            window._kbn_load_generation += 1
            window._kbn_frames_loading = False
            window._kbn_switching = False
        window.kbn_frame.hide()
        self._leave_selector()
        window.kbn_temp_selected = window.kbn_selected.copy()
        # 恢复 UI 选中状态到实际选中的看板娘
        self._restore_selection()

    def _leave_selector(self):
        if self._embedded_page is not None:
            self._embedded_page.hide()
            window._main_stack.setCurrentIndex(0)
        else:
            self.hide()

    # =========================
    # 回车 / ESC
    # =========================
    def keyPressEvent(self, event):

        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.ok_function()
            return

        if event.key() == Qt.Key_Escape:
            self.no_function()
            return

        super().keyPressEvent(event)

    # =========================
    # 关闭事件
    # =========================
    def closeEvent(self, event):
        if self._embedded_page is not None:
            event.ignore()
            self._leave_selector()
            return
        if getattr(window, 'kbn_temp_selected', None) == getattr(window, 'kbn_selected', None):
            return
        # 恢复 UI 选中状态
        self._restore_selection()
        window.kbn_temp_selected = window.kbn_selected.copy()

    def _restore_selection(self):
        """恢复 UI 到实际选中的看板娘状态"""
        # 清除临时选中的卡片高亮
        old_key = (window.kbn_temp_selected[0], window.kbn_temp_selected[2])
        old_card = self.hero_cards.get(old_key)
        if old_card:
            old_card.clearSelection()
            old_card.setActive(False)

        # 恢复实际选中的卡片高亮
        sel_key = (window.kbn_selected[0], window.kbn_selected[2])
        sel_card = self.hero_cards.get(sel_key)
        if sel_card:
            sel_card.setAnimSelected(window.kbn_selected[1])
            sel_card.setActive(True)
