# -*- coding: utf-8 -*-
"""阵营/国家信息系统 Mixin

包含国家按钮、国家信息加载、单位展示、视频教程等功能。
"""
from launcher_lib.utils.bundled_assets import artwork_path
from launcher_lib.core.config import COUNTRY_FLAG_NAMES
from launcher_lib.core.today_challenge import canonical_country_name
import os
import json
import random
import datetime
import logging
import time

from PyQt5 import QtCore, QtWidgets, QtGui
try:
    from PyQt5 import QtMultimedia
except ImportError:
    QtMultimedia = None
from PyQt5.QtCore import QUrl
from webbrowser import open as webopen
from launcher_lib.core.logger import log_info, log_error, log_warning

_translate = QtCore.QCoreApplication.translate
SCALE_FACTOR = 1


class CountryMixin:
    """阵营/国家信息系统相关方法的 Mixin"""

    def _ensure_today_recommendation_loaded(self, source='user'):
        """按需初始化今日推荐；点击入口和首屏后的预加载共用此方法。"""
        if getattr(self, '_today_recommendation_loaded', False):
            return True
        if getattr(self, '_today_recommendation_loading', False):
            return False
        # The first-paint preload can race with media-player construction.
        # Retry after the player has been initialized instead of losing the
        # autoplay request permanently.
        if not hasattr(self, 'player') or not hasattr(self, 'playerlist'):
            QtCore.QTimer.singleShot(
                300, lambda: self._ensure_today_recommendation_loaded(source='retry'))
            return False

        self._today_recommendation_loading = True
        started_at = time.perf_counter()
        log_info(
            f'[country_mixin.py] CountryMixin._ensure_today_recommendation_loaded: '
            f'开始加载，source={source}',
            force=True,
        )
        try:
            self.init_today_country()
            self._today_recommendation_loaded = True
            elapsed = time.perf_counter() - started_at
            if hasattr(self, '_timings'):
                self._timings['post_show_today_recommendation'] = elapsed
            log_info(
                f'[country_mixin.py] 今日推荐加载完成，source={source}，耗时={elapsed:.3f}s',
                force=True,
            )
            return True
        except Exception as exc:
            # 不设置 loaded，允许用户下次点击时重试。
            log_error(
                f'[country_mixin.py] 今日推荐加载失败，source={source} - {exc}'
            )
            logging.exception('今日推荐加载失败')
            return False
        finally:
            self._today_recommendation_loading = False

    def disable_side_main_page(self):
        self.ui.tabWidget.setCurrentIndex(6) # 进入阵营页面

    def cc_link(self, event):
        # 获取单位图标排列起点【第一个单位图标的左上角】
        sx = self.ui.graphicsView_4.x()
        sy = self.ui.graphicsView_4.y()
        sw = 160 # self.ui.graphicsView_4.width()
        sh = 128 # self.ui.graphicsView_4.height()
        for (i, j) in self.current_showing_index:
            self.t1viewlist[i][j].setGeometry(
                    QtCore.QRect(sx + j * sw, sy + i * (sh + 37), sw, sh))

    def mp4_link(self, event):
        x = event.windowPos().x()
        y = event.windowPos().y()
        kk = self.ui.scrollArea_4.verticalScrollBar().value()

        sx = self.ui.graphicsView_9.x()
        sy = self.ui.graphicsView_9.y()
        sw = 358 # self.ui.graphicsView_4.width()
        sh = 300 # self.ui.graphicsView_4.height()

        row = (kk + y - 10 - sy) / sw  # + 0.5
        col = (x - 10 - sx) / sw
        row = int(row)  # 单位所处的行
        col = int(col)  # 单位所处的列
        webopen(self.all_mp4_link[row])

    def unit_show(self, event):
        if self.currnet_country_type == 0:
            color = 'rgb(0, 191, 250)'
        elif self.currnet_country_type == 1:
            color = 'rgb(255, 0, 0)'
        else:
            color = 'rgb(128, 0, 128)'
        x = event.windowPos().x()
        y = event.windowPos().y()
        kk = self.ui.scrollArea_4.verticalScrollBar().value()

        sx = self.ui.graphicsView_4.x()
        sy = self.ui.graphicsView_4.y()
        sw = 160 # self.ui.graphicsView_4.width()
        sh = 128 # self.ui.graphicsView_4.height()

        row = (kk + y - 10 - sy) / (sh + 37)  # + 0.5
        col = (x - 10 - sx) / sw
        T_value = int(row) + 1  # 单位所处的T级别
        index = int(col)  # 当前国家的某T级单位中的第index个

        path = os.path.join(self.paths.country_image_dir, f'{self.current_country}/t{T_value}/')
        all_t_value_unit = os.listdir(path)
        unit_img_path = os.path.join(path, all_t_value_unit[index])
        unit_name = all_t_value_unit[index].split('.')[0]

        try:
            voice = self.unit_dict[self.current_country][unit_name]['voice']
            basic = self.unit_dict[self.current_country][unit_name]['basic']
            official = self.unit_dict[self.current_country][unit_name]['official']
            source = self.unit_dict[self.current_country][unit_name]['source']
        except:
            voice = '这里该有一局帅气的台词'
            basic = '世界战火独有单位'
            official = '官方只出了多功能坦克的介绍'
            source = '作者是谁？'

        unit_big_img_path = os.path.join(
            self.paths.country_image_dir, f'{self.current_country}/t{T_value}_/', unit_name + '.jpg')

        self.ui.label_106.setText(_translate(
            "MainWindow", f"<html><head/><body><p>{unit_name}</p></body></html>"))
        self.ui.label_113.setText(_translate(
            "MainWindow", f"<html><head/><body><p align=\"center\"><span style=\" font-family:\'微软雅黑\'; font-size:{17*SCALE_FACTOR}pt; color:#ffffff;\">{unit_name}</span></p></body></html>"))
        self.ui.label_113.setStyleSheet(f"background-color: {color};")
        self.ui.label_108.setStyleSheet("background-color: rgba(255, 255, 255, 0);\n"
                                        f"border-left: 2px solid {color};\n"
                                        f"border-right: 2px solid {color};\n"
                                        f"border-bottom: 2px solid {color};\n"
                                        "")
        self.ui.label_109.setStyleSheet("background-color: rgba(255, 255, 255, 0);\n"
                                        f"border-left: 2px solid {color};\n"
                                        f"border-right: 2px solid {color};\n"
                                        f"border-bottom: 2px solid {color};\n"
                                        "")
        self.ui.graphicsView_15.setStyleSheet(
            f"border-image: url({unit_big_img_path});")
        self.ui.graphicsView_16.setStyleSheet(
            f"border-image: url({unit_img_path});")
        self.ui.label_105.setText(_translate(
            "MainWindow", f"<html><head/><body><p><span style=\" font-weight:600; font-style:italic; text-decoration: underline; color:#ffff00;\">{voice}</span></p></body></html>"))
        self.ui.label_115.setText(_translate(
            "MainWindow", f"<html><head/><body><p align=\"justify\">{basic}</p></body></html>"))
        self.ui.label_115.setText(_translate(
            "MainWindow", f"<html><head/><body><p align=\"justify\">{official}</p></body></html>"))
        self.ui.label_116.setText(_translate(
            "MainWindow", f"<html><head/><body><p align=\"justify\">{source}</p></body></html>"))

        for pos in self.current_showing_index:
            self.t1viewlist[pos[0]][pos[1]].close()
        # self.ui.groupBox_3.show()
        self._ensure_settings_page_attached()
        self.ui.tabWidget.setCurrentIndex(5)
        # self.ui.scrollArea_4.verticalScrollBar().setValue(0)

    def load_conutry_info(self, name, type):
        log_info(f'[country_mixin.py] CountryMixin.load_conutry_info: 加载国家信息 name={name} type={type}')
        try:
            self._load_conutry_info_impl(name, type)
        except Exception as e:
            log_error(f'[country_mixin.py] load_conutry_info: 加载国家信息异常 - {e}')
            import traceback
            logging.critical(traceback.format_exc())

    def _load_conutry_info_impl(self, name, type):
        self.current_country = name  # 记录目前玩家所在的国家页面
        display_name = canonical_country_name(name, self.country_mapping)
        # Legacy detail resources retain their old keys, not their display names.
        name = COUNTRY_FLAG_NAMES.get(display_name, display_name)
        self.current_country = name
        self.currnet_country_type = type
        if type == 0:
            color = 'rgb(0, 191, 250)'
        elif type == 1:
            color = 'rgb(255, 0, 0)'
        else:
            color = 'rgb(128, 0, 128)'
        # 标题
        self.ui.label_65.setText(_translate(
            "MainWindow", f"<html><head/><body><p>{display_name}</p></body></html>"))
        # 简介
        with open(os.path.join(self.paths.country_image_dir, f'{name}/text.txt'), 'r', encoding='utf-8') as f:
            intro = f.readline().strip('\n')
        self.ui.label_64.setText(_translate(
            "MainWindow", f"<html><head/><body><p>{intro}</p></body></html>"))
        # 国旗上方文字
        self.ui.label_77.setText(_translate(
            "MainWindow", f"<html><head/><body><p align=\"center\"><span style=\" font-size:{17*SCALE_FACTOR}pt; font-family:\'微软雅黑\'; color:#ffffff;\">{display_name}</span></p></body></html>"))
        self.ui.label_77.setStyleSheet(f"background-color: {color};")
        # 国旗
        self.ui.graphicsView_3.setStyleSheet(
            f"border-image: url({artwork_path('flag', display_name + '_large.png').as_posix()});")

        # 军备
        self.ui.label_66.setText(_translate(
            "MainWindow", "<html><head/><body><p align=\"center\">独有军备</p></body></html>"))

        # 获取单位图标排列起点【第一个单位图标的左上角】
        sx = self.ui.graphicsView_4.x()
        sy = self.ui.graphicsView_4.y()
        sw = 160 # self.ui.graphicsView_4.width()
        sh = 128 # self.ui.graphicsView_4.height()

        self.current_showing_index = []
        for i in range(1, 6):
            path = os.path.join(self.paths.country_image_dir, f'{name}/t{i}/')
            img_list = os.listdir(path)
            # t1view = []
            for k in range(len(img_list)):
                if not len(self.t1viewlist[i - 1]) > k:
                    self.t1viewlist[i -
                                    1].append(QtWidgets.QGraphicsView(self.ui.scrollAreaWidgetContents_4))
                self.t1viewlist[i - 1][k].setGeometry(
                    QtCore.QRect(sx + k * sw, sy + (i - 1) * (sh + 37), sw, sh))
                self.t1viewlist[i - 1][k].viewport().setProperty("cursor",
                                                                 QtGui.QCursor(QtCore.Qt.PointingHandCursor))
                self.t1viewlist[i - 1][k].setMouseTracking(True)
                self.t1viewlist[i - 1][k].setStyleSheet(
                    f"border-image: url({path}{img_list[k]});")
                self.t1viewlist[i - 1][k].setObjectName(f"view_{i}{k}")
                self.t1viewlist[i - 1][k].mousePressEvent = self.unit_show
                self.t1viewlist[i - 1][k].show()
                self.current_showing_index.append([i-1, k])

        # 视频教程
        try:
            title = self.unit_dict[self.current_country]['视频教程']['title'].split(
                '$')
            link = self.unit_dict[self.current_country]['视频教程']['link'].split(
                '$')
        except:
            title = ['挑战极限！世界战火1V7困难上将！《红色警戒：世界战火》东欧革命阵线小队联盟困难模式1V7上将。']
            link = [
                'https://www.bilibili.com/video/BV1BZ4y1k7xJ/?spm_id_from=333.999.0.0&vd_source=d02ee4a3d6203bdab42ab33f8bf1f778']
        mp4_file_names = os.listdir(os.path.join(self.paths.country_image_dir, f'{name}/mp4/'))
        mp4_paths = []
        for mfn in mp4_file_names:
            mp4_paths.append(os.path.join(self.paths.country_image_dir, f'{name}/mp4/', mfn))

        self.all_mp4_link = link
        self.ui.graphicsView_9.setStyleSheet(
            f"border-image: url({mp4_paths[0]});")
        self.ui.label_97.setText(_translate(
            "MainWindow", f"<html><head/><body><p>{title[0]}</p></body></html>"))
        if len(mp4_paths) > 1:
            for i in range(1, len(mp4_paths)):
                if i + 1 > len(self.mp4_linkviewlist):
                    self.mp4_linkviewlist.append(
                        QtWidgets.QGraphicsView(self.ui.groupBox))
                    self.mp4_labelviewlist.append(
                        QtWidgets.QLabel(self.ui.groupBox))
                self.mp4_linkviewlist[i].setGeometry(
                    QtCore.QRect(50, 1030 + 350 * i, 351, 231))
                self.mp4_linkviewlist[i].viewport().setProperty(
                    "cursor", QtGui.QCursor(QtCore.Qt.PointingHandCursor))
                self.mp4_linkviewlist[i].setMouseTracking(True)
                self.mp4_linkviewlist[i].setStyleSheet(
                    f"border-image: url({mp4_paths[i]});")
                self.mp4_linkviewlist[i].setObjectName(f"mp4_view_{i}")
                self.mp4_linkviewlist[i].mousePressEvent = self.mp4_link
                self.mp4_linkviewlist[i].show()
                self.mp4_labelviewlist[i].setGeometry(
                    QtCore.QRect(50, 1270 + 350 * i, 351, 101))
                self.mp4_labelviewlist[i].setStyleSheet(f"font: {14*SCALE_FACTOR}pt \"微软雅黑\";\n"
                                                        "color: rgb(255, 255, 255);")
                self.mp4_labelviewlist[i].setWordWrap(True)
                self.mp4_labelviewlist[i].setObjectName(f"mp4_label_view_{i}")
                self.mp4_labelviewlist[i].setText(_translate(
                    "MainWindow", f"<html><head/><body><p>{title[i]}</p></body></html>"))
                self.mp4_labelviewlist[i].show()

    # ============ 国家按钮方法 ============
    def button10(self):
        # 盟军
        self.disable_side_main_page()

    def button14(self):
        # 苏联
        self.disable_side_main_page()

    def button15(self):
        # 尤里
        self.disable_side_main_page()

    def button16(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 0), 0)

    def button17(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 1), 0)

    def button18(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 8), 1)

    def button19(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 9), 2)

    def button20(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 2), 0)

    def button21(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 3), 0)

    def button22(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 4), 0)

    def button23(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 15), 0)

    def button24(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 12), 0)

    def button25(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 13), 0)

    def button26(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 16), 0)

    def button27(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 17), 0)

    def button28(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 18), 0)

    def button29(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 19), 0)

    def button30(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 14), 0)

    def button31(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 20), 0)

    def button32(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 6), 1)

    def button33(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 10), 2)

    def button34(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 11), 2)

    def button35(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 5), 1)

    def button36(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 7), 1)

    def button37(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 22), 1)

    def button38(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 24), 1)

    def button39(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 23), 1)

    def button40(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 25), 1)

    def button41(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 26), 1)

    def button42(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 27), 1)

    def button43(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 28), 1)

    def button44(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 29), 1)

    def button45(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 30), 1)

    def button46(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 21), 1)

    def button47(self):
        self.disable_side_main_page()
        self.load_conutry_info(next(name for name, info in self.country_mapping.items() if info['id'] == 31), 1)

    def button48(self):
        # 返回按钮
        self.ui.tabWidget.setCurrentIndex(1) # 返回说明页面
        for i in range(5):
            for j in range(len(self.t1viewlist[i])):
                self.t1viewlist[i][j].close()
        for i in range(1, len(self.mp4_linkviewlist)):
            self.mp4_linkviewlist[i].close()
            self.mp4_labelviewlist[i].close()

    def button56(self):
        # 单位页面的返回按钮
        self.ui.tabWidget.setCurrentIndex(6)
        for pos in self.current_showing_index:
            self.t1viewlist[pos[0]][pos[1]].show()

    def init_today_country(self):
        country_name = getattr(self, 'country_name', '?')
        log_info('[country_mixin.py] CountryMixin.init_today_country: 开始初始化今日推荐国家')
        # 初始化种子（从统一配置读取）
        seed_str = self.user_config.get('seed', '')
        if seed_str:
            try:
                seed = int(seed_str)
            except Exception:
                seed = int(100000 * random.random())
                self.user_config.set('seed', str(seed))
                self.user_config.save_if_dirty()
        else:
            seed = int(100000 * random.random())
            self.user_config.set('seed', str(seed))
            self.user_config.save_if_dirty()
            with open(self.paths.seed_lst, 'w') as f:
                f.write(str(seed))
        logging.info('随机化种子，每个用户一个独立key')
        log_info(f'[country_mixin.py] CountryMixin.init_today_country: 种子已加载，今日推荐={country_name if hasattr(self, "country_name") else "?"}')

        t = datetime.date.today()
        year = t.year
        month = t.month
        day = t.day
        countries = [name for name, info in sorted(
            self.country_mapping.items(), key=lambda item: item[1]['id'])
            if info['id'] != 31]
        if not countries:
            raise ValueError('国家配置为空，无法生成今日推荐')
        total = (year + month * day + seed) % len(countries)
        total2 = (month * year * day + seed) % len(countries)
        country_name, country_name2 = countries[total], countries[total2]
        self.country_name = country_name
        self.country_name2 = country_name2

        with open(self.paths.country_introduction_list, 'r', encoding='utf-8') as f:
            country_introductions_temp = f.readlines()
        country_introductions_temp = [
            ci.strip('\n') for ci in country_introductions_temp]
        index1 = 0
        index2 = 0
        index = 0
        intro1 = None
        intro2 = None
        for ci in country_introductions_temp:
            name, intro = ci.split(' ', 1)
            name = canonical_country_name(name, self.country_mapping)
            if name == country_name:
                intro1 = intro
                index1 = index
            if name == country_name2:
                intro2 = intro
                index2 = index
            index += 1
        logging.info('获取今日推荐与今日挑战')
        log_info(f'[country_mixin.py] CountryMixin.init_today_country: 今日推荐={country_name}, 今日挑战={country_name2}')

        if index1 <= 13:
            color1 = 'rgb(0, 191, 250)'
        elif index1 > 13 and index1 <= 28:
            color1 = 'rgb(255, 0, 0)'
        else:
            color1 = 'rgb(128, 0, 128)'
        if index2 <= 13:
            color2 = 'rgb(0, 191, 250)'
        elif index2 > 13 and index2 <= 28:
            color2 = 'rgb(255, 0, 0)'
        else:
            color2 = 'rgb(128, 0, 128)'

        # 替换宣言（使用JSON缓存加速，避免每次启动都解析xlsx）
        declaration_cache_path = self.paths.country_declaration_json
        xlsx_path = self.paths.country_declaration_xlsx
        if os.path.exists(declaration_cache_path):
            with open(declaration_cache_path, 'r', encoding='utf-8') as f:
                all_declarations = json.load(f)
        else:
            # 首次运行：从xlsx读取并缓存为json
            from xlrd import open_workbook
            book = open_workbook(xlsx_path)
            table = book.sheet_by_name(u'Sheet1')
            all_declarations = []
            for row_idx in range(table.nrows):
                row_data = []
                for col_idx in range(1, table.ncols):
                    val = table.cell(row_idx, col_idx).value
                    if val:
                        row_data.append(val)
                all_declarations.append(row_data)
            with open(declaration_cache_path, 'w', encoding='utf-8') as f:
                json.dump(all_declarations, f, ensure_ascii=False)
        dec1 = all_declarations[index1] if index1 < len(all_declarations) else ['世界战火']
        dec1_index = (year + month * day + seed) % len(dec1)

        # 今日推荐国音乐播放
        # Use one stable playlist for all recommendation music. The sound
        # folder contains UI effects and is intentionally excluded.
        self._replace_today_music_playlist()

        if self.music_state and getattr(self, 'player', None) is not None:
            try:
                self.player.play()
                log_info(f'[country_mixin.py] CountryMixin.init_today_country: 开始播放 {country_name} 音乐', force=True)
                logging.info('播放音乐')
            except Exception as e:
                logging.critical(repr(e))
                logging.error('音乐播放异常')

        display_country = canonical_country_name(country_name, self.country_mapping)
        display_opponent = canonical_country_name(country_name2, self.country_mapping)
        # 今日推荐替换
        self.ui.graphicsView.setStyleSheet(
            f"border-image: url({artwork_path('flag', country_name + '_large.png').as_posix()});")
        self.ui.label_19.setText(_translate(
            "MainWindow", f"<html><head/><body><p align=\"center\">{display_country}</p></body></html>"))
        self.ui.label_19.setStyleSheet(f"font: {18*SCALE_FACTOR}pt \"微软雅黑\";\n"
                                       f"color: {color1};")
        self.ui.textBrowser.setHtml(_translate("MainWindow", "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
                                               "<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
                                               "p, li { white-space: pre-wrap; }\n"
                                               f"</style></head><body style=\" font-family:\'SimSun\'; font-size:{9*SCALE_FACTOR}pt; font-weight:400; font-style:normal;\">\n"
                                               f"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'?0?2?0?5?0?1?0?1?0?1?0?9\'; font-size:{12*SCALE_FACTOR}pt; color:#ffaa00;\">{intro1}</span></p></body></html>"))
        # 今日挑战替换
        self.ui.graphicsView_2.setStyleSheet(
            f"border-image: url({artwork_path('flag', country_name2 + '_large.png').as_posix()});")
        self.ui.label_21.setText(_translate(
            "MainWindow", f"<html><head/><body><p align=\"center\">{display_opponent}</p></body></html>"))
        self.ui.label_21.setStyleSheet(f"font: {18*SCALE_FACTOR}pt \"微软雅黑\";\n"
                                       f"color: {color2};")
        self.ui.textBrowser_5.setHtml(_translate("MainWindow", "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
                                                 "<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
                                                 "p, li { white-space: pre-wrap; }\n"
                                                 f"</style></head><body style=\" font-family:\'SimSun\'; font-size:{9*SCALE_FACTOR}pt; font-weight:400; font-style:normal;\">\n"
                                                 f"<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-family:\'?0?2?0?5?0?1?0?1?0?1?0?9\'; font-size:{12*SCALE_FACTOR}pt; color:#ffaa00;\">{intro2}</span></p></body></html>"))

        #设置宣言
        self.ui.label_24.setText(_translate("MainWindow", dec1[dec1_index]))
        self._init_today_music_player()
        self.ui.label_24.setWordWrap(True)
        self.ui.label_24.setAlignment(QtCore.Qt.AlignTop)
        dispatcher = getattr(self, '_today_page_dispatcher', None)
        if dispatcher is not None:
            dispatcher.request_refresh()
