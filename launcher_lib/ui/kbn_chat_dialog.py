# -*- coding: utf-8 -*-
"""看板娘 AI 对话框

双击看板娘时弹出，支持用户输入问题，调用 GLM-4-Flash API 获取回复。
"""
import json
import urllib.request
import urllib.error

from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTextEdit,
    QLineEdit, QPushButton, QLabel, QSizePolicy
)
from PyQt5.QtGui import QFont


# ── GLM-4-Flash API Key（在此填写你的智谱 API Key）──────────────────────────
GLM_API_KEY = "a254c00adb9d4ca39fb16799dcfe1d93.AjOWIJH4qWZ4fqhN"   # 例如 "your_api_key_here"
GLM_API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
# ────────────────────────────────────────────────────────────────────────────


# 默认系统提示词
DEFAULT_SYSTEM_PROMPT = (
    "你是红色警戒：世界战火启动器的专属助手看板娘，熟悉游戏内容、单位、阵营和联机玩法。"
    "回答时语气亲切活泼，尽量简洁，必要时可以使用 Markdown 格式。"
)

# 需要展示给 AI 的单位属性（精简版，避免 token 过多）
_WAW_UNIT_ATTRS = [
    'strength', 'armor', 'cost', 'speed', 'sight', 'techlevel',
    'primary', 'secondary', 'owner', 'prerequisite',
]
# 单位类型标签
_UNIT_TYPE_LABELS = {
    'infantrytypes': '步兵',
    'vehicletypes':  '载具',
    'aircrafttypes': '飞机',
    'buildingtypes': '建筑',
}


def build_waw_context(rulesmd_value, csf_value, max_units: int = 800) -> str:
    """将 rulesmd + csf 数据整理成精简文本，供 AI 理解游戏单位信息。

    返回格式示例：
        ## WAW 游戏单位数据
        [载具] 超重型突击坦克 (HTNK): 生命值=1200, 护甲=heavy, 造价=2000, ...
        ...

    参数:
        rulesmd_value: rulesmd.ini 解析后的字典
        csf_value:     ra2md.csf 解析后的字典
        max_units:     最多包含的单位数量，避免 token 超限
    """
    if not rulesmd_value or not csf_value:
        return ""

    lines = ["## WAW 游戏单位数据（可通过中文名或ID查询）"]
    count = 0
    type_keys = ['infantrytypes', 'vehicletypes', 'aircrafttypes', 'buildingtypes']

    for type_key in type_keys:
        if type_key not in rulesmd_value:
            continue
        type_label = _UNIT_TYPE_LABELS.get(type_key, type_key)
        types_dict = rulesmd_value[type_key]

        for _, unit_id in types_dict.items():
            if count >= max_units:
                break
            if unit_id not in rulesmd_value:
                continue
            unit_info = rulesmd_value[unit_id]
            if 'uiname' not in unit_info:
                continue
            # 过滤 AI 专用单位
            if unit_info.get('techlevel', '') == '-1':
                continue
            prereq = unit_info.get('prerequisite', '')
            if prereq == 'unitlock' and unit_id.lower().endswith('ai'):
                base_id = unit_id[:-2]
                if base_id in rulesmd_value:
                    continue

            # 获取中文名
            ui_name = unit_info['uiname'].split(':')[-1]
            csf_key = f'name:{ui_name}'
            cn_name = csf_value.get(csf_key, {}).get('text', unit_id)

            # 收集属性
            attrs = []
            for attr in _WAW_UNIT_ATTRS:
                val = unit_info.get(attr, '')
                if val:
                    attrs.append(f"{attr}={val}")

            line = f"[{type_label}] {cn_name} ({unit_id}): {', '.join(attrs)}"
            lines.append(line)
            count += 1

    lines.append(f"\n共 {count} 个单位。查询时请先通过中文名找到单位ID，再说明其属性。")
    return "\n".join(lines)


class GlmWorker(QThread):
    """后台线程：调用 GLM-4-Flash API，避免阻塞 UI"""
    finished = pyqtSignal(str)   # 成功：返回回复文本
    error = pyqtSignal(str)      # 失败：返回错误信息

    def __init__(self, question: str, api_key: str, system_prompt: str = ""):
        super().__init__()
        self.question = question
        self.api_key = api_key
        self.system_prompt = system_prompt

    def run(self):
        try:
            messages = []
            if self.system_prompt:
                messages.append({"role": "system", "content": self.system_prompt})
            messages.append({"role": "user", "content": self.question})

            payload = json.dumps({
                "model": "glm-4-flash",
                "messages": messages,
                "temperature": 0.7,
                "max_tokens": 1024,
            }).encode("utf-8")

            req = urllib.request.Request(
                GLM_API_URL,
                data=payload,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.api_key}",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read().decode("utf-8"))
            reply = result["choices"][0]["message"]["content"]
            self.finished.emit(reply)
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            self.error.emit(f"HTTP {e.code}：{body}")
        except Exception as e:
            self.error.emit(f"请求失败：{e}")


class KbnChatDialog(QDialog):
    """看板娘 AI 对话框"""

    def __init__(self, parent=None, api_key: str = "", system_prompt: str = "",
                 waw_context: str = ""):
        super().__init__(parent)
        self.api_key = api_key or GLM_API_KEY
        self._base_system_prompt = system_prompt or DEFAULT_SYSTEM_PROMPT
        self._waw_context = waw_context
        self.system_prompt = self._build_full_prompt()
        self._worker = None
        self._setup_ui()

    def _build_full_prompt(self) -> str:
        """将基础系统提示词与游戏数据上下文拼接"""
        if self._waw_context:
            return self._base_system_prompt + "\n\n" + self._waw_context
        return self._base_system_prompt

    def update_waw_context(self, waw_context: str):
        """更新游戏数据上下文（数据加载完成后调用）"""
        self._waw_context = waw_context
        self.system_prompt = self._build_full_prompt()

    def _setup_ui(self):
        self.setWindowTitle("✨ 问问看板娘")
        self.setMinimumSize(480, 400)
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)

        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.setContentsMargins(12, 12, 12, 12)

        # 回复区域
        self.reply_area = QTextEdit()
        self.reply_area.setReadOnly(True)
        self.reply_area.setPlaceholderText("回复将显示在这里……")
        self.reply_area.setFont(QFont("微软雅黑", 10))
        self.reply_area.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout.addWidget(self.reply_area)

        # 输入区域
        input_layout = QHBoxLayout()
        self.input_line = QLineEdit()
        self.input_line.setPlaceholderText("输入你的问题，按 Enter 发送……")
        self.input_line.setFont(QFont("微软雅黑", 10))
        self.input_line.returnPressed.connect(self._send)
        input_layout.addWidget(self.input_line)

        self.send_btn = QPushButton("发送")
        self.send_btn.setFixedWidth(64)
        self.send_btn.clicked.connect(self._send)
        input_layout.addWidget(self.send_btn)
        layout.addLayout(input_layout)

        # 状态提示
        self.status_label = QLabel("")
        self.status_label.setAlignment(Qt.AlignRight)
        layout.addWidget(self.status_label)

        # API Key 未配置时提示
        if not self.api_key:
            self.reply_area.setPlainText(
                "⚠️ 尚未配置 GLM API Key。\n\n"
                "请在 launcher_lib/ui/kbn_chat_dialog.py 顶部填写 GLM_API_KEY，\n"
                "或在 user_config 中配置 glm_api_key。"
            )
            self.send_btn.setEnabled(False)
            self.input_line.setEnabled(False)

    def _send(self):
        question = self.input_line.text().strip()
        if not question:
            return
        if not self.api_key:
            return

        # 禁用输入，显示等待状态
        self.input_line.setEnabled(False)
        self.send_btn.setEnabled(False)
        self.status_label.setText("⏳ 正在思考中……")

        # 在回复区追加用户问题
        self.reply_area.append(f"<b>你：</b>{question}")
        self.reply_area.append("")
        self.input_line.clear()

        # 启动后台线程
        self._worker = GlmWorker(question, self.api_key, self.system_prompt)
        self._worker.finished.connect(self._on_reply)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_reply(self, text: str):
        self.reply_area.append(f"<b>看板娘：</b>")
        self.reply_area.append(text)
        self.reply_area.append("")
        self._reset_input()

    def _on_error(self, msg: str):
        self.reply_area.append(f"<span style='color:red'>❌ {msg}</span>")
        self.reply_area.append("")
        self._reset_input()

    def _reset_input(self):
        self.status_label.setText("")
        self.input_line.setEnabled(True)
        self.send_btn.setEnabled(True)
        self.input_line.setFocus()
        # 滚动到底部
        self.reply_area.verticalScrollBar().setValue(
            self.reply_area.verticalScrollBar().maximum()
        )
