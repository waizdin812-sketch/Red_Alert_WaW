# -*- coding: utf-8 -*-
"""UI主题/样式切换 Mixin

包含 style_change、style_change_single、style_change_ui_show 等方法。
注意：此文件较大，因为 style_change 方法本身包含大量 UI 状态分支逻辑。
"""
import os
import random
import logging

from PyQt5 import QtCore, QtMultimedia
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

SCALE_FACTOR = 1


class StyleMixin:
    """UI主题/样式切换相关方法的 Mixin"""

    def style_change_ui_show(self):
        log_info('[style_mixin.py] StyleMixin.style_change_ui_show: 打开风格选择窗口')
        def change_select_style():
            label = self.style_change_window.last_select
            if label is None:
                return
            self.ui_state = label.property('ui_state')
            self.style_change()
            self.style_change_window.close()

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
                label.setStyleSheet(style_change_ui_show_style.format(image_path=image_path))
            self.style_change_window.last_select = label

        # 连接信号
        self.style_change_window.confirm_button.clicked.connect(change_select_style)
        self.style_change_window.cancel_button.clicked.connect(self.style_change_window.close)

        # 设置双击回调：双击图片直接应用风格并关闭窗口
        self.style_change_window._double_click_callback = change_select_style

        self.style_change_window.show()
        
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
            
            self.ui.pushButton_3.setStyleSheet(style_change_single_button_style(button_name='pushButton_3', button_path=button_path, fontcolor=fontcolor))
            self.ui.pushButton.setStyleSheet(style_change_single_button_style(button_name='pushButton', button_path=button_path, fontcolor=fontcolor))
            self.ui.pushButton_4.setStyleSheet(style_change_single_button_style(button_name='pushButton_4', button_path=button_path, fontcolor=fontcolor))
            self.ui.pushButton_5.setStyleSheet(style_change_single_button_style(button_name='pushButton_5', button_path=button_path, fontcolor=fontcolor))
            self.ui.pushButton_12.setStyleSheet(style_change_single_button_style(button_name='pushButton_12', button_path=button_path, fontcolor=fontcolor))
            self.ui.pushButton_6.setStyleSheet(style_change_single_button_style(button_name='pushButton_6', button_path=button_path, fontcolor=fontcolor))
            self.ui.pushButton_7.setStyleSheet(style_change_single_button_style(button_name='pushButton_7', button_path=button_path, fontcolor=fontcolor))
            self.ui.pushButton_singleplayer.setStyleSheet(style_change_single_button_style(button_name='pushButton_singleplayer', button_path=button_path, fontcolor=fontcolor))
            self.ui.pushButton_63.setStyleSheet(style_change_single_button_style(button_name='pushButton_63', button_path=button_path, fontcolor=fontcolor))
            self.ui.frame_5.setStyleSheet("#frame_5 {border-image: url(" + image_path + ");}")
            self.ui.pushButton_50.setStyleSheet(style_change_single_button_50_style)

            self.ui.label.close()
            self.ui.frame_2.setStyleSheet(style_change_single_frame_2_style(color))
            self.ui.frame_3.setStyleSheet(style_change_single_frame_3_style(color3))
            self.ui.frame.setStyleSheet("#frame{ border-image: url(" + image_path_large + ");}")
            self.ui.tabWidget.setStyleSheet(style_change_single_tabWidget_style)
            self.ui.tab_2.setStyleSheet("background-color: rgba(0,0,0,0);")
            # 每日推荐界面
            self.ui.tab_4.setStyleSheet("background-color: rgba(0,0,0,0);")
            # 说明界面
            self.ui.tab_3.setStyleSheet("background-color: rgba(0,0,0,0);")
            self.ui.tabWidget_3.setStyleSheet(style_change_single_tabWidget_3_style)
            self.ui.tab_21.setStyleSheet("background-color: rgba(0,0,0,0);")
            self.ui.textBrowser_11.setStyleSheet("background-color: rgba(0,0,0,0);")
            self.ui.tab_22.setStyleSheet("background-color: rgba(0,0,0,0);")
            self.ui.scrollArea.setStyleSheet("background-color: rgba(0,0,0,0);")
            self.ui.scrollArea_4.setStyleSheet("background-color: rgba(0,0,0,0);")
            self.ui.scrollArea_6.setStyleSheet("background-color: rgba(0,0,0,0);")
            self.ui.scrollAreaWidgetContents.setStyleSheet("background-color: rgba(0,0,0,0);")
            self.ui.scrollAreaWidgetContents_4.setStyleSheet("background-color: rgba(0,0,0,0);")
            self.ui.scrollAreaWidgetContents_6.setStyleSheet("background-color: rgba(0,0,0,0);")
            self.ui.tab_23.setStyleSheet("background-color: rgba(0,0,0,0);")
            self.ui.textBrowser_13.setStyleSheet("background-color: rgba(0,0,0,0);")
            # 联机界面
            self.ui.tab_5.setStyleSheet("background-color: rgba(0,0,0,0);")
            self.ui.scrollArea_2.setStyleSheet("background-color: rgba(0,0,0,0);")
            self.ui.scrollAreaWidgetContents_2.setStyleSheet("background-color: rgba(0,0,0,0);")
            # 打赏界面
            self.ui.tab_6.setStyleSheet("background-color: rgba(0,0,0,0);")
            # 运行设置界面
            self.ui.tab_7.setStyleSheet("background-color: rgba(0,0,0,0);")
            self.ui.tab_10.setStyleSheet("background-color: rgba(0,0,0,0);")
            self.ui.tab_11.setStyleSheet("background-color: rgba(0,0,0,0);")
            self.ui.scrollArea_3.setStyleSheet("background-color: rgba(0,0,0,0);")
            self.ui.scrollAreaWidgetContents_3.setStyleSheet("background-color: rgba(0,0,0,0);")
            self.ui.groupBox_2.setStyleSheet("background-color: rgba(0,0,0,0);")
            self.ui.frame_4.setStyleSheet("background-color: rgba(0,0,0,0);")

            # 更新页面
            self.update_window.resize(963, 645)
            self.update_window.ui.centralwidget.setStyleSheet("#centralwidget{ border-image: url(" + image_path_large + ");}")
            self.update_window.ui.tabWidget.setStyleSheet(style_change_single_update_window_tabWidget_style)
            self.update_window.ui.label_6.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255,255,255);")
            self.update_window.ui.label.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255,255,255);")
            self.update_window.ui.label_4.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255,255,255);")
            self.update_window.ui.label_6.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255,255,255);")
            self.update_window.ui.label_9.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255,255,255);")
            self.update_window.ui.label_8.setStyleSheet(f"font: {10*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(199, 199, 199);")
            self.update_window.ui.label_11.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255, 255, 255);")
            self.update_window.ui.label_14.setStyleSheet(f"font: {10*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255, 255, 255);")
            self.update_window.ui.pushButton.setStyleSheet(style_change_single_update_window_button_style('pushButton', button_path, fontcolor))
            self.update_window.ui.pushButton_2.setStyleSheet(style_change_single_update_window_button_style('pushButton_2', button_path, fontcolor))
            self.update_window.ui.pushButton_3.setStyleSheet(style_change_single_update_window_button_style('pushButton_3', button_path, fontcolor))
            self.update_window.ui.pushButton_4.setStyleSheet(style_change_single_update_window_button_style('pushButton_4', button_path, fontcolor))
            self.update_window.ui.pushButton_5.setStyleSheet(style_change_single_update_window_button_style('pushButton_5', button_path, fontcolor))

    def style_change(self):
        log_info(f'[style_mixin.py] StyleMixin.style_change: 应用 UI 风格 ui_state={self.ui_state}')
        ui_state = self.ui_state # self.ui.comboBox_3.currentIndex()
        if not ui_state < 0:
            self.ui_state = ui_state
            self.user_config.set('ui_state', self.ui_state)
            self.user_config.save()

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
            self.ui.pushButton_3.setStyleSheet(style_change_ui_state_0_button_style('pushButton_3'))
            self.ui.pushButton_4.setStyleSheet(style_change_ui_state_0_button_style('pushButton_4'))
            self.ui.pushButton.setStyleSheet(style_change_ui_state_0_button_style('pushButton'))
            self.ui.pushButton_5.setStyleSheet(style_change_ui_state_0_button_style('pushButton_5'))
            self.ui.pushButton_12.setStyleSheet(style_change_ui_state_0_button_style('pushButton_12'))
            self.ui.pushButton_6.setStyleSheet(style_change_ui_state_0_button_style('pushButton_6'))
            self.ui.pushButton_7.setStyleSheet(style_change_ui_state_0_button_style('pushButton_7'))
            self.ui.pushButton_singleplayer.setStyleSheet(style_change_ui_state_0_button_style('pushButton_singleplayer'))
            self.ui.pushButton_63.setStyleSheet(style_change_ui_state_0_button_style('pushButton_63'))
            self.ui.frame_5.setStyleSheet("#frame_5 {border-image: url(image/show.png);}")
            self.ui.pushButton_50.setStyleSheet(style_change_ui_state_0_button_50_style)
        elif self.ui_state == 1:
            image_path = 'image/logo_style2.jpg'
            color = 'rgb(73,73, 170)'
            color2 = 'rgb(0, 0, 255)'
            color3 = 'rgb(133, 133, 133)'
            self.ui.pushButton_3.setStyleSheet(style_change_ui_state_1_button_style('pushButton_3'))
            self.ui.pushButton_4.setStyleSheet(style_change_ui_state_1_button_style('pushButton_4'))
            self.ui.pushButton.setStyleSheet(style_change_ui_state_1_button_style('pushButton'))
            self.ui.pushButton_5.setStyleSheet(style_change_ui_state_1_button_style('pushButton_5'))
            self.ui.pushButton_12.setStyleSheet(style_change_ui_state_1_button_style('pushButton_12'))
            self.ui.pushButton_6.setStyleSheet(style_change_ui_state_1_button_style('pushButton_6'))
            self.ui.pushButton_7.setStyleSheet(style_change_ui_state_1_button_style('pushButton_7'))
            self.ui.pushButton_singleplayer.setStyleSheet(style_change_ui_state_1_button_style('pushButton_singleplayer'))
            self.ui.pushButton_63.setStyleSheet(style_change_ui_state_1_button_style('pushButton_63'))
            self.ui.frame_5.setStyleSheet("#frame_5 {border-image: url(image/logo_style2.jpg);}")
            self.ui.pushButton_50.setStyleSheet(style_change_ui_state_1_button_50_style)
        elif self.ui_state == 2:
            image_path = 'image/logo_style3.jpg'
            color = 'rgb(209, 165, 133)'
            color2 = 'rgb(255, 225, 193)'
            color3 = 'rgb(85, 53, 43)'
            self.ui.pushButton_3.setStyleSheet(style_change_ui_state_2_button_style('pushButton_3'))
            self.ui.pushButton_4.setStyleSheet(style_change_ui_state_2_button_style('pushButton_4'))
            self.ui.pushButton.setStyleSheet(style_change_ui_state_2_button_style('pushButton'))
            self.ui.pushButton_5.setStyleSheet(style_change_ui_state_2_button_style('pushButton_5'))
            self.ui.pushButton_12.setStyleSheet(style_change_ui_state_2_button_style('pushButton_12'))
            self.ui.pushButton_6.setStyleSheet(style_change_ui_state_2_button_style('pushButton_6'))    
            self.ui.pushButton_7.setStyleSheet(style_change_ui_state_2_button_style('pushButton_7'))    
            self.ui.pushButton_singleplayer.setStyleSheet(style_change_ui_state_2_button_style('pushButton_singleplayer'))
            self.ui.pushButton_63.setStyleSheet(style_change_ui_state_2_button_style('pushButton_63'))
            self.ui.frame_5.setStyleSheet("#frame_5 {border-image: url(image/logo_style3.jpg);}")
            self.ui.pushButton_50.setStyleSheet(style_change_ui_state_2_button_50_style)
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
            self.ui.pushButton_3.setStyleSheet(buttons['pushButton_3'])
            self.ui.pushButton_4.setStyleSheet(buttons['pushButton_4'])
            self.ui.pushButton.setStyleSheet(buttons['pushButton'])
            self.ui.pushButton_5.setStyleSheet(buttons['pushButton_5'])
            self.ui.pushButton_12.setStyleSheet(buttons['pushButton_12'])
            self.ui.pushButton_6.setStyleSheet(buttons['pushButton_6'])
            self.ui.pushButton_7.setStyleSheet(buttons['pushButton_7'])
            self.ui.pushButton_singleplayer.setStyleSheet(buttons.get('pushButton_singleplayer', buttons['pushButton_7']))
            self.ui.pushButton_63.setStyleSheet(buttons.get('pushButton_63', buttons['pushButton_7']))
            # 设置logo和版本按钮样式
            self.ui.frame_5.setStyleSheet(buttons['frame_5'])
            if buttons['pushButton_50'] is not None:
                self.ui.pushButton_50.setStyleSheet(buttons['pushButton_50'])
            else:
                self.ui.pushButton_50.setStyleSheet(style_change_single_button_50_style)
        # self.movie = QMovie(image_path)
        # self.ui.label.setMovie(self.movie)
        # self.movie.start()
        if self.ui_state < 15:
            self.ui.label.show()
            self.ui.frame_2.setStyleSheet(style_change_single_frame_2_style(color))
            # self.ui.tab.setStyleSheet(f"background-color: {color};")
            self.ui.tab_2.setStyleSheet(f"background-color: {color};")
            self.ui.tab_3.setStyleSheet(f"background-color: {color};")
            self.ui.textBrowser_11.setStyleSheet(f"background-color: {color};\n"
"alternate-background-color: rgb(255, 255, 0);")
            # self.ui.textBrowser_12.setStyleSheet(f"background-color: {color};\n"
# "alternate-background-color: rgb(255, 255, 0);")
            self.ui.scrollArea.setStyleSheet(f"background-color: {color};")
            self.ui.scrollArea_4.setStyleSheet(f"background-color: {color};")
            self.ui.scrollArea_6.setStyleSheet(f"background-color: {color};")
            self.ui.textBrowser_13.setStyleSheet(f"background-color: {color};")
            self.ui.tab_4.setStyleSheet(f"background-color: {color};")
            self.ui.tab_5.setStyleSheet(f"background-color: {color};")
            self.ui.scrollArea_2.setStyleSheet(f"background-color: {color};")
            self.ui.tab_6.setStyleSheet(f"background-color: {color};")
            self.ui.tab_7.setStyleSheet(f"background-color: {color};")
            self.ui.tab_10.setStyleSheet(f"background-color: {color};")
            self.ui.tab_11.setStyleSheet(f"background-color: {color};")
            self.ui.tab_21.setStyleSheet(f"background-color: {color};")
            self.ui.tab_22.setStyleSheet(f"background-color: {color};")
            self.ui.tab_23.setStyleSheet(f"background-color: {color};")
            # self.ui.tab_24.setStyleSheet(f"background-color: {color};")
            # self.ui.groupBox.setStyleSheet(f"background-color: {color};")
            # self.ui.groupBox_3.setStyleSheet(f"background-color: {color};")
            self.ui.scrollAreaWidgetContents.setStyleSheet(f"background-color: {color};")
            self.ui.scrollAreaWidgetContents_4.setStyleSheet(f"background-color: {color};")
            self.ui.scrollAreaWidgetContents_6.setStyleSheet(f"background-color: {color};")
            self.ui.scrollAreaWidgetContents_3.setStyleSheet(f"background-color: {color};")
            self.ui.scrollAreaWidgetContents_2.setStyleSheet(f"background-color: {color};")
            self.ui.frame.setStyleSheet("#frame{\n"
f"    background-color: {color};\n"
"}")
            self.ui.frame_4.setStyleSheet(f"background-color: {color};")
            self.ui.tabWidget.setStyleSheet(style_change_tabWidget_with_color_style(color))
            self.ui.tabWidget_3.setStyleSheet(style_change_tabWidget_3_with_color_style(color, color2))
            self.ui.frame_3.setStyleSheet(style_change_single_frame_3_style(color3))
            
            #更新页面
            self.update_window.resize(963, 345)
            self.update_window.ui.centralwidget.setStyleSheet("#centralwidget{}")
            self.update_window.ui.tabWidget.setStyleSheet(style_change_update_window_tabWidget_plain_style)
            self.update_window.ui.label_6.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(0, 0, 0);")
            self.update_window.ui.label.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(0, 0, 0);")
            self.update_window.ui.label_4.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(0, 0, 0);")
            self.update_window.ui.label_6.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(0, 0, 0);")
            self.update_window.ui.label_9.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(0, 0, 0);")
            self.update_window.ui.label_8.setStyleSheet(f"font: {10*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(94, 94, 94);")
            self.update_window.ui.label_11.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(0, 0, 0);")
            self.update_window.ui.label_14.setStyleSheet(f"font: {10*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(0, 0, 0);")
            self.update_window.ui.pushButton.setStyleSheet(f"font: {12*SCALE_FACTOR}pt \"微软雅黑\";")
            self.update_window.ui.pushButton_2.setStyleSheet(f"font: {12*SCALE_FACTOR}pt \"微软雅黑\";")
            self.update_window.ui.pushButton_3.setStyleSheet(f"font: {12*SCALE_FACTOR}pt \"微软雅黑\";")
            self.update_window.ui.pushButton_4.setStyleSheet(f"font: {12*SCALE_FACTOR}pt \"微软雅黑\";")
            self.update_window.ui.pushButton_5.setStyleSheet(f"font: {12*SCALE_FACTOR}pt \"微软雅黑\";")
        elif self.ui_state == 15:
            self.ui.label.close()
            self.ui.frame_2.setStyleSheet(style_change_single_frame_2_style(color))
            self.ui.frame_3.setStyleSheet(style_change_single_frame_3_style(color3))
            self.ui.tabWidget.setStyleSheet(style_change_single_tabWidget_style)
            self.ui.frame.setStyleSheet("#frame{ border-image: url(image/logo_style15_large.jpg);}")
            self.ui.tabWidget_3.setStyleSheet(style_change_single_tabWidget_3_style)
            apply_transparent_bg_to_common_widgets(self.ui)

            # 更新页面
            self.update_window.resize(963, 645)
            self.update_window.ui.centralwidget.setStyleSheet("#centralwidget{ border-image: url(image/logo_style15_large.jpg);}")
            self.update_window.ui.tabWidget.setStyleSheet(style_change_single_update_window_tabWidget_style)
            self.update_window.ui.label_6.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255,255,255);")
            self.update_window.ui.label.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255,255,255);")
            self.update_window.ui.label_4.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255,255,255);")
            self.update_window.ui.label_6.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255,255,255);")
            self.update_window.ui.label_9.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255,255,255);")
            self.update_window.ui.label_8.setStyleSheet(f"font: {10*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(199, 199, 199);")
            self.update_window.ui.label_11.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255, 255, 255);")
            self.update_window.ui.label_14.setStyleSheet(f"font: {10*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255, 255, 255);")
            # 更新窗口按钮样式（使用配置驱动）
            _uw_btns = get_update_window_styles(15, fontcolor)
            self.update_window.ui.pushButton.setStyleSheet(_uw_btns['pushButton'])
            self.update_window.ui.pushButton_2.setStyleSheet(_uw_btns['pushButton_2'])
            self.update_window.ui.pushButton_3.setStyleSheet(_uw_btns['pushButton_3'])
            self.update_window.ui.pushButton_4.setStyleSheet(_uw_btns['pushButton_4'])
            self.update_window.ui.pushButton_5.setStyleSheet(_uw_btns['pushButton_5'])
        elif self.ui_state == 16:
            self.ui.label.close()
            self.ui.frame_2.setStyleSheet(style_change_single_frame_2_style(color))
            self.ui.frame_3.setStyleSheet(style_change_single_frame_3_style(color3))
            self.ui.frame.setStyleSheet("#frame{ border-image: url(image/logo_style16_large.jpg);}")
            self.ui.tabWidget.setStyleSheet(style_change_single_tabWidget_style)
            self.ui.tabWidget_3.setStyleSheet(style_change_single_tabWidget_3_style)
            apply_transparent_bg_to_common_widgets(self.ui)

            # 更新页面
            self.update_window.resize(963, 645)
            self.update_window.ui.centralwidget.setStyleSheet("#centralwidget{ border-image: url(image/logo_style16_large.jpg);}")
            self.update_window.ui.tabWidget.setStyleSheet(style_change_single_update_window_tabWidget_style)
            self.update_window.ui.label_6.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255,255,255);")
            self.update_window.ui.label.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255,255,255);")
            self.update_window.ui.label_4.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255,255,255);")
            self.update_window.ui.label_6.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255,255,255);")
            self.update_window.ui.label_9.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255,255,255);")
            self.update_window.ui.label_8.setStyleSheet(f"font: {10*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(199, 199, 199);")
            self.update_window.ui.label_11.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255, 255, 255);")
            self.update_window.ui.label_14.setStyleSheet(f"font: {10*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255, 255, 255);")
            # 更新窗口按钮样式（使用配置驱动）
            _uw_btns = get_update_window_styles(16, fontcolor)
            self.update_window.ui.pushButton.setStyleSheet(_uw_btns['pushButton'])
            self.update_window.ui.pushButton_2.setStyleSheet(_uw_btns['pushButton_2'])
            self.update_window.ui.pushButton_3.setStyleSheet(_uw_btns['pushButton_3'])
            self.update_window.ui.pushButton_4.setStyleSheet(_uw_btns['pushButton_4'])
            self.update_window.ui.pushButton_5.setStyleSheet(_uw_btns['pushButton_5'])
        elif self.ui_state == 17:
            self.ui.label.close()
            self.ui.frame_2.setStyleSheet(style_change_single_frame_2_style(color))
            self.ui.frame_3.setStyleSheet(style_change_single_frame_3_style(color3))
            self.ui.frame.setStyleSheet("#frame{ border-image: url(image/logo_style17_large.png);}")
            self.ui.tabWidget.setStyleSheet(style_change_single_tabWidget_style)
            self.ui.tabWidget_3.setStyleSheet(style_change_single_tabWidget_3_style)
            apply_transparent_bg_to_common_widgets(self.ui)

            # 更新页面
            self.update_window.resize(963, 645)
            self.update_window.ui.centralwidget.setStyleSheet("#centralwidget{ border-image: url(image/logo_style17_large.png);}")
            self.update_window.ui.tabWidget.setStyleSheet(style_change_single_update_window_tabWidget_style)
            self.update_window.ui.label_6.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255,255,255);")
            self.update_window.ui.label.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255,255,255);")
            self.update_window.ui.label_4.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255,255,255);")
            self.update_window.ui.label_6.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255,255,255);")
            self.update_window.ui.label_9.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255,255,255);")
            self.update_window.ui.label_8.setStyleSheet(f"font: {10*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(199, 199, 199);")
            self.update_window.ui.label_11.setStyleSheet(f"font: {16*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255, 255, 255);")
            self.update_window.ui.label_14.setStyleSheet(f"font: {10*SCALE_FACTOR}pt \"微软雅黑\"; color: rgb(255, 255, 255);")
            # 更新窗口按钮样式（使用配置驱动）
            _uw_btns = get_update_window_styles(17, fontcolor)
            self.update_window.ui.pushButton.setStyleSheet(_uw_btns['pushButton'])
            self.update_window.ui.pushButton_2.setStyleSheet(_uw_btns['pushButton_2'])
            self.update_window.ui.pushButton_3.setStyleSheet(_uw_btns['pushButton_3'])
            self.update_window.ui.pushButton_4.setStyleSheet(_uw_btns['pushButton_4'])
            self.update_window.ui.pushButton_5.setStyleSheet(_uw_btns['pushButton_5'])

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

        self.sound_name = self.paths.sound_file(self.ui_state)
        con = QtMultimedia.QMediaContent(QUrl.fromLocalFile(self.sound_name))
        self.sound_player.setMedia(con)
        self.sound_player.setVolume(50.0)

    def _init_style_and_sound(self):
        """初始化UI主题样式和音效"""
        log_info('[style_mixin.py] StyleMixin._init_style_and_sound: 开始初始化样式和音效')
        # 初始化UI（从统一配置读取）
        self.ui_state_path = self.paths.ui_lst  # 保留兼容引用
        self.ui_state = self.user_config.get('ui_state', 0)

        self.ui.pushButton_49.clicked.connect(self.style_change_ui_show)

        # --- 窗口风格下拉框初始化 ---
        self._init_window_theme_combobox()
        
        # 音效设置
        self.sound_player = QtMultimedia.QMediaPlayer() # 负责音效
        self.sound_name = self.paths.sound_file(self.ui_state)
        con = QtMultimedia.QMediaContent(QUrl.fromLocalFile(self.sound_name))
        self.sound_player.setMedia(con)
        self.sound_player.setVolume(50.0)

        with open('Woldata.key', 'r') as f:
            data = f.readline()
        label = data[-12:-10]
        self.ui.label_16.setText(_translate("MainWindow", f"当前序列号：{label}"))

        # 国家介绍界面视频按钮设置
        self.current_showing_index = []
        self.ui.graphicsView_9.mousePressEvent = self.mp4_link
        self.mp4_linkviewlist = [self.ui.graphicsView_9]
        self.mp4_labelviewlist = [self.ui.label_97]
        # 国家介绍界面单位按钮设置
        self.t1viewlist = []
        for i in range(4, 9):
            name = f'graphicsView_{i}'
            getattr(self.ui, name).mousePressEvent = self.unit_show
            self.t1viewlist.append([getattr(self.ui, name)])
        self.ui.pushButton_52.clicked.connect(self.music_pause)
        self.ui.pushButton_11.clicked.connect(self.switch_muisc)

        self.ui.graphicsView_4.moveEvent = self.cc_link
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
        self.setStyleSheet(window_qss)
        
        # 应用标题栏样式
        titlebar_qss = get_titlebar_style(theme_index)
        if hasattr(self, 'title_bar'):
            self.title_bar.setStyleSheet(titlebar_qss)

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
            'kanbanniang_style_window',    # 看板娘风格选择 (KanbanniangStyle/QDialog)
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
            sub_win.setStyleSheet(combined_qss)
