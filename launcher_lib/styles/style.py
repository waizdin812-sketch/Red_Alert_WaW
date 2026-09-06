from PyQt5 import QtCore
from launcher_lib.core.config import (
    UI_FONT_BASE_POINT_SIZE,
    GAME_HELP_TAB_BASE_WIDTH,
    GAME_HELP_TAB_BASE_HEIGHT,
    UPDATE_GAME_TAB_BASE_WIDTH,
    UPDATE_GAME_TAB_BASE_HEIGHT,
)

_translate = QtCore.QCoreApplication.translate

SCALE_FACTOR = 1

OnlineDetectThread_style = {
    'combo_box_style': "#comboBox_2{\n"
                                                       "    border: 2px solid #f3f3f3;\n"
                                                       "    padding: 1px 2px 1px 2px;\n"
                                                       "    background-color: rgb(237, 242, 255);\n"
                                                       "    text-align:bottom;\n"
                                                       f"    font: {14*SCALE_FACTOR}pt \"微软雅黑\";\n"
                                                       "    color: rgb(0,200,0);\n"
                                                       "    border-radius: 12px;\n"
                                                       "    min-width: 12em;\n"
                                                       "    border-style:solid;\n"
                                                       "    border-width:2px;\n"
                                                       "    border-color:rgb(0, 0, 0);\n"
                                                       "    padding-left: 10px;\n"
                                                       "}\n"
                                                       "\n"
                                                       "#comboBox_2::drop-down {\n"
                                                       "    subcontrol-origin: padding;\n"
                                                       "    subcontrol-position: top right;/*放于右方顶部*/\n"
                                                       "    width: 50px;/*设置按钮范围宽度*/\n"
                                                       "     border-radius: 15px;\n"
                                                       "    border-left-width: 1px;\n"
                                                       "    border-left-color: darkgray;\n"
                                                       "    border-left-style: solid;\n"
                                                       "\n"
                                                       "    border-top-right-radius: 3px;/*设置边框圆角*/\n"
                                                       "    border-bottom-right-radius: 3px;\n"
                                                       "    padding-right: -10px;\n"
                                                       "}\n"
                                                       "\n"
                                                       "#comboBox_2::down-arrow {\n"
                                                       "    border: none;\n"
                                                       "    background: transparent;\n"
                                                       "    image: url(\\\"./image/down.png\\\");\n"
                                                       "    width: 30px;\n"
                                                       "    height: 25px;\n"
                                                       "}\n"
                                                       "\n"
                                                       "#comboBox_2 QAbstractItemView {\n"
                                                       "    border: 2px solid #f3f3f3;\n"
                                                       "    background-color: rgba(237, 242, 255, 1);\n"
                                                       "    border-radius: 15px;\n"
                                                       "    padding: 1px 2px 1px 2px; \n"
                                                       "    min-width: 9em; \n"
                                                       "}\n"
                                                       "\n"
                                                       "#comboBox_2 QAbstractItemView::item {\n"
                                                       "    border-radius: 15px;\n"
                                                       "    height: 30px;  \n"
                                                       "    background-color: rgb(237, 242, 255);\n"
                                                       "\n"
                                                       "}\n"
                                                       "\n"
                                                       "/*以下部分不知为何不生效，有待调试*/\n"
                                                       "/* 下拉后，整个下拉窗体越过每项的样式 */\n"
                                                       "#comboBox_2 QAbstractItemView::item:hover {\n"
                                                       "    color: #FFFFF0;\n"
                                                       "       /* 整个下拉窗体越过每项的背景色 */\n"
                                                       "    background-color: rgb(98, 0, 255);\n"
                                                       "}\n"
                                                       "\n"
                                                       "/* 下拉后，整个下拉窗体被选择的每项的样式 */\n"
                                                       "#comboBox_2 QAbstractItemView::item:selected {\n"
                                                       "    color: #FFFFF0;\n"
                                                       "    background-color: rgb(0, 85, 200);\n"
                                                       "}",
    'combo_box_style_connected': "#comboBox_2{\n"
                                                       "    border: 2px solid #f3f3f3;\n"
                                                       "    padding: 1px 2px 1px 2px;\n"
                                                       "    background-color: rgb(237, 242, 255);\n"
                                                       "    text-align:bottom;\n"
                                                       f"    font: {14*SCALE_FACTOR}pt \"微软雅黑\";\n"
                                                       "    color: rgb(0,200,0);\n"
                                                       "    border-radius: 12px;\n"
                                                       "    min-width: 12em;\n"
                                                       "    border-style:solid;\n"
                                                       "    border-width:2px;\n"
                                                       "    border-color:rgb(0, 0, 0);\n"
                                                       "    padding-left: 10px;\n"
                                                       "}\n"
                                                       "\n"
                                                       "#comboBox_2::drop-down {\n"
                                                       "    subcontrol-origin: padding;\n"
                                                       "    subcontrol-position: top right;/*放于右方顶部*/\n"
                                                       "    width: 50px;/*设置按钮范围宽度*/\n"
                                                       "     border-radius: 15px;\n"
                                                       "    border-left-width: 1px;\n"
                                                       "    border-left-color: darkgray;\n"
                                                       "    border-left-style: solid;\n"
                                                       "\n"
                                                       "    border-top-right-radius: 3px;/*设置边框圆角*/\n"
                                                       "    border-bottom-right-radius: 3px;\n"
                                                       "    padding-right: -10px;\n"
                                                       "}\n"
                                                       "\n"
                                                       "#comboBox_2::down-arrow {\n"
                                                       "    border: none;\n"
                                                       "    background: transparent;\n"
                                                       "    image: url(\\\"./image/down.png\\\");\n"
                                                       "    width: 30px;\n"
                                                       "    height: 25px;\n"
                                                       "}\n"
                                                       "\n"
                                                       "#comboBox_2 QAbstractItemView {\n"
                                                       "    border: 2px solid #f3f3f3;\n"
                                                       "    background-color: rgba(237, 242, 255, 1);\n"
                                                       "    border-radius: 15px;\n"
                                                       "    padding: 1px 2px 1px 2px; \n"
                                                       "    min-width: 9em; \n"
                                                       "}\n"
                                                       "\n"
                                                       "#comboBox_2 QAbstractItemView::item {\n"
                                                       "    border-radius: 15px;\n"
                                                       "    height: 30px;  \n"
                                                       "    background-color: rgb(237, 242, 255);\n"
                                                       "\n"
                                                       "}\n"
                                                       "\n"
                                                       "/*以下部分不知为何不生效，有待调试*/\n"
                                                       "/* 下拉后，整个下拉窗体越过每项的样式 */\n"
                                                       "#comboBox_2 QAbstractItemView::item:hover {\n"
                                                       "    color: #FFFFF0;\n"
                                                       "       /* 整个下拉窗体越过每项的背景色 */\n"
                                                       "    background-color: rgb(98, 0, 255);\n"
                                                       "}\n"
                                                       "\n"
                                                       "/* 下拉后，整个下拉窗体被选择的每项的样式 */\n"
                                                       "#comboBox_2 QAbstractItemView::item:selected {\n"
                                                       "    color: #FFFFF0;\n"
                                                       "    background-color: rgb(0, 85, 200);\n"
                                                       "}",
    'label_status_style_red': "border-radius: 10px; \n"
                                                "border:3px groove gray;\n"
                                                "border-style: outset;\n"
                                                "background-color: rgb(255, 0, 0)",
    'label_status_style_green': "border-radius: 10px; \n"
                                                    "border:3px groove gray;\n"
                                                    "border-style: outset;\n"
                                                    "background-color: rgb(0, 255, 0)",
    'button_style': "#pushButton_8{\n"
                                                     f"    font: {13*SCALE_FACTOR}pt \"微软雅黑\";\n"
                                                     "    color: #2f3640;\n"
                                                     "    background-color: #f5f6fa;\n"
                                                     "    border-color: #2f3640;\n"
                                                     "    border-radius: 15px;\n"
                                                     "    border-style: solid;\n"
                                                     "    border-width: 2px;\n"
                                                     "    padding: 5px;\n"
                                                     "}\n"
                                                     "\n"
                                                     "/**鼠标停留在按钮上的样式**/\n"
                                                     "#pushButton_8::hover{    \n"
                                                     "    color: #FFFFFF;\n"
                                                     "    background-color: #CC0000; /**#718093;**/\n"
                                                     "    border-color: #2f3640;\n"
                                                     "}\n"
                                                     "\n"
                                                     "/**鼠标按压下去的样式**/\n"
                                                     "#pushButton_8::pressed,QPushButton::checked{\n"
                                                     "    color: #FFFFFF;\n"
                                                     "    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
                                                     "}\n"
                                                     "\n"
                                                     "/**按钮失能情况下样式**/\n"
                                                     "#pushButton_8::disabled{\n"
                                                     "    color: #FFFFFF;\n"
                                                     "    background-color: #dcdde1;\n"
                                                     "    border-color: #dcdde1;\n"
                                                     "}",
}

OnlineThread_style = {
    'label_status_style_red': "border-radius: 10px; \n"
                                        "border:3px groove gray;\n"
                                        "border-style: outset;\n"
                                        "background-color: rgb(255, 0, 0)",
    'label_status_style_green': "border-radius: 10px; \n"
                                        "border:3px groove gray;\n"
                                        "border-style: outset;\n"
                                        "background-color: rgb(0, 255, 0)",
    'label_status_style_black': "border-radius: 10px; \n"
                                        "border:3px groove gray;\n"
                                        "border-style: outset;\n"
                                        "background-color: rgb(0, 0, 0)",
    'button_style': "#pushButton_8{\n"
                                             f"    font: {13*SCALE_FACTOR}pt \"微软雅黑\";\n"
                                             "    color: #000000;\n"
                                             "    background-color: #f5f6fa;\n"
                                             "    border-color: #2f3640;\n"
                                             "    border-radius: 15px;\n"
                                             "    border-style: solid;\n"
                                             "    border-width: 2px;\n"
                                             "    padding: 5px;\n"
                                             "}\n"
                                             "\n"
                                             "/**鼠标停留在按钮上的样式**/\n"
                                             "#pushButton_8::hover{    \n"
                                             "    color: #000000;\n"
                                             "    background-color: #CC0000; /**#718093;**/\n"
                                             "    border-color: #2f3640;\n"
                                             "}\n"
                                             "\n"
                                             "/**鼠标按压下去的样式**/\n"
                                             "#pushButton_8::pressed,QPushButton::checked{\n"
                                             "    color: #000000;\n"
                                             "    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
                                             "}\n"
                                             "\n"
                                             "/**按钮失能情况下样式**/\n"
                                             "#pushButton_8::disabled{\n"
                                             "    color: #000000;\n"
                                             "    background-color: #dcdde1;\n"
                                             "    border-color: #dcdde1;\n"
                                             "}",
    'combo_box_style': "#comboBox_2{\n"
                                           "    border: 2px solid #f3f3f3;\n"
                                           "    padding: 1px 2px 1px 2px;\n"
                                           "    background-color: rgb(237, 242, 255);\n"
                                           "    text-align:bottom;\n"
                                           f"    font: {14*SCALE_FACTOR}pt \"微软雅黑\";\n"
                                           "    color: grey;\n"
                                           "    border-radius: 12px;\n"
                                           "    min-width: 12em;\n"
                                           "    border-style:solid;\n"
                                           "    border-width:2px;\n"
                                           "    border-color:rgb(0, 0, 0);\n"
                                           "    padding-left: 10px;\n"
                                           "}\n"
                                           "\n"
                                           "#comboBox_2::drop-down {\n"
                                           "    subcontrol-origin: padding;\n"
                                           "    subcontrol-position: top right;/*放于右方顶部*/\n"
                                           "    width: 50px;/*设置按钮范围宽度*/\n"
                                           "     border-radius: 15px;\n"
                                           "    border-left-width: 1px;\n"
                                           "    border-left-color: darkgray;\n"
                                           "    border-left-style: solid;\n"
                                           "\n"
                                           "    border-top-right-radius: 3px;/*设置边框圆角*/\n"
                                           "    border-bottom-right-radius: 3px;\n"
                                           "    padding-right: -10px;\n"
                                           "}\n"
                                           "\n"
                                           "#comboBox_2::down-arrow {\n"
                                           "    border: none;\n"
                                           "    background: transparent;\n"
                                           "    image: url(\\\"./image/down.png\\\");\n"
                                           "    width: 30px;\n"
                                           "    height: 25px;\n"
                                           "}\n"
                                           "\n"
                                           "#comboBox_2 QAbstractItemView {\n"
                                           "    border: 2px solid #f3f3f3;\n"
                                           "    background-color: rgba(237, 242, 255, 1);\n"
                                           "    border-radius: 15px;\n"
                                           "    padding: 1px 2px 1px 2px; \n"
                                           "    min-width: 9em; \n"
                                           "}\n"
                                           "\n"
                                           "#comboBox_2 QAbstractItemView::item {\n"
                                           "    border-radius: 15px;\n"
                                           "    height: 30px;  \n"
                                           "    background-color: rgb(237, 242, 255);\n"
                                           "\n"
                                           "}\n"
                                           "\n"
                                           "/*以下部分不知为何不生效，有待调试*/\n"
                                           "/* 下拉后，整个下拉窗体越过每项的样式 */\n"
                                           "#comboBox_2 QAbstractItemView::item:hover {\n"
                                           "    color: #FFFFF0;\n"
                                           "       /* 整个下拉窗体越过每项的背景色 */\n"
                                           "    background-color: rgb(98, 0, 255);\n"
                                           "}\n"
                                           "\n"
                                           "/* 下拉后，整个下拉窗体被选择的每项的样式 */\n"
                                           "#comboBox_2 QAbstractItemView::item:selected {\n"
                                           "    color: #FFFFF0;\n"
                                           "    background-color: rgb(0, 85, 200);\n"
                                           "}",
    'button_style_2': "#pushButton_8{\n"
                                             f"    font: {13*SCALE_FACTOR}pt \"微软雅黑\";\n"
                                             "    color: #2f3640;\n"
                                             "    background-color: #f5f6fa;\n"
                                             "    border-color: #2f3640;\n"
                                             "    border-radius: 15px;\n"
                                             "    border-style: solid;\n"
                                             "    border-width: 2px;\n"
                                             "    padding: 5px;\n"
                                             "}\n"
                                             "\n"
                                             "/**鼠标停留在按钮上的样式**/\n"
                                             "#pushButton_8::hover{    \n"
                                             "    color: #FFFFFF;\n"
                                             "    background-color: #CC0000; /**#718093;**/\n"
                                             "    border-color: #2f3640;\n"
                                             "}\n"
                                             "\n"
                                             "/**鼠标按压下去的样式**/\n"
                                             "#pushButton_8::pressed,QPushButton::checked{\n"
                                             "    color: #FFFFFF;\n"
                                             "    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
                                             "}\n"
                                             "\n"
                                             "/**按钮失能情况下样式**/\n"
                                             "#pushButton_8::disabled{\n"
                                             "    color: #FFFFFF;\n"
                                             "    background-color: #dcdde1;\n"
                                             "    border-color: #dcdde1;\n"
                                             "}",
    'combo_box_style_2': "#comboBox_2{\n"
                                               "    border: 2px solid #f3f3f3;\n"
                                               "    padding: 1px 2px 1px 2px;\n"
                                               "    background-color: rgb(237, 242, 255);\n"
                                               "    text-align:bottom;\n"
                                               f"    font: {14*SCALE_FACTOR}pt \"微软雅黑\";\n"
                                               "    color: rgb(0,200,0);\n"
                                               "    border-radius: 12px;\n"
                                               "    min-width: 12em;\n"
                                               "    border-style:solid;\n"
                                               "    border-width:2px;\n"
                                               "    border-color:rgb(0, 0, 0);\n"
                                               "    padding-left: 10px;\n"
                                               "}\n"
                                               "\n"
                                               "#comboBox_2::drop-down {\n"
                                               "    subcontrol-origin: padding;\n"
                                               "    subcontrol-position: top right;/*放于右方顶部*/\n"
                                               "    width: 50px;/*设置按钮范围宽度*/\n"
                                               "     border-radius: 15px;\n"
                                               "    border-left-width: 1px;\n"
                                               "    border-left-color: darkgray;\n"
                                               "    border-left-style: solid;\n"
                                               "\n"
                                               "    border-top-right-radius: 3px;/*设置边框圆角*/\n"
                                               "    border-bottom-right-radius: 3px;\n"
                                               "    padding-right: -10px;\n"
                                               "}\n"
                                               "\n"
                                               "#comboBox_2::down-arrow {\n"
                                               "    border: none;\n"
                                               "    background: transparent;\n"
                                               "    image: url(\\\"./image/down.png\\\");\n"
                                               "    width: 30px;\n"
                                               "    height: 25px;\n"
                                               "}\n"
                                               "\n"
                                               "#comboBox_2 QAbstractItemView {\n"
                                               "    border: 2px solid #f3f3f3;\n"
                                               "    background-color: rgba(237, 242, 255, 1);\n"
                                               "    border-radius: 15px;\n"
                                               "    padding: 1px 2px 1px 2px; \n"
                                               "    min-width: 9em; \n"
                                               "}\n"
                                               "\n"
                                               "#comboBox_2 QAbstractItemView::item {\n"
                                               "    border-radius: 15px;\n"
                                               "    height: 30px;  \n"
                                               "    background-color: rgb(237, 242, 255);\n"
                                               "\n"
                                               "}\n"
                                               "\n"
                                               "/*以下部分不知为何不生效，有待调试*/\n"
                                               "/* 下拉后，整个下拉窗体越过每项的样式 */\n"
                                               "#comboBox_2 QAbstractItemView::item:hover {\n"
                                               "    color: #FFFFF0;\n"
                                               "       /* 整个下拉窗体越过每项的背景色 */\n"
                                               "    background-color: rgb(98, 0, 255);\n"
                                               "}\n"
                                               "\n"
                                               "/* 下拉后，整个下拉窗体被选择的每项的样式 */\n"
                                               "#comboBox_2 QAbstractItemView::item:selected {\n"
                                               "    color: #FFFFF0;\n"
                                               "    background-color: rgb(0, 85, 200);\n"
                                               "}",
    'combo_box_style_3': "#comboBox_2{\n"
                                               "    border: 2px solid #f3f3f3;\n"
                                               "    padding: 1px 2px 1px 2px;\n"
                                               "    background-color: rgb(237, 242, 255);\n"
                                               "    text-align:bottom;\n"
                                               f"    font: {14*SCALE_FACTOR}pt \"微软雅黑\";\n"
                                               "    color: rgb(19,19,19);\n"
                                               "    border-radius: 12px;\n"
                                               "    min-width: 12em;\n"
                                               "    border-style:solid;\n"
                                               "    border-width:2px;\n"
                                               "    border-color:rgb(0, 0, 0);\n"
                                               "    padding-left: 10px;\n"
                                               "}\n"
                                               "\n"
                                               "#comboBox_2::drop-down {\n"
                                               "    subcontrol-origin: padding;\n"
                                               "    subcontrol-position: top right;/*放于右方顶部*/\n"
                                               "    width: 50px;/*设置按钮范围宽度*/\n"
                                               "     border-radius: 15px;\n"
                                               "    border-left-width: 1px;\n"
                                               "    border-left-color: darkgray;\n"
                                               "    border-left-style: solid;\n"
                                               "\n"
                                               "    border-top-right-radius: 3px;/*设置边框圆角*/\n"
                                               "    border-bottom-right-radius: 3px;\n"
                                               "    padding-right: -10px;\n"
                                               "}\n"
                                               "\n"
                                               "#comboBox_2::down-arrow {\n"
                                               "    border: none;\n"
                                               "    background: transparent;\n"
                                               "    image: url(\\\"./image/down.png\\\");\n"
                                               "    width: 30px;\n"
                                               "    height: 25px;\n"
                                               "}\n"
                                               "\n"
                                               "#comboBox_2 QAbstractItemView {\n"
                                               "    border: 2px solid #f3f3f3;\n"
                                               "    background-color: rgba(237, 242, 255, 1);\n"
                                               "    border-radius: 15px;\n"
                                               "    padding: 1px 2px 1px 2px; \n"
                                               "    min-width: 9em; \n"
                                               "}\n"
                                               "\n"
                                               "#comboBox_2 QAbstractItemView::item {\n"
                                               "    border-radius: 15px;\n"
                                               "    height: 30px;  \n"
                                               "    background-color: rgb(237, 242, 255);\n"
                                               "\n"
                                               "}\n"
                                               "\n"
                                               "/*以下部分不知为何不生效，有待调试*/\n"
                                               "/* 下拉后，整个下拉窗体越过每项的样式 */\n"
                                               "#comboBox_2 QAbstractItemView::item:hover {\n"
                                               "    color: #FFFFF0;\n"
                                               "       /* 整个下拉窗体越过每项的背景色 */\n"
                                               "    background-color: rgb(98, 0, 255);\n"
                                               "}\n"
                                               "\n"
                                               "/* 下拉后，整个下拉窗体被选择的每项的样式 */\n"
                                               "#comboBox_2 QAbstractItemView::item:selected {\n"
                                               "    color: #FFFFF0;\n"
                                               "    background-color: rgb(0, 85, 200);\n"
                                               "}"                                                                     
}

kbn_qipao_label_style = (
    "#kbn_qipao_label{\n"
    f"    font: {15*SCALE_FACTOR}pt \"微软雅黑\";\n"
    "    color: #2f3640;\n"
    "    background-color: #f5f6fa;\n"
    "    border-color: #2f3640;\n"
    "    border-radius: 15px;\n"
    "    border-style: solid;\n"
    "    border-width: 4px;\n"
    "    padding: 5px;\n"
    "}"
)

kbn_qipao_label_style2 = (
    "#kbn_qipao_label{\n"
    f"    font: {15*SCALE_FACTOR}pt \"微软雅黑\";\n"
    "    color: #2f3640;\n"
    "    background-color: #f5f6fa;\n"
    "    border-color: #f5f6fa;\n"
    "    border-style: solid;\n"
    "    border-width: 4px;\n"
    "    padding: 5px;\n"
    "}"
)

kanbanniang_rightkey_button_style = """
QPushButton#customButton {
    font: {13*FACTOR}pt "微软雅黑";
    color: #2f3640;
    background-color: #f5f6fa;
    border-color: #2f3640;
    border-style: solid;
    border-radius: 5px;
    border-width: 2px;
    padding: 5px;
}

QPushButton#customButton::hover {
    color: #202020;
    background-color: #dddddd;
}

QPushButton#customButton::pressed, QPushButton#customButton::checked {
    color: #FFFFFF;
    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);
}

QPushButton#customButton::disabled {
    color: #FFFFFF;
    background-color: #dddddd;
    border-color: #dddddd;
}
"""

kanbanniang_rightkey_frame_style = (
    "#frame{\n"
"    background-color: #ffffff;\n"                                     
"    border-color: #2f3640;\n"
"    border-style: solid;\n"
"    border-width: 2px;\n"
"}"
)

def kanbanniang_rightkey_tlabel_style(stype=1, name=None, kbn_avatar_image_path=None):
    if stype == 0:
        return (
"border-color: #2f3640;\n"
"border-style: solid;\n"
"border-width: 2px;\n"
"padding: 5px;"
        )
    elif stype == 1:
        return (
    "background-color: #D0D0D0;\n"
    "border-color: #707070;\n"
    "border-radius: 15px;\n"
    "border-style: solid;\n"
    "border-width: 5px;\n"
    "padding: 5px;\n"
    f"font-size:{15*SCALE_FACTOR}pt;\n"
    "font-family: 'SimHei';\n"
    "font-weight:400;\n" 
    "color: #303030;\n"
)
    elif stype == 2:
        return (
            f'#{name}' + "{\n"
"    border-color: #000000;\n"
"    border-radius: 15px;\n"
"    border-style: solid;\n"
"    border-width: 5px;\n"
f"font-size:{15*SCALE_FACTOR}pt;\n"
    "font-family: 'SimHei';\n"
    "font-weight:400;\n"
"    padding: 5px;\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
f'#{name}' + "::hover{    \n"
"    color: #FFFFFF;\n"
"    background-color: #C1B0D3; /**#718093;**/\n"
"    border-color: #2f3640;\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
f'#{name}' + "::pressed," + f'#{name}' + "::checked{\n"
"    color: #FFFFFF;\n"
"    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
f'#{name}' + "::disabled{\n"
"    color: #FFFFFF;\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}"
        )
    elif stype == 3:
        return (
            f'#{name}' + "{\n"
"    color: #000000;\n"
f"    font-size:{15*SCALE_FACTOR}pt;\n"
"    font-family: 'SimHei';\n"
"    font-weight:400;\n"                 
"    border-color: #000000;\n"
"    border-radius: 15px;\n"
"    border-style: solid;\n"
"    border-width: 5px;\n"
"    padding: 5px;\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
f'#{name}' + "::hover{    \n"
"    color: #FFFFFF;\n"
"    background-color: #AAAAAA; /**#718093;**/\n"
"    border-color: #2f3640;\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
f'#{name}' + "::pressed," + f'#{name}' + "::checked{\n"
"    color: #FFFFFF;\n"
"    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
f'#{name}' + "::disabled{\n"
"    color: #FFFFFF;\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}"
        )
    elif stype == 4:
        return (
"background-color: rgb(85,0,0); /**#718093;**/\n"
"border-color: #000000;\n"
"border-radius: 15px;\n"
"border-style: solid;\n"
"border-width: 5px;\n"
"padding: 5px;"
f"font-size:{15*SCALE_FACTOR}pt;\n"
    "font-family: 'SimHei';\n"
    "font-weight:400;\n"
        )
style_change_ui_show_style = """
QLabel#image_label {{
    border: 10px solid rgb(85, 0, 0);  /* Black border around the image */
    padding: 10px;  /* Add padding inside the border to avoid overlapping with the image */
    background-color: rgb(85, 0, 0);  /* Set background color to black */
    border-image: url({image_path}) 0 0 0 0 stretch stretch;
}}
"""

def style_change_single_button_style(button_name, button_path, fontcolor):
    return (
        "\n"
"\n"
f"#{button_name}"
"{\n"
f"    border-image: url("+button_path+".png);\n"
f"    font: {18*SCALE_FACTOR}pt solid;\n"
"    border-radius: 10px;\n"
f"    color: {fontcolor};\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
f"#{button_name}" + "::hover{    \n"
f"    border-image: url("+button_path+"_light.png);\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
f"#{button_name}::pressed, " + "QPushButton::checked{\n"
f"    border-image: url("+button_path+"_down.png);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
f"#{button_name}" + "::disabled{\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}"
    )

style_change_single_button_50_style = (
    "#pushButton_50{\n"
f"    font: {UI_FONT_BASE_POINT_SIZE*SCALE_FACTOR}pt \"微软雅黑\";\n"
"    color: rgb(226, 166, 166);\n"
"    background-color: rgba(255, 255, 255, 0);\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
"#pushButton_50::hover{    \n"
"    color: rgb(200, 166, 166);\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_50::pressed,QPushButton::checked{\n"
"    color: rgb(255, 255, 255);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_50::disabled{\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}"
)

def style_change_single_frame_2_style(color):
    return (
        "#frame_2{\n"
f"    background-color: {color};\n"
"    border: 5px solid rgb(67,67,67);\n"
"}"
    )

def style_change_single_frame_3_style(color3):
    return (
        "#frame_3{\n"
f"    background-color: {color3};\n"
"}"
    )

style_change_single_tabWidget_style = (
    "#tabWidget::pane{\n"
"    border: none;\n"
"}\n"
"QTabBar::tab{\n"
"    min-width: 100px;\n"
"    height: 0px;\n"
"    background-color: rgba(85, 0, 0, 0);\n"
"    color: transparent;\n"
"}\n"
"QTabBar::tab:selected{\n"
f"    font-size: {22*SCALE_FACTOR}px;\n"
"    border-bottom: 0px solid rgba(85, 255, 0, 0);\n"
"\n"
"}"
)

style_change_single_tabWidget_3_style = (
    "#tabWidget_3::pane{\n"
"    border: none;\n"
"}\n"
"QTabBar::tab{\n"
f"    font: {12*SCALE_FACTOR}pt \"微软雅黑\";\n"
f"    min-width: {GAME_HELP_TAB_BASE_WIDTH}px;\n"
f"    min-height: {GAME_HELP_TAB_BASE_HEIGHT}px;\n"
"    border: 2px solid rgb(133, 143, 149);\n"
"    background-color: rgba(33, 17, 19, 0);\n"
"    color: white;\n"
"}\n"
"QTabBar::tab:selected{\n"
f"    font: {UI_FONT_BASE_POINT_SIZE*SCALE_FACTOR}pt \"微软雅黑\";\n"
"    background-color: rgba(133, 17, 19, 0);\n"
"    border-bottom: 2px solid rgb(133, 143, 149);\n"
"}"
)

style_change_single_update_window_tabWidget_style = (
    "#tabWidget::pane{\n"
"    border: none;\n"
"}\n"
"QTabBar::tab{\n"
f"    min-width: {UPDATE_GAME_TAB_BASE_WIDTH}px;\n"
f"    min-height: {UPDATE_GAME_TAB_BASE_HEIGHT}px;\n"
"    color: rgb(255,255,255);\n"
"    background-color: rgba(0,0,0,0);\n"
"}\n"
"QTabBar::tab:selected{\n"
f"    font-size: {18*SCALE_FACTOR}px;\n"
"}\n"
)

def style_change_single_update_window_button_style(button_name, button_path, fontcolor):
    return (
        "\n"
"\n"
f"#{button_name}" + "{\n"
f"    border-image: url("+button_path+".png);\n"
f"    font: {12*SCALE_FACTOR}pt solid;\n"
"    border-radius: 10px;\n"
f"    color: {fontcolor};\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
f"#{button_name}::hover"+"{    \n"
f"    border-image: url("+button_path+"_light.png);\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
f"#{button_name}::pressed,QPushButton::checked"+"{\n"
f"    border-image: url("+button_path+"_down.png);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
f"#{button_name}::disabled"+"{\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}"
    )

def style_change_ui_state_0_button_style(button_name):
    return (
        "\n"
"\n"
f"#{button_name}" + "{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255), stop:0.19397 rgba(222, 0, 0, 255), stop:0.202312 rgba(200, 0, 0, 255), stop:0.495514 rgba(150, 0, 0, 255), stop:0.504819 rgba(140, 0, 0, 255), stop:0.79 rgba(100, 0, 0, 255), stop:1 rgba(0, 0, 0, 255));\n"
f"    font: {18*SCALE_FACTOR}pt;\n"
"    color: rgb(255, 255, 0);\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
f"#{button_name}" + "::hover{    \n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(235, 0, 0, 255), stop:0.19397 rgba(200, 0, 0, 255), stop:0.202312 rgba(180, 0, 0, 255), stop:0.495514 rgba(130, 0, 0, 255), stop:0.504819 rgba(120, 0, 0, 255), stop:0.79 rgba(80, 0, 0, 255), stop:1 rgba(0, 0, 0, 255));\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
f"#{button_name}" + "::pressed,QPushButton::checked{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255), stop:0.19397 rgba(240, 0, 0, 255), stop:0.202312 rgba(220, 0, 0, 255), stop:0.495514 rgba(170, 0, 0, 255), stop:0.504819 rgba(160, 0, 0, 255), stop:0.79 rgba(120, 0, 0, 255), stop:1 rgba(20, 0, 0, 255));\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
f"#{button_name}" + "::disabled{\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}"
    )

style_change_ui_state_0_button_50_style =(
    "#pushButton_50{\n"
f"    font: {UI_FONT_BASE_POINT_SIZE*SCALE_FACTOR}pt \"微软雅黑\";\n"
"    color: rgb(161, 161, 161);\n"
"    background-color: rgba(255, 255, 255, 0);\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
"#pushButton_50::hover{    \n"
"    color: rgb(255, 255, 255);\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_50::pressed,QPushButton::checked{\n"
"    color: rgb(255, 255, 255);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_50::disabled{\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}"
)

def style_change_ui_state_1_button_style(button_name):
    return (
        "\n"
"\n"
f"#{button_name}" + "{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(0, 0, 0, 255), stop:0.19397 rgba(0, 0, 50, 255), stop:0.202312 rgba(0, 0, 100, 255), stop:0.495514 rgba(0, 0, 120, 255), stop:0.504819 rgba(0, 0, 140, 255), stop:0.79 rgba(0, 0, 170, 255), stop:1 rgba(0, 0, 200, 255));\n"
f"    font: {18*SCALE_FACTOR}pt solid;\n"
"    color: rgb(255, 255, 255);\n"
"    border-radius: 15px;\n"
"	 border-style: solid;\n"
"	 border-width: 2px;\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
f"#{button_name}" + "::hover{    \n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(0, 0, 0, 255), stop:0.19397 rgba(0, 0, 30, 255), stop:0.202312 rgba(0, 0, 80, 255), stop:0.495514 rgba(0, 0, 100, 255), stop:0.504819 rgba(0, 0, 120, 255), stop:0.79 rgba(0, 0, 150, 255), stop:1 rgba(0, 0, 180, 255));\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
f"#{button_name}" + "::pressed,QPushButton::checked{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(0, 0, 0, 255), stop:0.19397 rgba(0, 0, 50, 255), stop:0.202312 rgba(0, 0, 100, 255), stop:0.495514 rgba(0, 0, 120, 255), stop:0.504819 rgba(0, 0, 140, 255), stop:0.79 rgba(0, 0, 170, 255), stop:1 rgba(0, 0, 200, 255));\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
f"#{button_name}" + "::disabled{\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}"
    )

style_change_ui_state_1_button_50_style =(
    "#pushButton_50{\n"
f"    font: {UI_FONT_BASE_POINT_SIZE*SCALE_FACTOR}pt \"微软雅黑\";\n"
"    color: rgb(255, 255, 255);\n"
"    background-color: rgba(255, 255, 255, 0);\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
"#pushButton_50::hover{    \n"
"    color: rgb(0, 0, 170);\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_50::pressed,QPushButton::checked{\n"
"    color: rgb(0, 0, 170);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_50::disabled{\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}"
)

def style_change_ui_state_2_button_style(button_name):
    return (
        "\n"
"\n"
f"#{button_name}" + "{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(249, 205, 173, 255), stop:0.19397 rgba(229, 185, 153, 255), stop:0.202312 rgba(209, 165, 133, 255), stop:0.495514 rgba(189, 145, 113, 255), stop:0.504819 rgba(169, 125, 93, 255), stop:0.79 rgba(149, 105, 73, 255), stop:1 rgba(129, 85, 53, 255));\n"
f"    font: {18*SCALE_FACTOR}pt solid;\n"
"    color: rgb(0, 0, 0);\n"
"    border-radius: 25px;\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
f"#{button_name}" + "::hover{    \n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(255, 225, 193, 255), stop:0.19397 rgba(239, 205, 173, 255), stop:0.202312 rgba(229, 185, 153, 255), stop:0.495514 rgba(209, 165, 133, 255), stop:0.504819 rgba(189, 145, 113, 255), stop:0.79 rgba(169, 125, 93, 255), stop:1 rgba(149, 105, 73, 255));\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
f"#{button_name}" + "::pressed,QPushButton::checked{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(249, 205, 173, 255), stop:0.19397 rgba(229, 185, 153, 255), stop:0.202312 rgba(209, 165, 133, 255), stop:0.495514 rgba(189, 145, 113, 255), stop:0.504819 rgba(169, 125, 93, 255), stop:0.79 rgba(149, 105, 73, 255), stop:1 rgba(129, 85, 53, 255));\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
f"#{button_name}" + "::disabled{\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}"
    )

# ============================================================
# ui_state 2 的 pushButton_50 样式
# ============================================================
style_change_ui_state_2_button_50_style = (
    "#pushButton_50{\n"
f"    font: {14*SCALE_FACTOR}pt \"微软雅黑\";\n"
"    color: rgb(32, 32, 32);\n"
"    background-color: rgba(255, 255, 255, 0);\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
"#pushButton_50::hover{    \n"
"    color: rgb(255, 255, 255);\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_50::pressed,QPushButton::checked{\n"
"    color: rgb(255, 255, 255);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_50::disabled{\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}"
)

# ============================================================
# ui_state 0~2 公共代码中的 tabWidget 样式（带 color 参数）
# ============================================================
def style_change_tabWidget_with_color_style(color):
    """ui_state 0~2 的 tabWidget 样式，背景色和边框色使用传入的 color"""
    return (
        "#tabWidget::pane{\n"
"    border: none;\n"
"}\n"
"QTabBar::tab{\n"
"    min-width: 100px;\n"
"    height: 0px;\n"
f"    background-color: {color};\n"
"    color: transparent;\n"
"}\n"
"QTabBar::tab:selected{\n"
f"    font-size: {22*SCALE_FACTOR}px;\n"
f"    border-bottom: 2px solid {color};\n"
"\n"
"}"
    )

# ============================================================
# ui_state 0~2 公共代码中的 tabWidget_3 样式（带 color/color2 参数）
# ============================================================
def style_change_tabWidget_3_with_color_style(color, color2):
    """ui_state 0~2 的 tabWidget_3 样式，背景色使用传入的 color/color2"""
    return (
        "#tabWidget_3::pane{\n"
"    border: none;\n"
f"    background-color: {color};\n"
"}\n"
"QTabBar::tab{\n"
f"    font: {12*SCALE_FACTOR}pt \"微软雅黑\";\n"
f"    min-width: {GAME_HELP_TAB_BASE_WIDTH}px;\n"
f"    min-height: {GAME_HELP_TAB_BASE_HEIGHT}px;\n"
"    border: 2px solid rgb(133, 143, 149);\n"
"    background-color: rgb(33, 17, 19);\n"
"    color: white;\n"
"}\n"
"QTabBar::tab:selected{\n"
f"    font: {14*SCALE_FACTOR}pt \"微软雅黑\";\n"
f"    background-color: {color2};\n"
"    border-bottom: 2px solid rgb(133, 143, 149);\n"
"}"
    )

# ============================================================
# ui_state 0~2 公共代码中的 update_window tabWidget 样式（纯色文字）
# ============================================================
style_change_update_window_tabWidget_plain_style = (
    "#tabWidget::pane{\n"
"    border: none;\n"
"}\n"
"QTabBar::tab{\n"
f"    min-width: {UPDATE_GAME_TAB_BASE_WIDTH}px;\n"
f"    min-height: {UPDATE_GAME_TAB_BASE_HEIGHT}px;\n"
"    color: rgb(0,0,0);\n"
"    background-color: rgba(0,0,0,0);\n"
"}\n"
"QTabBar::tab:selected{\n"
f"    font-size: {18*SCALE_FACTOR}px;\n"
"}\n"
)

# ============================================================
# break_connection / button7 中的 pushButton_8 和 comboBox_2 样式
# 这些样式与 OnlineThread_style 中的完全相同，直接复用
# ============================================================
break_connection_button_style = OnlineThread_style['button_style']
break_connection_combo_box_style = OnlineThread_style['combo_box_style']
break_connection_combo_box_style_reset = OnlineThread_style['combo_box_style_3']
break_connection_button_style_reset = OnlineThread_style['button_style_2']

# ============================================================
# 联机状态指示灯样式
# ============================================================
label_status_style_red = OnlineThread_style['label_status_style_red']
label_status_style_black = OnlineThread_style['label_status_style_black']

# ============================================================
# ui_state 15~17 公共代码中的透明背景辅助函数
# ============================================================
def apply_transparent_bg_to_common_widgets(ui):
    """为 ui_state >= 15 的公共 UI 元素设置透明背景"""
    transparent = "background-color: rgba(0,0,0,0);"
    ui.tab_2.setStyleSheet(transparent)
    ui.tab_4.setStyleSheet(transparent)
    ui.tab_3.setStyleSheet(transparent)
    for name in ('tab_21', 'textBrowser_11', 'tab_23', 'textBrowser_13'):
        widget = getattr(ui, name, None)
        if widget is not None:
            widget.setStyleSheet(transparent)
    ui.tab_5.setStyleSheet(transparent)
    ui.scrollArea_2.setStyleSheet(transparent)
    ui.scrollAreaWidgetContents_2.setStyleSheet(transparent)
    ui.tab_6.setStyleSheet(transparent)
    ui.tab_7.setStyleSheet(transparent)
    ui.scrollArea_3.setStyleSheet(transparent)
    ui.scrollAreaWidgetContents_3.setStyleSheet(transparent)
    ui.groupBox_2.setStyleSheet(transparent)
    ui.frame_4.setStyleSheet(transparent)


# ============================================================
# 遭遇战公共样式（单人/多人游戏窗口共用）
# ============================================================

# 主背景色
SKIRMISH_MAIN_BG = "#2b0b0b"

# ComboBox 高度
SKIRMISH_COMBO_HEIGHT = 48

# 红警风格下拉框样式模板
SKIRMISH_COMBO_STYLE_TEMPLATE = """
QComboBox {{
    background-color: #1a1a2e;
    color: #FFD400;
    border: 2px solid #ffffff;
    border-radius: 3px;
    padding: 0px 0 0px 0px;
    min-height: 39px;
    font-size: 12pt;
    font-family: SimSun;
}}
QComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: right center;
    width: 35px;
    border: none;
    background-color: #1a1a2e;
}}
QComboBox::down-arrow {{
    border-image: url("{arrow_url}");
    width: 30px;
    height: 30px;
    background-color: transparent;
}}
QComboBox QAbstractItemView {{
    background-color: #1a1a2e;
    color: #FFD400;
    border: 1px solid #ffffff;
    selection-background-color: #16213e;
    padding: 0px;
    outline: none;
    font-size: 11pt;
}}
QComboBox QAbstractItemView::item {{
    padding: 4px 8px;
    min-height: 22px;
}}
QComboBox QAbstractItemView::item:selected {{
    background-color: #0f3460;
    color: #ffffff;
}}
QComboBox:disabled {{
    color: #888888;
    background-color: #151515;
}}
"""
def get_skirmish_combo_style(arrow_url=None):
    """Build combo styling with an optional game-resource arrow image."""
    return SKIRMISH_COMBO_STYLE_TEMPLATE.format(
        arrow_url=arrow_url or './image/comboBoxArrow.png')


SKIRMISH_COMBO_STYLE = get_skirmish_combo_style()

# 按钮样式
SKIRMISH_BUTTON_STYLE = """
QPushButton {
    background-color: #1a1a2e;
    color: #FFD400;
    border: 2px solid #FFD400;
    border-radius: 4px;
    padding: 8px 16px;
    font-size: 12pt;
    font-family: SimSun;
    font-weight: bold;
}
QPushButton:hover {
    background-color: #2a2a4e;
    border-color: #ffffff;
}
QPushButton:pressed {
    background-color: #0f0f1e;
}
QPushButton:disabled {
    color: #666666;
    border-color: #444444;
    background-color: #151515;
}
"""

# 准备按钮样式（绿色）
SKIRMISH_READY_BUTTON_STYLE = """
QPushButton {
    background-color: #0a3d0a;
    color: #00ff00;
    border: 2px solid #00ff00;
    border-radius: 4px;
    padding: 8px 16px;
    font-size: 13pt;
    font-family: SimSun;
    font-weight: bold;
}
QPushButton:hover {
    background-color: #1a5d1a;
}
QPushButton:pressed {
    background-color: #052d05;
}
"""

# 取消准备按钮样式（橙色）
SKIRMISH_UNREADY_BUTTON_STYLE = """
QPushButton {
    background-color: #3d2a0a;
    color: #ffaa00;
    border: 2px solid #ffaa00;
    border-radius: 4px;
    padding: 8px 16px;
    font-size: 13pt;
    font-family: SimSun;
    font-weight: bold;
}
QPushButton:hover {
    background-color: #5d3a1a;
}
QPushButton:pressed {
    background-color: #2d1a05;
}
"""

# 开始游戏按钮样式（红色醒目）
SKIRMISH_START_BUTTON_STYLE = """
QPushButton {
    background-color: #5a0f0f;
    color: #FFD400;
    border: 2px solid #ff4444;
    border-radius: 4px;
    padding: 10px 20px;
    font-size: 14pt;
    font-family: SimSun;
    font-weight: bold;
}
QPushButton:hover {
    background-color: #7a1f1f;
    border-color: #ffffff;
}
QPushButton:pressed {
    background-color: #3a0505;
}
QPushButton:disabled {
    color: #666666;
    border-color: #444444;
    background-color: #1a0505;
}
"""

# 列表样式
SKIRMISH_LIST_STYLE = """
QListWidget {
    background-color: #2b0b0b;
    color: #FFD400;
    border: 1px solid #440000;
    border-radius: 4px;
    font-size: 12pt;
    outline: none;
}
QListWidget::item {
    padding: 8px 10px;
    border: none;
}
QListWidget::item:selected {
    background-color: #7a2a00;
    color: #FFD400;
    padding: 8px 10px;
    border: none;
}
QListWidget::item:selected:active {
    background-color: #7a2a00;
    color: #FFD400;
}
QListWidget::item:selected:!active {
    background-color: #5a1a00;
    color: #FFD400;
}
QListWidget::item:hover:!selected {
    background-color: #441010;
}
"""

# 输入框样式
SKIRMISH_INPUT_STYLE = """
QLineEdit {
    background-color: #1a1a2e;
    color: #FFD400;
    border: 2px solid #ffffff;
    border-radius: 3px;
    padding: 6px 10px;
    font-size: 12pt;
    font-family: SimSun;
}
"""

# 聊天框样式
SKIRMISH_CHAT_STYLE = """
QTextEdit {
    background-color: #1a0505;
    color: #cccccc;
    border: 1px solid #440000;
    border-radius: 4px;
    font-size: 10pt;
    font-family: SimSun;
}
"""

# 复选框样式
SKIRMISH_CHECKBOX_STYLE = """
QCheckBox {
    color: #FFD400;
    font-size: 13pt;
    font-family: SimSun;
    spacing: 10px;
}
QCheckBox::indicator {
    width: 36px;
    height: 36px;
}
QCheckBox::indicator:checked {
    border-image: url('./image/checkBoxChecked.png');
}
QCheckBox::indicator:unchecked {
    border-image: url('./image/checkBoxClear.png');
}
"""


def get_skirmish_checkbox_style(checked_url=None, unchecked_url=None):
    """Build checkbox styling with optional MIX-derived indicator images."""
    return (SKIRMISH_CHECKBOX_STYLE
            .replace('./image/checkBoxChecked.png',
                     checked_url or './image/checkBoxChecked.png')
            .replace('./image/checkBoxClear.png',
                     unchecked_url or './image/checkBoxClear.png'))

# 滑动条样式
SKIRMISH_SLIDER_STYLE = """
QSlider {
    background: transparent;
    border: none;
    min-height: 24px;
}
QSlider::groove:horizontal {
    height: 24px;
    background: transparent;
    border: none;
}
QSlider::handle:horizontal {
    border-image: url('./image/trackbarButton.png');
    width: 16px;
    height: 24px;
    margin: 0px 0;
}
"""


def get_skirmish_slider_style(handle_url=None):
    """Build slider styling with an optional MIX-derived handle image."""
    return SKIRMISH_SLIDER_STYLE.replace(
        './image/trackbarButton.png',
        handle_url or './image/trackbarButton.png')

# 数值显示模块样式
SKIRMISH_TRACK_VALUE_STYLE = """
QLabel {
    background: transparent;
    border: 2px solid #ffffff;
    border-top-right-radius: 3px;
    border-bottom-right-radius: 3px;
    border-top-left-radius: 0px;
    border-bottom-left-radius: 0px;
    color: #FFD400;
    font-size: 11pt;
    font-family: SimSun;
    font-weight: bold;
    padding: 4px 8px;
    min-width: 70px;
    qproperty-alignment: AlignCenter;
}
"""


def get_skirmish_track_value_style(background_url=None):
    """Return the value-label frame style; its MIX image is painted by the label."""
    return SKIRMISH_TRACK_VALUE_STYLE

# 滑动条框样式
SKIRMISH_SLIDER_BOX_STYLE = """
QWidget {
    background-color: #1a1a2e;
    border: 2px solid #ffffff;
    border-right: none;
    border-top-left-radius: 3px;
    border-bottom-left-radius: 3px;
    border-top-right-radius: 0px;
    border-bottom-right-radius: 0px;
    padding: 0px 0px;
}
"""

# GroupBox 公共样式模板
SKIRMISH_GROUPBOX_STYLE = """
QGroupBox {
    border: 1px solid #550000;
    border-radius: 6px;
    margin-top: 10px;
    padding-top: 15px;
    background-color: %s;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 5px;
    color: #FFD400;
}
""" % SKIRMISH_MAIN_BG

# ============================================================
# 遭遇战公共数据（单人/多人游戏窗口共用）
# ============================================================

# 颜色名称→索引映射
SKIRMISH_COLOR_MAPPING = {
    '粉色': 0, '淡紫色': 1, '紫色': 2, '红色': 4, '棕色': 5,
    '橙色': 6, '黄色': 7, '黄绿色': 8, '深绿色': 9, '浅绿色': 10,
    '绿色': 11, '蓝绿色': 12, '蓝色': 13, '天蓝色': 14, '青色': 15
}

# 颜色hex列表
SKIRMISH_COLOR_LIST = [
    '#f493e5', '#b392e3', '#8c26b3', '#f21717', '#b75200',
    '#f49b17', '#eedf5c', '#8e9300', '#468336', '#17f200',
    '#08bd57', '#008381', '#206ad7', '#27b2c5', '#6df2db'
]

# hex→中文名映射
SKIRMISH_COLOR_LIST_TO_TEXT = {
    '#f493e5': '粉色', '#b392e3': '淡紫色', '#8c26b3': '紫色', '#f21717': '红色', '#b75200': '棕色',
    '#f49b17': '橙色', '#eedf5c': '黄色', '#8e9300': '黄绿色', '#468336': '深绿色', '#17f200': '浅绿色',
    '#08bd57': '绿色', '#008381': '蓝绿色', '#206ad7': '蓝色', '#27b2c5': '天蓝色', '#6df2db': '青色'
}
