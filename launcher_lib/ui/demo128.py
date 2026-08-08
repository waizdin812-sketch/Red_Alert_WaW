# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'demo128.ui'
#
# Created by: PyQt5 UI code generator 5.12
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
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
        self.tab_3 = QtWidgets.QWidget()
        self.tab_3.setStyleSheet("background-color: rgb(85, 0, 0);")
        self.tab_3.setObjectName("tab_3")
        self.horizontalLayout_15 = QtWidgets.QHBoxLayout(self.tab_3)
        self.horizontalLayout_15.setObjectName("horizontalLayout_15")
        self.tabWidget_3 = QtWidgets.QTabWidget(self.tab_3)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.tabWidget_3.sizePolicy().hasHeightForWidth())
        self.tabWidget_3.setSizePolicy(sizePolicy)
        self.tabWidget_3.setMaximumSize(QtCore.QSize(16777215, 16777215))
        self.tabWidget_3.setCursor(QtGui.QCursor(QtCore.Qt.ArrowCursor))
        self.tabWidget_3.setStyleSheet("#tabWidget_3::pane{\n"
"    border: none;\n"
"}\n"
"QTabBar::tab{\n"
"    font: 12pt \"微软雅黑\";\n"
"    min-width: 163px;\n"
"    min-height: 35px;\n"
"    border: 2px solid rgb(133, 143, 149);\n"
"    background-color: rgb(33, 17, 19);\n"
"    color: white;\n"
"}\n"
"QTabBar::tab:selected{\n"
"    font: 14pt \"微软雅黑\";\n"
"    background-color: rgb(133, 17, 19);\n"
"    border-bottom: 2px solid rgb(133, 143, 149);\n"
"}\n"
"QTabBar::tab_8{\n"
"    font: 1pt \"微软雅黑\";\n"
"    min-width: 1px;\n"
"    min-height: 35px;\n"
"    border: 2px solid rgb(133, 143, 149);\n"
"    background-color: rgb(33, 17, 19);\n"
"    color: red;\n"
"}\n"
"QTabBar::tab_8:selected{\n"
"    font: 1pt \"微软雅黑\";\n"
"    background-color: rgb(133, 17, 19);\n"
"    border-bottom: 2px solid rgb(133, 143, 149);\n"
"}")
        self.tabWidget_3.setDocumentMode(False)
        self.tabWidget_3.setTabsClosable(False)
        self.tabWidget_3.setMovable(False)
        self.tabWidget_3.setTabBarAutoHide(False)
        self.tabWidget_3.setObjectName("tabWidget_3")
        self.tab_21 = QtWidgets.QWidget()
        self.tab_21.setObjectName("tab_21")
        self.horizontalLayout_12 = QtWidgets.QHBoxLayout(self.tab_21)
        self.horizontalLayout_12.setObjectName("horizontalLayout_12")
        self.textBrowser_11 = QtWidgets.QTextBrowser(self.tab_21)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.textBrowser_11.sizePolicy().hasHeightForWidth())
        self.textBrowser_11.setSizePolicy(sizePolicy)
        self.textBrowser_11.setMouseTracking(False)
        self.textBrowser_11.setTabletTracking(False)
        self.textBrowser_11.setStyleSheet("background-color: rgb(85, 0, 0);\n"
"alternate-background-color: rgb(85, 255, 0);")
        self.textBrowser_11.setOverwriteMode(False)
        self.textBrowser_11.setCursorWidth(1)
        self.textBrowser_11.setObjectName("textBrowser_11")
        self.horizontalLayout_12.addWidget(self.textBrowser_11)
        self.tabWidget_3.addTab(self.tab_21, "")
        self.tab_22 = QtWidgets.QWidget()
        self.tab_22.setObjectName("tab_22")
        self.horizontalLayout_11 = QtWidgets.QHBoxLayout(self.tab_22)
        self.horizontalLayout_11.setObjectName("horizontalLayout_11")
        self.scrollArea_6 = QtWidgets.QScrollArea(self.tab_22)
        self.scrollArea_6.setWidgetResizable(True)
        self.scrollArea_6.setObjectName("scrollArea_6")
        self.scrollAreaWidgetContents_6 = QtWidgets.QWidget()
        self.scrollAreaWidgetContents_6.setGeometry(QtCore.QRect(0, 0, 925, 5725))
        self.scrollAreaWidgetContents_6.setObjectName("scrollAreaWidgetContents_6")
        self.horizontalLayout_46 = QtWidgets.QHBoxLayout(self.scrollAreaWidgetContents_6)
        self.horizontalLayout_46.setObjectName("horizontalLayout_46")
        self.gridLayout_5 = QtWidgets.QGridLayout()
        self.gridLayout_5.setContentsMargins(-1, -1, -1, 2333)
        self.gridLayout_5.setHorizontalSpacing(6)
        self.gridLayout_5.setVerticalSpacing(0)
        self.gridLayout_5.setObjectName("gridLayout_5")
        self.label_37 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_37.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(0, 191, 250);")
        self.label_37.setObjectName("label_37")
        self.gridLayout_5.addWidget(self.label_37, 25, 1, 1, 1)
        self.label_38 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_38.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(0, 191, 250);")
        self.label_38.setObjectName("label_38")
        self.gridLayout_5.addWidget(self.label_38, 28, 1, 1, 1)
        spacerItem = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_5.addItem(spacerItem, 3, 6, 1, 1)
        self.label_44 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_44.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(0, 191, 250);")
        self.label_44.setObjectName("label_44")
        self.gridLayout_5.addWidget(self.label_44, 47, 1, 1, 1)
        self.label_34 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_34.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(128, 0, 128);")
        self.label_34.setObjectName("label_34")
        self.gridLayout_5.addWidget(self.label_34, 8, 5, 1, 1)
        self.pushButton_21 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_21.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_21.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_21.setStyleSheet("border-image: url(./image/flag/德意志联邦_large.png);")
        self.pushButton_21.setText("")
        self.pushButton_21.setObjectName("pushButton_21")
        self.gridLayout_5.addWidget(self.pushButton_21, 24, 1, 1, 1)
        self.pushButton_37 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_37.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_37.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_37.setStyleSheet("border-image: url(./image/flag/苏维埃巴尔干_large.png);")
        self.pushButton_37.setText("")
        self.pushButton_37.setObjectName("pushButton_37")
        self.gridLayout_5.addWidget(self.pushButton_37, 27, 3, 1, 1)
        self.label_63 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_63.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(255, 0, 0);")
        self.label_63.setObjectName("label_63")
        self.gridLayout_5.addWidget(self.label_63, 59, 3, 1, 1)
        spacerItem1 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.gridLayout_5.addItem(spacerItem1, 0, 1, 1, 1)
        spacerItem2 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_5.addItem(spacerItem2, 33, 1, 1, 1)
        self.pushButton_38 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_38.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_38.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_38.setStyleSheet("border-image: url(./image/flag/苏维埃阿拉什_large.png);")
        self.pushButton_38.setText("")
        self.pushButton_38.setObjectName("pushButton_38")
        self.gridLayout_5.addWidget(self.pushButton_38, 30, 3, 1, 1)
        self.pushButton_46 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_46.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_46.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_46.setStyleSheet("border-image: url(./image/flag/东欧革命阵线_large.png);")
        self.pushButton_46.setText("")
        self.pushButton_46.setObjectName("pushButton_46")
        self.gridLayout_5.addWidget(self.pushButton_46, 55, 3, 1, 1)
        self.label_43 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_43.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(0, 191, 250);")
        self.label_43.setObjectName("label_43")
        self.gridLayout_5.addWidget(self.label_43, 44, 1, 1, 1)
        self.pushButton_40 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_40.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_40.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_40.setStyleSheet("border-image: url(./image/flag/苏维埃高加索_large.png);")
        self.pushButton_40.setText("")
        self.pushButton_40.setObjectName("pushButton_40")
        self.gridLayout_5.addWidget(self.pushButton_40, 37, 3, 1, 1)
        self.label_54 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_54.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(255, 0, 0);")
        self.label_54.setObjectName("label_54")
        self.gridLayout_5.addWidget(self.label_54, 32, 3, 1, 1)
        self.label_33 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_33.setMaximumSize(QtCore.QSize(16777215, 50))
        self.label_33.setStyleSheet("font: 24pt \"微软雅黑\";\n"
"color: rgb(128, 0, 128);")
        self.label_33.setObjectName("label_33")
        self.gridLayout_5.addWidget(self.label_33, 4, 5, 1, 1)
        self.pushButton_31 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_31.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_31.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_31.setStyleSheet("border-image: url(./image/flag/东欧自由阵线_large.png);")
        self.pushButton_31.setText("")
        self.pushButton_31.setObjectName("pushButton_31")
        self.gridLayout_5.addWidget(self.pushButton_31, 55, 1, 1, 1)
        self.pushButton_39 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_39.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_39.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_39.setStyleSheet("border-image: url(./image/flag/苏维埃乌克兰_large.png);")
        self.pushButton_39.setText("")
        self.pushButton_39.setObjectName("pushButton_39")
        self.gridLayout_5.addWidget(self.pushButton_39, 34, 3, 1, 1)
        self.label_55 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_55.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(255, 0, 0);")
        self.label_55.setObjectName("label_55")
        self.gridLayout_5.addWidget(self.label_55, 38, 3, 1, 1)
        self.pushButton_25 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_25.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_25.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_25.setStyleSheet("border-image: url(./image/flag/民主阿非利加_large.png);")
        self.pushButton_25.setText("")
        self.pushButton_25.setObjectName("pushButton_25")
        self.gridLayout_5.addWidget(self.pushButton_25, 37, 1, 1, 1)
        self.label_59 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_59.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(255, 0, 0);")
        self.label_59.setObjectName("label_59")
        self.gridLayout_5.addWidget(self.label_59, 47, 3, 1, 1)
        self.label_52 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_52.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(255, 0, 0);")
        self.label_52.setObjectName("label_52")
        self.gridLayout_5.addWidget(self.label_52, 25, 3, 1, 1)
        self.pushButton_36 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_36.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_36.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_36.setStyleSheet("border-image: url(./image/flag/拉丁革命联盟_large.png);")
        self.pushButton_36.setText("")
        self.pushButton_36.setObjectName("pushButton_36")
        self.gridLayout_5.addWidget(self.pushButton_36, 24, 3, 1, 1)
        spacerItem3 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_5.addItem(spacerItem3, 3, 0, 1, 1)
        self.label_29 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_29.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(0, 191, 250);")
        self.label_29.setObjectName("label_29")
        self.gridLayout_5.addWidget(self.label_29, 8, 1, 1, 1)
        spacerItem4 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_5.addItem(spacerItem4, 23, 1, 1, 1)
        self.pushButton_30 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_30.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_30.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_30.setStyleSheet("border-image: url(./image/flag/加拿大_large.png);")
        self.pushButton_30.setText("")
        self.pushButton_30.setObjectName("pushButton_30")
        self.gridLayout_5.addWidget(self.pushButton_30, 52, 1, 1, 1)
        self.pushButton_26 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_26.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_26.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_26.setStyleSheet("border-image: url(./image/flag/北欧联合政府_large.png);")
        self.pushButton_26.setText("")
        self.pushButton_26.setObjectName("pushButton_26")
        self.gridLayout_5.addWidget(self.pushButton_26, 40, 1, 1, 1)
        self.pushButton_45 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_45.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_45.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_45.setStyleSheet("border-image: url(./image/flag/奥斯曼土耳其_large.png);")
        self.pushButton_45.setText("")
        self.pushButton_45.setObjectName("pushButton_45")
        self.gridLayout_5.addWidget(self.pushButton_45, 52, 3, 1, 1)
        spacerItem5 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_5.addItem(spacerItem5, 9, 1, 1, 1)
        spacerItem6 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_5.addItem(spacerItem6, 48, 1, 1, 1)
        spacerItem7 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_5.addItem(spacerItem7, 57, 1, 1, 1)
        self.pushButton_47 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_47.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_47.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_47.setStyleSheet("border-image: url(./image/flag/共产国际_large.png);")
        self.pushButton_47.setText("")
        self.pushButton_47.setObjectName("pushButton_47")
        self.gridLayout_5.addWidget(self.pushButton_47, 58, 3, 1, 1)
        self.label_47 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_47.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(0, 191, 250);")
        self.label_47.setObjectName("label_47")
        self.gridLayout_5.addWidget(self.label_47, 56, 1, 1, 1)
        self.pushButton_33 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_33.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_33.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_33.setStyleSheet("border-image: url(./image/flag/尤里菁英守卫_large.png);")
        self.pushButton_33.setText("")
        self.pushButton_33.setObjectName("pushButton_33")
        self.gridLayout_5.addWidget(self.pushButton_33, 15, 5, 1, 1)
        spacerItem8 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_5.addItem(spacerItem8, 51, 1, 1, 1)
        self.label_51 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_51.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(255, 0, 0);")
        self.label_51.setObjectName("label_51")
        self.gridLayout_5.addWidget(self.label_51, 22, 3, 1, 1)
        self.label_53 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_53.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(255, 0, 0);")
        self.label_53.setObjectName("label_53")
        self.gridLayout_5.addWidget(self.label_53, 28, 3, 1, 1)
        self.pushButton_42 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_42.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_42.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_42.setStyleSheet("border-image: url(./image/flag/伊比利亚公社_large.png);")
        self.pushButton_42.setText("")
        self.pushButton_42.setObjectName("pushButton_42")
        self.gridLayout_5.addWidget(self.pushButton_42, 43, 3, 1, 1)
        self.label_46 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_46.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(0, 191, 250);")
        self.label_46.setObjectName("label_46")
        self.gridLayout_5.addWidget(self.label_46, 53, 1, 1, 1)
        spacerItem9 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_5.addItem(spacerItem9, 45, 1, 1, 1)
        self.pushButton_14 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_14.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_14.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_14.setStyleSheet("border-image: url(./image/Logo_soviet.webp);")
        self.pushButton_14.setText("")
        self.pushButton_14.setObjectName("pushButton_14")
        self.gridLayout_5.addWidget(self.pushButton_14, 3, 3, 1, 1)
        self.pushButton_24 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_24.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_24.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_24.setStyleSheet("border-image: url(./image/flag/澳大拉西亚_large.png);")
        self.pushButton_24.setText("")
        self.pushButton_24.setObjectName("pushButton_24")
        self.gridLayout_5.addWidget(self.pushButton_24, 34, 1, 1, 1)
        self.pushButton_22 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_22.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_22.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_22.setStyleSheet("border-image: url(./image/flag/联合王国_large.png);")
        self.pushButton_22.setText("")
        self.pushButton_22.setObjectName("pushButton_22")
        self.gridLayout_5.addWidget(self.pushButton_22, 27, 1, 1, 1)
        self.pushButton_10 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_10.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_10.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_10.setStyleSheet("border-image: url(./image/Logo_allied.webp);")
        self.pushButton_10.setText("")
        self.pushButton_10.setObjectName("pushButton_10")
        self.gridLayout_5.addWidget(self.pushButton_10, 3, 1, 1, 1)
        self.pushButton_15 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_15.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_15.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_15.setStyleSheet("border-image: url(./image/Logo_yuri.webp);")
        self.pushButton_15.setText("")
        self.pushButton_15.setObjectName("pushButton_15")
        self.gridLayout_5.addWidget(self.pushButton_15, 3, 5, 1, 1)
        self.pushButton_29 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_29.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_29.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_29.setStyleSheet("border-image: url(./image/flag/地中海共同体_large.png);")
        self.pushButton_29.setText("")
        self.pushButton_29.setObjectName("pushButton_29")
        self.gridLayout_5.addWidget(self.pushButton_29, 49, 1, 1, 1)
        self.label_3 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_3.setMaximumSize(QtCore.QSize(16777215, 50))
        self.label_3.setStyleSheet("font: 24pt \"微软雅黑\";\n"
"color: rgb(0, 191, 250);")
        self.label_3.setObjectName("label_3")
        self.gridLayout_5.addWidget(self.label_3, 4, 1, 1, 1)
        self.pushButton_23 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_23.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_23.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_23.setStyleSheet("border-image: url(./image/flag/多瑙河联邦_large.png);")
        self.pushButton_23.setText("")
        self.pushButton_23.setObjectName("pushButton_23")
        self.gridLayout_5.addWidget(self.pushButton_23, 30, 1, 1, 1)
        self.label_42 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_42.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(0, 191, 250);")
        self.label_42.setObjectName("label_42")
        self.gridLayout_5.addWidget(self.label_42, 41, 1, 1, 1)
        spacerItem10 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_5.addItem(spacerItem10, 5, 1, 1, 1)
        self.label_39 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_39.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(0, 191, 250);")
        self.label_39.setObjectName("label_39")
        self.gridLayout_5.addWidget(self.label_39, 32, 1, 1, 1)
        spacerItem11 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_5.addItem(spacerItem11, 3, 2, 1, 1)
        spacerItem12 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_5.addItem(spacerItem12, 26, 1, 1, 1)
        self.label_45 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_45.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(0, 191, 250);")
        self.label_45.setObjectName("label_45")
        self.gridLayout_5.addWidget(self.label_45, 50, 1, 1, 1)
        spacerItem13 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_5.addItem(spacerItem13, 29, 1, 1, 1)
        spacerItem14 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_5.addItem(spacerItem14, 42, 1, 1, 1)
        spacerItem15 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.gridLayout_5.addItem(spacerItem15, 2, 1, 1, 1)
        self.pushButton_18 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_18.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_18.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_18.setStyleSheet("border-image: url(./image/flag/苏维埃俄罗斯_large.png);")
        self.pushButton_18.setText("")
        self.pushButton_18.setObjectName("pushButton_18")
        self.gridLayout_5.addWidget(self.pushButton_18, 6, 3, 1, 1)
        spacerItem16 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_5.addItem(spacerItem16, 54, 1, 1, 1)
        self.label_41 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_41.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(0, 191, 250);")
        self.label_41.setObjectName("label_41")
        self.gridLayout_5.addWidget(self.label_41, 38, 1, 1, 1)
        self.pushButton_27 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_27.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_27.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_27.setStyleSheet("border-image: url(./image/flag/巴西共和国_large.png);")
        self.pushButton_27.setText("")
        self.pushButton_27.setObjectName("pushButton_27")
        self.gridLayout_5.addWidget(self.pushButton_27, 43, 1, 1, 1)
        self.label_61 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_61.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(255, 0, 0);")
        self.label_61.setObjectName("label_61")
        self.gridLayout_5.addWidget(self.label_61, 53, 3, 1, 1)
        self.pushButton_44 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_44.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_44.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_44.setStyleSheet("border-image: url(./image/flag/暹罗王国_large.png);")
        self.pushButton_44.setText("")
        self.pushButton_44.setObjectName("pushButton_44")
        self.gridLayout_5.addWidget(self.pushButton_44, 49, 3, 1, 1)
        spacerItem17 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_5.addItem(spacerItem17, 36, 1, 1, 1)
        self.label_32 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_32.setMaximumSize(QtCore.QSize(16777215, 50))
        self.label_32.setStyleSheet("font: 24pt \"微软雅黑\";\n"
"color: rgb(255, 0, 0);")
        self.label_32.setObjectName("label_32")
        self.gridLayout_5.addWidget(self.label_32, 4, 3, 1, 1)
        self.label_60 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_60.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(255, 0, 0);")
        self.label_60.setObjectName("label_60")
        self.gridLayout_5.addWidget(self.label_60, 41, 3, 1, 1)
        self.label_57 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_57.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(255, 0, 0);")
        self.label_57.setObjectName("label_57")
        self.gridLayout_5.addWidget(self.label_57, 44, 3, 1, 1)
        spacerItem18 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_5.addItem(spacerItem18, 1, 1, 1, 1)
        spacerItem19 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_5.addItem(spacerItem19, 39, 1, 1, 1)
        self.pushButton_43 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_43.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_43.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_43.setStyleSheet("border-image: url(./image/flag/拉普拉塔同盟_large.png);")
        self.pushButton_43.setText("")
        self.pushButton_43.setObjectName("pushButton_43")
        self.gridLayout_5.addWidget(self.pushButton_43, 46, 3, 1, 1)
        self.pushButton_16 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_16.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_16.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_16.setStyleSheet("border-image: url(./image/flag/美利坚合众国_large.png);")
        self.pushButton_16.setText("")
        self.pushButton_16.setObjectName("pushButton_16")
        self.gridLayout_5.addWidget(self.pushButton_16, 6, 1, 1, 1)
        self.label_40 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_40.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(0, 191, 250);")
        self.label_40.setObjectName("label_40")
        self.gridLayout_5.addWidget(self.label_40, 35, 1, 1, 1)
        self.pushButton_32 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_32.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_32.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_32.setStyleSheet("border-image: url(./image/flag/阿拉伯联盟_large.png);")
        self.pushButton_32.setText("")
        self.pushButton_32.setObjectName("pushButton_32")
        self.gridLayout_5.addWidget(self.pushButton_32, 15, 3, 1, 1)
        self.label_56 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_56.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(255, 0, 0);")
        self.label_56.setObjectName("label_56")
        self.gridLayout_5.addWidget(self.label_56, 35, 3, 1, 1)
        self.label_50 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_50.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(128, 0, 128);")
        self.label_50.setObjectName("label_50")
        self.gridLayout_5.addWidget(self.label_50, 22, 5, 1, 1)
        self.pushButton_19 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_19.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_19.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_19.setStyleSheet("border-image: url(./image/flag/尤里心灵军团_large.png);")
        self.pushButton_19.setText("")
        self.pushButton_19.setObjectName("pushButton_19")
        self.gridLayout_5.addWidget(self.pushButton_19, 6, 5, 1, 1)
        self.label_35 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_35.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(0, 191, 250);")
        self.label_35.setObjectName("label_35")
        self.gridLayout_5.addWidget(self.label_35, 16, 1, 1, 1)
        self.label_36 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_36.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(0, 191, 250);")
        self.label_36.setObjectName("label_36")
        self.gridLayout_5.addWidget(self.label_36, 22, 1, 1, 1)
        self.pushButton_28 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_28.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_28.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_28.setStyleSheet("border-image: url(./image/flag/印度共和国_large.png);")
        self.pushButton_28.setText("")
        self.pushButton_28.setObjectName("pushButton_28")
        self.gridLayout_5.addWidget(self.pushButton_28, 46, 1, 1, 1)
        self.pushButton_41 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_41.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_41.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_41.setStyleSheet("border-image: url(./image/flag/人民合作组织_large.png);")
        self.pushButton_41.setText("")
        self.pushButton_41.setObjectName("pushButton_41")
        self.gridLayout_5.addWidget(self.pushButton_41, 40, 3, 1, 1)
        self.label_62 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_62.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(255, 0, 0);")
        self.label_62.setObjectName("label_62")
        self.gridLayout_5.addWidget(self.label_62, 56, 3, 1, 1)
        self.pushButton_34 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_34.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_34.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_34.setStyleSheet("border-image: url(./image/flag/尤里登月部队_large.png);")
        self.pushButton_34.setText("")
        self.pushButton_34.setObjectName("pushButton_34")
        self.gridLayout_5.addWidget(self.pushButton_34, 20, 5, 1, 1)
        self.pushButton_20 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_20.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_20.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_20.setStyleSheet("border-image: url(./image/flag/法兰西共和国_large.png);")
        self.pushButton_20.setText("")
        self.pushButton_20.setObjectName("pushButton_20")
        self.gridLayout_5.addWidget(self.pushButton_20, 20, 1, 1, 1)
        self.label_58 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_58.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(255, 0, 0);")
        self.label_58.setObjectName("label_58")
        self.gridLayout_5.addWidget(self.label_58, 50, 3, 1, 1)
        spacerItem20 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.gridLayout_5.addItem(spacerItem20, 3, 4, 1, 1)
        self.label_30 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_30.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(255, 0, 0);")
        self.label_30.setObjectName("label_30")
        self.gridLayout_5.addWidget(self.label_30, 8, 3, 1, 1)
        self.pushButton_35 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_35.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_35.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_35.setStyleSheet("border-image: url(./image/flag/苏维埃北非_large.png);")
        self.pushButton_35.setText("")
        self.pushButton_35.setObjectName("pushButton_35")
        self.gridLayout_5.addWidget(self.pushButton_35, 20, 3, 1, 1)
        self.label_49 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_49.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(128, 0, 128);")
        self.label_49.setObjectName("label_49")
        self.gridLayout_5.addWidget(self.label_49, 16, 5, 1, 1)
        self.pushButton_17 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_6)
        self.pushButton_17.setMinimumSize(QtCore.QSize(0, 0))
        self.pushButton_17.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_17.setStyleSheet("border-image: url(./image/flag/西太平洋公约_large.png);")
        self.pushButton_17.setText("")
        self.pushButton_17.setObjectName("pushButton_17")
        self.gridLayout_5.addWidget(self.pushButton_17, 15, 1, 1, 1)
        self.label_48 = QtWidgets.QLabel(self.scrollAreaWidgetContents_6)
        self.label_48.setStyleSheet("font: 16pt \"微软雅黑\";\n"
"color: rgb(255, 0, 0);")
        self.label_48.setObjectName("label_48")
        self.gridLayout_5.addWidget(self.label_48, 16, 3, 1, 1)
        self.horizontalLayout_46.addLayout(self.gridLayout_5)
        self.scrollArea_6.setWidget(self.scrollAreaWidgetContents_6)
        self.horizontalLayout_11.addWidget(self.scrollArea_6)
        self.tabWidget_3.addTab(self.tab_22, "")
        self.tab_23 = QtWidgets.QWidget()
        self.tab_23.setObjectName("tab_23")
        self.horizontalLayout_13 = QtWidgets.QHBoxLayout(self.tab_23)
        self.horizontalLayout_13.setObjectName("horizontalLayout_13")
        self.textBrowser_13 = QtWidgets.QTextBrowser(self.tab_23)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.textBrowser_13.sizePolicy().hasHeightForWidth())
        self.textBrowser_13.setSizePolicy(sizePolicy)
        self.textBrowser_13.setSizeIncrement(QtCore.QSize(0, 0))
        self.textBrowser_13.setStyleSheet("background-color: rgb(85, 0, 0);")
        self.textBrowser_13.setFrameShadow(QtWidgets.QFrame.Sunken)
        self.textBrowser_13.setObjectName("textBrowser_13")
        self.horizontalLayout_13.addWidget(self.textBrowser_13)
        self.tabWidget_3.addTab(self.tab_23, "")
        self.horizontalLayout_15.addWidget(self.tabWidget_3)
        self.tabWidget.addTab(self.tab_3, "")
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
        spacerItem45 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_10.addItem(spacerItem45)
        self.verticalLayout_14 = QtWidgets.QVBoxLayout()
        self.verticalLayout_14.setObjectName("verticalLayout_14")
        self.label_7 = QtWidgets.QLabel(self.scrollAreaWidgetContents_2)
        self.label_7.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 20pt \"微软雅黑\";")
        self.label_7.setObjectName("label_7")
        self.verticalLayout_14.addWidget(self.label_7)
        spacerItem46 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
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
        self.horizontalLayout_6.addWidget(self.label_6)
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
        self.horizontalLayout_6.addWidget(self.comboBox_2)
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
        self.horizontalLayout_6.addWidget(self.pushButton_8)
        self.horizontalLayout_7.addLayout(self.horizontalLayout_6)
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
        self.horizontalLayout_32 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_32.setObjectName("horizontalLayout_32")
        self.horizontalLayout_35 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_35.setObjectName("horizontalLayout_35")
        spacerItem47 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_35.addItem(spacerItem47)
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
        spacerItem48 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_35.addItem(spacerItem48)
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
        spacerItem50 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_35.addItem(spacerItem50)
        self.horizontalLayout_32.addLayout(self.horizontalLayout_35)
        self.verticalLayout_14.addLayout(self.horizontalLayout_32)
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
        self.listWidget_online_players.setMinimumSize(QtCore.QSize(300, 120))
        self.listWidget_online_players.setMaximumSize(QtCore.QSize(16777215, 200))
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
        self.horizontalLayout_online_players.addLayout(self.verticalLayout_online_players)
        spacerItem_online_right = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_online_players.addItem(spacerItem_online_right)
        self.verticalLayout_14.addLayout(self.horizontalLayout_online_players)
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
        self.horizontalLayout_8.addWidget(self.label_8)
        spacerItem51 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.horizontalLayout_8.addItem(spacerItem51)
        self.verticalLayout_14.addLayout(self.horizontalLayout_8)
        self.horizontalLayout_9 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_9.setContentsMargins(-1, 0, -1, 0)
        self.horizontalLayout_9.setSpacing(6)
        self.horizontalLayout_9.setObjectName("horizontalLayout_9")
        self.horizontalLayout_26 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_26.setObjectName("horizontalLayout_26")
        self.label_22 = QtWidgets.QLabel(self.scrollAreaWidgetContents_2)
        self.label_22.setMinimumSize(QtCore.QSize(0, 0))
        self.label_22.setStyleSheet("image: url(image/扫码.jpg);")
        self.label_22.setText("")
        self.label_22.setObjectName("label_22")
        self.horizontalLayout_26.addWidget(self.label_22)
        self.horizontalLayout_9.addLayout(self.horizontalLayout_26)
        self.label_5 = QtWidgets.QLabel(self.scrollAreaWidgetContents_2)
        self.label_5.setMinimumSize(QtCore.QSize(0, 0))
        self.label_5.setMaximumSize(QtCore.QSize(16777215, 16777215))
        self.label_5.setStyleSheet("font: 24pt \"微软雅黑\";\n"
"color: white;")
        self.label_5.setWordWrap(True)
        self.label_5.setObjectName("label_5")
        self.horizontalLayout_9.addWidget(self.label_5)
        self.verticalLayout_14.addLayout(self.horizontalLayout_9)
        self.horizontalLayout_10.addLayout(self.verticalLayout_14)
        spacerItem52 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_10.addItem(spacerItem52)
        self.horizontalLayout_17.addLayout(self.horizontalLayout_10)
        self.scrollArea_2.setWidget(self.scrollAreaWidgetContents_2)
        self.horizontalLayout_4.addWidget(self.scrollArea_2)
        self.tabWidget.addTab(self.tab_5, "")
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
        self.tab_10 = QtWidgets.QWidget()
        self.tab_10.setStyleSheet("background-color: rgb(85, 0, 0);")
        self.tab_10.setObjectName("tab_10")
        self.horizontalLayout_39 = QtWidgets.QHBoxLayout(self.tab_10)
        self.horizontalLayout_39.setObjectName("horizontalLayout_39")
        self.scrollArea = QtWidgets.QScrollArea(self.tab_10)
        self.scrollArea.setWidgetResizable(True)
        self.scrollArea.setObjectName("scrollArea")
        self.scrollAreaWidgetContents = QtWidgets.QWidget()
        self.scrollAreaWidgetContents.setGeometry(QtCore.QRect(0, 0, 951, 1072))
        self.scrollAreaWidgetContents.setMinimumSize(QtCore.QSize(0, 0))
        self.scrollAreaWidgetContents.setObjectName("scrollAreaWidgetContents")
        self.horizontalLayout_33 = QtWidgets.QHBoxLayout(self.scrollAreaWidgetContents)
        self.horizontalLayout_33.setObjectName("horizontalLayout_33")
        self.verticalLayout_23 = QtWidgets.QVBoxLayout()
        self.verticalLayout_23.setObjectName("verticalLayout_23")
        spacerItem55 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_23.addItem(spacerItem55)
        self.horizontalLayout_36 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_36.setObjectName("horizontalLayout_36")
        spacerItem56 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_36.addItem(spacerItem56)
        self.verticalLayout_20 = QtWidgets.QVBoxLayout()
        self.verticalLayout_20.setObjectName("verticalLayout_20")
        self.pushButton_56 = QtWidgets.QPushButton(self.scrollAreaWidgetContents)
        self.pushButton_56.setMinimumSize(QtCore.QSize(45, 45))
        self.pushButton_56.setMaximumSize(QtCore.QSize(45, 45))
        self.pushButton_56.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_56.setStyleSheet("border-image: url(./image/左-圆_left-c.png);")
        self.pushButton_56.setText("")
        self.pushButton_56.setObjectName("pushButton_56")
        self.verticalLayout_20.addWidget(self.pushButton_56)
        self.label_106 = QtWidgets.QLabel(self.scrollAreaWidgetContents)
        self.label_106.setMaximumSize(QtCore.QSize(16777215, 16777215))
        self.label_106.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 20pt \"微软雅黑\";")
        self.label_106.setObjectName("label_106")
        self.verticalLayout_20.addWidget(self.label_106)
        self.label_105 = QtWidgets.QLabel(self.scrollAreaWidgetContents)
        self.label_105.setMinimumSize(QtCore.QSize(300, 0))
        self.label_105.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 14pt \"Times New Roman\";")
        self.label_105.setWordWrap(True)
        self.label_105.setObjectName("label_105")
        self.verticalLayout_20.addWidget(self.label_105)
        self.horizontalLayout_36.addLayout(self.verticalLayout_20)
        spacerItem57 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.horizontalLayout_36.addItem(spacerItem57)
        self.verticalLayout_22 = QtWidgets.QVBoxLayout()
        self.verticalLayout_22.setSpacing(0)
        self.verticalLayout_22.setObjectName("verticalLayout_22")
        self.label_113 = QtWidgets.QLabel(self.scrollAreaWidgetContents)
        self.label_113.setMinimumSize(QtCore.QSize(0, 40))
        self.label_113.setStyleSheet("background-color: rgb(0, 191, 250);")
        self.label_113.setObjectName("label_113")
        self.verticalLayout_22.addWidget(self.label_113)
        self.horizontalLayout_14 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_14.setContentsMargins(-1, 0, -1, 0)
        self.horizontalLayout_14.setSpacing(6)
        self.horizontalLayout_14.setObjectName("horizontalLayout_14")
        self.label_108 = QtWidgets.QLabel(self.scrollAreaWidgetContents)
        self.label_108.setMinimumSize(QtCore.QSize(80, 0))
        self.label_108.setStyleSheet("background-color: rgba(255, 255, 255, 0);\n"
"border-left: 2px solid rgb(0, 191, 250);\n"
"\n"
"")
        self.label_108.setText("")
        self.label_108.setObjectName("label_108")
        self.horizontalLayout_14.addWidget(self.label_108)
        self.graphicsView_16 = QtWidgets.QGraphicsView(self.scrollAreaWidgetContents)
        self.graphicsView_16.setMinimumSize(QtCore.QSize(0, 0))
        self.graphicsView_16.setMaximumSize(QtCore.QSize(16777215, 16777215))
        self.graphicsView_16.viewport().setProperty("cursor", QtGui.QCursor(QtCore.Qt.ArrowCursor))
        self.graphicsView_16.setMouseTracking(False)
        self.graphicsView_16.setStyleSheet("border-image: url(image/country/民主阿非利加/t4/多功能坦克.webp);")
        self.graphicsView_16.setObjectName("graphicsView_16")
        self.horizontalLayout_14.addWidget(self.graphicsView_16)
        self.label_109 = QtWidgets.QLabel(self.scrollAreaWidgetContents)
        self.label_109.setMinimumSize(QtCore.QSize(80, 0))
        self.label_109.setStyleSheet("background-color: rgba(255, 255, 255, 0);\n"
"border-right: 2px solid rgb(0, 191, 250);\n"
"\n"
"")
        self.label_109.setText("")
        self.label_109.setObjectName("label_109")
        self.horizontalLayout_14.addWidget(self.label_109)
        self.verticalLayout_22.addLayout(self.horizontalLayout_14)
        self.graphicsView_15 = QtWidgets.QGraphicsView(self.scrollAreaWidgetContents)
        self.graphicsView_15.setMinimumSize(QtCore.QSize(0, 0))
        self.graphicsView_15.setMaximumSize(QtCore.QSize(16777215, 16777215))
        self.graphicsView_15.setBaseSize(QtCore.QSize(0, 0))
        self.graphicsView_15.setStyleSheet("border-image: url(./image/country/民主阿非利加/t4_/多功能坦克.jpg);")
        self.graphicsView_15.setObjectName("graphicsView_15")
        self.verticalLayout_22.addWidget(self.graphicsView_15)
        self.horizontalLayout_36.addLayout(self.verticalLayout_22)
        spacerItem58 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_36.addItem(spacerItem58)
        self.verticalLayout_23.addLayout(self.horizontalLayout_36)
        spacerItem59 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_23.addItem(spacerItem59)
        self.horizontalLayout_37 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_37.setObjectName("horizontalLayout_37")
        spacerItem60 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_37.addItem(spacerItem60)
        self.verticalLayout_15 = QtWidgets.QVBoxLayout()
        self.verticalLayout_15.setObjectName("verticalLayout_15")
        self.label_115 = QtWidgets.QLabel(self.scrollAreaWidgetContents)
        self.label_115.setMinimumSize(QtCore.QSize(0, 0))
        self.label_115.setStyleSheet("font: 14pt \"微软雅黑\";\n"
"color: rgb(255, 255, 255);")
        self.label_115.setWordWrap(True)
        self.label_115.setObjectName("label_115")
        self.verticalLayout_15.addWidget(self.label_115)
        spacerItem61 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_15.addItem(spacerItem61)
        self.label_107 = QtWidgets.QLabel(self.scrollAreaWidgetContents)
        self.label_107.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 20pt \"微软雅黑\";")
        self.label_107.setObjectName("label_107")
        self.verticalLayout_15.addWidget(self.label_107)
        self.label_117 = QtWidgets.QLabel(self.scrollAreaWidgetContents)
        self.label_117.setStyleSheet("font: 14pt \"微软雅黑\";\n"
"color: rgb(255, 255, 255);")
        self.label_117.setWordWrap(True)
        self.label_117.setObjectName("label_117")
        self.verticalLayout_15.addWidget(self.label_117)
        spacerItem62 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_15.addItem(spacerItem62)
        self.label_110 = QtWidgets.QLabel(self.scrollAreaWidgetContents)
        self.label_110.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 20pt \"微软雅黑\";")
        self.label_110.setObjectName("label_110")
        self.verticalLayout_15.addWidget(self.label_110)
        self.label_116 = QtWidgets.QLabel(self.scrollAreaWidgetContents)
        self.label_116.setStyleSheet("font: 14pt \"微软雅黑\";\n"
"color: rgb(255, 255, 255);")
        self.label_116.setWordWrap(True)
        self.label_116.setObjectName("label_116")
        self.verticalLayout_15.addWidget(self.label_116)
        self.horizontalLayout_37.addLayout(self.verticalLayout_15)
        spacerItem63 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_37.addItem(spacerItem63)
        self.verticalLayout_23.addLayout(self.horizontalLayout_37)
        self.horizontalLayout_33.addLayout(self.verticalLayout_23)
        self.scrollArea.setWidget(self.scrollAreaWidgetContents)
        self.horizontalLayout_39.addWidget(self.scrollArea)
        self.tabWidget.addTab(self.tab_10, "")
        self.tab_11 = QtWidgets.QWidget()
        self.tab_11.setAutoFillBackground(False)
        self.tab_11.setStyleSheet("background-color: rgb(85, 0, 0);")
        self.tab_11.setObjectName("tab_11")
        self.horizontalLayout_48 = QtWidgets.QHBoxLayout(self.tab_11)
        self.horizontalLayout_48.setObjectName("horizontalLayout_48")
        self.scrollArea_4 = QtWidgets.QScrollArea(self.tab_11)
        self.scrollArea_4.setWidgetResizable(True)
        self.scrollArea_4.setObjectName("scrollArea_4")
        self.scrollAreaWidgetContents_4 = QtWidgets.QWidget()
        self.scrollAreaWidgetContents_4.setGeometry(QtCore.QRect(0, 0, 951, 1887))
        self.scrollAreaWidgetContents_4.setObjectName("scrollAreaWidgetContents_4")
        self.horizontalLayout_47 = QtWidgets.QHBoxLayout(self.scrollAreaWidgetContents_4)
        self.horizontalLayout_47.setObjectName("horizontalLayout_47")
        self.verticalLayout_26 = QtWidgets.QVBoxLayout()
        self.verticalLayout_26.setObjectName("verticalLayout_26")
        spacerItem64 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_26.addItem(spacerItem64)
        self.horizontalLayout_40 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_40.setObjectName("horizontalLayout_40")
        spacerItem65 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_40.addItem(spacerItem65)
        self.verticalLayout_25 = QtWidgets.QVBoxLayout()
        self.verticalLayout_25.setObjectName("verticalLayout_25")
        self.pushButton_48 = QtWidgets.QPushButton(self.scrollAreaWidgetContents_4)
        self.pushButton_48.setMinimumSize(QtCore.QSize(45, 45))
        self.pushButton_48.setMaximumSize(QtCore.QSize(45, 45))
        self.pushButton_48.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.pushButton_48.setStyleSheet("border-image: url(./image/左-圆_left-c.png);")
        self.pushButton_48.setText("")
        self.pushButton_48.setObjectName("pushButton_48")
        self.verticalLayout_25.addWidget(self.pushButton_48)
        self.label_65 = QtWidgets.QLabel(self.scrollAreaWidgetContents_4)
        self.label_65.setMaximumSize(QtCore.QSize(16777215, 16777215))
        self.label_65.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 20pt \"微软雅黑\";")
        self.label_65.setObjectName("label_65")
        self.verticalLayout_25.addWidget(self.label_65)
        self.label_64 = QtWidgets.QLabel(self.scrollAreaWidgetContents_4)
        self.label_64.setMinimumSize(QtCore.QSize(300, 0))
        self.label_64.setStyleSheet("font: 14pt \"微软雅黑\";\n"
"color: rgb(255, 255, 255);")
        self.label_64.setWordWrap(True)
        self.label_64.setObjectName("label_64")
        self.verticalLayout_25.addWidget(self.label_64)
        self.horizontalLayout_40.addLayout(self.verticalLayout_25)
        self.verticalLayout_24 = QtWidgets.QVBoxLayout()
        self.verticalLayout_24.setContentsMargins(0, 0, 0, -1)
        self.verticalLayout_24.setSpacing(0)
        self.verticalLayout_24.setObjectName("verticalLayout_24")
        self.label_77 = QtWidgets.QLabel(self.scrollAreaWidgetContents_4)
        self.label_77.setMinimumSize(QtCore.QSize(0, 0))
        self.label_77.setMaximumSize(QtCore.QSize(16777215, 16777215))
        self.label_77.setStyleSheet("background-color: rgb(0, 191, 250);")
        self.label_77.setObjectName("label_77")
        self.verticalLayout_24.addWidget(self.label_77)
        self.graphicsView_3 = QtWidgets.QGraphicsView(self.scrollAreaWidgetContents_4)
        self.graphicsView_3.setMinimumSize(QtCore.QSize(0, 0))
        self.graphicsView_3.setMaximumSize(QtCore.QSize(16777215, 16777215))
        self.graphicsView_3.setStyleSheet("border-image: url(./image/盟军.png);")
        self.graphicsView_3.setObjectName("graphicsView_3")
        self.verticalLayout_24.addWidget(self.graphicsView_3)
        self.horizontalLayout_40.addLayout(self.verticalLayout_24)
        spacerItem66 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_40.addItem(spacerItem66)
        self.verticalLayout_26.addLayout(self.horizontalLayout_40)
        self.horizontalLayout_45 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_45.setObjectName("horizontalLayout_45")
        spacerItem67 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_45.addItem(spacerItem67)
        self.verticalLayout_28 = QtWidgets.QVBoxLayout()
        self.verticalLayout_28.setObjectName("verticalLayout_28")
        spacerItem68 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_28.addItem(spacerItem68)
        self.label_66 = QtWidgets.QLabel(self.scrollAreaWidgetContents_4)
        self.label_66.setMinimumSize(QtCore.QSize(0, 0))
        self.label_66.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 105 18pt \"微软雅黑\";")
        self.label_66.setObjectName("label_66")
        self.verticalLayout_28.addWidget(self.label_66)
        spacerItem69 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_28.addItem(spacerItem69)
        self.horizontalLayout_42 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_42.setObjectName("horizontalLayout_42")
        spacerItem70 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.horizontalLayout_42.addItem(spacerItem70)
        self.verticalLayout_27 = QtWidgets.QVBoxLayout()
        self.verticalLayout_27.setObjectName("verticalLayout_27")
        self.label_67 = QtWidgets.QLabel(self.scrollAreaWidgetContents_4)
        self.label_67.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 105 14pt \"微软雅黑\";")
        self.label_67.setObjectName("label_67")
        self.verticalLayout_27.addWidget(self.label_67)
        self.graphicsView_4 = QtWidgets.QGraphicsView(self.scrollAreaWidgetContents_4)
        self.graphicsView_4.setMinimumSize(QtCore.QSize(80, 64))
        self.graphicsView_4.setMaximumSize(QtCore.QSize(160, 128))
        self.graphicsView_4.viewport().setProperty("cursor", QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.graphicsView_4.setMouseTracking(True)
        self.graphicsView_4.setStyleSheet("border-image: url(:/icon/image/5.jpg);")
        self.graphicsView_4.setObjectName("graphicsView_4")
        self.verticalLayout_27.addWidget(self.graphicsView_4)
        self.label_68 = QtWidgets.QLabel(self.scrollAreaWidgetContents_4)
        self.label_68.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 105 14pt \"微软雅黑\";")
        self.label_68.setObjectName("label_68")
        self.verticalLayout_27.addWidget(self.label_68)
        self.graphicsView_5 = QtWidgets.QGraphicsView(self.scrollAreaWidgetContents_4)
        self.graphicsView_5.setMinimumSize(QtCore.QSize(80, 64))
        self.graphicsView_5.setMaximumSize(QtCore.QSize(160, 128))
        self.graphicsView_5.viewport().setProperty("cursor", QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.graphicsView_5.setMouseTracking(True)
        self.graphicsView_5.setStyleSheet("border-image: url(:/icon/image/5.jpg);")
        self.graphicsView_5.setObjectName("graphicsView_5")
        self.verticalLayout_27.addWidget(self.graphicsView_5)
        self.label_69 = QtWidgets.QLabel(self.scrollAreaWidgetContents_4)
        self.label_69.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 105 14pt \"微软雅黑\";")
        self.label_69.setObjectName("label_69")
        self.verticalLayout_27.addWidget(self.label_69)
        self.graphicsView_6 = QtWidgets.QGraphicsView(self.scrollAreaWidgetContents_4)
        self.graphicsView_6.setMinimumSize(QtCore.QSize(80, 64))
        self.graphicsView_6.setMaximumSize(QtCore.QSize(160, 128))
        self.graphicsView_6.viewport().setProperty("cursor", QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.graphicsView_6.setMouseTracking(True)
        self.graphicsView_6.setStyleSheet("border-image: url(:/icon/image/5.jpg);")
        self.graphicsView_6.setObjectName("graphicsView_6")
        self.verticalLayout_27.addWidget(self.graphicsView_6)
        self.label_70 = QtWidgets.QLabel(self.scrollAreaWidgetContents_4)
        self.label_70.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 105 14pt \"微软雅黑\";")
        self.label_70.setObjectName("label_70")
        self.verticalLayout_27.addWidget(self.label_70)
        self.graphicsView_7 = QtWidgets.QGraphicsView(self.scrollAreaWidgetContents_4)
        self.graphicsView_7.setMinimumSize(QtCore.QSize(80, 64))
        self.graphicsView_7.setMaximumSize(QtCore.QSize(160, 128))
        self.graphicsView_7.viewport().setProperty("cursor", QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.graphicsView_7.setMouseTracking(True)
        self.graphicsView_7.setStyleSheet("border-image: url(:/icon/image/5.jpg);")
        self.graphicsView_7.setObjectName("graphicsView_7")
        self.verticalLayout_27.addWidget(self.graphicsView_7)
        self.label_71 = QtWidgets.QLabel(self.scrollAreaWidgetContents_4)
        self.label_71.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 105 14pt \"微软雅黑\";")
        self.label_71.setObjectName("label_71")
        self.verticalLayout_27.addWidget(self.label_71)
        self.graphicsView_8 = QtWidgets.QGraphicsView(self.scrollAreaWidgetContents_4)
        self.graphicsView_8.setMinimumSize(QtCore.QSize(80, 64))
        self.graphicsView_8.setMaximumSize(QtCore.QSize(160, 128))
        self.graphicsView_8.viewport().setProperty("cursor", QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.graphicsView_8.setMouseTracking(True)
        self.graphicsView_8.setStyleSheet("border-image: url(:/icon/image/5.jpg);")
        self.graphicsView_8.setObjectName("graphicsView_8")
        self.verticalLayout_27.addWidget(self.graphicsView_8)
        self.horizontalLayout_42.addLayout(self.verticalLayout_27)
        spacerItem71 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_42.addItem(spacerItem71)
        self.verticalLayout_28.addLayout(self.horizontalLayout_42)
        spacerItem72 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_28.addItem(spacerItem72)
        self.label_96 = QtWidgets.QLabel(self.scrollAreaWidgetContents_4)
        self.label_96.setStyleSheet("color: rgb(255, 255, 255);\n"
"font: 105 18pt \"微软雅黑\";")
        self.label_96.setObjectName("label_96")
        self.verticalLayout_28.addWidget(self.label_96)
        self.horizontalLayout_44 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_44.setObjectName("horizontalLayout_44")
        spacerItem73 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.horizontalLayout_44.addItem(spacerItem73)
        self.graphicsView_9 = QtWidgets.QGraphicsView(self.scrollAreaWidgetContents_4)
        self.graphicsView_9.setMinimumSize(QtCore.QSize(0, 300))
        self.graphicsView_9.viewport().setProperty("cursor", QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.graphicsView_9.setMouseTracking(True)
        self.graphicsView_9.setStyleSheet("border-image: url(:/icon/image/5.jpg);")
        self.graphicsView_9.setObjectName("graphicsView_9")
        self.horizontalLayout_44.addWidget(self.graphicsView_9)
        spacerItem74 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_44.addItem(spacerItem74)
        self.verticalLayout_28.addLayout(self.horizontalLayout_44)
        spacerItem75 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_28.addItem(spacerItem75)
        self.label_97 = QtWidgets.QLabel(self.scrollAreaWidgetContents_4)
        self.label_97.setStyleSheet("font: 14pt \"微软雅黑\";\n"
"color: rgb(255, 255, 255);")
        self.label_97.setWordWrap(True)
        self.label_97.setObjectName("label_97")
        self.verticalLayout_28.addWidget(self.label_97)
        self.horizontalLayout_45.addLayout(self.verticalLayout_28)
        spacerItem76 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_45.addItem(spacerItem76)
        self.verticalLayout_26.addLayout(self.horizontalLayout_45)
        self.horizontalLayout_43 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_43.setObjectName("horizontalLayout_43")
        self.verticalLayout_26.addLayout(self.horizontalLayout_43)
        self.horizontalLayout_47.addLayout(self.verticalLayout_26)
        self.scrollArea_4.setWidget(self.scrollAreaWidgetContents_4)
        self.horizontalLayout_48.addWidget(self.scrollArea_4)
        self.tabWidget.addTab(self.tab_11, "")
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
        self.scrollArea_3.setWidget(self.scrollAreaWidgetContents_3)
        self.verticalLayout_30.addWidget(self.scrollArea_3)
        self.tabWidget.addTab(self.tab_7, "")
        self.horizontalLayout_34.addWidget(self.tabWidget)
        self.frame_2 = QtWidgets.QFrame(self.splitter)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.frame_2.sizePolicy().hasHeightForWidth())
        self.frame_2.setSizePolicy(sizePolicy)
        self.frame_2.setMinimumSize(QtCore.QSize(200, 0))
        self.frame_2.setMaximumSize(QtCore.QSize(16777215, 16777215))
        self.frame_2.setStyleSheet("#frame_2{\n"
"    background-color: rgb(13,13,13);\n"
"    border: 5px solid rgb(67,67,67);\n"
"}")
        self.frame_2.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.frame_2.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame_2.setObjectName("frame_2")
        self.horizontalLayout_2 = QtWidgets.QHBoxLayout(self.frame_2)
        self.horizontalLayout_2.setObjectName("horizontalLayout_2")
        self.verticalLayout_6 = QtWidgets.QVBoxLayout()
        self.verticalLayout_6.setObjectName("verticalLayout_6")
        self.frame_5 = QtWidgets.QFrame(self.frame_2)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        self.frame_5.setSizePolicy(sizePolicy)
        self.frame_5.setMinimumSize(QtCore.QSize(0, 0))
        self.frame_5.setStyleSheet("#frame_5 {border-image: url(image/show.png);}")
        self.frame_5.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.frame_5.setFrameShadow(QtWidgets.QFrame.Raised)
        self.frame_5.setObjectName("frame_5")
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
        spacerItem102b = QtWidgets.QSpacerItem(20, 10, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Fixed)
        self.verticalLayout.addItem(spacerItem102b)
        self.pushButton_7 = QtWidgets.QPushButton(self.frame_3)
        self.pushButton_7.setMinimumSize(QtCore.QSize(0, 50))
        self.pushButton_7.setStyleSheet("#pushButton_7{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255), stop:0.19397 rgba(222, 0, 0, 255), stop:0.202312 rgba(200, 0, 0, 255), stop:0.495514 rgba(150, 0, 0, 255), stop:0.504819 rgba(140, 0, 0, 255), stop:0.79 rgba(100, 0, 0, 255), stop:1 rgba(0, 0, 0, 255));\n"
"    font: 18pt;\n"
"    color: rgb(255, 255, 0);\n"
"}\n"
"\n"
"/**鼠标停留在按钮上的样式**/\n"
"#pushButton_7::hover{    \n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(235, 0, 0, 255), stop:0.19397 rgba(200, 0, 0, 255), stop:0.202312 rgba(180, 0, 0, 255), stop:0.495514 rgba(130, 0, 0, 255), stop:0.504819 rgba(120, 0, 0, 255), stop:0.79 rgba(80, 0, 0, 255), stop:1 rgba(0, 0, 0, 255));\n"
"}\n"
"\n"
"/**鼠标按压下去的样式**/\n"
"#pushButton_7::pressed,QPushButton::checked{\n"
"    background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255), stop:0.19397 rgba(240, 0, 0, 255), stop:0.202312 rgba(220, 0, 0, 255), stop:0.495514 rgba(170, 0, 0, 255), stop:0.504819 rgba(160, 0, 0, 255), stop:0.79 rgba(120, 0, 0, 255), stop:1 rgba(20, 0, 0, 255));\n"
"}\n"
"\n"
"/**按钮失能情况下样式**/\n"
"#pushButton_7::disabled{\n"
"    background-color: #dcdde1;\n"
"    border-color: #dcdde1;\n"
"}")
        self.pushButton_7.setObjectName("pushButton_7")
        self.verticalLayout.addWidget(self.pushButton_7)
        spacerItem103 = QtWidgets.QSpacerItem(20, 40, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding)
        self.verticalLayout.addItem(spacerItem103)
        self.verticalLayout_2.addLayout(self.verticalLayout)
        self.label_78 = QtWidgets.QLabel(self.frame_3)
        self.label_78.setStyleSheet("font:13pt \"Times New Roman\";")
        self.label_78.setObjectName("label_78")
        self.verticalLayout_2.addWidget(self.label_78)
        self.verticalLayout_3.addLayout(self.verticalLayout_2)
        self.verticalLayout_6.addWidget(self.frame_3, 8)
        self.horizontalLayout_2.addLayout(self.verticalLayout_6)
        self.horizontalLayout_5.addWidget(self.splitter)
        self.splitter.setStretchFactor(0, 7)
        self.splitter.setStretchFactor(1, 3)
        MainWindow.setCentralWidget(self.centralwidget)

        self.retranslateUi(MainWindow)
        self.tabWidget.setCurrentIndex(0)
        self.tabWidget_3.setCurrentIndex(0)
        QtCore.QMetaObject.connectSlotsByName(MainWindow)

    def retranslateUi(self, MainWindow):
        _translate = QtCore.QCoreApplication.translate
        MainWindow.setWindowTitle(_translate("MainWindow", "世界战火启动器v1.35"))
        self.textBrowser_11.setHtml(_translate("MainWindow", "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
"<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
"p, li { white-space: pre-wrap; }\n"
"</style></head><body style=\" font-family:\'SimSun\'; font-size:9pt; font-weight:400; font-style:normal;\">\n"
"<p style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:24pt; font-weight:600; color:#ffff00;\">写在最前（首次安装密码认真往下读就有！有任何问题先读说明！）</span></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">作者唯一QQ账号：925****030 作者唯一B站昵称：我爱二次元FM</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">作者不会轻易加好友与玩家私聊，</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">近期有人冒充多位红警mod作者，私聊传播劣质作品、收费作品乃至电脑病毒，请注意不要受骗上当。</span></p>\n"
"<p style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><br /></p>\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:18pt; font-weight:600; color:#ffffff;\">     </span></p>\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:18pt; font-weight:600; color:#ffffff;\">     mod作者信息详见「红色警戒：世界战火」导航页：</span><span style=\" font-family:\'微软雅黑\'; font-size:20pt; font-weight:600; color:#ffffff;\">：</span><a href=\"https://docs.qq.com/doc/DU2FLTU1xTVNzd0FR\"><span style=\" font-size:20pt; font-weight:600; text-decoration: underline; color:#ffff7f;\">点</span></a><a href=\"https://docs.qq.com/doc/DU2FLTU1xTVNzd0FR\"><span style=\" font-size:20pt; font-weight:600; text-decoration: underline; color:#ffff00;\">击访问!</span></a></p>\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:18pt; font-weight:600; color:#ffffff;\">     mod宣传账号：</span><a href=\"https://docs.qq.com/doc/DU2FLTU1xTVNzd0FR\"><span style=\" font-size:20pt; font-weight:600; text-decoration: underline; color:#ffff7f;\">点</span></a><a href=\"https://space.bilibili.com/3414372\"><span style=\" font-size:20pt; font-weight:600; text-decoration: underline; color:#ffff00;\">击访问!</span></a></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; font-family:\'微软雅黑\'; font-size:20pt; font-weight:600; color:#000000;\"><br /></p>\n"
"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:10.5pt; color:#000000;\"> </span></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">1. mod制作完全出于个人娱乐和对《红色警戒》的热爱，</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#c00000;\">不会进行有偿贩售，玩家如自愿支持作者，可以通过右边的“赞助作者”打赏</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">。</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">本mod目前仅通过QQ交流群和下载群分享，其他非官方途径容易出现版本过旧、内容不符、二次乱改等情况。</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#c00000;\">请抵制收费途径对《红色警戒：世界战火》的盗卖</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">，如遇网店盗卖，请各位玩家积极举报和骂娘。</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">2. 感谢广大玩家对《红色警戒：世界战火》mod的关注，大家的支持是mod制作与更新的最大动力！</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">mod制作离不开平台作者、素材作者、其他modder的无私分享与指导</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">，请大家关注「红色警戒：世界战火」导航页（</span><a href=\"https://docs.qq.com/doc/DU2FLTU1xTVNzd0FR\"><span style=\" font-size:16pt; font-weight:600; text-decoration: underline; color:#ffff7f;\">点</span></a><a href=\"https://docs.qq.com/doc/DU2FLTU1xTVNzd0FR\"><span style=\" font-size:16pt; font-weight:600; text-decoration: underline; color:#ffff00;\">击访问!</span></a><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">）中的“作者信息”。mod中的外来素材均为公共素材，在《MOD内容详细介绍》中标注了每个单位的素材作者信息。</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">3.</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt;\"> </span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#c00000;\">首次安装密码</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">见“游戏说明”中的“安装说明”（即本部分），一行一行认真往下读10分钟左右就能找到，一目十行、滚动条翻来翻去，就会错过安装密码。自2017年12月至今，作者花费了大量时间和金钱制作mod并免费分享，请玩家也花10分钟时间</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#c00000;\">认真阅读此说明</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">。凡是不看说明只要密码的行为，均视为对作者劳动成果的不尊重，不要在群里问，不欢迎。</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">4. </span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">mod作者不是客服</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">，工作业务和家庭生活繁忙，没有时间回复基础性问题。所有能想到的问题都已写在本说明里了（</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#aa0000;\">详见「红色警戒：世界战火」导航页：</span><a href=\"https://docs.qq.com/doc/DU2FLTU1xTVNzd0FR\"><span style=\" font-size:16pt; font-weight:600; text-decoration: underline; color:#ffff7f;\">点</span></a><a href=\"https://docs.qq.com/doc/DU2FLTU1xTVNzd0FR\"><span style=\" font-size:16pt; font-weight:600; text-decoration: underline; color:#ffff00;\">击访问!</span></a><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">），说明没写到的请自己去网上搜。</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">安装问题不要在群里@作者、私信作者或加作者好友</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">，真的没时间处理。</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">5. mod制作是用爱发电，无偿分享，任何人没有资格居高临下的做出评论。拒绝任何恶意抬杠，拒绝与其他mod进行比较，不喜欢就删掉别玩。</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">不建议使用mod之外的地图，</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">第三方地图大概率会造成游戏崩溃、电脑AI卡兵、mod内容不完整等问题。</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">6. 本mod是</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">PVE型模组，适合玩家联机打电脑</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">，一般模式的单位属性不具备PVP对战平衡性。喜欢真人之间的PVP对战的玩家，可以在联机时选择“PVP对战”模式或“PVP娱乐”模式，该模式下有专门调整的单位属性，更适合PVP对战。mod</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#c00000;\">暂时没有新战役</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">，会在遭遇战模式制作完成后，再开始制作战役。遭遇战模式还有大量内容没有完成。</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:24pt; font-weight:600; color:#ffff7f;\">安装与运行步骤</span><span style=\" font-size:16pt;\"> </span></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">（本文仅适于</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#c00000;\">能正常运行启动器的电脑玩家</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">，手机模拟器玩家请去「红色警戒：世界战火」导航页（</span><a href=\"https://docs.qq.com/doc/DU2FLTU1xTVNzd0FR\"><span style=\" font-size:16pt; font-weight:600; text-decoration: underline; color:#ffff7f;\">点</span></a><a href=\"https://docs.qq.com/doc/DU2FLTU1xTVNzd0FR\"><span style=\" font-size:16pt; font-weight:600; text-decoration: underline; color:#ffff00;\">击访问!</span></a><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">）的免费下载地址下方找到手机版下载群，在群文件下载）</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">1. </span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; text-decoration: underline; color:#ffffff;\">电脑配置</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\"> 《红色警戒：世界战火》中的单位数量会远大于原版游戏，而且红警游戏引擎过于老旧，因此有较高的CPU配置要求，低配置电脑不建议运行4人以上的地图。</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">最低配置：四代Intel酷睿i5处理器，单核主频2.4GHz以上</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">建议配置：八代Intel酷睿i7处理器，单核主频2.0GHz以上</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">2. </span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; text-decoration: underline; color:#ffffff;\">安装文件</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\"> 请将启动器解压至</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; text-decoration: underline; color:#ff0000;\">纯英文目录</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">下，并且路径中</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; text-decoration: underline; color:#ff0000;\">不要有空格</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">。通过安装包解压启动器请放在空文件夹内，</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; text-decoration: underline; color:#ff0000;\">不要覆盖到原版游戏或旧版本《世界战火》上</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">! 如果你已经将启动器安装在了原版游戏上或者旧版本《世界战火》上，请彻底删除并重新安装启动器。</span></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">这是纯英文目录（</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">盘符名的中文不影响，注意不要有空格</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">）：</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><img src=\"image/instruction/path1.png\" width=\"500\" /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">这是含中文目录（</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">路径中不要有中文文件夹</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">）：</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><img src=\"image/instruction/path2.png\" width=\"500\" /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; text-decoration: underline; color:#c00000;\">运行游戏请打开“启动游戏.exe”，不要运行“YURI.exe”或者“Ra2md.exe”！</span><span style=\" font-size:16pt;\"> </span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">第一次运行启动器需要在线“首次安装”。</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">首次安装密码</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">见本文，继续往下认真读可以看到。</span></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">第一次运行游戏需要在线“首次安装”，</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">请保证网络畅通</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">。首次安装密码见本文，继续往下认真读可以看到。</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">下载时请注意以下情况：</span><span style=\" font-size:16pt; font-weight:600; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">请保证网络畅通，并关闭VPN、游戏加速器、虚拟局域网平台等软件。</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">过程中请耐心等待，如果长时间卡条或者下载失败，请关闭启动器，重新尝试下载。</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">如果多次重新下载依然失败，请更换网络（比如手机热点）尝试。</span><span style=\" font-size:16pt; font-weight:600;\"> </span></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">3. </span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; text-decoration: underline; color:#ffffff;\">运行游戏</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\"> 能正常运行启动器的玩家，只需将游戏安装正确的路径下，就可以通过右侧“启动游戏”开始游戏了。启动器会自动为玩家运行注册表、设置兼容性、设置默认分辨率、设置序列号、安装补丁。鞍fang庄sou秘suo玛：RA2WAW</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">通过上述设置，仅可通过默认设置运行游戏。</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#c00000;\">建议继续进行下述几步设置</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">，使游戏运行更加符合不同玩家的需求。</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">4. </span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; text-decoration: underline; color:#ffffff;\">更新版本</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\"> </span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#c00000;\">需要更新mod版本的玩家</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">，可以直接通过右侧“检查更新”选项更新版本，在线更新时请输入任意的《世界战火》QQ交流群或下载群的群号（请注意是更新时输入群号，首次安装密码不是群号，如果没看到首次安装密码请重新认真阅读本文）。</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ff0000;\">需要重新下载mod安装包的玩家</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#000000;\">，</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">可在「红色警戒：世界战火」导航页（</span><a href=\"https://docs.qq.com/doc/DU2FLTU1xTVNzd0FR\"><span style=\" font-size:16pt; font-weight:600; text-decoration: underline; color:#ffff7f;\">点</span></a><a href=\"https://docs.qq.com/doc/DU2FLTU1xTVNzd0FR\"><span style=\" font-size:16pt; font-weight:600; text-decoration: underline; color:#ffff00;\">击访问!</span></a><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">）中的免费下载地址找到下载链接。</span></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">5. </span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; text-decoration: underline; color:#ffffff;\">游戏补丁</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\"> 由于红色警戒游戏引擎老旧，许多玩家需要安装补丁才能运行游戏。《世界战火》已经默认安装了cnc-ddraw补丁，</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#c00000;\">请不要自己随意安装补丁</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">，</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#c00000;\">否则会导致启动器功能失效</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">。玩家可以通过右侧“运行设置”-“游戏设置”-“调整画面选项”，进行cnc-ddraw配置修改。</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">6. </span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; text-decoration: underline; color:#ffffff;\">分辨率设置</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\"> 合理的分辨率设置，能使游戏画面更契合不同玩家的电脑屏幕。玩家可以通过右侧“运行设置”-“游戏设置”-“分辨率设置”，进行分辨率修改。</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">请尽量填写常见比例的分辨率</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">（比如1920x1080，1400x900，1366x768等等），不正常的分辨率极易造成游戏BUG。</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">关于分辨率设置，有几点需要说明：</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">a. 全屏模式运行游戏的玩家，</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">分辨率一定不要过大，尽量使用1080P，最大不要超过2K</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">。不然很容易遇到游戏运行卡顿、游戏视角过大、建造栏过小、部分区域单位无法操作、开始游戏立刻报错弹窗等问题。</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">b. 窗口化运行游戏的玩家，</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">建议游戏分辨率设置为与桌面分辨率相同</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">，或略小于桌面分辨率，实现铺满全屏的窗口化效果。</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">c. 关于分辨率设置经常有新手玩家疑惑，错误的分辨率也会导致各类问题。</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#aa0000;\">遇到问题请阅读「红色警戒：世界战火」导航页（</span><a href=\"https://docs.qq.com/doc/DU2FLTU1xTVNzd0FR\"><span style=\" font-size:16pt; font-weight:600; text-decoration: underline; color:#ffff7f;\">点</span></a><a href=\"https://docs.qq.com/doc/DU2FLTU1xTVNzd0FR\"><span style=\" font-size:16pt; font-weight:600; text-decoration: underline; color:#ffff00;\">击访问!</span></a><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#aa0000;\">）中的相关说明。</span><span style=\" font-size:16pt; font-weight:600; color:#aa0000;\"> </span></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">7.</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\"> </span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; text-decoration: underline; color:#ffffff;\">全屏运行与窗口化运行</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\"> 使用全屏还是窗口化，主要受到玩家桌面分辨率影响。《世界战火》启动器会根据玩家的桌面分辨率设置初始模式。玩家可以通过“运行设置”-“画面设置选项”中，点击全屏或窗口化，来更改运行模式。</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">a. 当玩家桌面分辨率为1080P或更小的级别（比如1920x1080，大多数笔记本电脑的桌面都小于等于此分辨率），启动器会默认设置为窗口化运行，并且设置游戏分辨率与桌面分辨率相同。</span></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">b. 当玩家桌面分辨率大于1080P级别时（比如2K、4K桌面分辨率，大多数台式电脑会使用较大的桌面分辨率），启动器会默认设置为全屏运行，并且设置游戏分辨率为1920x1080。</span></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><a name=\"_Hlk132558532\"></a><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">8</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">. </span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; text-decoration: underline; color:#ffffff;\">联机游戏</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\"> 玩家可以直接通过右侧“多人联机”连接好服务器后，启动游戏开始联机。</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">不能正常使用启动器联机的玩家，请去游戏目录中阅读“不能使用启动器请读此说明.pdf”。</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">如想跟其他世界战火玩家</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#aa0000;\">一起组队打电脑</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">，欢迎加入《世界战火》</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#aa0000;\">PVE联机群</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">，群号：575845474。如想和其他玩家</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#aa0000;\">进行玩家间对战</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">，欢迎加入《世界战火》</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#aa0000;\">PVP联机群</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">，群号：1001720692</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">（联机群仅保留活跃玩家，长时间不活跃玩家会被踢出）。</span><span style=\" font-size:16pt; color:#ffffff;\"> </span></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px; font-size:16pt; color:#ffffff;\"><br /></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px; font-size:16pt; color:#ffffff;\"><br /></p>\n"
"<p style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; font-size:16pt; color:#ffffff;\"><br /></p></body></html>"))
        self.tabWidget_3.setTabText(self.tabWidget_3.indexOf(self.tab_21), _translate("MainWindow", "安装说明"))
        self.label_37.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">德意志联邦</p></body></html>"))
        self.label_38.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">联合王国</p></body></html>"))
        self.label_44.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">印度共和国</p></body></html>"))
        self.label_34.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">尤里心灵军团</p></body></html>"))
        self.label_63.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">共产国际</p></body></html>"))
        self.label_43.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">巴西共和国</p></body></html>"))
        self.label_54.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">苏维埃阿拉什</p></body></html>"))
        self.label_33.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">尤里</p></body></html>"))
        self.label_55.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">苏维埃高加索</p></body></html>"))
        self.label_59.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">拉普拉塔同盟</p></body></html>"))
        self.label_52.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">拉丁革命联盟</p></body></html>"))
        self.label_29.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">美利坚合众国</p></body></html>"))
        self.label_47.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">东欧自由阵线</p></body></html>"))
        self.label_51.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">苏维埃北非</p></body></html>"))
        self.label_53.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">苏维埃巴尔干</p></body></html>"))
        self.label_46.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">加拿大</p></body></html>"))
        self.label_3.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">盟军</p></body></html>"))
        self.label_42.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">北欧联合政府</p></body></html>"))
        self.label_39.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">多瑙河联邦</p></body></html>"))
        self.label_45.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">地中海共同体</p></body></html>"))
        self.label_41.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">民主阿非利加</p></body></html>"))
        self.label_61.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">奥斯曼土耳其</p></body></html>"))
        self.label_32.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">苏联</p></body></html>"))
        self.label_60.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">人民合作组织</p></body></html>"))
        self.label_57.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">伊比利亚公社</p></body></html>"))
        self.label_40.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">澳大拉西亚</p></body></html>"))
        self.label_56.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">苏维埃乌克兰</p></body></html>"))
        self.label_50.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">尤里登月部队</p></body></html>"))
        self.label_35.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">西太平洋公约</p></body></html>"))
        self.label_36.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">法兰西共和国</p></body></html>"))
        self.label_62.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">东欧革命阵线</p></body></html>"))
        self.label_58.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">暹罗王国</p></body></html>"))
        self.label_30.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">苏维埃俄罗斯</p></body></html>"))
        self.label_49.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">尤里菁英守卫</p></body></html>"))
        self.label_48.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">阿拉伯联盟</p></body></html>"))
        self.tabWidget_3.setTabText(self.tabWidget_3.indexOf(self.tab_22), _translate("MainWindow", "单位介绍(暂未开放)"))
        self.textBrowser_13.setHtml(_translate("MainWindow", "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
"<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
"p, li { white-space: pre-wrap; }\n"
"</style></head><body style=\" font-family:\'SimSun\'; font-size:9pt; font-weight:400; font-style:normal;\">\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:20pt; font-weight:600; color:#000000;\">     </span><span style=\" font-family:\'微软雅黑\'; font-size:20pt; font-weight:600; color:#ffffff;\">《红色警戒：世界战火》最新版更新内容：</span><a href=\"https://docs.qq.com/doc/DU2FLTU1xTVNzd0FR\"><span style=\" font-size:20pt; font-weight:600; text-decoration: underline; color:#ffff7f;\">点</span></a><a href=\"https://docs.qq.com/doc/DU2FLTU1xTVNzd0FR\"><span style=\" font-size:20pt; font-weight:600; text-decoration: underline; color:#ffff00;\">击访问!</span></a></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; font-family:\'微软雅黑\'; font-size:20pt; font-weight:600; color:#000000;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:20pt; font-weight:600; color:#000000;\">     </span><span style=\" font-family:\'微软雅黑\'; font-size:20pt; font-weight:600; color:#ffffff;\">《红色警戒：世界战火》MOD详细介绍：</span><a href=\"https://docs.qq.com/doc/DU1pKbVZ6UUdTbU9B\"><span style=\" font-size:20pt; font-weight:600; text-decoration: underline; color:#ffff7f;\">点击访问!</span></a></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; font-size:20pt; font-weight:600; text-decoration: underline; color:#ffff7f;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:20pt; font-weight:600; color:#000000;\">     </span><span style=\" font-family:\'微软雅黑\'; font-size:20pt; font-weight:600; color:#ffffff;\">《红色警戒：世界战火》WIKI地址 ：</span><a href=\"https://ra2waw.fandom.com/zh/wiki/%E4%B8%96%E7%95%8C%E6%88%98%E7%81%ABWiki_Wiki\"><span style=\" font-size:20pt; font-weight:600; text-decoration: underline; color:#ffff7f;\">点击访问!</span></a></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; font-family:\'微软雅黑\'; font-size:16pt; color:#000000;\"><br /></p>\n"
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:24pt; font-weight:600; color:#ffff00;\">  关于世界战火MOD</span></p>\n"
"<p align=\"justify\" style=\" margin-top:24px; margin-bottom:24px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px; line-height:175%;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">    《红色警戒II：世界战火》（英文名：Red Alert II : World At War）是我爱二次元FM制作的《红色警戒II》的模组，简称WAW，是一款基于《红色警戒2：尤里的复仇》的原版风mod。于2017年12月开始制作，目前共有3大阵营和32个子阵营。相比于原版《红色警戒2：尤里的复仇》拥有更多样的战术玩法、更丰富的作战单位以及更有难度的AI挑战。</span></p>\n"
"<p align=\"justify\" style=\" margin-top:24px; margin-bottom:24px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px; line-height:175%;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">    本mod设计灵感主要来源于《红色警戒》系列游戏、《帝国时代》系列游戏、《钢铁雄心》系列游戏、以及真实历史梗、NPatch说明书、根据素材发挥等等。模型素材大多数是通过网站Project Perfect Mod红警专区获得的，部分来自红警DIY论坛、MadHQ\'s Graveyard素材站以及原作者直接分享，个别素材为自制。关于命名，此mod设计了以红色警戒世界观为基础的全面第三次世界大战，因而命名“世界战火”，使用了《使命召唤5》的英文名称World at War。</span></p>\n"
"<p align=\"justify\" style=\" margin-top:24px; margin-bottom:24px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; line-height:175%;\"><span style=\" font-size:24pt; font-weight:600; color:#ffffff;\">  游戏背景</span></p>\n"
"<p align=\"justify\" style=\" margin-top:24px; margin-bottom:24px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px; line-height:175%;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">    在《红色警戒1》的盟军战役线中，爱因斯坦为了避免第二次世界大战的悲剧，秘密研发了时间机器，回到过去刺杀了希特勒。却导致苏联的势力急剧膨胀，发动了侵略战争，第二次世界大战还是爆发了。在盟军将士的努力下，苏联被击败，美国总统杜根扶持了诺曼诺夫成为苏联的新总理，企图通过傀儡政权实现美国的世界霸权。故事进展到《红色警戒2》，诺曼诺夫不甘心只做一个傀儡领袖，在世界多国，甚至美国的邻国墨西哥都发展了军事力量，后在尤里的心灵科技帮助下，对以美国为首的盟军阵营发动了袭击。与此同时，尤里也有着属于自己的野心，在苏美两阵营战争的夹缝中，秘密发展了一支心灵军团，妄图操控整个地球，实现绝对统治。本mod在上述时间线基础上，设计了20多个虚拟国家或联盟，组成了更为庞大的苏美两阵营以及更为丰富的尤里秘密军团。新国家与联盟，是基于《红色警戒2》世界观发挥个人想象力而来，无关政治立场。</span></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:24px; margin-bottom:24px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; line-height:175%; font-family:\'rubik\'; font-size:16pt; color:#ffffff;\"><br /></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:24px; margin-bottom:24px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; line-height:175%; font-family:\'rubik\'; font-size:16pt; color:#ffffff;\"><br /></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:24px; margin-bottom:24px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; line-height:175%; font-family:\'rubik\'; font-size:16pt; color:#ffffff;\"><br /></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:24px; margin-bottom:24px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; line-height:175%; font-family:\'rubik\'; font-size:16pt; color:#ffffff;\"><br /></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:24px; margin-bottom:24px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; line-height:175%; font-family:\'rubik\'; font-size:16pt; color:#ffffff;\"><br /></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:24px; margin-bottom:24px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; line-height:175%; font-family:\'rubik\'; font-size:16pt; color:#ffffff;\"><br /></p></body></html>"))
        self.tabWidget_3.setTabText(self.tabWidget_3.indexOf(self.tab_23), _translate("MainWindow", "详细介绍"))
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
        self.label_106.setText(_translate("MainWindow", "<html><head/><body><p><span style=\" font-weight:600; font-style:italic; text-decoration: underline;\">多功能坦克</span></p></body></html>"))
        self.label_105.setText(_translate("MainWindow", "<html><head/><body><p><span style=\" font-weight:600; font-style:italic; text-decoration: underline; color:#ffff00;\">这里该有一句帅气的台词</span></p></body></html>"))
        self.label_113.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\"><span style=\" font-family:\'微软雅黑\'; font-size:17pt; color:#ffffff;\">多功能坦克</span></p></body></html>"))
        self.label_115.setText(_translate("MainWindow", "<html><head/><body><p align=\"justify\">生命值较高但速度一般的装甲单位，可以像多功能步兵车一样进驻不同的步兵变化攻击形态，武器威力相当于精英等级的多功能步兵车（包括变形后的武器），可以机动攻击。民主阿非利加的绝对主力单位。</p></body></html>"))
        self.label_107.setText(_translate("MainWindow", "<html><head/><body><p><span style=\" font-size:16pt; font-weight:600;\">官方介绍</span></p></body></html>"))
        self.label_117.setText(_translate("MainWindow", "<html><head/><body><p align=\"justify\">多功能车升级版，装不同步兵获得不同效果，可以说是万能的单位，可作为民主阿非利加的主力单位。</p></body></html>"))
        self.label_110.setText(_translate("MainWindow", "<html><head/><body><p><span style=\" font-size:16pt; font-weight:600;\">素材来源/作者</span></p></body></html>"))
        self.label_116.setText(_translate("MainWindow", "<html><head/><body><p align=\"justify\">模型：作者Salted Old</p></body></html>"))
        self.label_65.setText(_translate("MainWindow", "<html><head/><body><p>盟军</p></body></html>"))
        self.label_64.setText(_translate("MainWindow", "<html><head/><body><p>苏维埃俄罗斯（通常简称为RU）是苏联的十五大子阵营之一</p></body></html>"))
        self.label_77.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\"><span style=\" font-size:17pt; font-family:\'微软雅黑\'; color:#ffffff;\">盟军</span></p></body></html>"))
        self.label_66.setText(_translate("MainWindow", "<html><head/><body><p>通用军备</p></body></html>"))
        self.label_67.setText(_translate("MainWindow", "<html><head/><body><p>T1科技</p></body></html>"))
        self.label_68.setText(_translate("MainWindow", "<html><head/><body><p>T2科技</p></body></html>"))
        self.label_69.setText(_translate("MainWindow", "<html><head/><body><p>T3科技</p></body></html>"))
        self.label_70.setText(_translate("MainWindow", "<html><head/><body><p>T4科技</p></body></html>"))
        self.label_71.setText(_translate("MainWindow", "<html><head/><body><p>T5科技</p></body></html>"))
        self.label_96.setText(_translate("MainWindow", "<html><head/><body><p>视频教程</p></body></html>"))
        self.label_97.setText(_translate("MainWindow", "<html><head/><body><p>苏维埃俄罗斯（通常简称为RU）是苏联的十五大子阵营之一</p></body></html>"))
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
        self.pushButton_7.setText(_translate("MainWindow", "多人游戏"))
        self.label_78.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">1.6.5.0</p></body></html>"))


