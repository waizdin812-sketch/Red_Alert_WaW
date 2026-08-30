# -*- coding: utf-8 -*-
"""WIKI 可视化编辑器

为内测成员提供所见即所得的 WIKI 页面编辑功能：
- 直接在启动器内编辑当前浏览的 wiki 页面（index.html / page.html）
- 富文本工具栏：粗体、斜体、标题、列表、链接、图片插入
- 图片上传：选择本地图片 → 自动复制到 images/ 目录 → 插入到编辑器
- 新增页面：输入名称 → 自动创建目录和模板文件
- 删除页面：确认后删除整个页面目录
- 保存：写回 index.html 和 page.html
"""

import os
import re
import shutil
import urllib.parse
import html
import json

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QMessageBox, QInputDialog, QSplitter, QWidget,
    QListWidget, QListWidgetItem, QLineEdit, QFrame
)
from PyQt5.QtCore import Qt, QUrl, pyqtSlot, QObject
from PyQt5.QtWebEngineWidgets import QWebEngineView
from PyQt5.QtWebChannel import QWebChannel

from launcher_lib.core.logger import log_info, log_error, log_warning

# ─────────────────────────────────────────────────────────────────────────────
# 编辑器 HTML 模板（内嵌 contenteditable 富文本编辑器）
# ─────────────────────────────────────────────────────────────────────────────
_EDITOR_HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<script src="qrc:///qtwebchannel/qwebchannel.js"></script>
<title>WIKI 编辑器</title>
<style>
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: 'Microsoft YaHei', system-ui, sans-serif; background: #1a1a2e; color: #e0e0e0; height: 100vh; display: flex; flex-direction: column; }

/* 工具栏 */
#toolbar {
  display: flex; flex-wrap: wrap; gap: 4px; padding: 8px 10px;
  background: #16213e; border-bottom: 1px solid #0f3460;
  align-items: center;
}
#toolbar button {
  background: #0f3460; color: #e0e0e0; border: 1px solid #1a4a8a;
  border-radius: 4px; padding: 4px 10px; cursor: pointer; font-size: 13px;
  transition: background 0.15s;
}
#toolbar button:hover { background: #1a5a9a; }
#toolbar button.active { background: #e94560; border-color: #e94560; }
#toolbar .sep { width: 1px; height: 24px; background: #0f3460; margin: 0 4px; }
#toolbar select {
  background: #0f3460; color: #e0e0e0; border: 1px solid #1a4a8a;
  border-radius: 4px; padding: 4px 6px; font-size: 13px; cursor: pointer;
}

/* 编辑区 */
#editor-wrap { flex: 1; overflow-y: auto; padding: 16px 20px; }
#editor {
  min-height: 100%; outline: none; line-height: 1.7;
  font-size: 14px; color: #e0e0e0;
}
#editor h1 { font-size: 1.8em; color: #FFD400; margin: 0.6em 0 0.3em; border-bottom: 1px solid #333; padding-bottom: 4px; }
#editor h2 { font-size: 1.4em; color: #FFD400; margin: 0.6em 0 0.3em; border-bottom: 1px solid #333; padding-bottom: 4px; }
#editor h3 { font-size: 1.15em; color: #aad4ff; margin: 0.5em 0 0.2em; }
#editor p { margin: 0.4em 0; }
#editor ul, #editor ol { margin: 0.4em 0 0.4em 1.8em; }
#editor li { margin: 0.2em 0; }
#editor a { color: #6ab0f5; }
#editor img { max-width: 100%; border-radius: 4px; margin: 6px 0; display: block; }
#editor table { border-collapse: collapse; margin: 8px 0; }
#editor td, #editor th { border: 1px solid #444; padding: 4px 8px; }
#editor blockquote { border-left: 3px solid #e94560; padding-left: 12px; color: #aaa; margin: 6px 0; }

/* infobox 样式（只读显示） */
.pi-background { background: #16213e; border: 1px solid #0f3460; border-radius: 6px; padding: 10px; margin-bottom: 12px; float: right; max-width: 280px; margin-left: 16px; }
.pi-title { font-size: 1.2em; font-weight: bold; color: #FFD400; text-align: center; padding: 6px; }
.pi-data-label { font-size: 0.85em; color: #aaa; }
.pi-data-value { font-size: 0.95em; }
.pi-item { padding: 4px 6px; border-bottom: 1px solid #0f3460; }
.pi-image img { max-width: 100%; display: block; margin: 4px auto; }

/* 状态栏 */
#statusbar { padding: 4px 12px; background: #16213e; border-top: 1px solid #0f3460; font-size: 12px; color: #888; }
</style>
</head>
<body>
<div id="toolbar">
  <button onclick="fmt('bold')" title="粗体 Ctrl+B"><b>B</b></button>
  <button onclick="fmt('italic')" title="斜体 Ctrl+I"><i>I</i></button>
  <button onclick="fmt('underline')" title="下划线 Ctrl+U"><u>U</u></button>
  <button onclick="fmt('strikeThrough')" title="删除线"><s>S</s></button>
  <div class="sep"></div>
  <select onchange="setHeading(this.value)" title="标题级别">
    <option value="">正文</option>
    <option value="h1">标题 1</option>
    <option value="h2">标题 2</option>
    <option value="h3">标题 3</option>
  </select>
  <div class="sep"></div>
  <button onclick="fmt('insertUnorderedList')" title="无序列表">≡</button>
  <button onclick="fmt('insertOrderedList')" title="有序列表">1.</button>
  <div class="sep"></div>
  <button onclick="insertLink()" title="插入链接">🔗</button>
  <button onclick="insertImgBtn()" title="插入图片">🖼️</button>
  <div class="sep"></div>
  <button onclick="fmt('undo')" title="撤销 Ctrl+Z">↩</button>
  <button onclick="fmt('redo')" title="重做 Ctrl+Y">↪</button>
</div>
<div id="editor-wrap">
  <div id="editor" contenteditable="true" spellcheck="false"></div>
</div>
<div id="statusbar" id="statusbar">就绪</div>

<script>
// ── 与 Python 通信的 bridge ──
var bridge = null;
if (typeof QWebChannel === 'undefined') {
    setStatus('编辑器通信组件加载失败，请重试');
} else if (typeof qt === 'undefined' || !qt.webChannelTransport) {
    setStatus('编辑器通信通道不可用，请重试');
} else {
    new QWebChannel(qt.webChannelTransport, function(channel) {
        bridge = channel.objects.bridge;
        // 加载初始内容
        bridge.getContent(function(html) {
            document.getElementById('editor').innerHTML = html;
            setStatus('内容已加载');
        });
    });
}

function setStatus(msg) {
    document.getElementById('statusbar').textContent = msg;
}

// ── 格式化命令 ──
function fmt(cmd, val) {
    document.getElementById('editor').focus();
    document.execCommand(cmd, false, val || null);
}

function setHeading(tag) {
    document.getElementById('editor').focus();
    if (!tag) {
        document.execCommand('formatBlock', false, 'p');
    } else {
        document.execCommand('formatBlock', false, tag);
    }
}

function insertLink() {
    var sel = window.getSelection();
    var text = sel ? sel.toString() : '';
    var url = prompt('请输入链接地址（可以是页面名称，如：东欧自由阵线）：', '');
    if (!url) return;
    // 通过 DOM API 写入属性和文本，避免用户输入破坏编辑器 HTML。
    var href = url.trim();
    if (/^javascript:/i.test(href) || /^data:/i.test(href)) return;
    var a = document.createElement('a');
    a.href = href;
    a.textContent = text || href;
    var selRange = window.getSelection();
    if (selRange && selRange.rangeCount) {
        var range = selRange.getRangeAt(0);
        range.deleteContents();
        range.insertNode(a);
        range.setStartAfter(a); range.collapse(true);
        selRange.removeAllRanges(); selRange.addRange(range);
    }
}

// 插入图片按钮 → 通知 Python 弹出文件选择框
function insertImgBtn() {
    if (bridge) bridge.requestInsertImage();
}

// Python 调用此函数插入图片
function insertImageHtml(imgName) {
    document.getElementById('editor').focus();
    var img = document.createElement('img');
    img.src = '../../images/' + imgName;
    img.alt = imgName;
    img.style.maxWidth = '100%';
    var sel = window.getSelection();
    if (sel && sel.rangeCount) {
        var range = sel.getRangeAt(0);
        range.deleteContents();
        range.insertNode(img);
        range.setStartAfter(img); range.collapse(true);
        sel.removeAllRanges(); sel.addRange(range);
    }
    setStatus('已插入图片：' + imgName);
}

// ── 获取当前 HTML 内容（Python 调用） ──
function getEditorHtml() {
    return document.getElementById('editor').innerHTML;
}

// ── 自动保存提示 ──
var _dirty = false;
document.getElementById('editor').addEventListener('input', function() {
    if (!_dirty) { _dirty = true; setStatus('有未保存的修改...'); }
});
</script>
</body>
</html>
"""

# ─────────────────────────────────────────────────────────────────────────────
# Python ↔ JS 通信桥
# ─────────────────────────────────────────────────────────────────────────────
class _EditorBridge(QObject):
    """通过 QWebChannel 暴露给 JS 的 Python 对象。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._html_content = ''
        self._on_insert_image = None  # callable

    def set_content(self, html):
        self._html_content = html

    def set_insert_image_callback(self, cb):
        self._on_insert_image = cb

    @pyqtSlot(result=str)
    def getContent(self):
        return self._html_content

    @pyqtSlot()
    def requestInsertImage(self):
        if self._on_insert_image:
            self._on_insert_image()


# ─────────────────────────────────────────────────────────────────────────────
# 主编辑器对话框
# ─────────────────────────────────────────────────────────────────────────────
class WikiEditorDialog(QDialog):
    """所见即所得 WIKI 编辑器。

    参数:
        wiki_dir:    本地 wiki 根目录（.temp/waw_wiki）
        current_url: 当前 WebView 正在显示的 URL（用于定位当前页面目录）
        parent:      父窗口
    """

    def __init__(self, wiki_dir: str, current_url: str, parent=None):
        super().__init__(parent)
        self.wiki_dir = wiki_dir
        self.current_url = current_url
        self._current_page_dir = None   # 当前编辑的页面目录绝对路径
        self._current_page_name = ''    # 页面名称（用于显示）
        self._webview = None
        self._bridge = None
        self._channel = None

        self.setWindowTitle('✏️ 编辑 WIKI 页面')
        self.setMinimumSize(1100, 700)
        self.setStyleSheet('''
            QDialog { background: #1a1a2e; color: #e0e0e0; }
            QLabel { color: #e0e0e0; }
            QPushButton {
                background: #0f3460; color: #e0e0e0;
                border: 1px solid #1a4a8a; border-radius: 4px;
                padding: 6px 14px; font-size: 13px;
            }
            QPushButton:hover { background: #1a5a9a; }
            QPushButton#btn_save { background: #1a6a3a; border-color: #2a8a4a; }
            QPushButton#btn_save:hover { background: #2a8a4a; }
            QPushButton#btn_publish { background: #8a3a1a; border-color: #aa5a2a; }
            QPushButton#btn_publish:hover { background: #aa5a2a; }
            QPushButton#btn_delete { background: #6a1a1a; border-color: #8a2a2a; }
            QPushButton#btn_delete:hover { background: #8a2a2a; }
            QListWidget {
                background: #16213e; color: #e0e0e0;
                border: 1px solid #0f3460; border-radius: 4px;
                font-size: 13px;
            }
            QListWidget::item:selected { background: #0f3460; color: #FFD400; }
            QListWidget::item:hover { background: #1a3a5a; }
            QLineEdit {
                background: #16213e; color: #e0e0e0;
                border: 1px solid #0f3460; border-radius: 4px;
                padding: 4px 8px; font-size: 13px;
            }
        ''')

        self._build_ui()
        self._load_page_list()
        self._open_page_by_url(current_url)

    # ──────────────────────────────────────────────────────────────────────
    # UI 构建
    # ──────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(6)

        # 顶部标题栏
        title_bar = QHBoxLayout()
        self._title_label = QLabel('当前页面：未选择')
        self._title_label.setStyleSheet('font-size: 14px; font-weight: bold; color: #FFD400;')
        title_bar.addWidget(self._title_label)
        title_bar.addStretch()
        main_layout.addLayout(title_bar)

        # 主体：左侧页面列表 + 右侧编辑器
        splitter = QSplitter(Qt.Horizontal)
        splitter.setStyleSheet('QSplitter::handle { background: #0f3460; width: 3px; }')

        # ── 左侧面板 ──
        left_panel = QWidget()
        left_panel.setFixedWidth(220)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 4, 0)
        left_layout.setSpacing(6)

        lbl = QLabel('📄 页面列表')
        lbl.setStyleSheet('font-size: 12px; color: #aaa; padding: 2px 0;')
        left_layout.addWidget(lbl)

        self._search_box = QLineEdit()
        self._search_box.setPlaceholderText('搜索页面...')
        self._search_box.textChanged.connect(self._filter_page_list)
        left_layout.addWidget(self._search_box)

        self._page_list = QListWidget()
        self._page_list.itemClicked.connect(self._on_page_list_clicked)
        left_layout.addWidget(self._page_list, 1)

        # 新增/删除按钮
        page_btn_row = QHBoxLayout()
        btn_new = QPushButton('＋ 新增页面')
        btn_new.clicked.connect(self._new_page)
        btn_del = QPushButton('🗑 删除页面')
        btn_del.setObjectName('btn_delete')
        btn_del.clicked.connect(self._delete_current_page)
        page_btn_row.addWidget(btn_new)
        page_btn_row.addWidget(btn_del)
        left_layout.addLayout(page_btn_row)

        splitter.addWidget(left_panel)

        # ── 右侧编辑器 ──
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(4, 0, 0, 0)
        right_layout.setSpacing(6)

        # 图片管理行
        img_row = QHBoxLayout()
        img_lbl = QLabel('🖼️ 图片：')
        img_lbl.setStyleSheet('color: #aaa; font-size: 12px;')
        img_row.addWidget(img_lbl)
        btn_upload_img = QPushButton('📁 上传图片到 images/')
        btn_upload_img.clicked.connect(self._upload_image)
        img_row.addWidget(btn_upload_img)
        img_row.addStretch()
        right_layout.addLayout(img_row)

        # WebView 编辑器
        self._webview = QWebEngineView()
        self._bridge = _EditorBridge(self)
        self._bridge.set_insert_image_callback(self._insert_image_from_dialog)
        self._channel = QWebChannel(self._webview.page())
        self._channel.registerObject('bridge', self._bridge)
        self._webview.page().setWebChannel(self._channel)
        right_layout.addWidget(self._webview, 1)

        splitter.addWidget(right_panel)
        splitter.setSizes([220, 880])
        main_layout.addWidget(splitter, 1)

        # 底部按钮栏
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        btn_save = QPushButton('💾 保存到本地')
        btn_save.setObjectName('btn_save')
        btn_save.clicked.connect(self._save_current_page)
        btn_row.addWidget(btn_save)

        btn_publish = QPushButton('🚀 保存并发布')
        btn_publish.setObjectName('btn_publish')
        btn_publish.clicked.connect(self._save_and_publish)
        btn_row.addWidget(btn_publish)

        btn_cancel = QPushButton('✕ 关闭')
        btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(btn_cancel)

        main_layout.addLayout(btn_row)

    # ──────────────────────────────────────────────────────────────────────
    # 页面列表
    # ──────────────────────────────────────────────────────────────────────
    def _load_page_list(self):
        """扫描 pages/ 目录，填充左侧列表。"""
        self._all_pages = []  # [(显示名, 目录绝对路径)]
        # 首页不在 pages/ 下，也应作为可编辑的现有页面列出。
        root_index = os.path.join(self.wiki_dir, 'index.html')
        if os.path.isfile(root_index):
            self._all_pages.append(('WIKI 首页', self.wiki_dir, '.'))
        pages_dir = os.path.join(self.wiki_dir, 'pages')
        if not os.path.isdir(pages_dir):
            self._refresh_list_widget(self._all_pages)
            return
        for entry in sorted(os.listdir(pages_dir)):
            full = os.path.join(pages_dir, entry)
            if not os.path.isdir(full):
                continue
            # 目录名格式：ID-名称
            parts = entry.split('-', 1)
            display = parts[1] if len(parts) == 2 else entry
            self._all_pages.append((display, full, entry))
        self._refresh_list_widget(self._all_pages)

    def _refresh_list_widget(self, pages):
        self._page_list.clear()
        for display, full, dirname in pages:
            item = QListWidgetItem(display)
            item.setData(Qt.UserRole, full)
            self._page_list.addItem(item)

    def _filter_page_list(self, text):
        text = text.strip().lower()
        if not text:
            self._refresh_list_widget(self._all_pages)
        else:
            filtered = [(d, f, n) for d, f, n in self._all_pages if text in d.lower()]
            self._refresh_list_widget(filtered)

    def _on_page_list_clicked(self, item):
        page_dir = item.data(Qt.UserRole)
        self._load_page_dir(page_dir)

    # ──────────────────────────────────────────────────────────────────────
    # 页面加载
    # ──────────────────────────────────────────────────────────────────────
    def _open_page_by_url(self, url: str):
        """根据当前 WebView URL 定位并打开对应页面目录。"""
        if not url:
            return
        # 本地首页 URL 形如 http://127.0.0.1:PORT/index.html 或根路径。
        if re.search(r'/index\.html(?:[?#].*)?$', url, re.IGNORECASE) or re.search(r':\d+/?(?:[?#].*)?$', url):
            if os.path.isfile(os.path.join(self.wiki_dir, 'index.html')):
                self._load_page_dir(self.wiki_dir)
                if self._page_list.count() > 0:
                    self._page_list.setCurrentRow(0)
                return
        # URL 形如 http://127.0.0.1:PORT/pages/977-机枪悍马车/index.html
        # 从 URL 中提取页面目录名
        match = re.search(r'/pages/([^/]+)/', url)
        if not match:
            return
        dirname = urllib.parse.unquote(match.group(1))
        page_dir = os.path.join(self.wiki_dir, 'pages', dirname)
        if os.path.isdir(page_dir):
            self._load_page_dir(page_dir)
            # 在列表中高亮对应项
            for i in range(self._page_list.count()):
                item = self._page_list.item(i)
                if item.data(Qt.UserRole) == page_dir:
                    self._page_list.setCurrentItem(item)
                    self._page_list.scrollToItem(item)
                    break

    def _load_page_dir(self, page_dir: str):
        """加载指定页面目录到编辑器。"""
        index_html = os.path.join(page_dir, 'index.html')
        if not os.path.isfile(index_html):
            QMessageBox.warning(self, '打开页面', f'找不到 index.html：\n{index_html}')
            return

        self._current_page_dir = page_dir
        dirname = os.path.basename(page_dir) or 'WIKI 首页'
        parts = dirname.split('-', 1)
        self._current_page_name = 'WIKI 首页' if page_dir == self.wiki_dir else (parts[1] if len(parts) == 2 else dirname)
        self._title_label.setText(f'当前页面：{self._current_page_name}')

        # 读取 index.html 中的 body 内容
        try:
            with open(index_html, 'r', encoding='utf-8') as f:
                raw = f.read()
            # 提取 <body>...</body> 之间的内容
            body_match = re.search(r'<body[^>]*>(.*)</body>', raw, re.DOTALL | re.IGNORECASE)
            if body_match:
                content = body_match.group(1).strip()
            else:
                content = raw
            # 将相对路径 ../../images/ 转为绝对路径（file://）以便编辑器显示图片
            images_abs = os.path.join(self.wiki_dir, 'images').replace('\\', '/')
            # 首页位于 wiki 根目录，子页面位于 pages/<id>/，两者资源相对路径不同。
            if page_dir == self.wiki_dir:
                content = re.sub(r'(?<!\.\.)images/', f'file:///{images_abs}/', content)
            else:
                content = content.replace('../../images/', f'file:///{images_abs}/')
        except Exception as e:
            log_error(f'[wiki_editor.py] _load_page_dir: 读取失败 {index_html} - {e}')
            QMessageBox.warning(self, '打开页面', f'读取页面失败：{e}')
            return

        self._bridge.set_content(content)
        # 加载编辑器 HTML（每次切换页面重新加载）
        self._webview.setHtml(_EDITOR_HTML, QUrl('qrc:/'))
        log_info(f'[wiki_editor.py] 已加载页面：{self._current_page_name}')

    # ──────────────────────────────────────────────────────────────────────
    # 保存
    # ──────────────────────────────────────────────────────────────────────
    def _save_current_page(self, callback=None):
        """从编辑器获取 HTML 并写回文件。"""
        if not self._current_page_dir:
            QMessageBox.warning(self, '保存', '请先选择一个页面。')
            return

        def _do_save(html_content):
            try:
                # 将 file:///绝对路径/images/ 还原为相对路径 ../../images/
                images_abs = os.path.join(self.wiki_dir, 'images').replace('\\', '/')
                image_rel = 'images/' if self._current_page_dir == self.wiki_dir else '../../images/'
                html_content = html_content.replace(f'file:///{images_abs}/', image_rel)
                # 也处理 Windows 路径风格
                html_content = re.sub(
                    r'file:///[^"\']*?/images/', image_rel, html_content
                )

                # 写 page.html（纯内容片段）
                page_html_path = os.path.join(self._current_page_dir, 'page.html')
                with open(page_html_path, 'w', encoding='utf-8') as f:
                    f.write(html_content)

                # 保留原 index.html 的 head、脚本和页面属性，只替换 body 内容。
                index_html_path = os.path.join(self._current_page_dir, 'index.html')
                with open(index_html_path, 'r', encoding='utf-8') as f:
                    original_html = f.read()
                body_pattern = re.compile(r'(<body\b[^>]*>).*?(</body\s*>)', re.DOTALL | re.IGNORECASE)
                if body_pattern.search(original_html):
                    full_html = body_pattern.sub(lambda m: m.group(1) + html_content + m.group(2), original_html, count=1)
                else:
                    full_html = original_html + html_content
                with open(index_html_path, 'w', encoding='utf-8') as f:
                    f.write(full_html)

                log_info(f'[wiki_editor.py] 已保存页面：{self._current_page_name}')
                if callback:
                    callback(True)
                else:
                    QMessageBox.information(self, '保存成功', f'页面「{self._current_page_name}」已保存到本地。')
            except Exception as e:
                log_error(f'[wiki_editor.py] _save_current_page: 保存失败 - {e}')
                if callback:
                    callback(False)
                else:
                    QMessageBox.warning(self, '保存失败', f'保存失败：{e}')

        # 从 JS 获取编辑器内容
        self._webview.page().runJavaScript('getEditorHtml()', _do_save)

    def _save_and_publish(self):
        """保存到本地后，触发父窗口的发布流程。"""
        def _after_save(ok):
            if ok:
                # 通知父窗口触发发布
                parent = self.parent()
                if parent and hasattr(parent, '_wiki_sync_push_clicked'):
                    parent._wiki_sync_push_clicked()
                else:
                    QMessageBox.information(self, '保存成功',
                        '页面已保存到本地。\n请在 WIKI 页面点击「发布更改」上传到服务器。')
        self._save_current_page(callback=_after_save)

    # ──────────────────────────────────────────────────────────────────────
    # 图片上传
    # ──────────────────────────────────────────────────────────────────────
    def _upload_image(self):
        """弹出文件选择框，将图片复制到 images/ 目录。"""
        files, _ = QFileDialog.getOpenFileNames(
            self, '选择图片', '',
            '图片文件 (*.png *.jpg *.jpeg *.gif *.webp *.bmp);;所有文件 (*)'
        )
        if not files:
            return
        images_dir = os.path.join(self.wiki_dir, 'images')
        os.makedirs(images_dir, exist_ok=True)
        uploaded = []
        for src in files:
            fname = os.path.basename(src)
            dst = os.path.join(images_dir, fname)
            try:
                shutil.copy2(src, dst)
                uploaded.append(fname)
                log_info(f'[wiki_editor.py] 已上传图片：{fname}')
            except Exception as e:
                log_error(f'[wiki_editor.py] 上传图片失败 {fname}: {e}')
                QMessageBox.warning(self, '上传失败', f'图片 {fname} 上传失败：{e}')
        if uploaded:
            QMessageBox.information(self, '上传成功',
                f'已上传 {len(uploaded)} 张图片到 images/ 目录：\n' + '\n'.join(uploaded))

    def _insert_image_from_dialog(self):
        """JS 请求插入图片时，弹出文件选择框，上传并插入。"""
        # 先上传到 images/
        files, _ = QFileDialog.getOpenFileNames(
            self, '选择要插入的图片', '',
            '图片文件 (*.png *.jpg *.jpeg *.gif *.webp *.bmp);;所有文件 (*)'
        )
        if not files:
            return
        images_dir = os.path.join(self.wiki_dir, 'images')
        os.makedirs(images_dir, exist_ok=True)
        for src in files:
            fname = os.path.basename(src)
            dst = os.path.join(images_dir, fname)
            try:
                shutil.copy2(src, dst)
                # 通知 JS 插入图片
                self._webview.page().runJavaScript(
                    f'insertImageHtml({json.dumps(fname, ensure_ascii=False)})'
                )
                log_info(f'[wiki_editor.py] 已插入图片：{fname}')
            except Exception as e:
                log_error(f'[wiki_editor.py] 插入图片失败 {fname}: {e}')
                QMessageBox.warning(self, '插入失败', f'图片 {fname} 插入失败：{e}')

    # ──────────────────────────────────────────────────────────────────────
    # 新增 / 删除页面
    # ──────────────────────────────────────────────────────────────────────
    def _new_page(self):
        """新增页面：输入名称 → 自动创建目录和模板文件。"""
        name, ok = QInputDialog.getText(self, '新增页面', '请输入新页面名称：')
        if not ok or not name.strip():
            return
        name = name.strip()
        if (name in ('.', '..') or '/' in name or '\\' in name or
                any(ord(ch) < 32 for ch in name)):
            QMessageBox.warning(self, '新增页面', '页面名称包含非法字符。')
            return

        # 计算新 ID（取现有最大 ID + 1）
        pages_dir = os.path.join(self.wiki_dir, 'pages')
        max_id = 0
        if os.path.isdir(pages_dir):
            for entry in os.listdir(pages_dir):
                parts = entry.split('-', 1)
                try:
                    max_id = max(max_id, int(parts[0]))
                except ValueError:
                    pass
        new_id = max_id + 1
        dirname = f'{new_id}-{name}'
        new_dir = os.path.join(pages_dir, dirname)

        if os.path.exists(new_dir):
            QMessageBox.warning(self, '新增页面', f'页面目录已存在：{dirname}')
            return

        try:
            os.makedirs(new_dir, exist_ok=True)
            # 创建模板 index.html
            template_html = (
                f'<!doctype html><html lang="zh-CN">'
                f'<head><meta charset="utf-8"><title>{html.escape(name)}</title></head>'
                f'<body><div class="mw-content-ltr mw-parser-output" dir="ltr" lang="zh">'
                f'<h2><span class="mw-headline">简介</span></h2>'
                f'<p>在这里填写 {html.escape(name)} 的介绍内容。</p>'
                f'</div></body></html>'
            )
            with open(os.path.join(new_dir, 'index.html'), 'w', encoding='utf-8') as f:
                f.write(template_html)
            # page.html 同内容
            with open(os.path.join(new_dir, 'page.html'), 'w', encoding='utf-8') as f:
                f.write(f'<div class="mw-content-ltr mw-parser-output" dir="ltr" lang="zh">'
                        f'<h2><span class="mw-headline">简介</span></h2>'
                        f'<p>在这里填写 {name} 的介绍内容。</p></div>')
            # 空 wikitext
            with open(os.path.join(new_dir, 'page.wikitext'), 'w', encoding='utf-8') as f:
                f.write(f'== 简介 ==\n在这里填写 {name} 的介绍内容。\n')

            log_info(f'[wiki_editor.py] 已新增页面：{dirname}')
            # 刷新列表并打开新页面
            self._load_page_list()
            self._filter_page_list(self._search_box.text())
            self._load_page_dir(new_dir)
            # 高亮新页面
            for i in range(self._page_list.count()):
                item = self._page_list.item(i)
                if item.data(Qt.UserRole) == new_dir:
                    self._page_list.setCurrentItem(item)
                    self._page_list.scrollToItem(item)
                    break
            QMessageBox.information(self, '新增成功', f'页面「{name}」已创建，请编辑内容后保存。')
        except Exception as e:
            log_error(f'[wiki_editor.py] _new_page: 创建失败 - {e}')
            QMessageBox.warning(self, '新增失败', f'创建页面失败：{e}')

    def _delete_current_page(self):
        """删除当前选中的页面目录。"""
        if not self._current_page_dir:
            QMessageBox.warning(self, '删除页面', '请先在左侧列表选择要删除的页面。')
            return
        reply = QMessageBox.question(
            self, '确认删除',
            f'确定要删除页面「{self._current_page_name}」吗？\n此操作不可撤销！',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return
        try:
            shutil.rmtree(self._current_page_dir)
            log_info(f'[wiki_editor.py] 已删除页面：{self._current_page_name}')
            self._current_page_dir = None
            self._current_page_name = ''
            self._title_label.setText('当前页面：未选择')
            self._webview.setHtml('<html><body style="background:#1a1a2e;color:#aaa;padding:40px;font-family:sans-serif;">请从左侧选择页面</body></html>')
            self._load_page_list()
            self._filter_page_list(self._search_box.text())
            QMessageBox.information(self, '删除成功', '页面已删除。请点击「发布更改」同步到服务器。')
        except Exception as e:
            log_error(f'[wiki_editor.py] _delete_current_page: 删除失败 - {e}')
            QMessageBox.warning(self, '删除失败', f'删除失败：{e}')


def _url_decode(s: str) -> str:
    """简单的 URL 解码（不依赖 urllib）。"""
    try:
        import urllib.parse
        return urllib.parse.unquote(s)
    except Exception:
        return s
