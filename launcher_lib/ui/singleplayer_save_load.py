# -*- coding: utf-8 -*-
"""
存档读取页面组件

用于单人游戏窗口的存档读取功能：
- 中央：可滚动存档列表（存档名 + 玩家阵营）
- 右下角：返回按钮 / 载入游戏按钮
- 支持扫描 ./Saved Games/ 目录下的 .SAV 文件，解析 OLE 复合文档格式
"""
import os
import logging
import struct
import shutil
import re
try:
    import olefile
except ImportError:  # Keep the bundled/manual parser as a fallback.
    olefile = None

from PyQt5 import QtCore, QtWidgets
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem,
    QLabel, QPushButton, QMessageBox,
)
from PyQt5.QtGui import QFont, QColor
from launcher_lib.core import config

_translate = QtCore.QCoreApplication.translate


class SaveLoadPage(QWidget):
    """存档读取页面：中央滚动列表 + 右下角载入/返回按钮

    信号：
        game_start_requested(dict): 用户点击"载入游戏"时发射，携带存档信息
        back_requested(): 用户点击"返回"时发射
    """

    game_start_requested = pyqtSignal(dict)
    back_requested = pyqtSignal()

    def _apply_subpage_font_scale(self):
        reduction = int(config.SINGLEPLAYER_SUBPAGE_FONT_REDUCTION)
        for widget in self.findChildren(QWidget):
            # Keep action-button typography aligned with the main page.
            if isinstance(widget, QPushButton):
                continue
            base_font = getattr(widget, '_subpage_base_font', None)
            if base_font is None:
                base_font = QFont(widget.font())
                widget._subpage_base_font = base_font
            font = QFont(base_font)
            if font.pixelSize() > 0:
                font.setPixelSize(max(1, font.pixelSize() - reduction))
            elif font.pointSize() > 0:
                font.setPointSize(max(1, font.pointSize() - reduction))
            widget.setFont(font)

    def apply_visual_metrics(self, metrics):
        self.relayout_for_size(self.size())

    def __init__(self, parent=None):
        super().__init__(parent)
        self._save_data = []
        self._init_ui()

    def relayout_for_size(self, size):
        self.setMinimumSize(0, 0)
        title_font = self._title_label.font()
        title_font.setPointSize(int(config.SINGLEPLAYER_SUBPAGE_TITLE_FONT_SIZE))
        self._title_label.setFont(title_font)
        action_height = max(config.SINGLEPLAYER_ACTION_HEIGHT_MIN,
                            config.SINGLEPLAYER_ACTION_BUTTON_HEIGHT_MIN,
                            round(min(size.height() / config.SINGLEPLAYER_ACTION_HEIGHT_HEIGHT_DIVISOR,
                                      size.width() / config.SINGLEPLAYER_ACTION_HEIGHT_WIDTH_DIVISOR)
                                  * config.SINGLEPLAYER_ACTION_HEIGHT_FACTOR))
        button_width = max(int(config.SINGLEPLAYER_ACTION_BUTTON_WIDTH),
                           round(size.width() * float(config.SINGLEPLAYER_ACTION_BUTTON_WIDTH_FACTOR)))
        gap = max(1, round(min(size.width() / config.SINGLEPLAYER_LAYOUT_MARGIN_WIDTH_DIVISOR,
                               size.height() / config.SINGLEPLAYER_LAYOUT_MARGIN_HEIGHT_DIVISOR)
                           / config.SINGLEPLAYER_LAYOUT_GAP_DIVISOR))
        row = max(3, int((size.height() - config.SINGLEPLAYER_ROW_RESERVED_HEIGHT
                          - config.SINGLEPLAYER_ROW_RESERVED_GAPS * gap) / config.SINGLEPLAYER_ROW_COUNT))
        pixels = max(1, int(min(row * config.SINGLEPLAYER_FONT_ROW_FACTOR,
                                size.width() * (1 - config.SINGLEPLAYER_MAP_WIDTH_RATIO)
                                / config.SINGLEPLAYER_FONT_WIDTH_DIVISOR)))
        for button in (self._back_btn, self._load_game_btn):
            button.setFixedSize(button_width, action_height)
            button.setSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
            font = button.font()
            font.setPixelSize(pixels)
            button.setFont(font)
            button.setStyleSheet(re.sub(r'border-radius:\s*\d+px',
                                        f'border-radius: {int(config.SINGLEPLAYER_ACTION_BUTTON_BORDER_RADIUS)}px',
                                        button.styleSheet()))
        self._button_layout.setSpacing(int(config.SINGLEPLAYER_ACTION_BUTTON_SPACING))
        self._apply_subpage_font_scale()

    def _init_ui(self):
        """初始化界面布局"""
        page_layout = QVBoxLayout(self)
        page_layout.setContentsMargins(20, 20, 20, 20)
        page_layout.setSpacing(10)

        # 标题
        title_label = QLabel("载入储存游戏")
        self._title_label = title_label
        title_label.setFont(QFont("SimSun", config.SINGLEPLAYER_SUBPAGE_TITLE_FONT_SIZE, QFont.Bold))
        title_label.setStyleSheet("color: #FFD400;")
        title_label.setAlignment(Qt.AlignCenter)
        page_layout.addWidget(title_label)

        # 提示
        hint_label = QLabel("")
        hint_label.setFont(QFont("SimSun", 11))
        hint_label.setStyleSheet("color: #aaaaaa;")
        hint_label.setAlignment(Qt.AlignCenter)
        page_layout.addWidget(hint_label)

        # 存档列表（带滚动条）
        self._save_list_widget = QListWidget()
        self._save_list_widget.setStyleSheet("""
            QListWidget {
                background-color: rgba(43, 11, 11, 200);
                color: #FFD400;
                border: 1px solid #550000;
                border-radius: 0px;
                font-size: 13pt;
            }
            QListWidget::item {
                padding: 10px 16px;
                border-bottom: 1px solid #330000;
            }
            QListWidget::item:selected {
                background-color: #5a0f0f;
                color: #ffffff;
            }
            QListWidget::item:hover {
                background-color: #441010;
            }
        """)
        self._save_list_widget.setMinimumHeight(0)
        self._save_list_widget.setMinimumWidth(0)
        self._save_list_widget.setMaximumWidth(820)
        self._save_list_widget.setSizePolicy(
            QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        self._save_list_widget.currentRowChanged.connect(self._on_selection_changed)
        list_row = QHBoxLayout()
        list_row.addStretch()
        list_row.addWidget(self._save_list_widget, 1)
        list_row.addStretch()
        page_layout.addLayout(list_row, stretch=1)

        # 底部按钮栏
        btn_layout = QHBoxLayout()
        self._button_layout = btn_layout
        btn_layout.addStretch()

        # 返回按钮
        back_btn = QPushButton("返回")
        self._back_btn = back_btn
        back_btn.setFixedSize(config.SINGLEPLAYER_ACTION_BUTTON_WIDTH,
                              config.SINGLEPLAYER_ACTION_BUTTON_HEIGHT_MIN)
        back_btn.setFont(QFont("SimSun", 13, QFont.Bold))
        back_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(60, 60, 60, 200);
                color: #FFD400;
                border-radius: 0px;
                border: 2px solid #555555;
            }
            QPushButton:hover {
                background-color: rgba(80, 80, 80, 220);
            }
            QPushButton:pressed {
                background-color: rgba(40, 40, 40, 200);
            }
        """)
        back_btn.clicked.connect(self.back_requested.emit)
        btn_layout.addWidget(back_btn)

        # 载入游戏按钮
        self._load_game_btn = QPushButton("载入游戏")
        self._load_game_btn.setFixedSize(config.SINGLEPLAYER_ACTION_BUTTON_WIDTH,
                                         config.SINGLEPLAYER_ACTION_BUTTON_HEIGHT_MIN)
        self._load_game_btn.setFont(QFont("SimSun", 13, QFont.Bold))
        self._load_game_btn.setStyleSheet("""
            QPushButton {
                background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5,
                    fx:0.5, fy:0.5, stop:0 rgba(255, 0, 0, 255),
                    stop:0.5 rgba(150, 0, 0, 255), stop:1 rgba(80, 0, 0, 255));
                color: rgb(255, 255, 0);
                border-radius: 6px;
                border: 2px solid #800000;
            }
            QPushButton:hover {
                background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5,
                    fx:0.5, fy:0.5, stop:0 rgba(235, 0, 0, 255),
                    stop:0.5 rgba(130, 0, 0, 255), stop:1 rgba(60, 0, 0, 255));
            }
            QPushButton:pressed {
                background-color: qradialgradient(spread:pad, cx:0.5, cy:0.5, radius:0.5,
                    fx:0.5, fy:0.5, stop:0 rgba(255, 50, 50, 255),
                    stop:0.5 rgba(170, 0, 0, 255), stop:1 rgba(100, 0, 0, 255));
            }
            QPushButton:disabled {
                background-color: rgba(80, 80, 80, 180);
                color: #888888;
                border: 2px solid #555555;
            }
        """)
        self._load_game_btn.clicked.connect(self._on_load_selected_save)
        self._load_game_btn.setEnabled(False)
        btn_layout.addWidget(self._load_game_btn)
        page_layout.addLayout(btn_layout, 0)

    def _on_selection_changed(self, row):
        """存档列表选中项变化时启用/禁用载入按钮"""
        self._load_game_btn.setEnabled(row >= 0)

    def populate_save_list(self):
        """扫描 ./Saved Games/ 目录下的所有 .SAV 文件，解析并填入列表"""
        self._save_list_widget.clear()
        self._save_data = []

        save_dir = os.path.join(os.getcwd(), 'Saved Games')
        if not os.path.isdir(save_dir):
            item = QListWidgetItem("未找到存档目录 (Saved Games)")
            item.setFlags(Qt.NoItemFlags)
            self._save_list_widget.addItem(item)
            return

        sav_files = sorted(
            [f for f in os.listdir(save_dir) if f.upper().endswith('.SAV')],
            reverse=True,
        )

        if not sav_files:
            item = QListWidgetItem("未找到任何存档文件")
            item.setFlags(Qt.NoItemFlags)
            self._save_list_widget.addItem(item)
            return

        for filename in sav_files:
            filepath = os.path.join(save_dir, filename)
            sav_info = self.parse_sav_file(filepath)
            if sav_info:
                sav_info['filename'] = filename
                sav_info['filepath'] = filepath
                display_text = f"{sav_info['scenario_desc']}  —  {sav_info['player_house']}"
                item = QListWidgetItem(display_text)
                item.setFont(QFont("SimSun", 12))
                item.setData(Qt.UserRole, len(self._save_data))
                self._save_list_widget.addItem(item)
                self._save_data.append(sav_info)
            else:
                item = QListWidgetItem(f"{filename}  (无法解析)")
                item.setFont(QFont("SimSun", 12))
                item.setForeground(QColor("#888888"))
                item.setData(Qt.UserRole, len(self._save_data))
                self._save_list_widget.addItem(item)
                self._save_data.append({
                    'filename': filename,
                    'filepath': filepath,
                    'scenario_desc': '(无法解析)',
                    'player_house': '(无法解析)',
                    'parse_failed': True,
                })

    @staticmethod
    def parse_sav_file(filepath):
        """
        解析 .SAV 文件（OLE 复合文档格式），提取 Scenario Description（存档名）
        和 Player House（玩家阵营）。

        返回 dict: {'scenario_desc': str, 'player_house': str} 或 None
        """
        try:
            # YR saves are OLE compound documents.  The old local parser
            # mis-handled the Mini FAT for some files, turning valid names
            # such as CCHAPPY and 测试随机 into "(未知存档)".
            if olefile is not None:
                compound = olefile.OleFileIO(filepath)
                try:
                    def _read_text_stream(name):
                        if not compound.exists(name):
                            return ''
                        raw = compound.openstream(name).read()
                        if not raw:
                            return ''
                        return raw.decode('utf-16-le', errors='ignore').rstrip('\x00').strip()

                    scenario_desc = _read_text_stream('Scenario Description')
                    player_house = _read_text_stream('Player House')
                    if scenario_desc:
                        if not player_house or '\ufffd' in player_house or not all(
                                ch.isprintable() and ord(ch) < 128 for ch in player_house):
                            player_house = '(未知阵营)'
                        return {
                            'scenario_desc': scenario_desc,
                            'player_house': player_house,
                        }
                finally:
                    compound.close()

            with open(filepath, 'rb') as f:
                data = f.read()

            SECTOR_SIZE = 512
            MINI_SECTOR_SIZE = 64
            MINI_CUTOFF = 4096

            if data[:8] != b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1':
                return None

            header = data[:512]

            # 构建 FAT
            difat_entries = []
            for i in range(109):
                entry = struct.unpack_from('<I', header, 0x4C + i * 4)[0]
                if entry != 0xFFFFFFFF:
                    difat_entries.append(entry)

            FAT = []
            for fat_id in difat_entries:
                offset = (fat_id + 1) * SECTOR_SIZE
                sd = data[offset:offset + SECTOR_SIZE]
                for j in range(0, SECTOR_SIZE, 4):
                    FAT.append(struct.unpack_from('<I', sd, j)[0])

            if not FAT:
                return None

            def _rd_sec(sid):
                off = (sid + 1) * SECTOR_SIZE
                return data[off:off + SECTOR_SIZE] if off + SECTOR_SIZE <= len(data) else b'\x00' * SECTOR_SIZE

            # 读取目录
            dir_start = struct.unpack_from('<I', header, 0x30)[0]
            dir_raw = []
            ds = dir_start
            while ds < len(FAT) and ds not in (0xFFFFFFFE, 0xFFFFFFFF):
                sd = _rd_sec(ds)
                for j in range(0, SECTOR_SIZE, 128):
                    ed = sd[j:j + 128]
                    if len(ed) < 128:
                        break
                    dir_raw.append(ed)
                ds = FAT[ds]

            dir_info = {}
            for entry in dir_raw:
                nl = struct.unpack_from('<H', entry, 64)[0]
                if nl == 0:
                    continue
                # The OLE length is measured in bytes (including the UTF-16
                # terminator), and the fixed name buffer is 64 bytes.  Some
                # YR saves contain an overlong/padded value; clamping it to
                # the buffer prevents metadata from becoming part of the key.
                name_bytes = min(max(nl, 2), 64)
                name = entry[:name_bytes].decode('utf-16-le', errors='replace').rstrip('\x00')
                start = struct.unpack_from('<I', entry, 116)[0]
                size = struct.unpack_from('<I', entry, 120)[0]
                dir_info[name] = (start, size)

            # Mini FAT
            mf_start = struct.unpack_from('<I', header, 0x3C)[0]
            mf_count = struct.unpack_from('<I', header, 0x40)[0]
            MINI_FAT = []
            ms = mf_start
            for _ in range(max(mf_count, 1)):
                if ms >= len(FAT) or ms in (0xFFFFFFFE, 0xFFFFFFFF):
                    break
                md = _rd_sec(ms)
                for j in range(0, SECTOR_SIZE, 4):
                    MINI_FAT.append(struct.unpack_from('<I', md, j)[0])
                ms = FAT[ms]

            # Mini Stream (root 扇区链)
            root_start = struct.unpack_from('<I', dir_raw[0], 116)[0] if dir_raw else 3
            mini_stream = bytearray()
            rsec = root_start
            while rsec < len(FAT) and rsec not in (0xFFFFFFFE, 0xFFFFFFFF):
                mini_stream.extend(_rd_sec(rsec))
                rsec = FAT[rsec]

            # 流读取
            def _read_stream(start, size):
                if size == 0:
                    return b''
                result = bytearray()
                if size < MINI_CUTOFF and MINI_FAT:
                    sec = start
                    while sec < len(MINI_FAT) and sec not in (0xFFFFFFFE, 0xFFFFFFFF) and len(result) < size:
                        off = sec * MINI_SECTOR_SIZE
                        remain = size - len(result)
                        take = min(MINI_SECTOR_SIZE, remain)
                        if off + take <= len(mini_stream):
                            result.extend(mini_stream[off:off + take])
                        sec = MINI_FAT[sec]
                else:
                    sec = start
                    while sec < len(FAT) and sec not in (0xFFFFFFFE, 0xFFFFFFFF) and len(result) < size:
                        sd = _rd_sec(sec)
                        remain = size - len(result)
                        result.extend(sd[:remain])
                        sec = FAT[sec]
                return bytes(result[:size])

            # 提取字段
            scenario_desc = ''
            player_house = ''

            for key in ['Scenario Description', 'Player House']:
                if key in dir_info:
                    s, sz = dir_info[key]
                    content = _read_stream(s, sz)
                    try:
                        val = content.decode('utf-16-le').rstrip('\x00')
                    except Exception:
                        val = ''
                    if key == 'Scenario Description':
                        scenario_desc = val
                    else:
                        player_house = val

            if not scenario_desc and not player_house:
                return None

            return {
                'scenario_desc': scenario_desc or '(未知存档)',
                'player_house': player_house or '(未知阵营)',
            }
        except Exception as e:
            logging.warning(f'[SaveLoadPage] 解析存档 {filepath} 失败: {e}')
            return None

    def _on_load_selected_save(self):
        """点击"载入游戏"按钮：加载选中的存档并启动游戏"""
        current_row = self._save_list_widget.currentRow()
        if current_row < 0:
            return

        sav_info = self._save_data[current_row]
        if sav_info.get('parse_failed'):
            QMessageBox.warning(self, '提示', '该存档无法解析，无法载入。')
            return

        sav_path = sav_info['filepath']
        sav_filename = sav_info['filename']

        # 拷贝存档文件到游戏根目录
        dest_path = os.path.join(os.getcwd(), sav_filename)
        try:
            shutil.copy2(sav_path, dest_path)
        except Exception as e:
            QMessageBox.warning(self, '提示', f'复制存档文件失败: {e}')
            return

        # 生成 spawn.ini（加载存档模式），严格参考 spawn-.ini 的格式
        out_path = os.path.join(os.getcwd(), 'spawn.ini')
        try:
            lines = []
            lines.append('; generated by DTA Client')
            lines.append('[Settings]')
            lines.append('Scenario=spawnmap.ini')
            lines.append(f'SaveGameName={sav_filename}')
            lines.append('LoadSaveGame=Yes')
            lines.append('SidebarHack=True')
            lines.append('CustomLoadScreen=Resources/l600sg1.pcx')
            lines.append('Firestorm=No')
            lines.append('GameSpeed=1')
            # Savegames restore the complete Scenario RNG state. Keep the
            # new-match deterministic override explicitly disabled here.
            lines.append('DeterministicRNG=No')
            lines.append('DeterministicRNGSeed=0')
            lines.append('')

            with open(out_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(lines))
        except Exception as e:
            logging.error(f'[SaveLoadPage] 生成 spawn.ini 失败: {e}')
            QMessageBox.warning(self, '提示', f'生成 spawn.ini 失败: {e}')
            return

        # 发射信号，由父窗口负责启动游戏
        self.game_start_requested.emit({'load_save': sav_filename})

        # 启动游戏
        import subprocess
        subprocess.Popen(
            'Syringe.exe "gamemd.exe" -SPAWN',
            shell=True
        )
