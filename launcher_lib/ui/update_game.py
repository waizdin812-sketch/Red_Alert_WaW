# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'update_game.ui'
#
# Created by: PyQt5 UI code generator 5.12
#
# WARNING! All changes made in this file will be lost!

from PyQt5 import QtCore, QtGui, QtWidgets
from launcher_lib.core.config import (
    UPDATE_GAME_TAB_BASE_WIDTH, UPDATE_GAME_TAB_BASE_HEIGHT,
)
from launcher_lib.ui.metrics_widgets import append_metric_stylesheet, apply_control_metrics
from launcher_lib.ui.content_page_metrics import (
    apply_layout_metrics, apply_tab_bar_height, content_metrics, tab_rule,
)


class UpdateProgressBar(QtWidgets.QProgressBar):
    """Progress track with a percentage centered over the full bar."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(QtCore.Qt.AlignCenter)
        self.setFormat('%p%')
        self.setTextVisible(True)

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        bounds = QtCore.QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)

        track = QtGui.QLinearGradient(bounds.topLeft(), bounds.bottomLeft())
        track.setColorAt(0, QtGui.QColor('#303b40'))
        track.setColorAt(1, QtGui.QColor('#192125'))
        painter.setPen(QtGui.QPen(QtGui.QColor('#657277'), 1))
        painter.setBrush(track)
        painter.drawRect(bounds)

        span = self.maximum() - self.minimum()
        fraction = max(0.0, min(1.0, (self.value() - self.minimum()) / span)) if span > 0 else 0.0
        fill = bounds.adjusted(2, 2, -2, -2)
        fill_width = fill.width() * fraction
        if fill_width > 0:
            gradient = QtGui.QLinearGradient(fill.left(), 0, fill.right(), 0)
            gradient.setColorAt(0, QtGui.QColor('#54d88c'))
            gradient.setColorAt(0.55, QtGui.QColor('#27b96d'))
            gradient.setColorAt(1, QtGui.QColor('#14925a'))
            painter.fillRect(
                QtCore.QRectF(fill.left(), fill.top(), fill_width, fill.height()),
                QtGui.QBrush(gradient))
            if fill_width > 3:
                painter.setPen(QtGui.QColor(255, 255, 255, 65))
                painter.drawLine(
                    QtCore.QPointF(fill.left() + 2, fill.top() + 1),
                    QtCore.QPointF(fill.left() + fill_width, fill.top() + 1))

        if self.isTextVisible():
            font = self.font()
            font.setWeight(QtGui.QFont.DemiBold)
            painter.setFont(font)
            painter.setPen(QtGui.QColor(0, 0, 0, 170))
            painter.drawText(bounds.translated(0, 1), QtCore.Qt.AlignCenter, self.text())
            painter.setPen(QtGui.QColor('#ffffff'))
            painter.drawText(bounds, QtCore.Qt.AlignCenter, self.text())


class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        MainWindow.setObjectName("MainWindow")
        MainWindow.resize(1322, 437)
        MainWindow.setMaximumSize(QtCore.QSize(16777215, 16777215))
        icon = QtGui.QIcon()
        icon.addPixmap(QtGui.QPixmap("logo_trans.png"), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        MainWindow.setWindowIcon(icon)
        self.centralwidget = QtWidgets.QWidget(MainWindow)
        self.centralwidget.setMinimumSize(QtCore.QSize(0, 0))
        self.centralwidget.setMaximumSize(QtCore.QSize(16777215, 16777215))
        self.centralwidget.setObjectName("centralwidget")
        self.horizontalLayout_3 = QtWidgets.QHBoxLayout(self.centralwidget)
        self.horizontalLayout_3.setObjectName("horizontalLayout_3")
        self.tabWidget = QtWidgets.QTabWidget(self.centralwidget)
        self.tabWidget.setStyleSheet("#tabWidget::pane{\n"
"    border: none;\n"
"}\n"
"QTabBar::tab{\n"
f"    min-width: {UPDATE_GAME_TAB_BASE_WIDTH}px;\n"
f"    min-height: {UPDATE_GAME_TAB_BASE_HEIGHT}px;\n"
"}\n"
"QTabBar::tab:selected{\n"
"    font-size: 18px;\n"
"}")
        self.tabWidget.setObjectName("tabWidget")
        self.tab_3 = QtWidgets.QWidget()
        self.tab_3.setObjectName("tab_3")
        self.verticalLayout_7 = QtWidgets.QVBoxLayout(self.tab_3)
        self.verticalLayout_7.setObjectName("verticalLayout_7")
        self.verticalLayout_6 = QtWidgets.QVBoxLayout()
        self.verticalLayout_6.setObjectName("verticalLayout_6")
        self.horizontalLayout_12 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_12.setObjectName("horizontalLayout_12")
        spacerItem = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_12.addItem(spacerItem)
        self.label_6 = QtWidgets.QLabel(self.tab_3)
        self.label_6.setStyleSheet("font: 16pt \"微软雅黑\";")
        self.label_6.setWordWrap(False)
        self.label_6.setObjectName("label_6")
        self.horizontalLayout_12.addWidget(self.label_6)
        spacerItem1 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_12.addItem(spacerItem1)
        self.verticalLayout_6.addLayout(self.horizontalLayout_12)
        self.horizontalLayout_13 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_13.setObjectName("horizontalLayout_13")
        spacerItem2 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_13.addItem(spacerItem2)
        self.label_7 = QtWidgets.QLabel(self.tab_3)
        self.label_7.setStyleSheet("font: 12pt \"微软雅黑\";\n"
"color: rgb(255, 255, 255);")
        self.label_7.setObjectName("label_7")
        self.horizontalLayout_13.addWidget(self.label_7)
        self.lineEdit_3 = QtWidgets.QLineEdit(self.tab_3)
        self.lineEdit_3.setMinimumSize(QtCore.QSize(0, 30))
        self.lineEdit_3.setStyleSheet("color: rgb(255, 255, 255);")
        self.lineEdit_3.setObjectName("lineEdit_3")
        self.horizontalLayout_13.addWidget(self.lineEdit_3)
        spacerItem3 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_13.addItem(spacerItem3)
        self.verticalLayout_6.addLayout(self.horizontalLayout_13)
        spacerItem4 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_6.addItem(spacerItem4)
        spacerItem5 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_6.addItem(spacerItem5)
        self.horizontalLayout_14 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_14.setObjectName("horizontalLayout_14")
        self.verticalLayout_5 = QtWidgets.QVBoxLayout()
        self.verticalLayout_5.setObjectName("verticalLayout_5")
        self.label_8 = QtWidgets.QLabel(self.tab_3)
        self.label_8.setStyleSheet("font: 10pt \"微软雅黑\";\n"
"color: rgb(94, 94, 94);")
        self.label_8.setObjectName("label_8")
        self.verticalLayout_5.addWidget(self.label_8)
        self.progressBar_2 = UpdateProgressBar(self.tab_3)
        self.progressBar_2.setMinimumSize(QtCore.QSize(700, 32))
        font = QtGui.QFont()
        font.setBold(False)
        font.setWeight(50)
        self.progressBar_2.setFont(font)
        self.progressBar_2.setProperty("value", 0)
        self.progressBar_2.setAlignment(QtCore.Qt.AlignCenter)
        self.progressBar_2.setInvertedAppearance(False)
        self.progressBar_2.setObjectName("progressBar_2")
        self.verticalLayout_5.addWidget(self.progressBar_2)
        spacerItem6 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_5.addItem(spacerItem6)
        self.horizontalLayout_14.addLayout(self.verticalLayout_5)
        spacerItem7 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_14.addItem(spacerItem7)
        self.pushButton_3 = QtWidgets.QPushButton(self.tab_3)
        self.pushButton_3.setMinimumSize(QtCore.QSize(120, 40))
        self.pushButton_3.setStyleSheet("font: 12pt \"微软雅黑\";")
        self.pushButton_3.setObjectName("pushButton_3")
        self.horizontalLayout_14.addWidget(self.pushButton_3)
        self.verticalLayout_6.addLayout(self.horizontalLayout_14)
        self.verticalLayout_7.addLayout(self.verticalLayout_6)
        self.tabWidget.addTab(self.tab_3, "")
        self.tab = QtWidgets.QWidget()
        self.tab.setObjectName("tab")
        self.verticalLayout_8 = QtWidgets.QVBoxLayout(self.tab)
        self.verticalLayout_8.setObjectName("verticalLayout_8")
        self.verticalLayout_4 = QtWidgets.QVBoxLayout()
        self.verticalLayout_4.setObjectName("verticalLayout_4")
        self.horizontalLayout_8 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_8.setObjectName("horizontalLayout_8")
        self.label = QtWidgets.QLabel(self.tab)
        self.label.setStyleSheet("font: 16pt \"微软雅黑\";")
        self.label.setWordWrap(True)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        self.label.setSizePolicy(sizePolicy)
        self.label.setMinimumWidth(0)
        self.label.setObjectName("label")
        self.horizontalLayout_8.addWidget(self.label)
        self.verticalLayout_4.addLayout(self.horizontalLayout_8)
        self.horizontalLayout_9 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_9.setObjectName("horizontalLayout_9")
        spacerItem10 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_9.addItem(spacerItem10)
        self.label_2 = QtWidgets.QLabel(self.tab)
        self.label_2.setStyleSheet("font: 12pt \"微软雅黑\";\n"
"color: rgb(255, 0, 0);")
        self.label_2.setObjectName("label_2")
        self.horizontalLayout_9.addWidget(self.label_2)
        self.lineEdit_2 = QtWidgets.QLineEdit(self.tab)
        self.lineEdit_2.setMinimumSize(QtCore.QSize(0, 30))
        self.lineEdit_2.setStyleSheet("color: rgb(255, 255, 255);")
        self.lineEdit_2.setObjectName("lineEdit_2")
        self.horizontalLayout_9.addWidget(self.lineEdit_2)
        spacerItem11 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_9.addItem(spacerItem11)
        self.verticalLayout_4.addLayout(self.horizontalLayout_9)
        spacerItem12 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_4.addItem(spacerItem12)
        spacerItem13 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_4.addItem(spacerItem13)
        self.horizontalLayout_10 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_10.setObjectName("horizontalLayout_10")
        self.verticalLayout_3 = QtWidgets.QVBoxLayout()
        self.verticalLayout_3.setObjectName("verticalLayout_3")
        self.label_5 = QtWidgets.QLabel(self.tab)
        self.label_5.setStyleSheet("font: 10pt \"微软雅黑\";\n"
"color: rgb(94, 94, 94);")
        self.label_5.setObjectName("label_5")
        self.verticalLayout_3.addWidget(self.label_5)
        self.progressBar = UpdateProgressBar(self.tab)
        self.progressBar.setMinimumSize(QtCore.QSize(700, 32))
        self.progressBar.setProperty("value", 0)
        self.progressBar.setAlignment(QtCore.Qt.AlignCenter)
        self.progressBar.setObjectName("progressBar")
        self.verticalLayout_3.addWidget(self.progressBar)
        self.label_10 = QtWidgets.QLabel(self.tab)
        self.label_10.setStyleSheet("font: 9pt \"微软雅黑\";\n"
"color: rgb(255,0,0);")
        self.label_10.setObjectName("label_10")
        self.verticalLayout_3.addWidget(self.label_10)
        self.horizontalLayout_10.addLayout(self.verticalLayout_3)
        spacerItem14 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_10.addItem(spacerItem14)
        self.pushButton = QtWidgets.QPushButton(self.tab)
        self.pushButton.setMinimumSize(QtCore.QSize(120, 40))
        self.pushButton.setStyleSheet("font: 12pt \"微软雅黑\";")
        self.pushButton.setObjectName("pushButton")
        self.horizontalLayout_10.addWidget(self.pushButton)
        self.verticalLayout_4.addLayout(self.horizontalLayout_10)
        self.verticalLayout_8.addLayout(self.verticalLayout_4)
        self.tabWidget.addTab(self.tab, "")
        self.tab_2 = QtWidgets.QWidget()
        self.tab_2.setObjectName("tab_2")
        self.verticalLayout_9 = QtWidgets.QVBoxLayout(self.tab_2)
        self.verticalLayout_9.setObjectName("verticalLayout_9")
        self.verticalLayout_2 = QtWidgets.QVBoxLayout()
        self.verticalLayout_2.setObjectName("verticalLayout_2")
        self.horizontalLayout_4 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_4.setObjectName("horizontalLayout_4")
        spacerItem15 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_4.addItem(spacerItem15)
        self.label_4 = QtWidgets.QLabel(self.tab_2)
        self.label_4.setStyleSheet("font: 16pt \"微软雅黑\";")
        self.label_4.setObjectName("label_4")
        self.horizontalLayout_4.addWidget(self.label_4)
        spacerItem16 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_4.addItem(spacerItem16)
        self.verticalLayout_2.addLayout(self.horizontalLayout_4)
        spacerItem17 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_2.addItem(spacerItem17)
        self.horizontalLayout_5 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_5.setObjectName("horizontalLayout_5")
        spacerItem18 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_5.addItem(spacerItem18)
        self.label_3 = QtWidgets.QLabel(self.tab_2)
        self.label_3.setStyleSheet("font: 12pt \"微软雅黑\";\n"
"color: rgb(255, 0, 0);")
        self.label_3.setObjectName("label_3")
        self.horizontalLayout_5.addWidget(self.label_3)
        self.lineEdit = QtWidgets.QLineEdit(self.tab_2)
        self.lineEdit.setMinimumSize(QtCore.QSize(0, 30))
        self.lineEdit.setStyleSheet("color: rgb(255, 255, 255);")
        self.lineEdit.setObjectName("lineEdit")
        self.horizontalLayout_5.addWidget(self.lineEdit)
        spacerItem19 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_5.addItem(spacerItem19)
        self.verticalLayout_2.addLayout(self.horizontalLayout_5)
        self.horizontalLayout_6 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_6.setObjectName("horizontalLayout_6")
        self.label_14 = QtWidgets.QLabel(self.tab_2)
        self.label_14.setStyleSheet("font: 10pt \"微软雅黑\";\n"
"color: rgb(0, 0, 0);")
        self.label_14.setWordWrap(True)
        self.label_14.setObjectName("label_14")
        self.horizontalLayout_6.addWidget(self.label_14)
        spacerItem20 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_6.addItem(spacerItem20)
        self.pushButton_2 = QtWidgets.QPushButton(self.tab_2)
        self.pushButton_2.setMinimumSize(QtCore.QSize(120, 40))
        self.pushButton_2.setStyleSheet("font: 12pt \"微软雅黑\";")
        self.pushButton_2.setObjectName("pushButton_2")
        self.horizontalLayout_6.addWidget(self.pushButton_2)
        self.verticalLayout_2.addLayout(self.horizontalLayout_6)
        self.verticalLayout_9.addLayout(self.verticalLayout_2)
        self.tabWidget.addTab(self.tab_2, "")
        self.tab_4 = QtWidgets.QWidget()
        self.tab_4.setObjectName("tab_4")
        self.verticalLayout_10 = QtWidgets.QVBoxLayout(self.tab_4)
        self.verticalLayout_10.setObjectName("verticalLayout_10")
        self.verticalLayout = QtWidgets.QVBoxLayout()
        self.verticalLayout.setObjectName("verticalLayout")
        self.horizontalLayout = QtWidgets.QHBoxLayout()
        self.horizontalLayout.setObjectName("horizontalLayout")
        spacerItem21 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout.addItem(spacerItem21)
        self.label_9 = QtWidgets.QLabel(self.tab_4)
        self.label_9.setStyleSheet("font: 16pt \"微软雅黑\";")
        self.label_9.setObjectName("label_9")
        self.horizontalLayout.addWidget(self.label_9)
        spacerItem22 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout.addItem(spacerItem22)
        self.verticalLayout.addLayout(self.horizontalLayout)
        self.switch_file_label = QtWidgets.QLabel(self.tab_4)
        self.switch_file_label.setTextFormat(QtCore.Qt.PlainText)
        self.switch_file_label.setWordWrap(True)
        self.switch_file_label.setStyleSheet(self.label_8.styleSheet())
        self.switch_file_label.setText('等待切换版本')
        self.switch_progress_bar = UpdateProgressBar(self.tab_4)
        self.switch_progress_bar.setMinimumSize(QtCore.QSize(300, 32))
        self.switch_progress_bar.setValue(0)
        self.switch_file_label.hide()
        self.switch_progress_bar.hide()
        self.horizontalLayout_2 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_2.setObjectName("horizontalLayout_2")
        _switch_progress = QtWidgets.QVBoxLayout()
        _switch_progress.addWidget(self.switch_file_label)
        _switch_progress.addWidget(self.switch_progress_bar)
        self.horizontalLayout_2.addLayout(_switch_progress, 1)
        spacerItem23 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_2.addItem(spacerItem23)
        self.pushButton_4 = QtWidgets.QPushButton(self.tab_4)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.pushButton_4.sizePolicy().hasHeightForWidth())
        self.pushButton_4.setSizePolicy(sizePolicy)
        self.pushButton_4.setMinimumSize(QtCore.QSize(120, 40))
        self.pushButton_4.setStyleSheet("font: 12pt \"微软雅黑\";")
        self.pushButton_4.setObjectName("pushButton_4")
        self.horizontalLayout_2.addWidget(self.pushButton_4)
        self.verticalLayout.addLayout(self.horizontalLayout_2)
        self.verticalLayout_10.addLayout(self.verticalLayout)
        self.tabWidget.addTab(self.tab_4, "")
        self.tab_5 = QtWidgets.QWidget()
        self.tab_5.setObjectName("tab_5")
        self.horizontalLayout_11 = QtWidgets.QHBoxLayout(self.tab_5)
        self.horizontalLayout_11.setObjectName("horizontalLayout_11")
        self.verticalLayout_11 = QtWidgets.QVBoxLayout()
        self.verticalLayout_11.setObjectName("verticalLayout_11")
        self.horizontalLayout_7 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_7.setObjectName("horizontalLayout_7")
        spacerItem24 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_7.addItem(spacerItem24)
        self.label_11 = QtWidgets.QLabel(self.tab_5)
        self.label_11.setStyleSheet("font: 16pt \"微软雅黑\";")
        self.label_11.setObjectName("label_11")
        self.horizontalLayout_7.addWidget(self.label_11)
        spacerItem25 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_7.addItem(spacerItem25)
        self.verticalLayout_11.addLayout(self.horizontalLayout_7)
        self.horizontalLayout_19 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_19.setObjectName("horizontalLayout_19")
        self.verticalLayout_12 = QtWidgets.QVBoxLayout()
        self.verticalLayout_12.setObjectName("verticalLayout_12")
        spacerItem26 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_12.addItem(spacerItem26)
        self.label_12 = QtWidgets.QLabel(self.tab_5)
        self.label_12.setStyleSheet("font: 10pt \"微软雅黑\";\n"
"color: rgb(94, 94, 94);")
        self.label_12.setObjectName("label_12")
        self.verticalLayout_12.addWidget(self.label_12)
        self.progressBar_3 = QtWidgets.QProgressBar(self.tab_5)
        self.progressBar_3.setMinimumSize(QtCore.QSize(700, 25))
        self.progressBar_3.setProperty("value", 0)
        self.progressBar_3.setAlignment(QtCore.Qt.AlignJustify|QtCore.Qt.AlignVCenter)
        self.progressBar_3.setTextVisible(True)
        self.progressBar_3.setInvertedAppearance(False)
        self.progressBar_3.setObjectName("progressBar_3")
        self.verticalLayout_12.addWidget(self.progressBar_3)
        self.label_13 = QtWidgets.QLabel(self.tab_5)
        self.label_13.setStyleSheet("font: 9pt \"微软雅黑\";\n"
"color: rgb(94, 94, 94);")
        self.label_13.setObjectName("label_13")
        self.verticalLayout_12.addWidget(self.label_13)
        spacerItem27 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.verticalLayout_12.addItem(spacerItem27)
        self.horizontalLayout_19.addLayout(self.verticalLayout_12)
        spacerItem28 = QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        self.horizontalLayout_19.addItem(spacerItem28)
        self.pushButton_5 = QtWidgets.QPushButton(self.tab_5)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.pushButton_5.sizePolicy().hasHeightForWidth())
        self.pushButton_5.setSizePolicy(sizePolicy)
        self.pushButton_5.setMinimumSize(QtCore.QSize(120, 40))
        self.pushButton_5.setStyleSheet("font: 12pt \"微软雅黑\";")
        self.pushButton_5.setObjectName("pushButton_5")
        self.horizontalLayout_19.addWidget(self.pushButton_5)
        self.verticalLayout_11.addLayout(self.horizontalLayout_19)
        self.horizontalLayout_11.addLayout(self.verticalLayout_11)
        self.tabWidget.addTab(self.tab_5, "")
        self.horizontalLayout_3.addWidget(self.tabWidget)
        # 兼容QMainWindow和QDialog：QMainWindow使用setCentralWidget，QDialog使用布局
        if hasattr(MainWindow, 'setCentralWidget'):
            MainWindow.setCentralWidget(self.centralwidget)
        else:
            _layout = QtWidgets.QVBoxLayout(MainWindow)
            _layout.setContentsMargins(0, 0, 0, 0)
            _layout.addWidget(self.centralwidget)

        self.retranslateUi(MainWindow)
        self.tabWidget.setCurrentIndex(0)
        QtCore.QMetaObject.connectSlotsByName(MainWindow)

    def retranslateUi(self, MainWindow):
        _translate = QtCore.QCoreApplication.translate
        MainWindow.setWindowTitle(_translate("MainWindow", "游戏更新"))
        self.label_6.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\">请阅读【右侧】菜单“游戏说明”中的“安装说明”部分，获得首次安装密码</p><p align=\"center\"><span style=\" font-size:14pt; font-weight:600; color:#ffff00;\">请自己找密码，不要在群里问密码！作者没时间当客服，有问题请读说明！ </span></p></body></html>"))
        self.label_7.setText(_translate("MainWindow", "<html><head/><body><p>请输入密码：</p></body></html>"))
        self.label_8.setText(_translate("MainWindow", "<html><head/><body><p>下载时如长时间卡条或者下载失败，请<font color=red>重启启动器</font>重新下载，如果多次重新下载依然失败，请更换网络（比如手机热点）尝试。</p></body></html>"))
        self.pushButton_3.setText(_translate("MainWindow", "点击下载"))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.tab_3), _translate("MainWindow", "首次下载"))
        self.label.setText(_translate("MainWindow", "<html><head/><body><p>您的版本落后于最新版本1.6.5.1，请及时更新。（当前版本1.6.5.0）</p></body></html>"))
        self.label_2.setText(_translate("MainWindow", "<html><head/><body><p>请输入您所在的世界战火群号：</p></body></html>"))
        self.label_5.setText(_translate("MainWindow", "<html><head/><body><p>下载时如长时间卡条或者下载失败，请<span style=\" color:#ff0000;\">重启启动器</span>重新下载，如果多次重新下载依然失败，请更换网络（比如手机热点）尝试。</p></body></html>"))
        self.label_10.setText(_translate("MainWindow", "<html><head/><body><p><span style=\" font-weight:600;\">注意：更新游戏会导致旧版存档无法使用，并且可能需要重新设置画面选项</span></p></body></html>"))
        self.pushButton.setText(_translate("MainWindow", "点击更新"))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.tab), _translate("MainWindow", "更新游戏"))
        self.label_4.setText(_translate("MainWindow", "<html><head/><body><p>您还不是内测成员或未认证内测成员</p></body></html>"))
        self.label_3.setText(_translate("MainWindow", "<html><head/><body><p>请输入您的内测认证码：</p></body></html>"))
        self.label_14.setText(_translate("MainWindow", "内测码仅供内测玩家使用。若有意参与内测请先加入联机群，内测申请条件：\n"
"1，cpu配置高、网络通畅稳定；\n"
"2，已加入联机群3个月以上且联机活跃；\n"
"3，与群友相处融洽、语气平和不抬杠；\n"
"4，加入内测后能够按要求完成测试和制作协助任务；\n"
"5，若具备MOD制作相关技能，可以放宽条件。(请注意，技能是指模型、地图、复杂图片制作等，设计剧情、单位等不算具备技能，制作组不需要设计)"))
        self.pushButton_2.setText(_translate("MainWindow", "认证"))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.tab_2), _translate("MainWindow", "内测认证"))
        self.label_9.setText(_translate("MainWindow", "<html><head/><body><p>您现在为正式服版本1.7.0.3</p></body></html>"))
        self.pushButton_4.setText(_translate("MainWindow", "版本切换"))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.tab_4), _translate("MainWindow", "版本切换"))
        self.label_11.setText(_translate("MainWindow", "您的启动器版本为1.18"))
        self.label_12.setText(_translate("MainWindow", "<html><head/><body><p>下载时如长时间卡条或者下载失败，请<span style=\" color:#ff0000;\">重启启动器</span>重新下载，如果多次重新下载依然失败，请更换网络（比如手机热点）尝试。</p></body></html>"))
        self.label_13.setText(_translate("MainWindow", "正在下载"))
        self.pushButton_5.setText(_translate("MainWindow", "点击更新"))
        self.tabWidget.setTabText(
            self.tabWidget.indexOf(self.tab_5),
            _translate("MainWindow", "更新启动器"))
        self._init_responsive_contract()

    def _init_responsive_contract(self):
        self._responsive_pages = (
            self.tab_3, self.tab, self.tab_2, self.tab_4, self.tab_5)
        self._metric_labels = {
            16: (self.label_6, self.label, self.label_4,
                 self.label_9, self.label_11),
            12: (self.label_7, self.label_8, self.label_2,
                 self.label_5, self.label_3, self.label_14,
                self.label_12, self.switch_file_label),
            11: (self.label_10, self.label_13),
        }
        self._metric_inputs = (self.lineEdit_3, self.lineEdit_2, self.lineEdit)
        for label in self._metric_labels[16]:
            label.setMinimumWidth(0)
            label.setMaximumWidth(16777215)
            label.setSizePolicy(QtWidgets.QSizePolicy.Expanding,
                                QtWidgets.QSizePolicy.Preferred)
            label.setWordWrap(True)
            label.setAlignment(QtCore.Qt.AlignCenter)
            label.setStyleSheet(label.styleSheet() + '\nbackground-color: transparent;')
        self._metric_progress = (
            self.progressBar_2, self.progressBar, self.progressBar_3,
            self.switch_progress_bar)
        self._metric_buttons = (
            self.pushButton_3, self.pushButton, self.pushButton_2,
            self.pushButton_4, self.pushButton_5)
        if hasattr(self, 'pushButton_import_old'):
            self._metric_buttons += (self.pushButton_import_old,)
            self._metric_labels[12] += (self.label_import_old,)
        self._layout_baselines = {}
        self.set_embedded_mode(True)

    def _apply_layout_metrics(self, metrics):
        for page in self._responsive_pages:
            apply_layout_metrics(page, metrics, self._layout_baselines)

    def set_embedded_mode(self, enabled=True):
        self._embedded_mode = bool(enabled)
        if not self._embedded_mode:
            return
        for label in (self.label_8, self.label_5):
            label.setMinimumWidth(0)
            label.setWordWrap(True)
            label.setSizePolicy(QtWidgets.QSizePolicy.Ignored,
                                QtWidgets.QSizePolicy.Preferred)
        # Keep the download and install progress rows width-consistent. The
        # progress layout must consume the available width before the spacer
        # and action button are measured.
        for layout_name in ('horizontalLayout_14', 'horizontalLayout_10',
                            'horizontalLayout_12'):
            layout = getattr(self, layout_name, None)
            if layout is not None and layout.count() >= 2:
                layout.setStretch(0, 1)
                layout.setStretch(1, 0)
                if layout.count() >= 3:
                    layout.setStretch(2, 0)
        self.tabWidget.setMinimumSize(0, 0)
        self.tabWidget.setMaximumSize(16777215, 16777215)
        self.tabWidget.setSizePolicy(
            QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        self.tabWidget.tabBar().setUsesScrollButtons(True)
        self.tabWidget.tabBar().setExpanding(False)
        for page in getattr(self, '_responsive_pages', ()):
            page.setMinimumSize(0, 0)
            page.setSizePolicy(
                QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)

    @staticmethod
    def _append_metric_style(widget, rule):
        append_metric_stylesheet(widget, 'task-a-metrics', rule)

    def apply_visual_metrics(self, metrics):
        self._theme_metrics = metrics
        self._append_metric_style(
            self.tabWidget,
            tab_rule(metrics, UPDATE_GAME_TAB_BASE_WIDTH))
        apply_tab_bar_height(self.tabWidget, metrics)
        self.label.setMinimumWidth(0)

        for base_size, labels in self._metric_labels.items():
            for label in labels:
                self._append_metric_style(
                    label,
                    '#%s { font-size: %.6fpt; }' % (
                        label.objectName(), metrics.scaled_font(base_size)))
        for line_edit in self._metric_inputs:
            apply_control_metrics(line_edit, metrics, base_height=30,
                                  base_font=11)
        for progress in self._metric_progress:
            base_height = 32 if isinstance(progress, UpdateProgressBar) else 25
            apply_control_metrics(progress, metrics, base_height=base_height,
                                  base_font=10)
            progress.setMinimumWidth(0)
            progress.setSizePolicy(
                QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        for button in self._metric_buttons:
            name = button.objectName()
            apply_control_metrics(
                button, metrics, base_height=40, base_font=13,
                min_width=100,
                style_factory=lambda current, object_name=name: (
                    _settings_button_style(object_name) +
                    '\n#%s { font-size: %.6fpt; padding: %dpx; '
                    'border-radius: %dpx; }' % (
                        object_name, current.scaled_font(13),
                        current.scaled_spacing(5), current.scaled_spacing(15))))
            button.setSizePolicy(QtWidgets.QSizePolicy.Preferred,
                                 QtWidgets.QSizePolicy.Fixed)
            button.setMaximumWidth(max(metrics.scaled_size(120),
                                       button.sizeHint().width()))
        self._apply_layout_metrics(metrics)
        self.tabWidget.updateGeometry()

    def relayout_for_size(self, size):
        self.set_embedded_mode(True)
        self.apply_visual_metrics(
            getattr(self, '_theme_metrics', None) or content_metrics(size, self.tabWidget))
        self.label_6.setMinimumWidth(0)
        for progress in self._metric_progress:
            progress.setMinimumWidth(0)
        for page in self._responsive_pages:
            layout = page.layout()
            if layout is not None:
                layout.invalidate()
                layout.activate()



# ============================================================
# 可嵌入主窗口 tab 的版本（用于内置 tab 页，非独立窗口）
# ============================================================

def _settings_button_style(name):
    """生成与"运行设置"页面一致的按钮样式。"""
    return (
        f"#{name}{{\n"
        '    font: 13pt "微软雅黑";\n'
        "    color: #2f3640;\n"
        "    background-color: #f5f6fa;\n"
        "    border-color: #2f3640;\n"
        "    border-radius: 15px;\n"
        "    border-style: solid;\n"
        "    border-width: 2px;\n"
        "    padding: 5px;\n"
        "}\n"
        f"#{name}::hover{{\n"
        "    color: #FFFFFF;\n"
        "    background-color: #CC0000;\n"
        "    border-color: #2f3640;\n"
        "}\n"
        f"#{name}::pressed, QPushButton::checked{{\n"
        "    color: #FFFFFF;\n"
        "    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #273c75, stop:1 #487eb0);\n"
        "}\n"
        f"#{name}::disabled{{\n"
        "    color: #FFFFFF;\n"
        "    background-color: #dcdde1;\n"
        "    border-color: #dcdde1;\n"
        "}"
    )


class EmbeddedUpdateGameUI(Ui_MainWindow):
    """可嵌入主窗口 tab 的游戏更新 UI 对象。
    包含与原 Ui_MainWindow 相同的所有属性（tabWidget, tab, tab_3 等），
    但不包含窗口级别的组件（centralwidget, 窗口图标等）。
    """

    def __init__(self, parent_widget):
        # --- 直接构建 tabWidget ---
        self.tabWidget = QtWidgets.QTabWidget(parent_widget)
        self.tabWidget.setObjectName("tabWidget_update")
        self.tabWidget.setProperty('responsivePageManaged', True)

        # 应用样式（与原 update_game.ui 一致）
        self.tabWidget.setStyleSheet(
            "#tabWidget_update::pane{ border: none; }"
            f"QTabBar::tab{{ min-width: {UPDATE_GAME_TAB_BASE_WIDTH}px; "
            f"min-height: {UPDATE_GAME_TAB_BASE_HEIGHT}px; }}"
            "QTabBar::tab:selected{ font-size: 18px; }"
        )

        # ========================================
        # tab_3 - 首次下载
        # ========================================
        self.tab_3 = QtWidgets.QWidget()
        self.tab_3.setObjectName("tab_3")
        _l = QtWidgets.QVBoxLayout(self.tab_3)
        _l.setContentsMargins(9, 9, 9, 9)
        _vl6 = QtWidgets.QVBoxLayout()
        _hl12 = QtWidgets.QHBoxLayout()
        self.label_6 = QtWidgets.QLabel(self.tab_3)
        self.label_6.setStyleSheet('font: 16pt "微软雅黑"; color: white;')
        self.label_6.setWordWrap(True)  # 安装说明文字较长，保留自动换行
        self.label_6.setMinimumWidth(0)
        self.label_6.setObjectName("label_6")
        _hl12.addWidget(self.label_6)
        _vl6.addLayout(_hl12)
        _hl13 = QtWidgets.QHBoxLayout()
        _hl13.addItem(
            QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))
        self.label_7 = QtWidgets.QLabel(self.tab_3)
        self.label_7.setStyleSheet('font: 12pt "微软雅黑"; color: rgb(255, 255, 255);')
        self.label_7.setObjectName("label_7")
        _hl13.addWidget(self.label_7)
        self.lineEdit_3 = QtWidgets.QLineEdit(self.tab_3)
        self.lineEdit_3.setMinimumSize(QtCore.QSize(0, 30))
        self.lineEdit_3.setStyleSheet('color: rgb(255, 255, 255);')
        self.lineEdit_3.setObjectName("lineEdit_3")
        _hl13.addWidget(self.lineEdit_3)
        _hl13.addItem(
            QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))
        _vl6.addLayout(_hl13)
        _vl6.addItem(
            QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))
        _vl6.addItem(
            QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))
        _hl14 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_14 = _hl14
        _vl5 = QtWidgets.QVBoxLayout()
        self.label_8 = QtWidgets.QLabel(self.tab_3)
        self.label_8.setStyleSheet('font: 12pt "微软雅黑"; color: rgb(94, 94, 94);')
        self.label_8.setWordWrap(False)
        self.label_8.setObjectName("label_8")
        _vl5.addWidget(self.label_8)
        self.progressBar_2 = UpdateProgressBar(self.tab_3)
        self.progressBar_2.setMinimumSize(QtCore.QSize(300, 32))
        self.progressBar_2.setProperty("value", 0)
        self.progressBar_2.setObjectName("progressBar_2")
        _vl5.addWidget(self.progressBar_2)
        _vl5.addItem(
            QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))
        _hl14.addLayout(_vl5)
        _hl14.addItem(
            QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))
        self.pushButton_3 = QtWidgets.QPushButton(self.tab_3)
        self.pushButton_3.setMinimumSize(QtCore.QSize(120, 40))
        self.pushButton_3.setStyleSheet(_settings_button_style('pushButton_3'))
        self.pushButton_3.setObjectName("pushButton_3")
        _hl14.addWidget(self.pushButton_3)
        _vl6.addLayout(_hl14)
        _hl15 = QtWidgets.QHBoxLayout()
        self.label_import_old = QtWidgets.QLabel(self.tab_3)
        self.label_import_old.setStyleSheet('font: 12pt "微软雅黑"; color: white; background-color: transparent;')
        self.label_import_old.setWordWrap(True)
        self.label_import_old.setObjectName("label_import_old")
        self.label_import_old.setText("电脑上有旧启动器？可直接导入个人资料、设置、游戏文件和存档，不必重新下载。")
        _hl15.addWidget(self.label_import_old, 1)
        self.pushButton_import_old = QtWidgets.QPushButton("导入旧数据", self.tab_3)
        self.pushButton_import_old.setMinimumSize(QtCore.QSize(120, 40))
        self.pushButton_import_old.setStyleSheet(_settings_button_style('pushButton_import_old'))
        self.pushButton_import_old.setObjectName("pushButton_import_old")
        _hl15.addWidget(self.pushButton_import_old)
        _vl6.addLayout(_hl15)
        _l.addStretch(1)
        _l.addLayout(_vl6)
        _l.addStretch(1)
        self.tabWidget.addTab(self.tab_3, "首次下载")

        # ========================================
        # tab - 更新游戏
        # ========================================
        self.tab = QtWidgets.QWidget()
        self.tab.setObjectName("tab")
        _l2 = QtWidgets.QVBoxLayout(self.tab)
        _l2.setContentsMargins(9, 9, 9, 9)
        _vl4 = QtWidgets.QVBoxLayout()
        _hl8 = QtWidgets.QHBoxLayout()
        self.label = QtWidgets.QLabel(self.tab)
        self.label.setStyleSheet(
            'font: 16pt "微软雅黑"; color: white; background-color: transparent;')
        self.label.setAlignment(QtCore.Qt.AlignCenter)
        self.label.setWordWrap(True)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        self.label.setSizePolicy(sizePolicy)
        self.label.setMinimumWidth(0)
        self.label.setObjectName("label")
        _hl8.addWidget(self.label)
        _vl4.addLayout(_hl8)
        _hl9 = QtWidgets.QHBoxLayout()
        _hl9.addItem(
            QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))
        self.label_2 = QtWidgets.QLabel(self.tab)
        self.label_2.setStyleSheet('font: 12pt "微软雅黑"; color: rgb(255, 0, 0);')
        self.label_2.setObjectName("label_2")
        _hl9.addWidget(self.label_2)
        self.lineEdit_2 = QtWidgets.QLineEdit(self.tab)
        self.lineEdit_2.setMinimumSize(QtCore.QSize(0, 30))
        self.lineEdit_2.setStyleSheet('color: rgb(255, 255, 255);')
        self.lineEdit_2.setObjectName("lineEdit_2")
        _hl9.addWidget(self.lineEdit_2)
        _hl9.addItem(
            QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))
        _vl4.addLayout(_hl9)
        _vl4.addItem(
            QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))
        _vl4.addItem(
            QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))
        _hl10 = QtWidgets.QHBoxLayout()
        self.horizontalLayout_10 = _hl10
        _vl3 = QtWidgets.QVBoxLayout()
        self.label_5 = QtWidgets.QLabel(self.tab)
        self.label_5.setStyleSheet('font: 12pt "微软雅黑"; color: rgb(94, 94, 94);')
        self.label_5.setWordWrap(False)
        self.label_5.setObjectName("label_5")
        _vl3.addWidget(self.label_5)
        self.progressBar = UpdateProgressBar(self.tab)
        self.progressBar.setMinimumSize(QtCore.QSize(300, 32))
        self.progressBar.setProperty("value", 0)
        self.progressBar.setObjectName("progressBar")
        _vl3.addWidget(self.progressBar)
        self.label_10 = QtWidgets.QLabel(self.tab)
        self.label_10.setStyleSheet('font: 11pt "微软雅黑"; color: rgb(255,0,0);')
        self.label_10.setWordWrap(False)
        self.label_10.setObjectName("label_10")
        _vl3.addWidget(self.label_10)
        _hl10.addLayout(_vl3)
        _hl10.addItem(
            QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))
        self.pushButton = QtWidgets.QPushButton(self.tab)
        self.pushButton.setMinimumSize(QtCore.QSize(120, 40))
        self.pushButton.setStyleSheet(_settings_button_style('pushButton'))
        self.pushButton.setObjectName("pushButton")
        _hl10.addWidget(self.pushButton)
        _vl4.addLayout(_hl10)
        _l2.addStretch(1)
        _l2.addLayout(_vl4)
        _l2.addStretch(1)
        self.tabWidget.addTab(self.tab, "更新游戏")

        # ========================================
        # tab_2 - 内测认证
        # ========================================
        self.tab_2 = QtWidgets.QWidget()
        self.tab_2.setObjectName("tab_2")
        _l3 = QtWidgets.QVBoxLayout(self.tab_2)
        _l3.setContentsMargins(9, 9, 9, 9)
        _vl2 = QtWidgets.QVBoxLayout()
        _hl4 = QtWidgets.QHBoxLayout()
        self.label_4 = QtWidgets.QLabel(self.tab_2)
        self.label_4.setStyleSheet('font: 16pt "微软雅黑"; color: white;')
        self.label_4.setObjectName("label_4")
        _hl4.addWidget(self.label_4)
        _vl2.addLayout(_hl4)
        _vl2.addItem(
            QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))
        _hl5 = QtWidgets.QHBoxLayout()
        _hl5.addItem(
            QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))
        self.label_3 = QtWidgets.QLabel(self.tab_2)
        self.label_3.setStyleSheet('font: 12pt "微软雅黑"; color: rgb(255, 0, 0);')
        self.label_3.setObjectName("label_3")
        _hl5.addWidget(self.label_3)
        self.lineEdit = QtWidgets.QLineEdit(self.tab_2)
        self.lineEdit.setMinimumSize(QtCore.QSize(0, 30))
        self.lineEdit.setStyleSheet('color: rgb(255, 255, 255);')
        self.lineEdit.setObjectName("lineEdit")
        _hl5.addWidget(self.lineEdit)
        _hl5.addItem(
            QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))
        _vl2.addLayout(_hl5)
        _hl6 = QtWidgets.QHBoxLayout()
        self.label_14 = QtWidgets.QLabel(self.tab_2)
        self.label_14.setStyleSheet('font: 12pt "微软雅黑"; color: white;')
        self.label_14.setWordWrap(True)  # 内测条件说明文字较长，保留自动换行
        self.label_14.setObjectName("label_14")
        _hl6.addWidget(self.label_14)
        _hl6.addItem(
            QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))
        self.pushButton_2 = QtWidgets.QPushButton(self.tab_2)
        self.pushButton_2.setMinimumSize(QtCore.QSize(120, 40))
        self.pushButton_2.setStyleSheet(_settings_button_style('pushButton_2'))
        self.pushButton_2.setObjectName("pushButton_2")
        _hl6.addWidget(self.pushButton_2)
        _vl2.addLayout(_hl6)
        _l3.addStretch(1)
        _l3.addLayout(_vl2)
        _l3.addStretch(1)
        self.tabWidget.addTab(self.tab_2, "内测认证")

        # ========================================
        # tab_4 - 版本切换
        # ========================================
        self.tab_4 = QtWidgets.QWidget()
        self.tab_4.setObjectName("tab_4")
        _l4 = QtWidgets.QVBoxLayout(self.tab_4)
        _l4.setContentsMargins(9, 9, 9, 9)
        _vl = QtWidgets.QVBoxLayout()
        _hl = QtWidgets.QHBoxLayout()
        self.label_9 = QtWidgets.QLabel(self.tab_4)
        self.label_9.setStyleSheet('font: 16pt "微软雅黑"; color: white;')
        self.label_9.setObjectName("label_9")
        _hl.addWidget(self.label_9)
        _vl.addLayout(_hl)
        self.switch_file_label = QtWidgets.QLabel(self.tab_4)
        self.switch_file_label.setTextFormat(QtCore.Qt.PlainText)
        self.switch_file_label.setWordWrap(True)
        self.switch_file_label.setStyleSheet(self.label_8.styleSheet())
        self.switch_file_label.setText('等待切换版本')
        self.switch_progress_bar = UpdateProgressBar(self.tab_4)
        self.switch_progress_bar.setMinimumSize(QtCore.QSize(300, 32))
        self.switch_progress_bar.setValue(0)
        self.switch_file_label.hide()
        self.switch_progress_bar.hide()
        _hl2 = QtWidgets.QHBoxLayout()
        _switch_progress = QtWidgets.QVBoxLayout()
        _switch_progress.addWidget(self.switch_file_label)
        _switch_progress.addWidget(self.switch_progress_bar)
        _hl2.addLayout(_switch_progress, 1)
        _hl2.addItem(
            QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))
        self.pushButton_4 = QtWidgets.QPushButton(self.tab_4)
        self.pushButton_4.setMinimumSize(QtCore.QSize(120, 40))
        self.pushButton_4.setStyleSheet(_settings_button_style('pushButton_4'))
        self.pushButton_4.setObjectName("pushButton_4")
        _hl2.addWidget(self.pushButton_4)
        _vl.addLayout(_hl2)
        _l4.addStretch(1)
        _l4.addLayout(_vl)
        _l4.addStretch(1)
        self.tabWidget.addTab(self.tab_4, "版本切换")

        # ========================================
        # tab_5 - 更新启动器
        # ========================================
        self.tab_5 = QtWidgets.QWidget()
        self.tab_5.setObjectName("tab_5")
        _l5 = QtWidgets.QVBoxLayout(self.tab_5)
        _l5.setContentsMargins(9, 9, 9, 9)
        _vl11 = QtWidgets.QVBoxLayout()
        _hl7 = QtWidgets.QHBoxLayout()
        self.label_11 = QtWidgets.QLabel(self.tab_5)
        self.label_11.setStyleSheet('font: 16pt "微软雅黑"; color: white;')
        self.label_11.setObjectName("label_11")
        _hl7.addWidget(self.label_11)
        _vl11.addLayout(_hl7)
        _hl19 = QtWidgets.QHBoxLayout()
        _vl12 = QtWidgets.QVBoxLayout()
        _vl12.addItem(
            QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))
        self.label_12 = QtWidgets.QLabel(self.tab_5)
        self.label_12.setStyleSheet('font: 12pt "微软雅黑"; color: rgb(94, 94, 94);')
        self.label_12.setWordWrap(False)
        self.label_12.setObjectName("label_12")
        _vl12.addWidget(self.label_12)
        self.progressBar_3 = QtWidgets.QProgressBar(self.tab_5)
        self.progressBar_3.setMinimumSize(QtCore.QSize(300, 25))
        self.progressBar_3.setProperty("value", 0)
        self.progressBar_3.setObjectName("progressBar_3")
        _vl12.addWidget(self.progressBar_3)
        self.label_13 = QtWidgets.QLabel(self.tab_5)
        self.label_13.setStyleSheet('font: 11pt "微软雅黑"; color: rgb(94, 94, 94);')
        self.label_13.setWordWrap(True)
        self.label_13.setObjectName("label_13")
        self.label_13.hide()
        _vl12.addWidget(self.label_13)
        _vl12.addItem(
            QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))
        _hl19.addLayout(_vl12)
        _hl19.addItem(
            QtWidgets.QSpacerItem(40, 20, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum))
        self.pushButton_5 = QtWidgets.QPushButton(self.tab_5)
        self.pushButton_5.setMinimumSize(QtCore.QSize(120, 40))
        self.pushButton_5.setStyleSheet(_settings_button_style('pushButton_5'))
        self.pushButton_5.setObjectName("pushButton_5")
        _hl19.addWidget(self.pushButton_5)
        _vl11.addLayout(_hl19)
        _l5.addStretch(1)
        _l5.addLayout(_vl11)
        _l5.addStretch(1)
        self.tabWidget.addTab(self.tab_5, "更新启动器")

        # 设置 Tab 文本
        _translate = QtCore.QCoreApplication.translate
        self.label_6.setText(_translate("MainWindow",
            '<html><head/><body><p align="center">请阅读【右侧】菜单"游戏说明"中的"安装说明"部分，获得首次安装密码</p>'
            '<p align="center"><span style=" font-size:14pt; font-weight:600; color:#ffff00;">请自己找密码，不要在群里问密码！作者没时间当客服，有问题请读说明！ </span></p></body></html>'))
        self.label_7.setText(_translate("MainWindow", '<html><head/><body><p>请输入密码：</p></body></html>'))
        self.label_8.setText(_translate(
            "MainWindow",
            '<html><head/><body><p>下载时如长时间卡条或者下载失败，请<font color=red>重启启动器</font>重新下载，如果多次重新下载依然失败，请更换网络（比如手机热点）尝试。</p></body></html>'))
        self.pushButton_3.setText(_translate("MainWindow", "点击下载"))
        self.label.setText(_translate("MainWindow",
            '<html><head/><body><p align="center">您的版本落后于最新版本1.6.5.1，请及时更新。（当前版本1.6.5.0）</p></body></html>'))
        self.label_2.setText(_translate("MainWindow", '<html><head/><body><p>请输入您所在的世界战火群号：</p></body></html>'))
        self.label_5.setText(_translate("MainWindow",
            '<html><head/><body><p>下载时如长时间卡条或者下载失败，请<span style=" color:#ff0000;">重启启动器</span>重新下载，如果多次重新下载依然失败，请更换网络（比如手机热点）尝试。</p></body></html>'))
        self.label_10.setText(_translate("MainWindow",
            '<html><head/><body><p><span style=" font-weight:600;">注意：更新游戏会导致旧版存档无法使用，并且可能需要重新设置画面选项</span></p></body></html>'))
        self.pushButton.setText(_translate("MainWindow", "点击更新"))
        self.label_4.setText(_translate("MainWindow", '<html><head/><body><p>您还不是内测成员或未认证内测成员</p></body></html>'))
        self.label_3.setText(_translate("MainWindow", '<html><head/><body><p>请输入您的内测认证码：</p></body></html>'))
        self.label_14.setText(_translate("MainWindow",
            '内测码仅供内测玩家使用。若有意参与内测请先加入联机群，内测申请条件：\n'
            '1，cpu配置高、网络通畅稳定；\n'
            '2，已加入联机群3个月以上且联机活跃；\n'
            '3，与群友相处融洽、语气平和不抬杠；\n'
            '4，加入内测后能够按要求完成测试和制作协助任务；\n'
            '5，若具备MOD制作相关技能，可以放宽条件。(请注意，技能是指模型、地图、复杂图片制作等，设计剧情、单位等不算具备技能，制作组不需要设计)'))
        self.pushButton_2.setText(_translate("MainWindow", "认证"))
        self.label_9.setText(_translate("MainWindow", '<html><head/><body><p>您现在为正式服版本1.7.0.3</p></body></html>'))
        self.pushButton_4.setText(_translate("MainWindow", "版本切换"))
        self.label_11.setText(_translate("MainWindow", "您的启动器版本为1.18"))
        self.label_12.setText(_translate("MainWindow",
            '<html><head/><body><p>下载时如长时间卡条或者下载失败，请<span style=" color:#ff0000;">重启启动器</span>重新下载，如果多次重新下载依然失败，请更换网络（比如手机热点）尝试。</p></body></html>'))
        self.label_13.setText(_translate("MainWindow", "正在下载"))
        self.pushButton_5.setText(_translate("MainWindow", "点击更新"))

        self._init_responsive_contract()


def create_embeddable_widget(parent=None):
    """创建一个可嵌入主窗口 tab 的游戏更新 widget。

    Returns:
        (widget, ui): 外部容器 widget 和 EmbeddedUpdateGameUI 对象。
        widget 可直接通过 tabWidget.addTab 加入主窗口。
    """
    container = QtWidgets.QWidget(parent)
    container.setObjectName("game_update_container")
    layout = QtWidgets.QVBoxLayout(container)

    ui = EmbeddedUpdateGameUI(container)
    layout.addWidget(ui.tabWidget)
    return container, ui
