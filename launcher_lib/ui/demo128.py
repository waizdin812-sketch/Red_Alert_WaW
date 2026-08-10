# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'demo128.ui'
#
# Created by: PyQt5 UI code generator 5.12
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets
import time


class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        self._setup_timings = {}
        setup_step_started = time.perf_counter()

        def mark_step(key):
            nonlocal setup_step_started
            now = time.perf_counter()
            self._setup_timings[key] = now - setup_step_started
            setup_step_started = now

        MainWindow.setObjectName("MainWindow")
        MainWindow.resize(1366, 986)
        MainWindow.setMinimumSize(QtCore.QSize(0, 0))
        icon = QtGui.QIcon()
        icon.addPixmap(QtGui.QPixmap("logo_trans.png"), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        MainWindow.setWindowIcon(icon)
        MainWindow.setStyleSheet("")
        self.centralwidget = QtWidgets.QWidget(MainWindow)
        self.centralwidget.setObjectName("centralwidget")
        self.horizontalLayout_5 = QtWidgets.QHBoxLayout(self.centralwidget)
        self.horizontalLayout_5.setObjectName("horizontalLayout_5")
        self.splitter = QtWidgets.QSplitter(self.centralwidget)
        self.splitter.setEnabled(True)
        self.splitter.setMinimumSize(QtCore.QSize(630, 370))
        self.splitter.setOrientation(QtCore.Qt.Horizontal)
        self.splitter.setOpaqueResize(True)
        self.splitter.setObjectName("splitter")
        self.frame = QtWidgets.QFrame(self.splitter)
        # Register both splitter panes before building the expensive tab pages.
        # Adding the second pane after the left pane is fully populated forces
        # QSplitter to synchronously recalculate the whole left widget tree.
        self.frame_2 = QtWidgets.QFrame(self.splitter)
        mark_step('5c0_create_splitter_panes')
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.frame.sizePolicy().hasHeightForWidth())
        self.frame.setSizePolicy(sizePolicy)
        self.frame.setMinimumSize(QtCore.QSize(600, 0))
        self.frame.setStyleSheet("#frame{\n"
"    background-color: rgb(85, 0, 0);\n"
"}")
        self.frame.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.frame.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame.setObjectName("frame")
        self.horizontalLayout_34 = QtWidgets.QHBoxLayout(self.frame)
        self.horizontalLayout_34.setObjectName("horizontalLayout_34")
        self.tabWidget = QtWidgets.QTabWidget(self.frame)
        self.tabWidget.setCursor(QtGui.QCursor(QtCore.Qt.ArrowCursor))
        self.tabWidget.setFocusPolicy(QtCore.Qt.NoFocus)
        self.tabWidget.setToolTipDuration(-1)
        self.tabWidget.setLayoutDirection(QtCore.Qt.LeftToRight)
        self.tabWidget.setStyleSheet("#tabWidget::pane{\n"
"    border: none;\n"
"}\n"
"QTabBar::tab{\n"
"    min-width: 100px;\n"
"    height: 0px;\n"
"    background-color: rgb(85, 0, 0);\n"
"    color: transparent;\n"
"}\n"
"QTabBar::tab:selected{\n"
"    font-size: 22px;\n"
"    border-bottom: 0px solid rgb(85, 255, 0);\n"
"\n"
"}")
        self.tabWidget.setObjectName("tabWidget")
        self.tab_2 = QtWidgets.QWidget()
        self.tab_2.setAccessibleName("")
        self.tab_2.setAccessibleDescription("")
        self.tab_2.setStyleSheet("background-color: rgb(85, 0, 0);")
        self.tab_2.setObjectName("tab_2")
        self.horizontalLayout_3 = QtWidgets.QHBoxLayout(self.tab_2)
        self.horizontalLayout_3.setObjectName("horizontalLayout_3")
        self.verticalLayout_7 = QtWidgets.QVBoxLayout()
        self.verticalLayout_7.setObjectName("verticalLayout_7")
        self.label = QtWidgets.QLabel(self.tab_2)
        self.label.setMinimumSize(QtCore.QSize(0, 0))
        self.label.setStyleSheet("\n"
"background-image: url(./image/round.gif);")
        self.label.setText("")
        self.label.setObjectName("label")
        self.verticalLayout_7.addWidget(self.label)
        self.horizontalLayout_3.addLayout(self.verticalLayout_7)
        self.tabWidget.addTab(self.tab_2, "")
        mark_step('5c1_shell_and_home')
        # Game Help keeps this fixed-index placeholder until lazy initialization.
        self.tab_3 = QtWidgets.QWidget()
        self.tab_3.setStyleSheet("background-color: rgb(85, 0, 0);")
        self.tab_3.setObjectName("tab_3")
        self.horizontalLayout_15 = QtWidgets.QHBoxLayout(self.tab_3)
        self.horizontalLayout_15.setObjectName("horizontalLayout_15")
        self.game_help_placeholder_label = QtWidgets.QLabel(self.tab_3)
        self.game_help_placeholder_label.setAlignment(QtCore.Qt.AlignCenter)
        self.game_help_placeholder_label.setStyleSheet(
            'color: #dddddd; font: 12pt "Microsoft YaHei";'
        )
        self.game_help_placeholder_label.setText("\u6e38\u620f\u8bf4\u660e\u52a0\u8f7d\u4e2d\u2026\u2026")
        self.game_help_placeholder_label.setObjectName("game_help_placeholder_label")
        self.horizontalLayout_15.addWidget(self.game_help_placeholder_label)
        self.tabWidget.addTab(self.tab_3, "")
        mark_step('5c2_help_placeholder')
        self.tab_4 = QtWidgets.QWidget()
        self.tab_4.setStyleSheet("background-color: rgb(85, 0,0);")
        self.tab_4.setObjectName("tab_4")
        self.verticalLayout_12 = QtWidgets.QVBoxLayout(self.tab_4)
        self.verticalLayout_12.setObjectName("verticalLayout_12")
        self.verticalLayout_10 = QtWidgets.QVBoxLayout()
        self.verticalLayout_10.setObjectName("verticalLayout_10")
        spacerItem21 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.verticalLayout_10.addItem(spacerItem21)
        self.horizontalLayout_16 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_16.setObjectName("horizontalLayout_16")
        spacerItem22 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_16.addItem(spacerItem22)
        self.verticalLayout_8 = QtWidgets.QVBoxLayout()
        self.verticalLayout_8.setObjectName("verticalLayout_8")
        self.label_4 = QtWidgets.QLabel(self.tab_4)
        self.label_4.setStyleSheet("font: 24pt \"微软雅黑\";\n"
"color: rgb(255, 255, 255);")
        self.label_4.setObjectName("label_4")
        self.verticalLayout_8.addWidget(self.label_4)
        self.graphicsView = QtWidgets.QGraphicsView(self.tab_4)
        self.graphicsView.setMinimumSize(QtCore.QSize(280, 210))
        self.graphicsView.setMaximumSize(QtCore.QSize(350, 260))
        self.graphicsView.setStyleSheet("border-image: url(./image/flag/联合王国_large.png);")
        self.graphicsView.setObjectName("graphicsView")
        self.verticalLayout_8.addWidget(self.graphicsView, alignment=QtCore.Qt.AlignCenter)
        self.label_19 = QtWidgets.QLabel(self.tab_4)
        self.label_19.setStyleSheet("font: 18pt \"微软雅黑\";\n"
"color: rgb(255, 255, 255);")
        self.label_19.setObjectName("label_19")
        self.verticalLayout_8.addWidget(self.label_19, alignment=QtCore.Qt.AlignCenter)
        self.textBrowser = QtWidgets.QTextBrowser(self.tab_4)
        self.textBrowser.setMinimumSize(QtCore.QSize(280, 100))
        self.textBrowser.setMaximumSize(QtCore.QSize(350, 200))
        self.textBrowser.setObjectName("textBrowser")
        self.verticalLayout_8.addWidget(self.textBrowser, alignment=QtCore.Qt.AlignCenter)
        self.horizontalLayout_16.addLayout(self.verticalLayout_8)
        spacerItem25 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_16.addItem(spacerItem25)
        self.verticalLayout_9 = QtWidgets.QVBoxLayout()
        self.verticalLayout_9.setObjectName("verticalLayout_9")
        self.label_20 = QtWidgets.QLabel(self.tab_4)
        self.label_20.setStyleSheet("font: 24pt \"微软雅黑\";\n"
"color: rgb(255, 255, 255);")
        self.label_20.setObjectName("label_20")
        self.verticalLayout_9.addWidget(self.label_20)
        self.graphicsView_2 = QtWidgets.QGraphicsView(self.tab_4)
        self.graphicsView_2.setMinimumSize(QtCore.QSize(280, 210))
        self.graphicsView_2.setMaximumSize(QtCore.QSize(350, 260))
        self.graphicsView_2.setStyleSheet("border-image: url(./image/flag/联合王国_large.png);")
        self.graphicsView_2.setObjectName("graphicsView_2")
        self.verticalLayout_9.addWidget(self.graphicsView_2, alignment=QtCore.Qt.AlignCenter)
        self.label_21 = QtWidgets.QLabel(self.tab_4)
        self.label_21.setStyleSheet("font: 18pt \"微软雅黑\";\n"
"color: rgb(255, 255, 255);")
        self.label_21.setObjectName("label_21")
        self.verticalLayout_9.addWidget(self.label_21, alignment=QtCore.Qt.AlignCenter)
        self.textBrowser_5 = QtWidgets.QTextBrowser(self.tab_4)
        self.textBrowser_5.setMinimumSize(QtCore.QSize(280, 100))
        self.textBrowser_5.setMaximumSize(QtCore.QSize(350, 200))
        self.textBrowser_5.setObjectName("textBrowser_5")
        self.verticalLayout_9.addWidget(self.textBrowser_5, alignment=QtCore.Qt.AlignCenter)
        self.horizontalLayout_16.addLayout(self.verticalLayout_9)
        spacerItem35 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_16.addItem(spacerItem35)
        self.verticalLayout_10.addLayout(self.horizontalLayout_16)
        spacerItem38 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_10.addItem(spacerItem38)
        spacerItem39 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_10.addItem(spacerItem39)
        spacerItem40 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_10.addItem(spacerItem40)
        spacerItem41 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.verticalLayout_10.addItem(spacerItem41)
        self.label_24 = QtWidgets.QLabel(self.tab_4)
        self.label_24.setStyleSheet("color: rgb(255, 255, 0);\n"
"font: 24pt \"华文行楷\";")
        self.label_24.setWordWrap(True)
        self.label_24.setObjectName("label_24")
        self.verticalLayout_10.addWidget(self.label_24)
        spacerItem42 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_10.addItem(spacerItem42)
        spacerItem43 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_10.addItem(spacerItem43)
        self.pushButton_54 = QtWidgets.QPushButton(self.tab_4)
        self.pushButton_54.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_54.setStyleSheet("#pushButton_54{\n"
"    font: 14pt \"微软雅黑\";\n"
"    color: rgb(255, 255, 0);\n"
"    background-color: rgba(255, 255, 255, 0);\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
"#pushButton_54::hover{    \n"
"    color: rgb(255, 133, 133);\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_54::pressed,QPushButton::checked{\n"
"    color: rgb(255, 133, 133);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_54::disabled{\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_54.setObjectName("pushButton_54")
        self.verticalLayout_10.addWidget(self.pushButton_54)
        self.verticalLayout_11 = QtWidgets.QVBoxLayout()
        self.verticalLayout_11.setObjectName("verticalLayout_11")
        spacerItem44 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.verticalLayout_11.addItem(spacerItem44)
        self.verticalLayout_10.addLayout(self.verticalLayout_11)
        self.verticalLayout_12.addLayout(self.verticalLayout_10)
        self.tabWidget.addTab(self.tab_4, "")
        mark_step('5c3_today_page')
        multiplayer_step_started = time.perf_counter()

        def mark_multiplayer_step(key):
            nonlocal multiplayer_step_started
            now = time.perf_counter()
            self._setup_timings[key] = now - multiplayer_step_started
            multiplayer_step_started = now

        self.tab_5 = QtWidgets.QWidget()
        self.tab_5.setStyleSheet("background-color: rgb(85, 0, 0);")
        self.tab_5.setObjectName("tab_5")
        self.horizontalLayout_4 = QtWidgets.QHBoxLayout(self.tab_5)
        self.horizontalLayout_4.setObjectName("horizontalLayout_4")
        self.scrollArea_2 = QtWidgets.QScrollArea(self.tab_5)
        self.scrollArea_2.setMinimumSize(QtCore.QSize(0, 0))
        self.scrollArea_2.setMaximumSize(QtCore.QSize(16777215, 16777215))
        self.scrollArea_2.setStyleSheet("background-color: rgb(85, 0, 0);")
        self.scrollArea_2.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOn)
        self.scrollArea_2.setWidgetResizable(True)
        self.scrollArea_2.setObjectName("scrollArea_2")
        self.scrollAreaWidgetContents_2 = QtWidgets.QWidget()
        self.scrollAreaWidgetContents_2.setGeometry(QtCore.QRect(0, 0, 866, 700))
        self.scrollAreaWidgetContents_2.setMinimumSize(QtCore.QSize(0, 0))
        self.scrollAreaWidgetContents_2.setMaximumSize(QtCore.QSize(16777215, 16777215))
        self.scrollAreaWidgetContents_2.setObjectName("scrollAreaWidgetContents_2")
        self.horizontalLayout_17 = QtWidgets.QHBoxLayout(self.scrollAreaWidgetContents_2)
        self.horizontalLayout_17.setObjectName("horizontalLayout_17")
        self.horizontalLayout_10 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_10.setObjectName("horizontalLayout_10")
        spacerItem45 = QtWidgets.QSpacerItem(24, 20, QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_10.addItem(spacerItem45)
        self.verticalLayout_14 = QtWidgets.QVBoxLayout()
        self.verticalLayout_14.setObjectName("verticalLayout_14")
        self.label_7 = QtWidgets.QLabel(self.scrollAreaWidgetContents_2)
        self.label_7.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 20pt \"微软雅黑\";")
        self.label_7.setWordWrap(True)
        self.label_7.setObjectName("label_7")
        self.verticalLayout_14.addWidget(self.label_7)
        spacerItem46 = QtWidgets.QSpacerItem(20, 12, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Fixed)
        self.verticalLayout_14.addItem(spacerItem46)
        self.horizontalLayout_7 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_7.setContentsMargins(-1, 5, -1, 0)
        self.horizontalLayout_7.setObjectName("horizontalLayout_7")
        self.horizontalLayout_6 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_6.setObjectName("horizontalLayout_6")
        self.label_6 = QtWidgets.QLabel(self.scrollAreaWidgetContents_2)
        self.label_6.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 20pt \"微软雅黑\";")
        self.label_6.setObjectName("label_6")
        self.horizontalLayout_6.addWidget(self.label_6, 0)
        self.comboBox_2 = QtWidgets.QComboBox(self.scrollAreaWidgetContents_2)
        self.comboBox_2.setMinimumSize(QtCore.QSize(200, 0))
        self.comboBox_2.setMaximumSize(QtCore.QSize(16777215, 16777215))
        self.comboBox_2.setStyleSheet("#comboBox_2{\n"
"    border: 2px solid #f3f3f3;\n"
"    padding: 1px 2px 1px 2px;\n"
"    background-color: rgb(237, 242, 255);\n"
"    text-align:bottom;\n"
"    font: 14pt \"微软雅黑\";\n"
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
"}")
        self.comboBox_2.setObjectName("comboBox_2")
        self.comboBox_2.addItem("")
        self.comboBox_2.addItem("")
        self.comboBox_2.addItem("")
        self.comboBox_2.addItem("")
        self.comboBox_2.addItem("")
        self.horizontalLayout_6.addWidget(self.comboBox_2, 1)
        self.pushButton_8 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_2)
        self.pushButton_8.setMinimumSize(QtCore.QSize(120, 0))
        self.pushButton_8.setStyleSheet("#pushButton_8{\n"
"    font: 13pt \"微软雅黑\";\n"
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
"}")
        self.pushButton_8.setObjectName("pushButton_8")
        self.horizontalLayout_6.addWidget(self.pushButton_8, 0)
        self.horizontalLayout_7.addLayout(self.horizontalLayout_6, 1)
        self.verticalLayout_13 = QtWidgets.QVBoxLayout()
        self.verticalLayout_13.setObjectName("verticalLayout_13")
        self.label_10 = QtWidgets.QLabel(self.scrollAreaWidgetContents_2)
        self.label_10.setText("")
        self.label_10.setObjectName("label_10")
        self.verticalLayout_13.addWidget(self.label_10)
        self.label_2 = QtWidgets.QLabel(self.scrollAreaWidgetContents_2)
        self.label_2.setMaximumSize(QtCore.QSize(20, 20))
        self.label_2.setStyleSheet("border-radius: 10px; \n"
"border:3px groove gray;\n"
"border-style: outset;\n"
"background-color: rgb(0, 0, 0)")
        self.label_2.setText("")
        self.label_2.setObjectName("label_2")
        self.verticalLayout_13.addWidget(self.label_2)
        self.label_9 = QtWidgets.QLabel(self.scrollAreaWidgetContents_2)
        self.label_9.setText("")
        self.label_9.setObjectName("label_9")
        self.verticalLayout_13.addWidget(self.label_9)
        self.horizontalLayout_7.addLayout(self.verticalLayout_13)
        self.verticalLayout_14.addLayout(self.horizontalLayout_7)
        mark_multiplayer_step('5c4a_server_selector')
        self.horizontalLayout_32 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_32.setObjectName("horizontalLayout_32")
        self.horizontalLayout_35 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_35.setObjectName("horizontalLayout_35")
        self.pushButton_9 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_2)
        self.pushButton_9.setStyleSheet("#pushButton_9{\n"
"    font: 10pt \"微软雅黑\";\n"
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
"#pushButton_9::hover{    \n"
"    color: #FFFFFF;\n"
"    background-color: #CC0000; /**#718093;**/\n"
"    border-color: #2f3640;\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_9::pressed,QPushButton::checked{\n"
"    color: #FFFFFF;\n"
"    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_9::disabled{\n"
"    color: #FFFFFF;\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_9.setObjectName("pushButton_9")
        self.horizontalLayout_35.addWidget(self.pushButton_9)
        self.pushButton_59 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_2)
        self.pushButton_59.setStyleSheet("#pushButton_59{\n"
"    font: 10pt \"微软雅黑\";\n"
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
"#pushButton_59::hover{    \n"
"    color: #FFFFFF;\n"
"    background-color: #CC0000; /**#718093;**/\n"
"    border-color: #2f3640;\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_59::pressed,QPushButton::checked{\n"
"    color: #FFFFFF;\n"
"    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_59::disabled{\n"
"    color: #FFFFFF;\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_59.setObjectName("pushButton_59")
        self.horizontalLayout_35.addWidget(self.pushButton_59)
        spacerItem49 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_35.addItem(spacerItem49)
        self.label_16 = QtWidgets.QLabel(self.scrollAreaWidgetContents_2)
        self.label_16.setMinimumSize(QtCore.QSize(0, 0))
        self.label_16.setMaximumSize(QtCore.QSize(16777215, 16777215))
        self.label_16.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 10pt \"微软雅黑\";")
        self.label_16.setObjectName("label_16")
        self.horizontalLayout_35.addWidget(self.label_16)
        self.horizontalLayout_32.addLayout(self.horizontalLayout_35)
        self.verticalLayout_14.addLayout(self.horizontalLayout_32)
        mark_multiplayer_step('5c4b_server_actions')
        # ---- 在线玩家列表区域 ----
        self.horizontalLayout_online_players = QtWidgets.QHBoxLayout()
        self.horizontalLayout_online_players.setObjectName("horizontalLayout_online_players")
        self.verticalLayout_online_players = QtWidgets.QVBoxLayout()
        self.verticalLayout_online_players.setObjectName("verticalLayout_online_players")
        # 标题行：标题 + 刷新按钮
        self.horizontalLayout_online_title = QtWidgets.QHBoxLayout()
        self.horizontalLayout_online_title.setObjectName("horizontalLayout_online_title")
        self.label_online_players_title = QtWidgets.QLabel(self.scrollAreaWidgetContents_2)
        self.label_online_players_title.setStyleSheet("color: rgb(255, 220, 100);\nfont: 14pt \"微软雅黑\";")
        self.label_online_players_title.setObjectName("label_online_players_title")
        self.horizontalLayout_online_title.addWidget(self.label_online_players_title)
        self.pushButton_refresh_players = QtWidgets.QPushButton(self.scrollAreaWidgetContents_2)
        self.pushButton_refresh_players.setFixedSize(QtCore.QSize(80, 28))
        self.pushButton_refresh_players.setStyleSheet(
            "#pushButton_refresh_players{"
            "    font: 10pt \"微软雅黑\";"
            "    color: #2f3640;"
            "    background-color: #f5f6fa;"
            "    border-radius: 10px;"
            "    border-style: solid;"
            "    border-width: 2px;"
            "    border-color: #2f3640;"
            "    padding: 2px;"
            "}"
            "#pushButton_refresh_players::hover{"
            "    color: #FFFFFF;"
            "    background-color: #CC0000;"
            "}"
            "#pushButton_refresh_players::disabled{"
            "    color: #FFFFFF;"
            "    background-color: #dcdde1;"
            "    border-color: #dcdde1;"
            "}"
        )
        self.pushButton_refresh_players.setObjectName("pushButton_refresh_players")
        self.horizontalLayout_online_title.addWidget(self.pushButton_refresh_players)
        spacerItem_online_title = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_online_title.addItem(spacerItem_online_title)
        self.verticalLayout_online_players.addLayout(self.horizontalLayout_online_title)
        # 玩家列表
        self.listWidget_online_players = QtWidgets.QListWidget(self.scrollAreaWidgetContents_2)
        self.listWidget_online_players.setMinimumSize(QtCore.QSize(0, 120))
        self.listWidget_online_players.setMaximumSize(QtCore.QSize(16777215, 280))
        self.listWidget_online_players.setStyleSheet(
            "QListWidget {"
            "    background-color: rgba(0, 0, 0, 160);"
            "    color: rgb(255, 255, 255);"
            "    font: 12pt \"微软雅黑\";"
            "    border: 1px solid rgb(200, 200, 200);"
            "    border-radius: 6px;"
            "}"
            "QListWidget::item {"
            "    padding: 4px 8px;"
            "}"
            "QListWidget::item:selected {"
            "    background-color: rgba(100, 0, 0, 200);"
            "}"
        )
        self.listWidget_online_players.setObjectName("listWidget_online_players")
        self.verticalLayout_online_players.addWidget(self.listWidget_online_players)
        # 将"多人联机大厅"按钮放在玩家列表下方居中
        self.pushButton_7 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_2)
        self.pushButton_7.setMinimumSize(QtCore.QSize(180, 40))
        self.pushButton_7.setMaximumSize(QtCore.QSize(260, 60))
        self.pushButton_7.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_7.setStyleSheet("#pushButton_7{\n"
"    font: 13pt \"微软雅黑\";\n"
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
"#pushButton_7::hover{    \n"
"    color: #FFFFFF;\n"
"    background-color: #CC0000;\n"
"    border-color: #2f3640;\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_7::pressed,QPushButton::checked{\n"
"    color: #FFFFFF;\n"
"    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_7::disabled{\n"
"    color: #FFFFFF;\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_7.setObjectName("pushButton_7")
        self.verticalLayout_online_players.addWidget(self.pushButton_7, 0, QtCore.Qt.AlignHCenter)
        self.verticalLayout_online_players.addSpacing(6)
        self.horizontalLayout_online_players.addLayout(self.verticalLayout_online_players, 1)
        self.verticalLayout_14.addLayout(self.horizontalLayout_online_players)
        mark_multiplayer_step('5c4c_player_list')
        # ---- 在线玩家列表区域 END ----
        self.horizontalLayout_8 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_8.setContentsMargins(-1, 0, 0, 0)
        self.horizontalLayout_8.setObjectName("horizontalLayout_8")
        self.label_8 = QtWidgets.QLabel(self.scrollAreaWidgetContents_2)
        self.label_8.setMinimumSize(QtCore.QSize(0, 0))
        self.label_8.setStyleSheet("color: rgb(255, 255, 255);\nfont: 20pt \"微软雅黑\";")
        self.label_8.setScaledContents(False)
        self.label_8.setWordWrap(True)
        self.label_8.setObjectName("label_8")
        self.horizontalLayout_8.addWidget(self.label_8, 1)
        self.verticalLayout_14.addLayout(self.horizontalLayout_8)
        mark_multiplayer_step('5c4d_help_text')
        self.horizontalLayout_9 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_9.setContentsMargins(-1, 0, -1, 0)
        self.horizontalLayout_9.setSpacing(6)
        self.horizontalLayout_9.setObjectName("horizontalLayout_9")
        self.horizontalLayout_26 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_26.setObjectName("horizontalLayout_26")
        self.label_22 = QtWidgets.QLabel(self.scrollAreaWidgetContents_2)
        self.label_22.setMinimumSize(QtCore.QSize(400, 400))
        self.label_22.setMaximumSize(QtCore.QSize(400, 400))
        self.label_22.setScaledContents(True)
        self.label_22.setStyleSheet("image: url(image/扫码.jpg);")
        self.label_22.setText("")
        self.label_22.setObjectName("label_22")
        self.horizontalLayout_26.addWidget(self.label_22)
        self.horizontalLayout_9.addLayout(self.horizontalLayout_26, 0)
        self.label_5 = QtWidgets.QLabel(self.scrollAreaWidgetContents_2)
        self.label_5.setMinimumSize(QtCore.QSize(0, 0))
        self.label_5.setMaximumSize(QtCore.QSize(16777215, 16777215))
        self.label_5.setStyleSheet("font: 24pt \"微软雅黑\";\n"
"color: white;")
        self.label_5.setWordWrap(True)
        self.label_5.setObjectName("label_5")
        self.horizontalLayout_9.addWidget(self.label_5, 1)
        self.verticalLayout_14.addLayout(self.horizontalLayout_9)
        mark_multiplayer_step('5c4e_qr_section')
        self.horizontalLayout_10.addLayout(self.verticalLayout_14, 1)
        spacerItem52 = QtWidgets.QSpacerItem(24, 20, QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_10.addItem(spacerItem52)
        self.horizontalLayout_17.addLayout(self.horizontalLayout_10, 1)
        # Mounting this populated widget triggers an expensive synchronous
        # style/layout pass.  Keep it alive through the Ui_MainWindow
        # attribute and mount it when the multiplayer page is first opened.
        mark_multiplayer_step('5c4f1_set_scroll_widget')
        self.horizontalLayout_4.addWidget(self.scrollArea_2)
        mark_multiplayer_step('5c4f2_add_scroll_area')
        self.tabWidget.addTab(self.tab_5, "")
        mark_multiplayer_step('5c4f3_add_tab')
        self._setup_timings['5c4f_scroll_finalize'] = sum(
            self._setup_timings[key] for key in (
                '5c4f1_set_scroll_widget',
                '5c4f2_add_scroll_area',
                '5c4f3_add_tab',
            )
        )
        mark_step('5c4_multiplayer_page')
        self.tab_6 = QtWidgets.QWidget()
        self.tab_6.setStyleSheet("background-color: rgb(85, 0, 0);")
        self.tab_6.setObjectName("tab_6")
        self.horizontalLayout_22 = QtWidgets.QHBoxLayout(self.tab_6)
        self.horizontalLayout_22.setObjectName("horizontalLayout_22")
        spacerItem_tab6_left = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_22.addItem(spacerItem_tab6_left)
        self.verticalLayout_16 = QtWidgets.QVBoxLayout()
        self.verticalLayout_16.setContentsMargins(-1, 0, -1, 70)
        self.verticalLayout_16.setObjectName("verticalLayout_16")
        spacerItem53 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.verticalLayout_16.addItem(spacerItem53)
        self.label_17 = QtWidgets.QLabel(self.tab_6)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.label_17.sizePolicy().hasHeightForWidth())
        self.label_17.setSizePolicy(sizePolicy)
        self.label_17.setMinimumSize(QtCore.QSize(0, 0))
        self.label_17.setStyleSheet("font: 24pt \"微软雅黑\";\n"
"color: white;")
        self.label_17.setObjectName("label_17")
        self.label_17.setAlignment(QtCore.Qt.AlignCenter)
        self.verticalLayout_16.addWidget(self.label_17)
        self.label_18 = QtWidgets.QLabel(self.tab_6)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.label_18.sizePolicy().hasHeightForWidth())
        self.label_18.setSizePolicy(sizePolicy)
        self.label_18.setMinimumSize(QtCore.QSize(0, 0))
        self.label_18.setMaximumSize(QtCore.QSize(16777215, 16777215))
        self.label_18.setStyleSheet("image: url(image/扫码.jpg);")
        self.label_18.setText("")
        self.label_18.setObjectName("label_18")
        self.verticalLayout_16.addWidget(self.label_18)
        spacerItem54 = QtWidgets.QSpacerItem(20, 60, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.verticalLayout_16.addItem(spacerItem54)
        self.horizontalLayout_22.addLayout(self.verticalLayout_16)
        spacerItem_tab6_right = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_22.addItem(spacerItem_tab6_right)
        self.tabWidget.addTab(self.tab_6, "")
        mark_step('5c5_sponsor_page')
        self.tab_7 = QtWidgets.QWidget()
        self.tab_7.setStyleSheet("background-color: rgb(85, 0, 0);")
        self.tab_7.setObjectName("tab_7")
        self.verticalLayout_30 = QtWidgets.QVBoxLayout(self.tab_7)
        self.verticalLayout_30.setObjectName("verticalLayout_30")
        self.scrollArea_3 = QtWidgets.QScrollArea(self.tab_7)
        self.scrollArea_3.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOn)
        self.scrollArea_3.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        self.scrollArea_3.setWidgetResizable(True)
        self.scrollArea_3.setObjectName("scrollArea_3")
        self.scrollAreaWidgetContents_3 = QtWidgets.QWidget()
        self.scrollAreaWidgetContents_3.setGeometry(QtCore.QRect(0, 0, 951, 903))
        self.scrollAreaWidgetContents_3.setMinimumSize(QtCore.QSize(0, 0))
        self.scrollAreaWidgetContents_3.setObjectName("scrollAreaWidgetContents_3")
        self.horizontalLayout_21 = QtWidgets.QHBoxLayout(self.scrollAreaWidgetContents_3)
        self.horizontalLayout_21.setObjectName("horizontalLayout_21")
        self.groupBox_2 = QtWidgets.QGroupBox(self.scrollAreaWidgetContents_3)
        self.groupBox_2.setTitle("")
        self.groupBox_2.setObjectName("groupBox_2")
        self.horizontalLayout_31 = QtWidgets.QHBoxLayout(self.groupBox_2)
        self.horizontalLayout_31.setObjectName("horizontalLayout_31")
        self.verticalLayout_18 = QtWidgets.QVBoxLayout()
        self.verticalLayout_18.setObjectName("verticalLayout_18")
        self.horizontalLayout_30 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_30.setObjectName("horizontalLayout_30")
        spacerItem77 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_30.addItem(spacerItem77)
        self.frame_4 = QtWidgets.QFrame(self.groupBox_2)
        self.frame_4.setMinimumSize(QtCore.QSize(0, 0))
        self.frame_4.setStyleSheet("background-color: rgb(85, 0, 0);")
        self.frame_4.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.frame_4.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame_4.setObjectName("frame_4")
        self.horizontalLayout_29 = QtWidgets.QHBoxLayout(self.frame_4)
        self.horizontalLayout_29.setObjectName("horizontalLayout_29")
        self.verticalLayout_17 = QtWidgets.QVBoxLayout()
        self.verticalLayout_17.setObjectName("verticalLayout_17")
        spacerItem78 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.verticalLayout_17.addItem(spacerItem78)
        self.label_84 = QtWidgets.QLabel(self.frame_4)
        self.label_84.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 16pt \"微软雅黑\";")
        self.label_84.setObjectName("label_84")
        self.verticalLayout_17.addWidget(self.label_84)
        self.horizontalLayout_23 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_23.setObjectName("horizontalLayout_23")
        self.label_80 = QtWidgets.QLabel(self.frame_4)
        self.label_80.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 16pt \"微软雅黑\";")
        self.label_80.setObjectName("label_80")
        self.horizontalLayout_23.addWidget(self.label_80)
        spacerItem79 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.horizontalLayout_23.addItem(spacerItem79)
        self.pushButton_13 = QtWidgets.QPushButton(self.frame_4)
        self.pushButton_13.setStyleSheet("#pushButton_13{\n"
"    font: 13pt \"微软雅黑\";\n"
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
"#pushButton_13::hover{    \n"
"    color: #FFFFFF;\n"
"    background-color: #CC0000; /**#718093;**/\n"
"    border-color: #2f3640;\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_13::pressed,QPushButton::checked{\n"
"    color: #FFFFFF;\n"
"    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_13::disabled{\n"
"    color: #FFFFFF;\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_13.setObjectName("pushButton_13")
        self.horizontalLayout_23.addWidget(self.pushButton_13)
        self.pushButton_2 = QtWidgets.QPushButton(self.frame_4)
        self.pushButton_2.setStyleSheet("#pushButton_2{\n"
"    font: 13pt \"微软雅黑\";\n"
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
"#pushButton_2::hover{    \n"
"    color: #FFFFFF;\n"
"    background-color: #CC0000; /**#718093;**/\n"
"    border-color: #2f3640;\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_2::pressed,QPushButton::checked{\n"
"    color: #FFFFFF;\n"
"    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_2::disabled{\n"
"    color: #FFFFFF;\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_2.setObjectName("pushButton_2")
        self.horizontalLayout_23.addWidget(self.pushButton_2)
        self.verticalLayout_17.addLayout(self.horizontalLayout_23)
        self.horizontalLayout_24 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_24.setObjectName("horizontalLayout_24")
        self.label_82 = QtWidgets.QLabel(self.frame_4)
        self.label_82.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 16pt \"微软雅黑\";")
        self.label_82.setObjectName("label_82")
        self.horizontalLayout_24.addWidget(self.label_82)
        spacerItem80 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.horizontalLayout_24.addItem(spacerItem80)
        self.comboBox = QtWidgets.QComboBox(self.frame_4)
        self.comboBox.setStyleSheet("#comboBox{\n"
"    border: 2px solid #f3f3f3;\n"
"    padding: 1px 2px 1px 2px;\n"
"    background-color: rgb(237, 242, 255);\n"
"    text-align:bottom;\n"
"    font: 14pt \"微软雅黑\";\n"
"    color: grey;\n"
"    border-radius: 12px;\n"
"    min-width: 5em;\n"
"    border-style:solid;\n"
"    border-width:2px;\n"
"    border-color:rgb(0, 0, 0);\n"
"    padding-left: 10px;\n"
"}\n"
"\n"
"#comboBox::drop-down {\n"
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
"#comboBox::down-arrow {\n"
"    border: none;\n"
"    background: transparent;\n"
"    image: url(\\\"./image/down.png\\\");\n"
"    width: 30px;\n"
"    height: 25px;\n"
"}\n"
"\n"
"#comboBox QAbstractItemView {\n"
"    border: 2px solid #f3f3f3;\n"
"    background-color: rgba(237, 242, 255, 1);\n"
"    border-radius: 13px;\n"
"    padding: 1px 2px 1px 2px; \n"
"    min-width: 9em; \n"
"}\n"
"\n"
"/* 下拉后，整个下拉窗体每项的样式 */\n"
"#comboBox QAbstractItemView::item {\n"
"    border-radius: 15px;/*圆角*/\n"
"    height: 30px;   /* 项的高度（设置pComboBox->setView(new QListView());后，该项才起作用） */\n"
"    background-color: rgb(237, 242, 255);\n"
"\n"
"}\n"
"\n"
"/*以下部分不知为何不生效，有待调试*/\n"
"/* 下拉后，整个下拉窗体越过每项的样式 */\n"
"#comboBox QAbstractItemView::item:hover {\n"
"    color: #FFFFF0;\n"
"       /* 整个下拉窗体越过每项的背景色 */\n"
"    background-color: rgb(98, 0, 255);\n"
"}\n"
"\n"
"/* 下拉后，整个下拉窗体被选择的每项的样式 */\n"
"#comboBox QAbstractItemView::item:selected {\n"
"    color: #FFFFF0;\n"
"    background-color: rgb(0, 85, 200);\n"
"}")
        self.comboBox.setObjectName("comboBox")
        self.comboBox.addItem("")
        self.comboBox.addItem("")
        self.comboBox.addItem("")
        self.comboBox.addItem("")
        self.comboBox.addItem("")
        self.comboBox.addItem("")
        self.comboBox.addItem("")
        self.comboBox.addItem("")
        self.comboBox.addItem("")
        self.comboBox.addItem("")
        self.horizontalLayout_24.addWidget(self.comboBox)
        self.verticalLayout_17.addLayout(self.horizontalLayout_24)
        self.horizontalLayout_25 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_25.setObjectName("horizontalLayout_25")
        self.label_83 = QtWidgets.QLabel(self.frame_4)
        self.label_83.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 16pt \"微软雅黑\";")
        self.label_83.setObjectName("label_83")
        self.horizontalLayout_25.addWidget(self.label_83)
        spacerItem81 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.horizontalLayout_25.addItem(spacerItem81)
        self.checkBox_2 = QtWidgets.QCheckBox(self.frame_4)
        self.checkBox_2.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 11pt \"微软雅黑\";")
        self.checkBox_2.setObjectName("checkBox_2")
        self.horizontalLayout_25.addWidget(self.checkBox_2)
        self.verticalLayout_17.addLayout(self.horizontalLayout_25)
        self.horizontalLayout_18 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_18.setObjectName("horizontalLayout_18")
        self.label_12 = QtWidgets.QLabel(self.frame_4)
        self.label_12.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 16pt \"微软雅黑\";")
        self.label_12.setObjectName("label_12")
        self.horizontalLayout_18.addWidget(self.label_12)
        spacerItem82 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.horizontalLayout_18.addItem(spacerItem82)
        self.pushButton_55 = QtWidgets.QPushButton(self.frame_4)
        self.pushButton_55.setStyleSheet("#pushButton_55{\n"
"    font: 13pt \"微软雅黑\";\n"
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
"#pushButton_55::hover{    \n"
"    color: #FFFFFF;\n"
"    background-color: #CC0000; /**#718093;**/\n"
"    border-color: #2f3640;\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_55::pressed,QPushButton::checked{\n"
"    color: #FFFFFF;\n"
"    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_55::disabled{\n"
"    color: #FFFFFF;\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_55.setObjectName("pushButton_55")
        self.horizontalLayout_18.addWidget(self.pushButton_55)
        self.pushButton_57 = QtWidgets.QPushButton(self.frame_4)
        self.pushButton_57.setStyleSheet("#pushButton_57{\n"
"    font: 13pt \"微软雅黑\";\n"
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
"#pushButton_57::hover{    \n"
"    color: #FFFFFF;\n"
"    background-color: #CC0000; /**#718093;**/\n"
"    border-color: #2f3640;\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_57::pressed,QPushButton::checked{\n"
"    color: #FFFFFF;\n"
"    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_57::disabled{\n"
"    color: #FFFFFF;\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_57.setObjectName("pushButton_57")
        self.horizontalLayout_18.addWidget(self.pushButton_57)
        self.verticalLayout_17.addLayout(self.horizontalLayout_18)
        self.label_86 = QtWidgets.QLabel(self.frame_4)
        self.label_86.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 16pt \"微软雅黑\";")
        self.label_86.setObjectName("label_86")
        self.verticalLayout_17.addWidget(self.label_86)
        self.horizontalLayout_26 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_26.setObjectName("horizontalLayout_26")
        self.label_87 = QtWidgets.QLabel(self.frame_4)
        self.label_87.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 16pt \"微软雅黑\";")
        self.label_87.setObjectName("label_87")
        self.horizontalLayout_26.addWidget(self.label_87)
        spacerItem83 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.horizontalLayout_26.addItem(spacerItem83)
        self.pushButton_52 = QtWidgets.QPushButton(self.frame_4)
        self.pushButton_52.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_52.setStyleSheet("#pushButton_52{\n"
"    font: 13pt \"微软雅黑\";\n"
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
"#pushButton_52::hover{    \n"
"    color: #FFFFFF;\n"
"    background-color: #CC0000; /**#718093;**/\n"
"    border-color: #2f3640;\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_52::pressed,QPushButton::checked{\n"
"    color: #FFFFFF;\n"
"    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_52::disabled{\n"
"    color: #FFFFFF;\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_52.setObjectName("pushButton_52")
        self.pushButton_52.setMinimumHeight(40)
        self.pushButton_52.setMinimumWidth(100)
        self.horizontalLayout_26.addWidget(self.pushButton_52)
        spacerItem84 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.horizontalLayout_26.addItem(spacerItem84)
        self.pushButton_11 = QtWidgets.QPushButton(self.frame_4)
        self.pushButton_11.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_11.setStyleSheet("#pushButton_11{\n"
"    font: 13pt \"微软雅黑\";\n"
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
"#pushButton_11::hover{    \n"
"    color: #FFFFFF;\n"
"    background-color: #CC0000; /**#718093;**/\n"
"    border-color: #2f3640;\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_11::pressed,QPushButton::checked{\n"
"    color: #FFFFFF;\n"
"    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_11::disabled{\n"
"    color: #FFFFFF;\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_11.setObjectName("pushButton_11")
        self.pushButton_11.setMinimumHeight(40)
        self.pushButton_11.setMinimumWidth(100)
        self.horizontalLayout_26.addWidget(self.pushButton_11)
        self.verticalLayout_17.addLayout(self.horizontalLayout_26)
        self.horizontalLayout_28 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_28.setObjectName("horizontalLayout_28")
        self.label_91 = QtWidgets.QLabel(self.frame_4)
        self.label_91.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 16pt \"微软雅黑\";")
        self.label_91.setObjectName("label_91")
        self.horizontalLayout_28.addWidget(self.label_91)
        spacerItem85 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.horizontalLayout_28.addItem(spacerItem85)
        self.pushButton_51 = QtWidgets.QPushButton(self.frame_4)
        self.pushButton_51.setStyleSheet("#pushButton_51{\n"
"    font: 13pt \"微软雅黑\";\n"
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
"#pushButton_51::hover{    \n"
"    color: #FFFFFF;\n"
"    background-color: #CC0000; /**#718093;**/\n"
"    border-color: #2f3640;\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_51::pressed,QPushButton::checked{\n"
"    color: #FFFFFF;\n"
"    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_51::disabled{\n"
"    color: #FFFFFF;\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_51.setObjectName("pushButton_51")
        self.pushButton_51.setMinimumHeight(40)
        self.pushButton_51.setMinimumWidth(100)
        self.horizontalLayout_28.addWidget(self.pushButton_51)
        spacerItem86 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.horizontalLayout_28.addItem(spacerItem86)
        self.pushButton_53 = QtWidgets.QPushButton(self.frame_4)
        self.pushButton_53.setStyleSheet("#pushButton_53{\n"
"    font: 13pt \"微软雅黑\";\n"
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
"#pushButton_53::hover{    \n"
"    color: #FFFFFF;\n"
"    background-color: #CC0000; /**#718093;**/\n"
"    border-color: #2f3640;\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_53::pressed,QPushButton::checked{\n"
"    color: #FFFFFF;\n"
"    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_53::disabled{\n"
"    color: #FFFFFF;\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_53.setObjectName("pushButton_53")
        self.pushButton_53.setMinimumHeight(40)
        self.pushButton_53.setMinimumWidth(100)
        self.horizontalLayout_28.addWidget(self.pushButton_53)
        self.verticalLayout_17.addLayout(self.horizontalLayout_28)
        self.label_94 = QtWidgets.QLabel(self.frame_4)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.label_94.sizePolicy().hasHeightForWidth())
        self.label_94.setSizePolicy(sizePolicy)
        self.label_94.setStyleSheet("color: rgb(133, 133, 133);\n"
"font: 10pt \"微软雅黑\";")
        self.label_94.setObjectName("label_94")
        self.verticalLayout_17.addWidget(self.label_94)
        self.horizontalLayout_27 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_27.setObjectName("horizontalLayout_27")
        self.label_13 = QtWidgets.QLabel(self.frame_4)
        self.label_13.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 16pt \"微软雅黑\";")
        self.label_13.setObjectName("label_13")
        self.horizontalLayout_27.addWidget(self.label_13)
        spacerItem87 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.horizontalLayout_27.addItem(spacerItem87)
        self.pushButton_49 = QtWidgets.QPushButton(self.frame_4)
        self.pushButton_49.setStyleSheet("#pushButton_49{\n"
"    font: 13pt \"微软雅黑\";\n"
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
"#pushButton_49::hover{    \n"
"    color: #FFFFFF;\n"
"    background-color: #CC0000; /**#718093;**/\n"
"    border-color: #2f3640;\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_49::pressed,QPushButton::checked{\n"
"    color: #FFFFFF;\n"
"    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_49::disabled{\n"
"    color: #FFFFFF;\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_49.setObjectName("pushButton_49")
        self.horizontalLayout_27.addWidget(self.pushButton_49)
        self.verticalLayout_17.addLayout(self.horizontalLayout_27)
        self.horizontalLayout_19 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_19.setContentsMargins(-1, 0, -1, -1)
        self.horizontalLayout_19.setObjectName("horizontalLayout_19")
        self.label_11 = QtWidgets.QLabel(self.frame_4)
        self.label_11.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 16pt \"微软雅黑\";")
        self.label_11.setObjectName("label_11")
        self.horizontalLayout_19.addWidget(self.label_11)
        spacerItem88 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.horizontalLayout_19.addItem(spacerItem88)
        self.pushButton_60 = QtWidgets.QPushButton(self.frame_4)
        self.pushButton_60.setStyleSheet("#pushButton_60{\n"
"    font: 13pt \"微软雅黑\";\n"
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
"#pushButton_60::hover{    \n"
"    color: #FFFFFF;\n"
"    background-color: #CC0000; /**#718093;**/\n"
"    border-color: #2f3640;\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_60::pressed,QPushButton::checked{\n"
"    color: #FFFFFF;\n"
"    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_60::disabled{\n"
"    color: #FFFFFF;\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_60.setObjectName("pushButton_60")
        self.horizontalLayout_19.addWidget(self.pushButton_60)
        self.pushButton_61 = QtWidgets.QPushButton(self.frame_4)
        self.pushButton_61.setStyleSheet("#pushButton_61{\n"
"    font: 13pt \"微软雅黑\";\n"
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
"#pushButton_61::hover{    \n"
"    color: #FFFFFF;\n"
"    background-color: #CC0000; /**#718093;**/\n"
"    border-color: #2f3640;\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_61::pressed,QPushButton::checked{\n"
"    color: #FFFFFF;\n"
"    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_61::disabled{\n"
"    color: #FFFFFF;\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_61.setObjectName("pushButton_61")
        self.horizontalLayout_19.addWidget(self.pushButton_61)
        self.verticalLayout_17.addLayout(self.horizontalLayout_19)
        self.horizontalLayout_28 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_28.setContentsMargins(-1, 0, -1, -1)
        self.horizontalLayout_28.setObjectName("horizontalLayout_28")
        self.label_kbn_mode = QtWidgets.QLabel(self.frame_4)
        self.label_kbn_mode.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 16pt \"微软雅黑\";")
        self.label_kbn_mode.setObjectName("label_kbn_mode")
        self.horizontalLayout_28.addWidget(self.label_kbn_mode)
        spacerItem_kbn_mode = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.horizontalLayout_28.addItem(spacerItem_kbn_mode)
        self.pushButton_62 = QtWidgets.QPushButton(self.frame_4)
        self.pushButton_62.setStyleSheet("#pushButton_62{\n"
"    font: 13pt \"微软雅黑\";\n"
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
"#pushButton_62::hover{    \n"
"    color: #FFFFFF;\n"
"    background-color: #CC0000; /**#718093;**/\n"
"    border-color: #2f3640;\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_62::pressed,QPushButton::checked{\n"
"    color: #FFFFFF;\n"
"    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_62::disabled{\n"
"    color: #FFFFFF;\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_62.setObjectName("pushButton_62")
        self.horizontalLayout_28.addWidget(self.pushButton_62)
        self.verticalLayout_17.addLayout(self.horizontalLayout_28)
        self.verticalLayout_19 = QtWidgets.QVBoxLayout()
        self.verticalLayout_19.setObjectName("verticalLayout_19")
        self.horizontalLayout_20 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_20.setObjectName("horizontalLayout_20")
        self.label_15 = QtWidgets.QLabel(self.frame_4)
        self.label_15.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 16pt \"微软雅黑\";")
        self.label_15.setObjectName("label_15")
        self.horizontalLayout_20.addWidget(self.label_15)
        spacerItem89 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.horizontalLayout_20.addItem(spacerItem89)
        self.pushButton_58 = QtWidgets.QPushButton(self.frame_4)
        self.pushButton_58.setStyleSheet("#pushButton_58{\n"
"    font: 13pt \"微软雅黑\";\n"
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
"#pushButton_58::hover{    \n"
"    color: #FFFFFF;\n"
"    background-color: #CC0000; /**#718093;**/\n"
"    border-color: #2f3640;\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_58::pressed,QPushButton::checked{\n"
"    color: #FFFFFF;\n"
"    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_58::disabled{\n"
"    color: #FFFFFF;\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_58.setObjectName("pushButton_58")
        self.horizontalLayout_20.addWidget(self.pushButton_58)
        self.verticalLayout_19.addLayout(self.horizontalLayout_20)
        self.verticalLayout_17.addLayout(self.verticalLayout_19)
        self.horizontalLayout_38 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_38.setObjectName("horizontalLayout_38")
        self.label_23 = QtWidgets.QLabel(self.frame_4)
        self.label_23.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 16pt \"微软雅黑\";")
        self.label_23.setObjectName("label_23")
        self.horizontalLayout_38.addWidget(self.label_23)
        spacerItem90 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.horizontalLayout_38.addItem(spacerItem90)
        self.checkBox = QtWidgets.QCheckBox(self.frame_4)
        self.checkBox.setBaseSize(QtCore.QSize(33, 33))
        self.checkBox.setAutoFillBackground(False)
        self.checkBox.setText("")
        self.checkBox.setIconSize(QtCore.QSize(23, 23))
        self.checkBox.setChecked(False)
        self.checkBox.setTristate(False)
        self.checkBox.setObjectName("checkBox")
        self.horizontalLayout_38.addWidget(self.checkBox)
        self.verticalLayout_17.addLayout(self.horizontalLayout_38)
        self.label_25 = QtWidgets.QLabel(self.frame_4)
        self.label_25.setMinimumSize(QtCore.QSize(0, 100))
        self.label_25.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 13pt \"微软雅黑\";")
        self.label_25.setWordWrap(True)
        self.label_25.setAlignment(QtCore.Qt.AlignTop | QtCore.Qt.AlignLeft)
        self.label_25.setObjectName("label_25")
        self.verticalLayout_17.addWidget(self.label_25)
        self.horizontalLayout_window_style = QtWidgets.QHBoxLayout()
        self.horizontalLayout_window_style.setObjectName("horizontalLayout_window_style")
        self.label_window_style = QtWidgets.QLabel(self.frame_4)
        self.label_window_style.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 16pt \"微软雅黑\";")
        self.label_window_style.setObjectName("label_window_style")
        self.horizontalLayout_window_style.addWidget(self.label_window_style)
        spacerItem_ws = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.horizontalLayout_window_style.addItem(spacerItem_ws)
        self.comboBox_window_style = QtWidgets.QComboBox(self.frame_4)
        self.comboBox_window_style.setMinimumSize(QtCore.QSize(200, 0))
        self.comboBox_window_style.setMaximumSize(QtCore.QSize(300, 16777215))
        self.comboBox_window_style.setStyleSheet("#comboBox_window_style{\n"
"    font: 13pt \"微软雅黑\";\n"
"    color: #2f3640;\n"
"    background-color: #f5f6fa;\n"
"    border-color: #2f3640;\n"
"    border-radius: 10px;\n"
"    border-style: solid;\n"
"    border-width: 2px;\n"
"    padding: 3px 10px;\n"
"}\n"
"#comboBox_window_style::drop-down {\n"
"    border: none;\n"
"    width: 30px;\n"
"}\n"
"#comboBox_window_style QAbstractItemView {\n"
"    font: 12pt \"微软雅黑\";\n"
"    color: #2f3640;\n"
"    background-color: #f5f6fa;\n"
"    selection-background-color: #CC0000;\n"
"    selection-color: #FFFFFF;\n"
"    border: 1px solid #2f3640;\n"
"}")
        self.comboBox_window_style.setObjectName("comboBox_window_style")
        self.horizontalLayout_window_style.addWidget(self.comboBox_window_style)
        self.verticalLayout_17.addLayout(self.horizontalLayout_window_style)
        self.horizontalLayout_frameless = QtWidgets.QHBoxLayout()
        self.horizontalLayout_frameless.setObjectName("horizontalLayout_frameless")
        self.label_frameless = QtWidgets.QLabel(self.frame_4)
        self.label_frameless.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 16pt \"微软雅黑\";")
        self.label_frameless.setObjectName("label_frameless")
        self.label_frameless.setText("启用自定义标题栏（无边框窗口）")
        self.horizontalLayout_frameless.addWidget(self.label_frameless)
        spacerItem_fl = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.horizontalLayout_frameless.addItem(spacerItem_fl)
        self.checkBox_3 = QtWidgets.QCheckBox(self.frame_4)
        self.checkBox_3.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 13pt \"微软雅黑\";")
        self.checkBox_3.setText("启用（重启生效）")
        self.checkBox_3.setObjectName("checkBox_3")
        self.horizontalLayout_frameless.addWidget(self.checkBox_3)
        self.verticalLayout_17.addLayout(self.horizontalLayout_frameless)
        self.horizontalLayout_29.addLayout(self.verticalLayout_17)
        self.horizontalLayout_30.addWidget(self.frame_4)
        spacerItem91 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_30.addItem(spacerItem91)
        self.verticalLayout_18.addLayout(self.horizontalLayout_30)
        spacerItem92 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.verticalLayout_18.addItem(spacerItem92)
        self.horizontalLayout_31.addLayout(self.verticalLayout_18)
        self.horizontalLayout_21.addWidget(self.groupBox_2)
        mark_step('5c6a_settings_controls')
        # Defer the expensive style/layout pass until the settings page is
        # first opened.  The content and controls remain available to startup
        # configuration, styling, and signal binding.
        mark_step('5c6b1_set_scroll_widget')
        self.verticalLayout_30.addWidget(self.scrollArea_3)
        mark_step('5c6b2_add_scroll_area')
        self.tabWidget.addTab(self.tab_7, "")
        mark_step('5c6b3_add_tab')
        self._setup_timings['5c6b_settings_finalize'] = sum(
            self._setup_timings[key] for key in (
                '5c6b1_set_scroll_widget',
                '5c6b2_add_scroll_area',
                '5c6b3_add_tab',
            )
        )
        mark_step('5c6_settings_page')
        self._setup_timings['5c6_settings_page'] = (
            self._setup_timings['5c6a_settings_controls']
            + self._setup_timings['5c6b_settings_finalize']
        )
        self.horizontalLayout_34.addWidget(self.tabWidget)
        mark_step('5c7a_attach_tab_widget')
        mark_step('5c7b1a_create_frame2')
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        mark_step('5c7b1b_frame2_size_policy')
        sizePolicy.setHeightForWidth(self.frame_2.sizePolicy().hasHeightForWidth())
        mark_step('5c7b1c_frame2_height_for_width')
        self.frame_2.setSizePolicy(sizePolicy)
        mark_step('5c7b1d_frame2_set_policy')
        self.frame_2.setMinimumSize(QtCore.QSize(200, 0))
        self.frame_2.setMaximumSize(QtCore.QSize(16777215, 16777215))
        mark_step('5c7b1e_frame2_size_limits')
        self.frame_2.setStyleSheet("#frame_2{\n"
"    background-color: rgb(13,13,13);\n"
"    border: 5px solid rgb(67,67,67);\n"
"}")
        self.frame_2.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.frame_2.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame_2.setObjectName("frame_2")
        mark_step('5c7b2_frame2_style')
        self.horizontalLayout_2 = QtWidgets.QHBoxLayout(self.frame_2)
        self.horizontalLayout_2.setObjectName("horizontalLayout_2")
        self.verticalLayout_6 = QtWidgets.QVBoxLayout()
        self.verticalLayout_6.setObjectName("verticalLayout_6")
        mark_step('5c7b3_frame2_layouts')
        self.frame_5 = QtWidgets.QFrame(self.frame_2)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        self.frame_5.setSizePolicy(sizePolicy)
        self.frame_5.setMinimumSize(QtCore.QSize(0, 0))
        mark_step('5c7b4_frame5_properties')
        self.frame_5.setStyleSheet("#frame_5 {border-image: url(image/show.png);}")
        self.frame_5.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.frame_5.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame_5.setObjectName("frame_5")
        mark_step('5c7b5_frame5_style')
        self.verticalLayout_5 = QtWidgets.QVBoxLayout(self.frame_5)
        self.verticalLayout_5.setObjectName("verticalLayout_5")
        self.verticalLayout_4 = QtWidgets.QVBoxLayout()
        self.verticalLayout_4.setObjectName("verticalLayout_4")
        self.horizontalLayout = QtWidgets.QHBoxLayout()
        self.horizontalLayout.setObjectName("horizontalLayout")
        spacerItem93 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout.addItem(spacerItem93)
        self.pushButton_50 = QtWidgets.QPushButton(self.frame_5)
        self.pushButton_50.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_50.setStyleSheet("#pushButton_50{\n"
"    font: 14pt \"微软雅黑\";\n"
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
"}")
        self.pushButton_50.setCheckable(False)
        self.pushButton_50.setChecked(False)
        self.pushButton_50.setAutoExclusive(True)
        self.pushButton_50.setObjectName("pushButton_50")
        self.horizontalLayout.addWidget(self.pushButton_50)
        self.verticalLayout_4.addLayout(self.horizontalLayout)
        spacerItem94 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.verticalLayout_4.addItem(spacerItem94)
        self.verticalLayout_5.addLayout(self.verticalLayout_4)
        self.verticalLayout_6.addWidget(self.frame_5, 2)
        mark_step('5c7b6_frame5_layout')
        mark_step('5c7b_sidebar_header')
        self.frame_3 = QtWidgets.QFrame(self.frame_2)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.frame_3.sizePolicy().hasHeightForWidth())
        self.frame_3.setSizePolicy(sizePolicy)
        self.frame_3.setMinimumSize(QtCore.QSize(0, 0))
        font = QtGui.QFont()
        font.setPointSize(18)
        self.frame_3.setFont(font)
        self.frame_3.setStyleSheet("#frame_3{\n"
"    background-color: rgb(133, 133, 133);\n"
"}")
        self.frame_3.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.frame_3.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame_3.setObjectName("frame_3")
        self.verticalLayout_3 = QtWidgets.QVBoxLayout(self.frame_3)
        self.verticalLayout_3.setObjectName("verticalLayout_3")
        self.verticalLayout_2 = QtWidgets.QVBoxLayout()
        self.verticalLayout_2.setObjectName("verticalLayout_2")
        self.verticalLayout = QtWidgets.QVBoxLayout()
        self.verticalLayout.setContentsMargins(-1, -1, -1, 0)
        self.verticalLayout.setObjectName("verticalLayout")
        spacerItem95 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.verticalLayout.addItem(spacerItem95)
        mark_step('5c7c_navigation_container')
        self.pushButton_4 = QtWidgets.QPushButton(self.frame_3)
        self.pushButton_4.setMinimumSize(QtCore.QSize(0, 50))
        self.pushButton_4.setStyleSheet("#pushButton_4{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255), stop:0.19397 rgba(222, 0, 0, 255), stop:0.202312 rgba(200, 0, 0, 255), stop:0.495514 rgba(150, 0, 0, 255), stop:0.504819 rgba(140, 0, 0, 255), stop:0.79 rgba(100, 0, 0, 255), stop:1 rgba(0, 0, 0, 255));\n"
"    font: 18pt;\n"
"    color: rgb(255, 255, 0);\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
"#pushButton_4::hover{    \n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(235, 0, 0, 255), stop:0.19397 rgba(200, 0, 0, 255), stop:0.202312 rgba(180, 0, 0, 255), stop:0.495514 rgba(130, 0, 0, 255), stop:0.504819 rgba(120, 0, 0, 255), stop:0.79 rgba(80, 0, 0, 255), stop:1 rgba(0, 0, 0, 255));\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_4::pressed,QPushButton::checked{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255), stop:0.19397 rgba(240, 0, 0, 255), stop:0.202312 rgba(220, 0, 0, 255), stop:0.495514 rgba(170, 0, 0, 255), stop:0.504819 rgba(160, 0, 0, 255), stop:0.79 rgba(120, 0, 0, 255), stop:1 rgba(20, 0, 0, 255));\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_4::disabled{\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_4.setObjectName("pushButton_4")
        self.verticalLayout.addWidget(self.pushButton_4)
        mark_step('5c7d1_today_button')
        spacerItem96 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.verticalLayout.addItem(spacerItem96)
        self.pushButton_3 = QtWidgets.QPushButton(self.frame_3)
        self.pushButton_3.setMinimumSize(QtCore.QSize(0, 50))
        self.pushButton_3.setStyleSheet("\n"
"\n"
"#pushButton_3{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255), stop:0.19397 rgba(222, 0, 0, 255), stop:0.202312 rgba(200, 0, 0, 255), stop:0.495514 rgba(150, 0, 0, 255), stop:0.504819 rgba(140, 0, 0, 255), stop:0.79 rgba(100, 0, 0, 255), stop:1 rgba(0, 0, 0, 255));\n"
"    font: 18pt;\n"
"    color: rgb(255, 255, 0);\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
"#pushButton_3::hover{    \n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(235, 0, 0, 255), stop:0.19397 rgba(200, 0, 0, 255), stop:0.202312 rgba(180, 0, 0, 255), stop:0.495514 rgba(130, 0, 0, 255), stop:0.504819 rgba(120, 0, 0, 255), stop:0.79 rgba(80, 0, 0, 255), stop:1 rgba(0, 0, 0, 255));\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_3::pressed,QPushButton::checked{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255), stop:0.19397 rgba(240, 0, 0, 255), stop:0.202312 rgba(220, 0, 0, 255), stop:0.495514 rgba(170, 0, 0, 255), stop:0.504819 rgba(160, 0, 0, 255), stop:0.79 rgba(120, 0, 0, 255), stop:1 rgba(20, 0, 0, 255));\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_3::disabled{\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_3.setObjectName("pushButton_3")
        self.verticalLayout.addWidget(self.pushButton_3)
        mark_step('5c7d2_help_button')
        spacerItem97 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.verticalLayout.addItem(spacerItem97)
        self.pushButton = QtWidgets.QPushButton(self.frame_3)
        self.pushButton.setMinimumSize(QtCore.QSize(0, 50))
        self.pushButton.setStyleSheet("#pushButton{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255), stop:0.19397 rgba(222, 0, 0, 255), stop:0.202312 rgba(200, 0, 0, 255), stop:0.495514 rgba(150, 0, 0, 255), stop:0.504819 rgba(140, 0, 0, 255), stop:0.79 rgba(100, 0, 0, 255), stop:1 rgba(0, 0, 0, 255));\n"
"    font: 18pt;\n"
"    color: rgb(255, 255, 0);\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
"#pushButton::hover{    \n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(235, 0, 0, 255), stop:0.19397 rgba(200, 0, 0, 255), stop:0.202312 rgba(180, 0, 0, 255), stop:0.495514 rgba(130, 0, 0, 255), stop:0.504819 rgba(120, 0, 0, 255), stop:0.79 rgba(80, 0, 0, 255), stop:1 rgba(0, 0, 0, 255));\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton::pressed,QPushButton::checked{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255), stop:0.19397 rgba(240, 0, 0, 255), stop:0.202312 rgba(220, 0, 0, 255), stop:0.495514 rgba(170, 0, 0, 255), stop:0.504819 rgba(160, 0, 0, 255), stop:0.79 rgba(120, 0, 0, 255), stop:1 rgba(20, 0, 0, 255));\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton::disabled{\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton.setObjectName("pushButton")
        self.verticalLayout.addWidget(self.pushButton)
        mark_step('5c7d3_multiplayer_button')
        spacerItem98 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.verticalLayout.addItem(spacerItem98)
        self.pushButton_5 = QtWidgets.QPushButton(self.frame_3)
        self.pushButton_5.setMinimumSize(QtCore.QSize(0, 50))
        self.pushButton_5.setStyleSheet("#pushButton_5{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255), stop:0.19397 rgba(222, 0, 0, 255), stop:0.202312 rgba(200, 0, 0, 255), stop:0.495514 rgba(150, 0, 0, 255), stop:0.504819 rgba(140, 0, 0, 255), stop:0.79 rgba(100, 0, 0, 255), stop:1 rgba(0, 0, 0, 255));\n"
"    font: 18pt;\n"
"    color: rgb(255, 255, 0);\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
"#pushButton_5::hover{    \n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(235, 0, 0, 255), stop:0.19397 rgba(200, 0, 0, 255), stop:0.202312 rgba(180, 0, 0, 255), stop:0.495514 rgba(130, 0, 0, 255), stop:0.504819 rgba(120, 0, 0, 255), stop:0.79 rgba(80, 0, 0, 255), stop:1 rgba(0, 0, 0, 255));\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_5::pressed,QPushButton::checked{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255), stop:0.19397 rgba(240, 0, 0, 255), stop:0.202312 rgba(220, 0, 0, 255), stop:0.495514 rgba(170, 0, 0, 255), stop:0.504819 rgba(160, 0, 0, 255), stop:0.79 rgba(120, 0, 0, 255), stop:1 rgba(20, 0, 0, 255));\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_5::disabled{\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_5.setObjectName("pushButton_5")
        self.verticalLayout.addWidget(self.pushButton_5)
        mark_step('5c7d4_sponsor_button')
        spacerItem99 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.verticalLayout.addItem(spacerItem99)
        self.pushButton_12 = QtWidgets.QPushButton(self.frame_3)
        self.pushButton_12.setMinimumSize(QtCore.QSize(0, 50))
        self.pushButton_12.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_12.setStyleSheet("#pushButton_12{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255), stop:0.19397 rgba(222, 0, 0, 255), stop:0.202312 rgba(200, 0, 0, 255), stop:0.495514 rgba(150, 0, 0, 255), stop:0.504819 rgba(140, 0, 0, 255), stop:0.79 rgba(100, 0, 0, 255), stop:1 rgba(0, 0, 0, 255));\n"
"    font: 18pt;\n"
"    color: rgb(255, 255, 0);\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
"#pushButton_12::hover{    \n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(235, 0, 0, 255), stop:0.19397 rgba(200, 0, 0, 255), stop:0.202312 rgba(180, 0, 0, 255), stop:0.495514 rgba(130, 0, 0, 255), stop:0.504819 rgba(120, 0, 0, 255), stop:0.79 rgba(80, 0, 0, 255), stop:1 rgba(0, 0, 0, 255));\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_12::pressed,QPushButton::checked{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255), stop:0.19397 rgba(240, 0, 0, 255), stop:0.202312 rgba(220, 0, 0, 255), stop:0.495514 rgba(170, 0, 0, 255), stop:0.504819 rgba(160, 0, 0, 255), stop:0.79 rgba(120, 0, 0, 255), stop:1 rgba(20, 0, 0, 255));\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_12::disabled{\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_12.setObjectName("pushButton_12")
        self.verticalLayout.addWidget(self.pushButton_12)
        mark_step('5c7d5_settings_button')
        spacerItem100 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.verticalLayout.addItem(spacerItem100)
        self.pushButton_6 = QtWidgets.QPushButton(self.frame_3)
        self.pushButton_6.setMinimumSize(QtCore.QSize(0, 50))
        self.pushButton_6.setStyleSheet("#pushButton_6{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255), stop:0.19397 rgba(222, 0, 0, 255), stop:0.202312 rgba(200, 0, 0, 255), stop:0.495514 rgba(150, 0, 0, 255), stop:0.504819 rgba(140, 0, 0, 255), stop:0.79 rgba(100, 0, 0, 255), stop:1 rgba(0, 0, 0, 255));\n"
"    font: 18pt;\n"
"    color: rgb(255, 255, 0);\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
"#pushButton_6::hover{    \n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(235, 0, 0, 255), stop:0.19397 rgba(200, 0, 0, 255), stop:0.202312 rgba(180, 0, 0, 255), stop:0.495514 rgba(130, 0, 0, 255), stop:0.504819 rgba(120, 0, 0, 255), stop:0.79 rgba(80, 0, 0, 255), stop:1 rgba(0, 0, 0, 255));\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_6::pressed,QPushButton::checked{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255), stop:0.19397 rgba(240, 0, 0, 255), stop:0.202312 rgba(220, 0, 0, 255), stop:0.495514 rgba(170, 0, 0, 255), stop:0.504819 rgba(160, 0, 0, 255), stop:0.79 rgba(120, 0, 0, 255), stop:1 rgba(20, 0, 0, 255));\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_6::disabled{\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_6.setObjectName("pushButton_6")
        self.verticalLayout.addWidget(self.pushButton_6)
        mark_step('5c7d6_exit_button')
        spacerItem101 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.verticalLayout.addItem(spacerItem101)
        self.pushButton_63 = QtWidgets.QPushButton(self.frame_3)
        self.pushButton_63.setMinimumSize(QtCore.QSize(0, 50))
        self.pushButton_63.setStyleSheet("#pushButton_63{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255), stop:0.19397 rgba(222, 0, 0, 255), stop:0.202312 rgba(200, 0, 0, 255), stop:0.495514 rgba(150, 0, 0, 255), stop:0.504819 rgba(140, 0, 0, 255), stop:0.79 rgba(100, 0, 0, 255), stop:1 rgba(0, 0, 0, 255));\n"
"    font: 18pt;\n"
"    color: rgb(255, 255, 0);\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
"#pushButton_63::hover{    \n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(235, 0, 0, 255), stop:0.19397 rgba(200, 0, 0, 255), stop:0.202312 rgba(180, 0, 0, 255), stop:0.495514 rgba(130, 0, 0, 255), stop:0.504819 rgba(120, 0, 0, 255), stop:0.79 rgba(80, 0, 0, 255), stop:1 rgba(0, 0, 0, 255));\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_63::pressed,QPushButton::checked{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255), stop:0.19397 rgba(240, 0, 0, 255), stop:0.202312 rgba(220, 0, 0, 255), stop:0.495514 rgba(170, 0, 0, 255), stop:0.504819 rgba(160, 0, 0, 255), stop:0.79 rgba(120, 0, 0, 255), stop:1 rgba(20, 0, 0, 255));\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_63::disabled{\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_63.setObjectName("pushButton_63")
        self.verticalLayout.addWidget(self.pushButton_63)
        mark_step('5c7d7_extra_button')
        spacerItem101b = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.verticalLayout.addItem(spacerItem101b)
        spacerItem102 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout.addItem(spacerItem102)
        self.pushButton_singleplayer = QtWidgets.QPushButton(self.frame_3)
        self.pushButton_singleplayer.setMinimumSize(QtCore.QSize(0, 50))
        self.pushButton_singleplayer.setStyleSheet("#pushButton_singleplayer{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(0, 180, 0, 255), stop:0.19397 rgba(0, 150, 0, 255), stop:0.202312 rgba(0, 130, 0, 255), stop:0.495514 rgba(0, 100, 0, 255), stop:0.504819 rgba(0, 90, 0, 255), stop:0.79 rgba(0, 60, 0, 255), stop:1 rgba(0, 0, 0, 255));\n"
"    font: 18pt;\n"
"    color: rgb(255, 255, 0);\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
"#pushButton_singleplayer::hover{    \n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(0, 160, 0, 255), stop:0.19397 rgba(0, 130, 0, 255), stop:0.202312 rgba(0, 110, 0, 255), stop:0.495514 rgba(0, 80, 0, 255), stop:0.504819 rgba(0, 70, 0, 255), stop:0.79 rgba(0, 40, 0, 255), stop:1 rgba(0, 0, 0, 255));\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_singleplayer::pressed,QPushButton::checked{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(0, 200, 0, 255), stop:0.19397 rgba(0, 170, 0, 255), stop:0.202312 rgba(0, 150, 0, 255), stop:0.495514 rgba(0, 120, 0, 255), stop:0.504819 rgba(0, 110, 0, 255), stop:0.79 rgba(0, 80, 0, 255), stop:1 rgba(0, 20, 0, 255));\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_singleplayer::disabled{\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_singleplayer.setObjectName("pushButton_singleplayer")
        self.verticalLayout.addWidget(self.pushButton_singleplayer)
        self.verticalLayout_2.addLayout(self.verticalLayout)
        self.label_78 = QtWidgets.QLabel(self.frame_3)
        self.label_78.setStyleSheet("font:13pt \"Times New Roman\";")
        self.label_78.setObjectName("label_78")
        self.verticalLayout_2.addWidget(self.label_78)
        self.verticalLayout_3.addLayout(self.verticalLayout_2)
        mark_step('5c7e_singleplayer_and_footer')
        self.verticalLayout_6.addWidget(self.frame_3, 8)
        self.horizontalLayout_2.addLayout(self.verticalLayout_6)
        self.horizontalLayout_5.addWidget(self.splitter)
        self.splitter.setStretchFactor(0, 7)
        self.splitter.setStretchFactor(1, 3)
        mark_step('5c7f_attach_sidebar_layout')
        MainWindow.setCentralWidget(self.centralwidget)
        mark_step('5c7g_set_central_widget')
        self._setup_timings['5c7_navigation_and_finalize'] = sum(
            self._setup_timings[key] for key in (
                '5c7a_attach_tab_widget',
                '5c7b1a_create_frame2',
                '5c7b1b_frame2_size_policy',
                '5c7b1c_frame2_height_for_width',
                '5c7b1d_frame2_set_policy',
                '5c7b1e_frame2_size_limits',
                '5c7b2_frame2_style',
                '5c7b3_frame2_layouts',
                '5c7b4_frame5_properties',
                '5c7b5_frame5_style',
                '5c7b6_frame5_layout',
                '5c7c_navigation_container',
                '5c7d1_today_button',
                '5c7d2_help_button',
                '5c7d3_multiplayer_button',
                '5c7d4_sponsor_button',
                '5c7d5_settings_button',
                '5c7d6_exit_button',
                '5c7d7_extra_button',
                '5c7e_singleplayer_and_footer',
                '5c7f_attach_sidebar_layout',
                '5c7g_set_central_widget',
            )
        )

        self.retranslateUi(MainWindow)
        mark_step('5c8_retranslate')
        self.tabWidget.setCurrentIndex(0)
        mark_step('5c9_set_initial_index')

    def retranslateUi(self, MainWindow):
        _translate = QtCore.QCoreApplication.translate
        MainWindow.setWindowTitle(_translate("MainWindow", "世界战火启动器v1.35"))
        self.label_4.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">今日推荐</p></body></html>"))
        self.label_19.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">联合王国</p></body></html>"))
        self.textBrowser.setHtml(_translate("MainWindow", "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
"<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
"p, li { white-space: pre-wrap; }\n"
"</style></head><body style=\" font-family:\'SimSun\'; font-size:9pt; font-weight:400; font-style:normal;\">\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'宋体\'; font-size:12pt; color:#ffaa00;\">擅长特种作战的盟军子阵营，复制工厂和空勤团增援能够积累更多的作战单位</span></p></body></html>"))
        self.label_20.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">今日挑战</p></body></html>"))
        self.label_21.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">联合王国</p></body></html>"))
        self.textBrowser_5.setHtml(_translate("MainWindow", "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
"<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
"p, li { white-space: pre-wrap; }\n"
"</style></head><body style=\" font-family:\'SimSun\'; font-size:9pt; font-weight:400; font-style:normal;\">\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'宋体\'; font-size:12pt; color:#ffaa00;\">擅长特种作战的盟军子阵营，复制工厂和空勤团增援能够积累更多的作战单位</span></p></body></html>"))
        self.label_24.setText(_translate("MainWindow", "<html><head/><body><p align=\"justify\">你所面对的不只是日不落帝国，而是整个英联邦！</p></body></html>"))
        self.pushButton_54.setText(_translate("MainWindow", "立即体验"))
        self.label_7.setText(_translate("MainWindow", "<html><head/><body><p><span style=\" font-size:14pt;\">开始多人联机之前，建议加入WAW联机群</span><span style=\" font-size:14pt; font-weight:600;\">575845474</span></p><p><span style=\" font-size:14pt;\">WAW官方服务器由作者</span><span style=\" font-size:14pt; font-weight:600;\">自费</span><span style=\" font-size:14pt;\">提供，预计年花费4000-6000元。</span></p><p><span style=\" font-size:14pt;\">如愿帮助作者“回血”，可扫描下方二维码赞助作者！</span></p></body></html>"))
        self.label_6.setText(_translate("MainWindow", "<html><head/><body><p>请选择服务器</p></body></html>"))
        self.comboBox_2.setItemText(0, _translate("MainWindow", "WAW官方服务器1区"))
        self.comboBox_2.setItemText(1, _translate("MainWindow", "WAW官方服务器2区"))
        self.comboBox_2.setItemText(2, _translate("MainWindow", "WAW官方服务器3区"))
        self.comboBox_2.setItemText(3, _translate("MainWindow", "WAW官方服务器4区"))
        self.comboBox_2.setItemText(4, _translate("MainWindow", "WAW小鸭子区"))
        self.pushButton_8.setText(_translate("MainWindow", "连接"))
        self.pushButton_9.setText(_translate("MainWindow", "重装虚拟网卡"))
        self.pushButton_59.setText(_translate("MainWindow", "点我更新序列号"))
        self.label_16.setText(_translate("MainWindow", "当前序列号："))
        self.label_8.setText(_translate("MainWindow", "<html><head/><body><p><span style=\" font-size:16pt; font-weight:600;\">若进入游戏后看不到其他玩家或无法正常联机，请尝试以下步骤：</span></p><p><span style=\" font-size:12pt;\">1. 请检查本机的网络连接是否通畅，关闭VPN、游戏加速器、虚拟局域网平台等软件。</span></p><p><span style=\" font-size:12pt;\">2. 点击链接后没反应或链接失败，一般为虚拟网卡被占用，请重启电脑再尝试。 </span></p><p><span style=\" font-size:12pt;\">3. 重启电脑、关闭所有联网应用后，若仍然无法链接，请尝试上方“重装虚拟网卡”按钮。</span></p><p><span style=\" font-size:12pt;\">4. 点击链接后立马闪退，请关闭防火墙并在杀毒中将游戏路径添加信任。</span></p><p><span style=\" font-size:12pt;\">5. 关闭防火墙、添加信任后，若仍然无法链接，请尝试在信任路径内重新安装游戏。</span></p><p><span style=\" font-size:12pt;\">6. 请勿修改Red_Alert_WaW文件夹名，以免发生错误。</span></p><p><span style=\" font-size:12pt;\">7. 若提示序列号已被占用，可点击“点我更新序列号”按钮随机更换，并重启游戏。</span></p><p><span style=\" font-size:12pt;\">8. 如果有安装网易UU加速器，请卸载UU的虚拟网卡（可在网易UU设置中找到）。</span></p><p><span style=\" font-size:12pt;\">9. 若仍无法解决问题，可参阅导航页常见问题板块，</span><a href=\"https://docs.qq.com/doc/DU2FLTU1xTVNzd0FR\"><span style=\" font-size:12pt; text-decoration: underline; color:#0000ff;\">点击访问!</span></a></p></body></html>"))
        self.label_5.setText(_translate("MainWindow", "<html><head/><body><p align=\"right\"><br/><span style=\" font-size:12pt; font-weight:600; text-decoration: underline; color:#ffff00;\">特别鸣谢</span><span style=\" font-size:12pt; text-decoration: underline; color:#ffff00;\">：EasyN2N作者——Bug侠</span></p><p align=\"right\"><span style=\" font-size:12pt; text-decoration: underline; color:#ffff00;\">WAW服务器支持——膜法指南</span></p><p align=\"right\"><br/></p></body></html>"))
        self.label_online_players_title.setText(_translate("MainWindow", "当前在线玩家（0人）"))
        self.pushButton_refresh_players.setText(_translate("MainWindow", "刷新"))
        self.label_17.setText(_translate("MainWindow", "<html><head/><body><p>如自愿打赏作者<span style=\" font-weight:600; color:#ffff00;\">我爱二次元FM</span>，可扫码：</p></body></html>"))
        self.label_84.setText(_translate("MainWindow", "<html><head/><body><p><span style=\" font-size:20pt; font-weight:600;\">游戏设置</span></p></body></html>"))
        self.label_80.setText(_translate("MainWindow", "<html><head/><body><p>1.画面设置选项</p></body></html>"))
        self.pushButton_13.setText(_translate("MainWindow", "全屏"))
        self.pushButton_2.setText(_translate("MainWindow", "窗口化"))
        self.label_82.setText(_translate("MainWindow", "<html><head/><body><p>2.分辨率设置</p></body></html>"))
        self.comboBox.setItemText(0, _translate("MainWindow", "1600x900"))
        self.comboBox.setItemText(1, _translate("MainWindow", "1920x1080"))
        self.comboBox.setItemText(2, _translate("MainWindow", "1680x1050"))
        self.comboBox.setItemText(3, _translate("MainWindow", "1366x768"))
        self.comboBox.setItemText(4, _translate("MainWindow", "1280x1024"))
        self.comboBox.setItemText(5, _translate("MainWindow", "1280x800"))
        self.comboBox.setItemText(6, _translate("MainWindow", "1280x768"))
        self.comboBox.setItemText(7, _translate("MainWindow", "1024x768"))
        self.comboBox.setItemText(8, _translate("MainWindow", "800x600"))
        self.comboBox.setItemText(9, _translate("MainWindow", "自定义分辨率"))
        self.label_83.setText(_translate("MainWindow", "<html><head/><body><p>3.轮核设置</p></body></html>"))
        self.checkBox_2.setText(_translate("MainWindow", "开启轮核游戏更流畅，但个别电脑不兼容"))
        self.label_12.setText(_translate("MainWindow", "<html><head/><body><p>4.更多画面设置</p></body></html>"))
        self.pushButton_55.setText(_translate("MainWindow", "调整画面选项"))
        self.pushButton_57.setText(_translate("MainWindow", "恢复默认"))
        self.label_86.setText(_translate("MainWindow", "<html><head/><body><p><span style=\" font-size:20pt; font-weight:600;\">启动器设置</span></p></body></html>"))
        self.pushButton_51.setText(_translate("MainWindow", "自定义首页"))
        self.label_94.setText(_translate("MainWindow", "png, jpg, gif, mp4"))
        self.label_87.setText(_translate("MainWindow", "<html><head/><body><p>1.音乐设置选项</p></body></html>"))
        self.pushButton_52.setText(_translate("MainWindow", "关闭音乐"))
        self.pushButton_53.setText(_translate("MainWindow", "默认首页"))
        self.label_91.setText(_translate("MainWindow", "<html><head/><body><p>2.自定义首页</p></body></html>"))
        self.pushButton_11.setText(_translate("MainWindow", "自定义音乐"))
        self.label_13.setText(_translate("MainWindow", "<html><head/><body><p>3.风格切换</p></body></html>"))
        self.pushButton_49.setText(_translate("MainWindow", "点击切换"))
        self.label_11.setText(_translate("MainWindow", "4.看板娘设置"))
        self.pushButton_60.setText(_translate("MainWindow", "关闭看板娘"))
        self.pushButton_61.setText(_translate("MainWindow", "关闭小贴士"))
        self.label_kbn_mode.setText(_translate("MainWindow", "   显示模式"))
        self.pushButton_62.setText(_translate("MainWindow", "桌面模式"))
        self.label_15.setText(_translate("MainWindow", "<html><head/><body><p>5.恢复首次安装</p></body></html>"))
        self.pushButton_58.setText(_translate("MainWindow", "恢复"))
        self.label_23.setText(_translate("MainWindow", "6.强制窗口化运行游戏"))
        self.label_25.setText(_translate("MainWindow", "运行游戏有声音但黑屏时，可以尝试打开此功能，\n"
"需要手动将游戏目录gamemd.exe兼容性设置为16位色。\n"
"不开启此功能时，必须将gamemd.exe的16位色关闭。"))
        self.label_window_style.setText(_translate("MainWindow", "7.窗口风格"))
        self.pushButton_50.setText(_translate("MainWindow", "回到首页"))
        self.pushButton_4.setText(_translate("MainWindow", "今日推荐"))
        self.pushButton_3.setText(_translate("MainWindow", "游戏说明"))
        self.pushButton.setText(_translate("MainWindow", "运行设置"))
        self.pushButton_5.setText(_translate("MainWindow", "多人联机"))
        self.pushButton_12.setText(_translate("MainWindow", "检查更新"))
        self.pushButton_6.setText(_translate("MainWindow", "赞助作者"))
        self.pushButton_63.setText(_translate("MainWindow", "留言板"))
        self.pushButton_singleplayer.setText(_translate("MainWindow", "单人游戏"))
        self.pushButton_7.setText(_translate("MainWindow", "多人联机大厅"))
        self.label_78.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">1.6.5.0</p></body></html>"))


