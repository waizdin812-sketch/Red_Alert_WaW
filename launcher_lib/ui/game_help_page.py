# -*- coding: utf-8 -*-
"""Lazy factory for the heavy Game Help page extracted from demo128.py."""
import re

from PyQt5 import QtCore, QtGui, QtWidgets
from launcher_lib.core.config import GAME_HELP_TAB_BASE_WIDTH, GAME_HELP_TAB_BASE_HEIGHT
from launcher_lib.ui.page_contract import ResponsivePage
from launcher_lib.ui.content_page_metrics import (
    apply_layout_metrics, apply_tab_bar_height, content_metrics, tab_rule,
)


class GameHelpPage(ResponsivePage):
    """Responsive owner for the lazily built help tab and rich text."""

    def __init__(self, ui):
        self._ui = ui
        self._html_baselines = {}
        self._layout_baselines = {}
        super().__init__()

    @staticmethod
    def _metric_style(widget, rule):
        marker = '/* task-a-help-metrics */'
        current = widget.styleSheet() or ''
        base = widget.property('taskAHelpBaseStyle')
        if base is None or marker not in current:
            base = current
            widget.setProperty('taskAHelpBaseStyle', base)
        widget.setStyleSheet(base + '\n' + marker + '\n' + rule)

    def _scale_html(self, browser, factor):
        base = self._html_baselines.get(browser)
        if base is None:
            base = browser.toHtml()
            self._html_baselines[browser] = base
        pattern = re.compile(
            r'(?i)(font-size\s*:\s*)([0-9]+(?:\.[0-9]+)?)(\s*pt)')
        scaled = pattern.sub(
            lambda match: '%s%.6f%s' % (
                match.group(1), float(match.group(2)) * factor,
                match.group(3)),
            base)
        pixel_pattern = re.compile(
            r'(?i)((?:margin-(?:top|bottom|left|right)|text-indent)\s*:\s*)'
            r'([0-9]+(?:\.[0-9]+)?)(px)')
        scaled = pixel_pattern.sub(
            lambda match: '%s%.6f%s' % (
                match.group(1), float(match.group(2)) * factor,
                match.group(3)),
            scaled)
        if scaled != browser.toHtml():
            browser.setHtml(scaled)

    def apply_visual_metrics(self, metrics):
        super().apply_visual_metrics(metrics)
        ui = self._ui
        tab = getattr(ui, 'tabWidget_3', None)
        if tab is None:
            return
        tab.tabBar().setUsesScrollButtons(True)
        tab.tabBar().setExpanding(False)
        for browser in (ui.textBrowser_11, ui.textBrowser_13):
            font = browser.font()
            font.setPointSizeF(metrics.scaled_font(9))
            browser.setFont(font)
            self._scale_html(browser, metrics.scale.scale_factor)
        self._metric_style(tab, tab_rule(metrics, GAME_HELP_TAB_BASE_WIDTH))
        apply_tab_bar_height(tab, metrics)
        apply_layout_metrics(self, metrics, self._layout_baselines)

    def relayout_for_size(self, size):
        super().relayout_for_size(size)
        self.setMinimumSize(0, 0)
        self._ui.tabWidget_3.setMinimumSize(0, 0)
        metrics = self.visual_metrics or content_metrics(size, self)
        self.apply_visual_metrics(metrics)


def build_game_help_page(ui, MainWindow):
    """Build the complete page and expose generated widgets on ``ui``."""
    ui.tab_3 = GameHelpPage(ui)
    ui.tab_3.setStyleSheet("background-color: rgb(85, 0, 0);")
    ui.tab_3.setObjectName("tab_3")
    ui.horizontalLayout_15 = QtWidgets.QHBoxLayout(ui.tab_3)
    ui.horizontalLayout_15.setObjectName("horizontalLayout_15")
    ui.tabWidget_3 = QtWidgets.QTabWidget(ui.tab_3)
    sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
    sizePolicy.setHorizontalStretch(0)
    sizePolicy.setVerticalStretch(0)
    sizePolicy.setHeightForWidth(ui.tabWidget_3.sizePolicy().hasHeightForWidth())
    ui.tabWidget_3.setSizePolicy(sizePolicy)
    ui.tabWidget_3.setMaximumSize(QtCore.QSize(16777215, 16777215))
    ui.tabWidget_3.setCursor(QtGui.QCursor(QtCore.Qt.ArrowCursor))
    ui.tabWidget_3.setStyleSheet("#tabWidget_3::pane{\n"
"    border: none;\n"
"}\n"
"QTabBar::tab{\n"
"    font: 12pt \"微软雅黑\";\n"
f"    min-width: {GAME_HELP_TAB_BASE_WIDTH}px;\n"
f"    min-height: {GAME_HELP_TAB_BASE_HEIGHT}px;\n"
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
f"    min-height: {GAME_HELP_TAB_BASE_HEIGHT}px;\n"
"    border: 2px solid rgb(133, 143, 149);\n"
"    background-color: rgb(33, 17, 19);\n"
"    color: red;\n"
"}\n"
"QTabBar::tab_8:selected{\n"
"    font: 1pt \"微软雅黑\";\n"
"    background-color: rgb(133, 17, 19);\n"
"    border-bottom: 2px solid rgb(133, 143, 149);\n"
"}")
    ui.tabWidget_3.setDocumentMode(False)
    ui.tabWidget_3.setTabsClosable(False)
    ui.tabWidget_3.setMovable(False)
    ui.tabWidget_3.setTabBarAutoHide(False)
    ui.tabWidget_3.setObjectName("tabWidget_3")
    ui.tab_21 = QtWidgets.QWidget()
    ui.tab_21.setObjectName("tab_21")
    ui.horizontalLayout_12 = QtWidgets.QHBoxLayout(ui.tab_21)
    ui.horizontalLayout_12.setObjectName("horizontalLayout_12")
    ui.textBrowser_11 = QtWidgets.QTextBrowser(ui.tab_21)
    sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
    sizePolicy.setHorizontalStretch(0)
    sizePolicy.setVerticalStretch(0)
    sizePolicy.setHeightForWidth(ui.textBrowser_11.sizePolicy().hasHeightForWidth())
    ui.textBrowser_11.setSizePolicy(sizePolicy)
    ui.textBrowser_11.setMouseTracking(False)
    ui.textBrowser_11.setTabletTracking(False)
    ui.textBrowser_11.setStyleSheet("background-color: rgb(85, 0, 0);\n"
"alternate-background-color: rgb(85, 255, 0);")
    ui.textBrowser_11.setOverwriteMode(False)
    ui.textBrowser_11.setCursorWidth(1)
    ui.textBrowser_11.setObjectName("textBrowser_11")
    ui.horizontalLayout_12.addWidget(ui.textBrowser_11)
    ui.tabWidget_3.addTab(ui.tab_21, "")
    ui.tab_23 = QtWidgets.QWidget()
    ui.tab_23.setObjectName("tab_23")
    ui.horizontalLayout_13 = QtWidgets.QHBoxLayout(ui.tab_23)
    ui.horizontalLayout_13.setObjectName("horizontalLayout_13")
    ui.textBrowser_13 = QtWidgets.QTextBrowser(ui.tab_23)
    sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
    sizePolicy.setHorizontalStretch(0)
    sizePolicy.setVerticalStretch(0)
    sizePolicy.setHeightForWidth(ui.textBrowser_13.sizePolicy().hasHeightForWidth())
    ui.textBrowser_13.setSizePolicy(sizePolicy)
    ui.textBrowser_13.setSizeIncrement(QtCore.QSize(0, 0))
    ui.textBrowser_13.setStyleSheet("background-color: rgb(85, 0, 0);")
    ui.textBrowser_13.setFrameShadow(QtWidgets.QFrame.Sunken)
    ui.textBrowser_13.setObjectName("textBrowser_13")
    ui.horizontalLayout_13.addWidget(ui.textBrowser_13)
    ui.tabWidget_3.addTab(ui.tab_23, "")
    ui.horizontalLayout_15.addWidget(ui.tabWidget_3)
    _translate = QtCore.QCoreApplication.translate
    ui.textBrowser_11.setHtml(_translate("MainWindow", "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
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
"<p align=\"justify\" style=\" margin-top:0px; margin-bottom:0px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; text-decoration: underline; color:#c00000;\">运行游戏请打开“StartGame.exe”，不要运行“YURI.exe”或者“Ra2md.exe”！</span><span style=\" font-size:16pt;\"> </span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">第一次运行启动器需要在线“首次安装”。</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; font-weight:600; color:#ffffff;\">首次安装密码</span><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">见本文，继续往下认真读可以看到。</span></p>\n"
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
    ui.tabWidget_3.setTabText(ui.tabWidget_3.indexOf(ui.tab_21), _translate("MainWindow", "安装说明"))
    ui.textBrowser_13.setHtml(_translate("MainWindow", "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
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
"<p align=\"justify\" style=\" margin-top:24px; margin-bottom:24px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px; line-height:175%;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">    本mod设计灵感主要来源于《红色警戒》系列游戏、《帝国时代》系列游戏、《钢铁雄心》系列游戏、以及真实历史梗、NPatch说明书、根据素材发挥等等。本mod模型素材约70%为公共素材，主要来自网站Project Perfect Mod红警专区、MadHQ\'s Graveyard素材站、红警DIY论坛、素材原作者直接分享；约30%为自制或定制的私有素材，玩家不可擅自使用或公开分享，本mod作者和素材作者有权追究任何未经授权的使用行为。关于命名，此mod设计了以红色警戒世界观为基础的全面第三次世界大战，因而命名“世界战火”，使用了《使命召唤5》的英文名称World at War。</span></p>\n"
"<p align=\"justify\" style=\" margin-top:24px; margin-bottom:24px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; line-height:175%;\"><span style=\" font-size:24pt; font-weight:600; color:#ffffff;\">  游戏背景</span></p>\n"
"<p align=\"justify\" style=\" margin-top:24px; margin-bottom:24px; margin-left:50px; margin-right:50px; -qt-block-indent:0; text-indent:0px; line-height:175%;\"><span style=\" font-family:\'微软雅黑\'; font-size:16pt; color:#ffffff;\">    在《红色警戒1》的盟军战役线中，爱因斯坦为了避免第二次世界大战的悲剧，秘密研发了时间机器，回到过去刺杀了希特勒。却导致苏联的势力急剧膨胀，发动了侵略战争，第二次世界大战还是爆发了。在盟军将士的努力下，苏联被击败，美国总统杜根扶持了诺曼诺夫成为苏联的新总理，企图通过傀儡政权实现美国的世界霸权。故事进展到《红色警戒2》，诺曼诺夫不甘心只做一个傀儡领袖，在世界多国，甚至美国的邻国墨西哥都发展了军事力量，后在尤里的心灵科技帮助下，对以美国为首的盟军阵营发动了袭击。与此同时，尤里也有着属于自己的野心，在苏美两阵营战争的夹缝中，秘密发展了一支心灵军团，妄图操控整个地球，实现绝对统治。本mod在上述时间线基础上，设计了20多个虚拟国家或联盟，组成了更为庞大的苏美两阵营以及更为丰富的尤里秘密军团。新国家与联盟，是基于《红色警戒2》世界观发挥个人想象力而来，无关政治立场。</span></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:24px; margin-bottom:24px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; line-height:175%; font-family:\'rubik\'; font-size:16pt; color:#ffffff;\"><br /></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:24px; margin-bottom:24px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; line-height:175%; font-family:\'rubik\'; font-size:16pt; color:#ffffff;\"><br /></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:24px; margin-bottom:24px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; line-height:175%; font-family:\'rubik\'; font-size:16pt; color:#ffffff;\"><br /></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:24px; margin-bottom:24px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; line-height:175%; font-family:\'rubik\'; font-size:16pt; color:#ffffff;\"><br /></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:24px; margin-bottom:24px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; line-height:175%; font-family:\'rubik\'; font-size:16pt; color:#ffffff;\"><br /></p>\n"
"<p align=\"justify\" style=\"-qt-paragraph-type:empty; margin-top:24px; margin-bottom:24px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; line-height:175%; font-family:\'rubik\'; font-size:16pt; color:#ffffff;\"><br /></p></body></html>"))
    ui.tabWidget_3.setTabText(ui.tabWidget_3.indexOf(ui.tab_23), _translate("MainWindow", "详细介绍"))
    ui.tabWidget_3.setCurrentIndex(0)
    return ui.tab_3
