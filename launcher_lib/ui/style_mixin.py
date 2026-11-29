# -*- coding: utf-8 -*-
"""UI主题/样式切换 Mixin

包含 style_change、style_change_single、style_change_ui_show 等方法。
注意：此文件较大，因为 style_change 方法本身包含大量 UI 状态分支逻辑。
"""
import os
import random
import logging

from PyQt5 import QtCore
try:
    from PyQt5 import QtMultimedia
except ImportError:
    QtMultimedia = None
from PyQt5.QtCore import QUrl

from launcher_lib.styles.style import (
    _translate,
    style_change_ui_show_style,
    style_change_single_button_style,
    style_change_single_button_50_style,
    style_change_single_frame_2_style,
    style_change_single_frame_3_style,
    style_change_single_tabWidget_style,
    style_change_single_tabWidget_3_style,
    style_change_single_update_window_tabWidget_style,
    style_change_single_update_window_button_style,
    style_change_ui_state_0_button_style,
    style_change_ui_state_0_button_50_style,
    style_change_ui_state_1_button_style,
    style_change_ui_state_1_button_50_style,
    style_change_ui_state_2_button_style,
    style_change_ui_state_2_button_50_style,
    style_change_tabWidget_with_color_style,
    style_change_tabWidget_3_with_color_style,
    style_change_update_window_tabWidget_plain_style,
    apply_transparent_bg_to_common_widgets,
)
from launcher_lib.styles.style_change_config import (
    UI_STATE_STYLE_GETTERS,
    get_update_window_styles,
)
from launcher_lib.styles.window_themes import (
    THEME_NAMES,
    get_titlebar_style,
    get_window_qss,
)
from launcher_lib.core.logger import log_info, log_error, log_warning
from launcher_lib.core.config import UPDATE_GAME_TAB_BASE_WIDTH, UPDATE_GAME_TAB_BASE_HEIGHT
from launcher_lib.core.performance_diagnostics import slow_stage

SCALE_FACTOR = 1


class StyleMixin:
    @staticmethod
    def _set_stylesheet_if_changed(widget, stylesheet):
        if widget.styleSheet() != stylesheet:
            widget.setStyleSheet(stylesheet)

    def _apply_game_help_style(self):
        """Apply the active theme to controls created by the lazy page factory."""
        if not getattr(self, '_game_help_loaded', False):
            return
        if self.ui_state < 15:
            if self.ui_state == 0:
                color, color2 = 'rgb(85, 0, 0)', 'rgb(255, 0, 0)'
            elif self.ui_state == 1:
                color, color2 = 'rgb(73,73, 170)', 'rgb(0, 0, 255)'
            elif self.ui_state == 2:
                color, color2 = 'rgb(209, 165, 133)', 'rgb(255, 225, 193)'
            else:
                styles = UI_STATE_STYLE_GETTERS[self.ui_state]()
                color, color2 = styles['color'], styles['color2']
            self._set_stylesheet_if_changed(self.ui.tab_3, f"background-color: {color};")
            self._set_stylesheet_if_changed(self.ui.tab_21, f"background-color: {color};")
            self._set_stylesheet_if_changed(self.ui.tab_23, f"background-color: {color};")
            self._set_stylesheet_if_changed(
                self.ui.textBrowser_11,
                f"background-color: {color};\nalternate-background-color: rgb(255, 255, 0);")
            self._set_stylesheet_if_changed(self.ui.textBrowser_13, f"background-color: {color};")
            self._set_stylesheet_if_changed(
                self.ui.tabWidget_3,
                style_change_tabWidget_3_with_color_style(color, color2))
            self._sync_game_update_tab_style(color, color2, is_single=False)
        else:
            self._set_stylesheet_if_changed(self.ui.tabWidget_3, style_change_single_tabWidget_3_style)
            transparent = "background-color: rgba(0,0,0,0);"
            for name in ('tab_3', 'tab_21', 'textBrowser_11', 'tab_23', 'textBrowser_13'):
                self._set_stylesheet_if_changed(getattr(self.ui, name), transparent)
            self._sync_game_update_tab_style(transparent, "", is_single=True)

        # Theme QSS replaces the tab widget stylesheet, so restore the
        # screen-height override after the base theme has been applied.
        refresh_visuals = getattr(self, '_refresh_game_help_visual_scaling', None)
        if refresh_visuals is not None:
            refresh_visuals()

    def _apply_update_window_style(self):
        """Apply the update window's fixed default (ui_state=0) style.

        The update window is intentionally independent from the main window
        theme.  In particular, do not use ``self.ui_state`` here: that would
        make the window inherit styles such as the France theme.
        """
        # 内嵌版本：UI 已在 init_mixin 中以默认样式创建，无需额外处理。
        # 如果是独立窗口模式（兼容旧版），则应用原有样式。
        if not hasattr(self, 'update_game_ui') or self.update_game_ui is None:
            return
        # 内嵌 tab 已使用默认 style，这里仅确保 tabWidget 样式正确
        self._set_stylesheet_if_changed(self.update_game_ui.tabWidget,
            style_change_update_window_tabWidget_plain_style)
        dispatcher = getattr(self, '_game_update_dispatcher', None)
        if dispatcher is not None:
            dispatcher.request_refresh()

    def _sync_game_update_tab_style(self, color, color2, is_single=False):
        """同步更新页面 tab 的容器背景和 tabWidget 样式，与游戏说明页面保持一致。"""
        if not hasattr(self, 'update_game_ui') or self.update_game_ui is None:
            return
        ui = self.update_game_ui
        container = ui.tabWidget.parent()
        self._set_stylesheet_if_changed(container, f"background-color: {color};")

        if is_single:
            # ui_state >= 15: 透明背景风格
            tab_style = (
                "#tabWidget_update::pane{\n"
                "    border: 1px solid rgb(180, 180, 180);\n"
                "    padding: 16px 6px 6px 6px;\n"
                "    color: white;\n"
                "}\n"
                "QTabBar::tab{\n"
                "    font: 12pt \"微软雅黑\";\n"
                f"    min-width: {UPDATE_GAME_TAB_BASE_WIDTH}px;\n"
                f"    min-height: {UPDATE_GAME_TAB_BASE_HEIGHT}px;\n"
                "    height: auto;\n"
                "    border: 2px solid rgb(133, 143, 149);\n"
                "    background-color: rgba(33, 17, 19, 0);\n"
                "    color: white;\n"
                "}\n"
                "QTabBar::tab:selected{\n"
                "    font: 14pt \"微软雅黑\";\n"
                "    background-color: rgba(133, 17, 19, 0);\n"
                "    border-bottom: 2px solid rgb(133, 143, 149);\n"
                "}"
            )
        else:
            # ui_state < 15: 带颜色背景风格
            tab_style = (
                "#tabWidget_update::pane{\n"
                "    border: 1px solid rgb(180, 180, 180);\n"
                "    padding: 16px 6px 6px 6px;\n"
                "    color: white;\n"
                f"    background-color: {color};\n"
                "}\n"
                "QTabBar::tab{\n"
                "    font: 12pt \"微软雅黑\";\n"
                f"    min-width: {UPDATE_GAME_TAB_BASE_WIDTH}px;\n"
                f"    min-height: {UPDATE_GAME_TAB_BASE_HEIGHT}px;\n"
                "    height: auto;\n"
                "    border: 2px solid rgb(133, 143, 149);\n"
                "    background-color: rgb(33, 17, 19);\n"
                "    color: white;\n"
                "}\n"
                "QTabBar::tab:selected{\n"
                "    font: 14pt \"微软雅黑\";\n"
                f"    background-color: {color2};\n"
                "    border-bottom: 2px solid rgb(133, 143, 149);\n"
                "}"
            )
        self._set_stylesheet_if_changed(ui.tabWidget, tab_style)
        dispatcher = getattr(self, '_game_update_dispatcher', None)
        if dispatcher is not None:
            dispatcher.request_refresh()

    """UI主题/样式切换相关方法的 Mixin"""

    def style_change_ui_show(self):
        """打开风格选择页面 —— 嵌入主窗口内显示"""
        log_info('[style_mixin.py] StyleMixin.style_change_ui_show: 嵌入风格选择页面')

        # Show the target stack page before first-time construction. The legacy
        # selector builds ~30 image cards synchronously on its first access;
        # defer that work until Qt has painted the page so the click responds.
        if getattr(self, '_style_change_window', None) is None:
            from PyQt5.QtCore import QTimer
            self._main_stack.setCurrentIndex(7)
            QTimer.singleShot(0, self._finish_style_change_ui_show)
            return

        self._finish_style_change_ui_show()

    def _finish_style_change_ui_show(self):
        """Construct and attach the style selector after its page is visible."""

        def change_select_style():
            label = self.style_change_window.last_select
            if label is None:
                return
            self.ui_state = label.property('ui_state')
            self.style_change()
            self._main_stack.setCurrentIndex(0)

        # 先断开旧信号，防止重复连接导致异常行为
        try:
            self.style_change_window.confirm_button.clicked.disconnect()
        except TypeError:
            pass
        try:
            self.style_change_window.cancel_button.clicked.disconnect()
        except TypeError:
            pass

        # 高亮当前选中的风格
        label = getattr(self.style_change_window, str(self.ui_state), None)
        if label is not None:
            image_path = label.property('image_path')
            if image_path:
                self._set_stylesheet_if_changed(label, style_change_ui_show_style.format(image_path=image_path))
            self.style_change_window.last_select = label

        # 连接信号：确定→应用风格并返回主菜单；取消→直接返回主菜单
        self.style_change_window.confirm_button.clicked.connect(change_select_style)
        self.style_change_window.cancel_button.clicked.connect(lambda: self._main_stack.setCurrentIndex(0))

        # 设置双击回调：双击图片直接应用风格并返回主菜单
        self.style_change_window._double_click_callback = change_select_style

        # 嵌入主窗口
        if not getattr(self, '_style_selector_embedded', False):
            self._create_embed_page(
                self.style_change_window,
                self._style_select_embed_layout,
                self._style_select_embed_page,
                '风格选择',
                back_text='← 返回主菜单',
            )
            self._style_selector_embedded = True
        self._main_stack.setCurrentIndex(7)
        
    def style_change_single(self, color='#002A57', color3='#002A57', fontcolor='rgb(255, 255, 255)'):
        log_info(f'[style_mixin.py] StyleMixin.style_change_single: 应用单一风格 ui_state={self.ui_state}')
        if True:
            image_path = f'image/logo_style{self.ui_state}.jpg'
            if not os.path.exists(image_path):
                image_path = f'image/logo_style{self.ui_state}.png'
                if not os.path.exists(image_path):
                    if os.path.exists(f'image/logo_style{self.ui_state}'):
                        smallpath = f'image/logo_style{self.ui_state}/small/'
                        datanum = len(os.listdir(smallpath))
                        random_num = int(datanum * random.random())
                        image_path = os.path.join(smallpath, f'{random_num}.jpg')
                    else:
                        logging.error('未找到图片')
                        image_path = 'image/show.png'

            image_path_large = f'image/logo_style{self.ui_state}_large.jpg'
            if not os.path.exists(image_path_large):
                image_path_large = f'image/logo_style{self.ui_state}_large.png'
                if not os.path.exists(image_path_large):
                    if os.path.exists(f'image/logo_style{self.ui_state}'):
                        bigpath = f'image/logo_style{self.ui_state}/big/'
                        datanum = len(os.listdir(bigpath))
                        random_num = int(datanum * random.random())
                        image_path_large = os.path.join(bigpath, f'{random_num}.jpg')
                    else:
                        logging.error('未找到图片large')
                        image_path_large = 'image/show.png' 
            
            button_path = f'image/button_style{self.ui_state}'
            if not os.path.exists(button_path + '.png') and os.path.exists(f'image/logo_style{self.ui_state}'):
                buttonpath = f'image/logo_style{self.ui_state}/button/'
                datanum = len(os.listdir(buttonpath)) / 3
                random_num = int(datanum * random.random()) + 1
                button_path = f'image/logo_style{self.ui_state}/button/button_style{self.ui_state}_{random_num}'
            
            self._set_stylesheet_if_changed(self.ui.pushButton_3, style_change_single_button_style(button_name='pushButton_3', button_path=button_path, fontcolor=fontcolor))
            self._set_stylesheet_if_changed(self.ui.pushButton, style_change_single_button_style(button_name='pushButton', button_path=button_path, fontcolor=fontcolor))
            self._set_stylesheet_if_changed(self.ui.pushButton_4, style_change_single_button_style(button_name='pushButton_4', button_path=button_path, fontcolor=fontcolor))
            self._set_stylesheet_if_changed(self.ui.pushButton_5, style_change_single_button_style(button_name='pushButton_5', button_path=button_path, fontcolor=fontcolor))
            self._set_stylesheet_if_changed(self.ui.pushButton_12, style_change_single_button_style(button_name='pushButton_12', button_path=button_path, fontcolor=fontcolor))
            self._set_stylesheet_if_changed(self.ui.pushButton_6, style_change_single_button_style(button_name='pushButton_6', button_path=button_path, fontcolor=fontcolor))
            self._set_stylesheet_if_changed(self.ui.pushButton_singleplayer, style_change_single_button_style(button_name='pushButton_singleplayer', button_path=button_path, fontcolor=fontcolor))
            self._set_stylesheet_if_changed(self.ui.frame_5, "#frame_5 {border-image: url(" + image_path + ");}")
            self._set_stylesheet_if_changed(self.ui.pushButton_50, style_change_single_button_50_style)

            self.ui.label.close()
            frame_player = getattr(self, '_homepage_frame_player', None)
            if frame_player is not None:
                frame_player.pause()
            if hasattr(self, 'wgt_video'):
                self.wgt_video.close()
            self._set_stylesheet_if_changed(self.ui.frame_2, style_change_single_frame_2_style(color))
            self._set_stylesheet_if_changed(self.ui.frame_3, style_change_single_frame_3_style(color3))
            self._set_stylesheet_if_changed(self.ui.frame, "#frame{ border-image: url(" + image_path_large + ");}")
            self._set_stylesheet_if_changed(self.ui.tabWidget, style_change_single_tabWidget_style)
            self._set_stylesheet_if_changed(self.ui.tab_2, "background-color: rgba(0,0,0,0);")
            # 每日推荐界面
            self._set_stylesheet_if_changed(self.ui.tab_4, "background-color: rgba(0,0,0,0);")
            # 说明界面
            self._set_stylesheet_if_changed(self.ui.tab_3, "background-color: rgba(0,0,0,0);")
            if getattr(self, '_game_help_loaded', False):
                self._set_stylesheet_if_changed(self.ui.tabWidget_3, style_change_single_tabWidget_3_style)
                self._set_stylesheet_if_changed(self.ui.tab_21, "background-color: rgba(0,0,0,0);")
                self._set_stylesheet_if_changed(self.ui.textBrowser_11, "background-color: rgba(0,0,0,0);")
                self._set_stylesheet_if_changed(self.ui.tab_23, "background-color: rgba(0,0,0,0);")
                self._set_stylesheet_if_changed(self.ui.textBrowser_13, "background-color: rgba(0,0,0,0);")
            # 联机界面
            self._set_stylesheet_if_changed(self.ui.tab_5, "background-color: rgba(0,0,0,0);")
            self._set_stylesheet_if_changed(self.ui.scrollArea_2, "background-color: rgba(0,0,0,0);")
            self._set_detached_page_style('scrollAreaWidgetContents_2', "background-color: rgba(0,0,0,0);", '_multiplayer_page_attached')
            # 打赏界面
            self._set_stylesheet_if_changed(self.ui.tab_6, "background-color: rgba(0,0,0,0);")
            # 运行设置界面
            self._set_stylesheet_if_changed(self.ui.tab_7, "background-color: rgba(0,0,0,0);")
            self._set_stylesheet_if_changed(self.ui.scrollArea_3, "background-color: rgba(0,0,0,0);")
            self._set_detached_page_style('scrollAreaWidgetContents_3', "background-color: rgba(0,0,0,0);", '_settings_page_attached')
            self._set_stylesheet_if_changed(self.ui.groupBox_2, "background-color: rgba(0,0,0,0);")
            self._set_settings_frame_style("background-color: rgba(0,0,0,0);")

            # 更新窗口固定使用默认样式，不随主界面 ui_state 改变。

    @slow_stage('launcher.theme_apply')
    def style_change(self):
        log_info(f'[style_mixin.py] StyleMixin.style_change: 应用 UI 风格 ui_state={self.ui_state}')
        ui_state = self.ui_state # self.ui.comboBox_3.currentIndex()
        if not ui_state < 0:
            self.ui_state = ui_state
            self.user_config.set('ui_state', self.ui_state)
            self.user_config.save_if_dirty()

        # 为各分支提供默认值，防止 ui_state=15/16/17 等分支中变量未定义就被使用
        color = 'rgb(85, 0, 0)'
        color2 = 'rgb(255, 0, 0)'
        color3 = 'rgb(133, 133, 133)'
        fontcolor = 'rgb(255, 255, 255)'
        image_path = 'image/show.png'

        if self.ui_state > 17 and self.ui_state <= 19:
            self.style_change_single()
        elif self.ui_state == 20:
            self.style_change_single('#5EACBD', '#5EACBD', 'rgb(33, 0, 0)')
        elif self.ui_state == 21:
            self.style_change_single('#323232', '#323232', 'rgb(222, 222, 222)')
        elif self.ui_state == 22:
            self.style_change_single('#EEEEEE', '#EEEEEE', 'rgb(100, 33, 33)')
        elif self.ui_state == 23:
            self.style_change_single('#53536B', '#CECEEE', 'rgb(188, 243, 203)')
        elif self.ui_state == 24:
            self.style_change_single('#6B5353', '#EECECE', 'rgb(188, 243, 203)')
        elif self.ui_state == 25:
            self.style_change_single('#6B5353', '#A3B4B4', 'rgb(208, 43, 143)')
        elif self.ui_state == 26 or self.ui_state == 27:
            self.style_change_single('#6B5353', '#A3B4B4', 'rgb(208, 43, 143)')
        elif self.ui_state == 28:
            self.style_change_single('#A3B4B4', '#BBC8C3', '#CCD8D3')
        elif self.ui_state == 29:
            self.style_change_single('#BBC8C3', '#BBC8C3', '#222222')
        elif self.ui_state == 30:
            self.style_change_single('#274e70', '#578cb8', '#52718d')
        if self.ui_state == 0:
            image_path = 'image/round2.gif'
            color = 'rgb(85, 0, 0)'
            color2 = 'rgb(255, 0, 0)'
            color3 = 'rgb(133, 133, 133)'
            self._set_stylesheet_if_changed(self.ui.pushButton_3, style_change_ui_state_0_button_style('pushButton_3'))
            self._set_stylesheet_if_changed(self.ui.pushButton_4, style_change_ui_state_0_button_style('pushButton_4'))
            self._set_stylesheet_if_changed(self.ui.pushButton, style_change_ui_state_0_button_style('pushButton'))
            self._set_stylesheet_if_changed(self.ui.pushButton_5, style_change_ui_state_0_button_style('pushButton_5'))
            self._set_stylesheet_if_changed(self.ui.pushButton_12, style_change_ui_state_0_button_style('pushButton_12'))
            self._set_stylesheet_if_changed(self.ui.pushButton_6, style_change_ui_state_0_button_style('pushButton_6'))
            self._set_stylesheet_if_changed(self.ui.pushButton_singleplayer, style_change_ui_state_0_button_style('pushButton_singleplayer'))
            self._set_stylesheet_if_changed(self.ui.frame_5, "#frame_5 {border-image: url(image/show.png);}")
            self._set_stylesheet_if_changed(self.ui.pushButton_50, style_change_ui_state_0_button_50_style)
        elif self.ui_state == 1:
            image_path = 'image/logo_style2.jpg'
            color = 'rgb(73,73, 170)'
            color2 = 'rgb(0, 0, 255)'
            color3 = 'rgb(133, 133, 133)'
            self._set_stylesheet_if_changed(self.ui.pushButton_3, style_change_ui_state_1_button_style('pushButton_3'))
            self._set_stylesheet_if_changed(self.ui.pushButton_4, style_change_ui_state_1_button_style('pushButton_4'))
            self._set_stylesheet_if_changed(self.ui.pushButton, style_change_ui_state_1_button_style('pushButton'))
            self._set_stylesheet_if_changed(self.ui.pushButton_5, style_change_ui_state_1_button_style('pushButton_5'))
            self._set_stylesheet_if_changed(self.ui.pushButton_12, style_change_ui_state_1_button_style('pushButton_12'))
            self._set_stylesheet_if_changed(self.ui.pushButton_6, style_change_ui_state_1_button_style('pushButton_6'))
            self._set_stylesheet_if_changed(self.ui.pushButton_singleplayer, style_change_ui_state_1_button_style('pushButton_singleplayer'))
            self._set_stylesheet_if_changed(self.ui.frame_5, "#frame_5 {border-image: url(image/logo_style2.jpg);}")
            self._set_stylesheet_if_changed(self.ui.pushButton_50, style_change_ui_state_1_button_50_style)
        elif self.ui_state == 2:
            image_path = 'image/logo_style3.jpg'
            color = 'rgb(209, 165, 133)'
            color2 = 'rgb(255, 225, 193)'
            color3 = 'rgb(85, 53, 43)'
            self._set_stylesheet_if_changed(self.ui.pushButton_3, style_change_ui_state_2_button_style('pushButton_3'))
            self._set_stylesheet_if_changed(self.ui.pushButton_4, style_change_ui_state_2_button_style('pushButton_4'))
            self._set_stylesheet_if_changed(self.ui.pushButton, style_change_ui_state_2_button_style('pushButton'))
            self._set_stylesheet_if_changed(self.ui.pushButton_5, style_change_ui_state_2_button_style('pushButton_5'))
            self._set_stylesheet_if_changed(self.ui.pushButton_12, style_change_ui_state_2_button_style('pushButton_12'))
            self._set_stylesheet_if_changed(self.ui.pushButton_6, style_change_ui_state_2_button_style('pushButton_6'))
            self._set_stylesheet_if_changed(self.ui.pushButton_singleplayer, style_change_ui_state_2_button_style('pushButton_singleplayer'))
            self._set_stylesheet_if_changed(self.ui.frame_5, "#frame_5 {border-image: url(image/logo_style3.jpg);}")
            self._set_stylesheet_if_changed(self.ui.pushButton_50, style_change_ui_state_2_button_50_style)
        # ============ ui_state 3~17: 使用配置驱动的样式 ============
        elif self.ui_state in UI_STATE_STYLE_GETTERS:
            styles = UI_STATE_STYLE_GETTERS[self.ui_state]()
            image_path = styles['image_path']
            color = styles['color']
            color2 = styles['color2']
            color3 = styles['color3']
            fontcolor = styles.get('fontcolor', 'rgb(255, 255, 255)')
            buttons = styles['buttons']
            # 设置7个主按钮样式
            self._set_stylesheet_if_changed(self.ui.pushButton_3, buttons['pushButton_3'])
            self._set_stylesheet_if_changed(self.ui.pushButton_4, buttons['pushButton_4'])
            self._set_stylesheet_if_changed(self.ui.pushButton, buttons['pushButton'])
            self._set_stylesheet_if_changed(self.ui.pushButton_5, buttons['pushButton_5'])
            self._set_stylesheet_if_changed(self.ui.pushButton_12, buttons['pushButton_12'])
            self._set_stylesheet_if_changed(self.ui.pushButton_6, buttons['pushButton_6'])
            self._set_stylesheet_if_changed(self.ui.pushButton_singleplayer, buttons.get('pushButton_singleplayer', buttons['pushButton_6']))
            # 设置logo和版本按钮样式
            self._set_stylesheet_if_changed(self.ui.frame_5, buttons['frame_5'])
            if buttons['pushButton_50'] is not None:
                self._set_stylesheet_if_changed(self.ui.pushButton_50, buttons['pushButton_50'])
            else:
                self._set_stylesheet_if_changed(self.ui.pushButton_50, style_change_single_button_50_style)
        # self.movie = QMovie(image_path)
        # self.ui.label.setMovie(self.movie)
        # self.movie.start()
        if self.ui_state < 15:
            if (getattr(self, 'page_path', None) is None
                    and not getattr(self, '_homepage_playback_pending', False)
                    and hasattr(self, '_default_homepage_media_path')):
                desired_media = self._default_homepage_media_path()
                if os.path.abspath(desired_media) != getattr(
                        self, '_homepage_active_media_path', ''):
                    self._show_homepage_media(desired_media)
            frame_player = getattr(self, '_homepage_frame_player', None)
            if frame_player is not None:
                self.ui.label.show()
                frame_player.play()
            elif getattr(self, 'mp4player', None) is not None:
                self.wgt_video.show()
                self.wgt_video.raise_()
            else:
                self.ui.label.show()
            self._set_stylesheet_if_changed(self.ui.frame_2, style_change_single_frame_2_style(color))
            # self._set_stylesheet_if_changed(self.ui.tab, f"background-color: {color};")
            self._set_stylesheet_if_changed(self.ui.tab_2, f"background-color: {color};")
            self._set_stylesheet_if_changed(self.ui.tab_3, f"background-color: {color};")
            if getattr(self, '_game_help_loaded', False):
                self._set_stylesheet_if_changed(self.ui.textBrowser_11, f"background-color: {color};\n"
"alternate-background-color: rgb(255, 255, 0);")
            # self._set_stylesheet_if_changed(self.ui.textBrowser_12, f"background-color: {color};\n"
# "alternate-background-color: rgb(255, 255, 0);")
            # TODO: scrollArea/scrollArea_4/scrollArea_6 已随 tab_22 移除，暂时注释
            # self._set_stylesheet_if_changed(self.ui.scrollArea, f"background-color: {color};")
            # self._set_stylesheet_if_changed(self.ui.scrollArea_4, f"background-color: {color};")
            # self._set_stylesheet_if_changed(self.ui.scrollArea_6, f"background-color: {color};")
            if getattr(self, '_game_help_loaded', False):
                self._set_stylesheet_if_changed(self.ui.textBrowser_13, f"background-color: {color};")
            self._set_stylesheet_if_changed(self.ui.tab_4, f"background-color: {color};")
            self._set_stylesheet_if_changed(self.ui.tab_5, f"background-color: {color};")
            self._set_stylesheet_if_changed(self.ui.scrollArea_2, f"background-color: {color};")
            self._set_stylesheet_if_changed(self.ui.tab_6, f"background-color: {color};")
            self._set_stylesheet_if_changed(self.ui.tab_7, f"background-color: {color};")
            if getattr(self, '_game_help_loaded', False):
                self._set_stylesheet_if_changed(self.ui.tab_21, f"background-color: {color};")
                self._set_stylesheet_if_changed(self.ui.tab_23, f"background-color: {color};")
            # self._set_stylesheet_if_changed(self.ui.tab_24, f"background-color: {color};")
            # self._set_stylesheet_if_changed(self.ui.groupBox, f"background-color: {color};")
            # self._set_stylesheet_if_changed(self.ui.groupBox_3, f"background-color: {color};")
            self._set_detached_page_style('scrollAreaWidgetContents_3', f"background-color: {color};", '_settings_page_attached')
            self._set_detached_page_style('scrollAreaWidgetContents_2', f"background-color: {color};", '_multiplayer_page_attached')
            self._set_stylesheet_if_changed(self.ui.frame, "#frame{\n"
f"    background-color: {color};\n"
"}")
            self._set_settings_frame_style(f"background-color: {color};")
            self._set_stylesheet_if_changed(self.ui.tabWidget, style_change_tabWidget_with_color_style(color))
            if getattr(self, '_game_help_loaded', False):
                self._set_stylesheet_if_changed(self.ui.tabWidget_3, style_change_tabWidget_3_with_color_style(color, color2))
            self._set_stylesheet_if_changed(self.ui.frame_3, style_change_single_frame_3_style(color3))
            
            self._sync_game_update_tab_style(color, color2, is_single=False)
        elif self.ui_state == 15:
            self.ui.label.close()
            frame_player = getattr(self, '_homepage_frame_player', None)
            if frame_player is not None:
                frame_player.pause()
            if hasattr(self, 'wgt_video'):
                self.wgt_video.close()
            self._set_stylesheet_if_changed(self.ui.frame_2, style_change_single_frame_2_style(color))
            self._set_stylesheet_if_changed(self.ui.frame_3, style_change_single_frame_3_style(color3))
            self._set_stylesheet_if_changed(self.ui.tabWidget, style_change_single_tabWidget_style)
            self._set_stylesheet_if_changed(self.ui.frame, "#frame{ border-image: url(image/logo_style15_large.jpg);}")
            if getattr(self, '_game_help_loaded', False):
                self._set_stylesheet_if_changed(self.ui.tabWidget_3, style_change_single_tabWidget_3_style)
            apply_transparent_bg_to_common_widgets(self.ui)

            self._sync_game_update_tab_style("rgba(0,0,0,0)", "", is_single=True)
        elif self.ui_state == 16:
            self.ui.label.close()
            frame_player = getattr(self, '_homepage_frame_player', None)
            if frame_player is not None:
                frame_player.pause()
            if hasattr(self, 'wgt_video'):
                self.wgt_video.close()
            self._set_stylesheet_if_changed(self.ui.frame_2, style_change_single_frame_2_style(color))
            self._set_stylesheet_if_changed(self.ui.frame_3, style_change_single_frame_3_style(color3))
            self._set_stylesheet_if_changed(self.ui.frame, "#frame{ border-image: url(image/logo_style16_large.jpg);}")
            self._set_stylesheet_if_changed(self.ui.tabWidget, style_change_single_tabWidget_style)
            if getattr(self, '_game_help_loaded', False):
                self._set_stylesheet_if_changed(self.ui.tabWidget_3, style_change_single_tabWidget_3_style)
            apply_transparent_bg_to_common_widgets(self.ui)

            self._sync_game_update_tab_style("rgba(0,0,0,0)", "", is_single=True)
        elif self.ui_state == 17:
            self.ui.label.close()
            frame_player = getattr(self, '_homepage_frame_player', None)
            if frame_player is not None:
                frame_player.pause()
            if hasattr(self, 'wgt_video'):
                self.wgt_video.close()
            self._set_stylesheet_if_changed(self.ui.frame_2, style_change_single_frame_2_style(color))
            self._set_stylesheet_if_changed(self.ui.frame_3, style_change_single_frame_3_style(color3))
            self._set_stylesheet_if_changed(self.ui.frame, "#frame{ border-image: url(image/logo_style17_large.png);}")
            self._set_stylesheet_if_changed(self.ui.tabWidget, style_change_single_tabWidget_style)
            if getattr(self, '_game_help_loaded', False):
                self._set_stylesheet_if_changed(self.ui.tabWidget_3, style_change_single_tabWidget_3_style)
            apply_transparent_bg_to_common_widgets(self.ui)
            self._sync_game_update_tab_style("rgba(0,0,0,0)", "", is_single=True)


        # ---- 同步留言板 tab 背景色 ----
        # 注意：tab_bulletin 是动态 addTab 进去的 QWidget，直接 setStyleSheet 的
        # background-color 会被 tabWidget 的 pane QSS 覆盖显示为白色。
        # 使用 QPalette + setAutoFillBackground 是 Qt 对动态 widget 设置背景色的正确方式。
        # 注意：QColor 不能直接解析 'rgb(r,g,b)' 格式，需手动解析。
        if hasattr(self, 'tab_bulletin'):
            from PyQt5.QtGui import QPalette, QColor
            import re as _re
            palette = self.tab_bulletin.palette()
            if self.ui_state < 15:
                # color 格式可能是 'rgb(140,84,36)' 或 '#RRGGBB'，需兼容两种格式
                _m = _re.match(r'rgb\s*\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)', color)
                if _m:
                    qcolor = QColor(int(_m.group(1)), int(_m.group(2)), int(_m.group(3)))
                else:
                    # 尝试直接用 #RRGGBB 格式构造
                    qcolor = QColor(color)
                    if not qcolor.isValid():
                        qcolor = QColor(85, 0, 0)  # 兜底：默认深红色
            else:
                # ui_state >= 15（含 style_change_single 分支）：透明背景
                qcolor = QColor(0, 0, 0, 0)
            palette.setColor(QPalette.Window, qcolor)
            self.tab_bulletin.setPalette(palette)
            self.tab_bulletin.setAutoFillBackground(True)

        # ---- 同步指挥中心按钮样式（跟随 pushButton_singleplayer 主题）----
        self._sync_commander_button_styles()

        self.sound_name = self.paths.sound_file(self.ui_state)
        con = QtMultimedia.QMediaContent(QUrl.fromLocalFile(self.sound_name))
        self.sound_player.setMedia(con)
        self.sound_player.setVolume(50)

        # Theme branches above replace the full game-help tab stylesheet.
        # Restore its runtime scaling after all theme rules have settled.
        refresh_help_visuals = getattr(
            self, '_refresh_game_help_visual_scaling', None)
        if refresh_help_visuals is not None:
            refresh_help_visuals()
        settings_dispatcher = getattr(self, '_settings_page_dispatcher', None)
        if settings_dispatcher is not None:
            settings_dispatcher.request_refresh()
        multiplayer_dispatcher = getattr(
            self, '_multiplayer_landing_dispatcher', None)
        if multiplayer_dispatcher is not None:
            multiplayer_dispatcher.request_refresh()
        refresh_page_visuals = getattr(
            self, '_refresh_screen_height_page_visual_scaling', None)
        if refresh_page_visuals is not None:
            refresh_page_visuals()

    def _set_detached_page_style(self, name, stylesheet, attached_flag):
        if not getattr(self, attached_flag, False):
            pending = getattr(self, '_pending_native_page_styles', None)
            if pending is None:
                pending = self._pending_native_page_styles = {}
            pending[name] = stylesheet
        else:
            widget = getattr(self.ui, name)
            if widget.styleSheet() != stylesheet:
                self._set_stylesheet_if_changed(widget, stylesheet)

    def _set_settings_frame_style(self, stylesheet):
        """Do not polish the detached settings tree merely to theme the home page."""
        if not getattr(self, '_settings_page_attached', False):
            self._pending_settings_frame_style = stylesheet
        elif self.ui.frame_4.styleSheet() != stylesheet:
            self._set_stylesheet_if_changed(self.ui.frame_4, stylesheet)

    def _sync_commander_button_styles(self):
        """将主界面各按钮的当前 stylesheet 同步到对应的指挥中心按钮。
        
        策略：读取对应主按钮的完整 stylesheet，替换 CSS 选择器名，
        确保指挥官按钮与主按钮外观完全一致，并支持主题切换。
        """
        if not hasattr(self, '_commander_btn'):
            return

        #  辅助：从主按钮 stylesheet 生成指挥官按钮 stylesheet
        def _clone_style(main_btn, new_sel):
            """读取 main_btn 的 stylesheet，把选择器替换为 new_sel 后返回"""
            src = (main_btn.styleSheet() if main_btn is not None else '') or ''
            if not src:
                return ''
            old_sel = main_btn.objectName()
            if not old_sel:
                return src
            # 精确替换：#old_sel → #new_sel（只替换选择器名，保留 ::hover 等伪状态）
            # 注意：必须处理 #old_sel、#old_sel::、#old_sel, 等形态
            import re
            # 使用正则确保只替换完整选择器名（不替换子字符串）
            # 例如 #pushButton 不匹配 #pushButton_3
            return re.sub(
                r'(?<=#)' + re.escape(old_sel) + r'(?=[,\s:{])',
                new_sel,
                src
            )

        # 1. 指挥官入口按钮：跟随单人游戏按钮（绿色系）
        if self._commander_btn is not None and self._commander_btn.objectName():
            sp = self.ui.pushButton_singleplayer
            cloned = _clone_style(sp, self._commander_btn.objectName())
            if cloned:
                self._set_stylesheet_if_changed(self._commander_btn, cloned)

        # 2. 指挥官子按钮：分别跟随对应主按钮
        if hasattr(self, '_commander_sub_btns'):
            _sub_map = [
                (self.ui.pushButton_4,  'personal'),     # 战绩系统 ← 今日推荐
                (self.ui.pushButton_3,  'achievement'),  # 成就奖励 ← 游戏说明
                (self.ui.pushButton_3,  'hologlobe'),  # 全球全息投影 ← 游戏说明
                (self.ui.pushButton,    'database'),     # WAW数据库 ← 运行设置
                (self.ui.pushButton_5,  'wiki'),         # WAW WIKI  ← 多人联机
                (self.ui.pushButton_6,  'intro'),        # WAW详细介绍
                (self.ui.pushButton_12, 'map_editor'),   # 地图编辑器 ← 检查更新
                (self.ui.pushButton_12, 'global'),       # 总体数据  ← 检查更新
                (self.ui.pushButton_6,  'bulletin'),     # 留言板    ← 第六个主按钮
            ]
            for main_btn, btn_id in _sub_map:
                sub_btn = self._commander_sub_btns.get(btn_id)
                if sub_btn is None:
                    continue
                cloned = _clone_style(main_btn, sub_btn.objectName())
                if cloned:
                    self._set_stylesheet_if_changed(sub_btn, cloned)

        # 3. 返回按钮：恢复原有逻辑，直接复用单人游戏按钮样式，不再改写渐变
        if hasattr(self, '_commander_return_btn') and self._commander_return_btn is not None:
            sp = self.ui.pushButton_singleplayer
            if sp is not None:
                ret_name = self._commander_return_btn.objectName()
                ret_style = _clone_style(sp, ret_name)
                if ret_style:
                    self._set_stylesheet_if_changed(self._commander_return_btn, ret_style)

        # Theme changes replace complete button style sheets. Restore the
        # physical-size/font compensation after native and cloned styles settle.
        apply_dpi_compensation = getattr(
            self, '_apply_sidebar_button_dpi_compensation', None
        )
        if apply_dpi_compensation is not None:
            apply_dpi_compensation()

    def _init_style_and_sound(self):
        """初始化UI主题样式和音效"""
        log_info('[style_mixin.py] StyleMixin._init_style_and_sound: 开始初始化样式和音效')
        # 初始化UI（从统一配置读取）
        self.ui_state_path = self.paths.ui_lst  # 保留兼容引用
        self.ui_state = self.user_config.get('ui_state', 0)

        self.ui.pushButton_49.clicked.connect(self.style_change_ui_show)

        # 窗口风格设置已移除，保留固定主题初始化。
        self.ui.label_window_style.hide()
        self.ui.comboBox_window_style.hide()
        self.ui.label_frameless.hide()
        self.ui.checkBox_3.hide()
        
        # 音效设置
        self.sound_player = QtMultimedia.QMediaPlayer() # 负责音效
        self.sound_name = self.paths.sound_file(self.ui_state)
        con = QtMultimedia.QMediaContent(QUrl.fromLocalFile(self.sound_name))
        self.sound_player.setMedia(con)
        self.sound_player.setVolume(50)


        # TODO: 国家介绍界面相关按钮已随 tab_22 移除，暂时注释
        # self.current_showing_index = []
        # self.ui.graphicsView_9.mousePressEvent = self.mp4_link
        # self.mp4_linkviewlist = [self.ui.graphicsView_9]
        # self.mp4_labelviewlist = [self.ui.label_97]
        # # 国家介绍界面单位按钮设置
        # self.t1viewlist = []
        # for i in range(4, 9):
        #     name = f'graphicsView_{i}'
        #     getattr(self.ui, name).mousePressEvent = self.unit_show
        #     self.t1viewlist.append([getattr(self.ui, name)])
        self.current_showing_index = []
        self.mp4_linkviewlist = []
        self.mp4_labelviewlist = []
        self.t1viewlist = []
        self.ui.pushButton_52.clicked.connect(self.music_pause)
        self.ui.pushButton_11.clicked.connect(self.switch_muisc)

        # self.ui.graphicsView_4.moveEvent = self.cc_link
        log_info('[style_mixin.py] StyleMixin._init_style_and_sound: 样式和音效初始化完成')

    # ============================================================
    # 窗口风格（QSS 主题）相关方法
    # ============================================================

    def _init_window_theme_combobox(self):
        """初始化窗口风格下拉框"""
        combo = self.ui.comboBox_window_style
        combo.blockSignals(True)
        # 填充主题选项
        for name in THEME_NAMES:
            combo.addItem(name)
        # 读取当前状态：如果无边框窗口禁用，则显示系统默认（索引 0）
        frameless_enabled = self.user_config.get('enable_frameless_window', 1)
        if not frameless_enabled:
            combo.setCurrentIndex(0)
        else:
            saved_theme = self.user_config.get('window_theme', 0)
            if saved_theme < 0 or saved_theme >= len(THEME_NAMES):
                saved_theme = 0
            combo.setCurrentIndex(saved_theme)
        combo.blockSignals(False)
        # 连接信号
        combo.currentIndexChanged.connect(self._on_window_theme_changed)

    def _on_window_theme_changed(self, index):
        """窗口风格下拉框选项变化时的回调"""
        if index < 0 or index >= len(THEME_NAMES):
            return
        if index == 0:
            # 系统默认：禁用无边框窗口
            self.user_config.set('enable_frameless_window', 0)
            self.user_config.set('window_theme', 0)
        else:
            # 其他主题：启用无边框窗口
            self.user_config.set('enable_frameless_window', 1)
            self.user_config.set('window_theme', index)
            self.apply_window_theme(index)
        # 同步 checkBox_3 状态
        if hasattr(self, 'ui') and hasattr(self.ui, 'checkBox_3'):
            self.ui.checkBox_3.blockSignals(True)
            self.ui.checkBox_3.setChecked(index != 0)
            self.ui.checkBox_3.blockSignals(False)
        self.user_config.save()
        from PyQt5.QtWidgets import QMessageBox
        QMessageBox.information(self, "提示", "窗口风格设置已保存，重启启动器后完全生效。")

    def apply_window_theme(self, theme_index=None):
        """应用窗口风格主题
        
        参数:
            theme_index: 主题索引，None 则从配置读取
        """
        if theme_index is None:
            theme_index = self.user_config.get('window_theme', 0)
        log_info(f'[style_mixin.py] StyleMixin.apply_window_theme: 应用窗口主题 theme_index={theme_index}')
        
        # 应用全局 QSS
        window_qss = get_window_qss(theme_index)
        self._set_stylesheet_if_changed(self, window_qss)
        
        # 应用标题栏样式
        titlebar_qss = get_titlebar_style(theme_index)
        if hasattr(self, 'title_bar'):
            self._set_stylesheet_if_changed(self.title_bar, titlebar_qss)

        # 同步全局 QSS 到所有子窗口（QToolTip、QScrollBar 等风格统一）
        self._apply_theme_to_subwindows(window_qss)

    def _apply_theme_to_subwindows(self, window_qss):
        """将全局窗口主题 QSS 同步到所有子窗口
        
        对于有自己内部样式的子窗口（如 WAW 数据库、个人中心），
        将主题 QSS 追加到其已有样式之后，避免覆盖其内部样式。
        """
        # 需要同步主题的子窗口列表
        # 注意：record_system_window / waw_database_window / waw_global_data_window 是懒加载 property，
        # 使用私有变量名访问，避免触发创建
        subwindow_names = [
            'update_window',              # 更新页面 (Second/QDialog)
            'resolusion_setting_window',   # 分辨率设置 (ResolutionSetting/QDialog)
            '_kanbanniang_style_window',   # Only theme an already-created dialog.
            '_record_system_window',       # 个人中心 (PlayinfoSystem/QMainWindow) — 懒加载
            '_waw_database_window',        # WAW数据库 (WAWDatabaseWindow/QWidget) — 懒加载
            '_waw_global_data_window',     # WAW总体数据 (WawGlobalDataWindow/QDialog) — 懒加载
            '_style_change_window',        # 风格选择 (StyleChangeSystem/QWidget) — 懒加载
        ]
        for name in subwindow_names:
            sub_win = getattr(self, name, None)
            if sub_win is None:
                continue
            # 读取子窗口原有的内部样式
            existing_qss = getattr(sub_win, '_base_stylesheet', '')
            if not existing_qss:
                # 首次同步时，保存子窗口的原始样式作为基准
                existing_qss = sub_win.styleSheet() or ''
                sub_win._base_stylesheet = existing_qss
            # 将主题 QSS 追加到子窗口原有样式之后
            combined_qss = existing_qss + '\n' + window_qss
            self._set_stylesheet_if_changed(sub_win, combined_qss)
