import os
import sys
import json
import traceback
from pathlib import Path
from PyQt5 import QtCore, QtGui, QtWidgets

ROOT = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
SKILL = ROOT / "skill" / "SKILL.md"
RUNTIME = ROOT / "runtime"
if not getattr(sys, "frozen", False) and not RUNTIME.exists():
    RUNTIME = ROOT.parent / "dist" / "VXL_AI_Editor" / "runtime"
CODEX = os.environ.get("CODEX_CMD", str(RUNTIME / "codex.cmd"))
CONFIG_FILE = Path(os.environ.get(
    "VXL_AI_CONFIG_OVERRIDE",
    str(ROOT / "config.toml") if getattr(sys, "frozen", False)
    else str(Path(__file__).resolve().parent / "config.toml"),
))


def log_error(message):
    try:
        logdir = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "VXL_AI_Editor"
        logdir.mkdir(parents=True, exist_ok=True)
        with (logdir / "crash.log").open("a", encoding="utf-8") as f:
            f.write("\n" + "=" * 72 + "\n" + message + "\n")
    except Exception:
        pass


class CodexProcess(QtCore.QObject):
    activity = QtCore.pyqtSignal(dict)
    completed = QtCore.pyqtSignal(int)

    def __init__(self, prompt, cwd, parent=None):
        super().__init__(parent)
        self.prompt, self.cwd = prompt, cwd
        self.proc = QtCore.QProcess(parent)
        self.proc.setWorkingDirectory(cwd)
        self.proc.setProcessChannelMode(QtCore.QProcess.SeparateChannels)
        self.proc.readyReadStandardOutput.connect(self.read_output)
        self.proc.readyReadStandardError.connect(self.read_error)
        self.proc.errorOccurred.connect(lambda error: self.handle_process_error(error))
        self.proc.finished.connect(lambda code, status: self.handle_process_finished(code, status))
        self.buffer = ""
        env = QtCore.QProcessEnvironment.systemEnvironment()
        config = {}
        if CONFIG_FILE.exists():
            try:
                import tomllib
                config = tomllib.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            except Exception:
                try:
                    import tomli
                    config = tomli.loads(CONFIG_FILE.read_text(encoding="utf-8"))
                except Exception as exc:
                    raise RuntimeError("config.toml parsing failed: " + str(exc))
        api_key = config.get("api_key", "").strip()
        if api_key:
            env.insert("OPENAI_API_KEY", api_key)
        if not api_key:
            QtCore.QTimer.singleShot(0, lambda: self.activity.emit({"kind":"error", "text":"api_key is empty in config.toml"}))
        node = str(RUNTIME / "node")
        if Path(node).exists():
            env.insert("PATH", node + os.pathsep + env.value("PATH"))
        # Isolate the bundled CLI from unrelated per-user Codex config files.
        codex_home = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "VXL_AI_Editor" / "codex_home"
        codex_home.mkdir(parents=True, exist_ok=True)
        # The API key belongs in the child environment; the remaining TOML
        # config must also be visible to Codex so it uses the configured route.
        if CONFIG_FILE.exists():
            codex_config = "\n".join(
                line for line in CONFIG_FILE.read_text(encoding="utf-8").splitlines()
                if not line.lstrip().startswith("api_key =")
            ) + "\n"
            (codex_home / "config.toml").write_text(codex_config, encoding="utf-8")
        env.insert("CODEX_HOME", str(codex_home))
        self.proc.setProcessEnvironment(env)

    def start(self):
        codex = RUNTIME / "node_modules" / "@openai" / "codex" / "node_modules" / "@openai" / "codex-win32-x64" / "vendor" / "x86_64-pc-windows-msvc" / "bin" / "codex.exe"
        args = ["exec", "--json", "--cd", self.cwd, "--sandbox", "danger-full-access", "--skip-git-repo-check", "-"]
        self.activity.emit({"kind": "status", "text": "Codex is starting..."})
        self.proc.setWorkingDirectory(self.cwd)
        self.proc.start(str(codex), args)

    def handle_process_error(self, error):
        if error == QtCore.QProcess.FailedToStart:
            msg = "Codex failed to start: " + self.proc.errorString()
            self.activity.emit({"kind": "error", "text": msg})
            log_error(msg)
            self.completed.emit(-1)

    def read_output(self):
        self.buffer += bytes(self.proc.readAllStandardOutput()).decode("utf-8", "replace")
        while "\n" in self.buffer:
            line, self.buffer = self.buffer.split("\n", 1)
            self.parse_line(line.strip())

    def read_error(self):
        # stderr is diagnostic text, often emitted in the Windows console code page.
        raw = bytes(self.proc.readAllStandardError())
        if not raw:
            return
        text = raw.decode("utf-8", "replace")
        if "\ufffd" in text:
            for encoding in ("gb18030", "cp1252"):
                try:
                    text = raw.decode(encoding)
                    break
                except UnicodeDecodeError:
                    continue
        self.activity.emit({"kind": "error", "text": text.strip()})

    def parse_line(self, line):
        if not line:
            return
        try:
            obj = json.loads(line)
        except Exception:
            self.activity.emit({"kind": "error", "text": line})
            return
        typ = obj.get("type", "")
        item = obj.get("item") or {}
        itype = item.get("type", "")
        if typ == "thread.started":
            self.activity.emit({"kind": "status", "text": "Codex session started"})
        elif typ == "turn.started":
            self.activity.emit({"kind": "thinking", "text": "Analyzing task..."})
        elif typ == "item.started":
            if itype in ("command_execution", "shell"):
                self.activity.emit({"kind": "action", "text": "Executing a command"})
            elif itype == "file_change":
                self.activity.emit({"kind": "action", "text": "Updating files"})
        elif typ == "item.updated":
            if itype in ("reasoning", "analysis"):
                summary = item.get("text") or item.get("summary") or "Analyzing the approach..."
                self.activity.emit({"kind": "thinking", "text": str(summary)})
            elif itype in ("command_execution", "shell"):
                self.activity.emit({"kind": "command", "text": item.get("command") or "Command running..."})
        elif typ == "item.completed":
            if itype in ("agent_message", "assistant_message"):
                self.activity.emit({"kind": "answer", "text": item.get("text", "")})
            elif itype == "file_change":
                for change in item.get("changes", []):
                    self.activity.emit({"kind": "file", "text": change.get("path", "") + " | " + change.get("kind", "")})
            elif itype in ("command_execution", "shell"):
                pass
        elif typ == "turn.completed":
            self.activity.emit({"kind": "status", "text": "Turn completed"})
        elif typ == "turn.failed":
            self.activity.emit({"kind": "error", "text": json.dumps(obj.get("error", obj), ensure_ascii=False)})
        elif typ == "error":
            self.activity.emit({"kind": "error", "text": obj.get("message", str(obj))})

    def handle_process_finished(self, code, status):
        if self.buffer.strip():
            self.parse_line(self.buffer.strip())
        self.completed.emit(code)

    def send_prompt(self):
        if self.proc.state() == QtCore.QProcess.Running:
            self.proc.write(self.prompt.encode("utf-8"))
            self.proc.closeWriteChannel()

    def stop(self):
        if self.proc.state() != QtCore.QProcess.NotRunning:
            self.proc.kill()


class Window(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("VXL AI Studio")
        self.resize(1280, 850)
        self.setMinimumSize(980, 680)
        self.proc = None
        self._finished_processes = []
        self.chat_history = []
        self.setStyleSheet("""
        QWidget { background:#0b1020; color:#e6eaf2; font-family:'Microsoft YaHei UI'; font-size:10pt }
        QFrame#Card { background:#121a2b; border:1px solid #243149; border-radius:14px }
        QLabel#Title { font-size:25pt; font-weight:700; color:#f7f9fc }
        QLabel#Sub { color:#91a0b8; font-size:10pt }
        QLineEdit,QPlainTextEdit { background:#0d1423; border:1px solid #293650; border-radius:9px; padding:10px; color:#e9eef8; selection-background-color:#5b8cff }
        QLineEdit:focus,QPlainTextEdit:focus { border:1px solid #648cff }
        QPushButton { background:#1b263a; border:1px solid #34445e; border-radius:9px; padding:10px 16px; font-weight:600 }
        QPushButton:hover { background:#263752 }
        QPushButton#Primary { background:#4778f5; border:0; color:white; padding:12px 22px }
        QPushButton#Primary:hover { background:#5b88ff }
        QPushButton#Stop { color:#ff9696 }
        QScrollBar:vertical { background:#0d1423; width:10px }
        QScrollBar::handle:vertical { background:#34435d; border-radius:5px; min-height:24px }
        """)
        self.build_ui()

    def card(self):
        frame = QtWidgets.QFrame(); frame.setObjectName("Card"); return frame

    def label(self, text):
        label = QtWidgets.QLabel(text); label.setStyleSheet("color:#aab6c9;font-size:9pt;font-weight:600"); return label

    def section(self, title, subtitle):
        widget = QtWidgets.QWidget(); layout = QtWidgets.QVBoxLayout(widget); layout.setContentsMargins(0,0,0,0); layout.setSpacing(3)
        top = QtWidgets.QLabel(title); top.setStyleSheet("font-size:13pt;font-weight:700")
        sub = QtWidgets.QLabel(subtitle); sub.setWordWrap(True); sub.setStyleSheet("color:#91a0b8;font-size:9pt")
        layout.addWidget(top); layout.addWidget(sub); return widget

    def build_ui(self):
        base = QtWidgets.QWidget()
        self.setCentralWidget(base)
        outer = QtWidgets.QVBoxLayout(base)
        outer.setContentsMargins(24, 18, 24, 18)
        outer.setSpacing(14)

        header = QtWidgets.QHBoxLayout()
        brand = QtWidgets.QVBoxLayout()
        title = QtWidgets.QLabel("VXL AI Studio")
        title.setObjectName("Title")
        subtitle = QtWidgets.QLabel("Voxel normal workflow · Powered by Codex")
        subtitle.setObjectName("Sub")
        brand.addWidget(title)
        brand.addWidget(subtitle)
        header.addLayout(brand)
        header.addStretch()
        self.badge = QtWidgets.QLabel()
        self.set_badge("ready")
        header.addWidget(self.badge)
        outer.addLayout(header)

        workspace = self.card()
        workspace_layout = QtWidgets.QVBoxLayout(workspace)
        workspace_layout.setContentsMargins(16, 12, 16, 12)
        workspace_layout.setSpacing(7)
        workspace_layout.addWidget(self.label("工作目录"))
        path_row = QtWidgets.QHBoxLayout()
        self.cwd = QtWidgets.QLineEdit(str(ROOT.parent))
        self.cwd.setMinimumHeight(40)
        browse = QtWidgets.QPushButton("浏览…")
        browse.setMinimumHeight(40)
        browse.clicked.connect(self.pick_dir)
        path_row.addWidget(self.cwd, 1)
        path_row.addWidget(browse)
        workspace_layout.addLayout(path_row)
        outer.addWidget(workspace)

        chat = self.card()
        chat_layout = QtWidgets.QVBoxLayout(chat)
        chat_layout.setContentsMargins(16, 14, 16, 14)
        chat_layout.setSpacing(10)
        chat_header = QtWidgets.QHBoxLayout()
        chat_header.addWidget(self.section("对话", "描述你想完成的 VXL 处理任务"))
        chat_header.addStretch()
        clear = QtWidgets.QPushButton("清空对话")
        clear.clicked.connect(self.feed_clear)
        chat_header.addWidget(clear)
        chat_layout.addLayout(chat_header)

        self.feed = QtWidgets.QListWidget()
        self.feed.setObjectName("ChatHistory")
        self.feed.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.feed.setSpacing(8)
        self.feed.setStyleSheet("QListWidget#ChatHistory{background:#0d1423;border:1px solid #202c40;border-radius:10px;padding:12px} QListWidget::item{border:0;padding:0}")
        chat_layout.addWidget(self.feed, 1)

        composer = QtWidgets.QHBoxLayout()
        composer.setSpacing(10)
        self.prompt = QtWidgets.QPlainTextEdit()
        self.prompt.setObjectName("Composer")
        self.prompt.setMinimumHeight(76)
        self.prompt.setMaximumHeight(130)
        self.prompt.setPlaceholderText("输入消息…（Ctrl+Enter 发送）")
        self.prompt.installEventFilter(self)
        composer.addWidget(self.prompt, 1)
        buttons = QtWidgets.QVBoxLayout()
        self.run_button = QtWidgets.QPushButton("发送")
        self.run_button.setMinimumSize(100, 44)
        self.run_button.setObjectName("Primary")
        self.run_button.clicked.connect(self.start)
        self.stop_button = QtWidgets.QPushButton("停止")
        self.stop_button.setMinimumSize(100, 40)
        self.stop_button.setObjectName("Stop")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop)
        buttons.addWidget(self.run_button)
        buttons.addWidget(self.stop_button)
        buttons.addStretch()
        composer.addLayout(buttons)
        chat_layout.addLayout(composer)
        outer.addWidget(chat, 1)

        footer = QtWidgets.QLabel("内置技能  vxl-normal-reset  ·  Codex runtime bundled")
        footer.setStyleSheet("color:#64748b;font-size:9pt")
        outer.addWidget(footer)

    def feed_clear(self):
        if self.proc is None:
            self.feed.clear()
            self.chat_history.clear()

    def set_badge(self, state):
        states={"ready":"READY","running":"RUNNING","done":"COMPLETED","error":"ERROR"}
        self.badge.setText("● "+states[state])
        colors={"ready":"#66d9a3","running":"#9cc0ff","done":"#66d9a3","error":"#ff9999"}
        self.badge.setStyleSheet("color:%s;background:#172746;border:1px solid #35588d;border-radius:14px;padding:8px 14px;font-weight:bold"%colors[state])

    def pick_dir(self):
        directory=QtWidgets.QFileDialog.getExistingDirectory(self,"\u9009\u62e9\u5de5\u4f5c\u76ee\u5f55",self.cwd.text())
        if directory:self.cwd.setText(directory)

    def add_event(self, kind, text):
        if not text:
            return
        if kind in ("status", "detail"):
            return
        if kind == "answer":
            self.chat_history.append(("assistant", text))
        titles={"user":"You","answer":"VXL AI","thinking":"Thinking","action":"Action","command":"Command","file":"File","error":"Error","status":"Status","detail":"Output"}
        colors={"user":"#9bbcff","answer":"#8fe0b2","thinking":"#8c9bb3","action":"#77a7ff","command":"#85d6c1","file":"#d7b76d","error":"#ff8888","status":"#7f91ae","detail":"#9aa7bb"}
        item = QtWidgets.QListWidgetItem()
        row = QtWidgets.QWidget()
        row_layout = QtWidgets.QHBoxLayout(row)
        row_layout.setContentsMargins(2, 1, 2, 1)
        bubble = QtWidgets.QFrame()
        bubble.setMaximumWidth(850)
        bubble.setStyleSheet("QFrame{background:%s;border:1px solid #28364e;border-radius:12px}" % ("#172746" if kind == "user" else "#121a2b"))
        bubble_layout = QtWidgets.QVBoxLayout(bubble)
        bubble_layout.setContentsMargins(13, 9, 13, 9)
        bubble_layout.setSpacing(5)
        caption = QtWidgets.QLabel(titles.get(kind, "Message"))
        caption.setStyleSheet("color:%s;font-weight:700;font-size:9pt;background:transparent;border:0" % colors.get(kind, "#9aa7bb"))
        bubble_layout.addWidget(caption)
        content = QtWidgets.QLabel(text)
        content.setWordWrap(True)
        content.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
        content.setStyleSheet("color:#d7deea;font-size:10pt;background:transparent;border:0")
        bubble_layout.addWidget(content)
        if kind == "user":
            row_layout.addStretch(1)
            row_layout.addWidget(bubble, 0, QtCore.Qt.AlignRight)
        else:
            row_layout.addWidget(bubble, 0, QtCore.Qt.AlignLeft)
            row_layout.addStretch(1)
        self.feed.addItem(item)
        self.feed.setItemWidget(item, row)
        item.setSizeHint(row.sizeHint())
        self.feed.scrollToBottom()

    def eventFilter(self, watched, event):
        if watched is self.prompt and event.type() == QtCore.QEvent.KeyPress:
            if event.key() in (QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter) and event.modifiers() & QtCore.Qt.ControlModifier:
                self.start()
                return True
        return super().eventFilter(watched, event)

    def start(self):
        text=self.prompt.toPlainText().strip()
        if not text:
            self.add_event("error", "\u8bf7\u5148\u5199\u4e0b\u4efb\u52a1\u63cf\u8ff0\u3002"); return
        if not CONFIG_FILE.exists():
            self.add_event("error", "\u627e\u4e0d\u5230\u914d\u7f6e\u6587\u4ef6\uff1a"+str(CONFIG_FILE)); return
        if not SKILL.exists():
            self.add_event("error", "\u627e\u4e0d\u5230\u5185\u7f6e skill\uff1a"+str(SKILL)); return
        self.add_event("user", text)
        self.chat_history.append(("user", text))
        self.prompt.clear()
        cwd=str(Path(self.cwd.text()).expanduser().resolve())
        transcript = "\n\n".join(("User" if role == "user" else "Assistant") + ":\n" + message for role, message in self.chat_history)
        prompt=("You are using VXL AI Studio. Read and follow the bundled skill at: "+str(SKILL)+". Continue this conversation and respond to the latest user message. Provide brief progress updates in Chinese. For VXL processing tasks, at completion list absolute paths for the output VXL, eight-direction images, comparison image, and report.json.\n\nConversation:\n"+transcript)
        self.add_event("status", "\u4efb\u52a1\u5df2\u63d0\u4ea4 \u00b7 \u5de5\u4f5c\u76ee\u5f55\uff1a"+cwd)
        self.set_badge("running"); self.run_button.setEnabled(False); self.stop_button.setEnabled(True)
        try:
            self.proc=CodexProcess(prompt,cwd,self)
            self.proc.activity.connect(lambda event:self.add_event(event.get("kind","status"),event.get("text","")))
            self.proc.completed.connect(self.on_codex_finished)
            self.proc.proc.started.connect(self.proc.send_prompt)
            self.proc.start()
        except Exception as exc:
            log_error(traceback.format_exc()); self.add_event("error",str(exc)); self.on_codex_finished(-1)

    def on_codex_finished(self, code):
        self.set_badge("done" if code==0 else "error")
        self.add_event("status", "Codex exit code: "+str(code))
        self.run_button.setEnabled(True); self.stop_button.setEnabled(False)
        finished_proc = self.proc
        self.proc = None
        if finished_proc is not None:
            self._finished_processes.append(finished_proc)
            QtCore.QTimer.singleShot(0, lambda proc=finished_proc: self._release_process(proc))

    def _release_process(self, proc):
        if proc in self._finished_processes:
            self._finished_processes.remove(proc)
            proc.deleteLater()

    def stop(self):
        if self.proc:
            self.proc.stop(); self.add_event("status", "Stop requested")

    def closeEvent(self, event):
        if self.proc:self.proc.stop()
        event.accept()


def excepthook(exc_type, exc_value, exc_tb):
    detail="".join(traceback.format_exception(exc_type,exc_value,exc_tb)); log_error(detail)
    try:
        QtWidgets.QMessageBox.critical(None,"VXL AI Studio Error","An unexpected error occurred. Log: LocalAppData\\VXL_AI_Editor\\crash.log\n\n"+str(exc_value))
    except Exception:
        pass


if __name__ == "__main__":
    sys.excepthook = excepthook
    app = QtWidgets.QApplication(sys.argv)
    app.setStyle("Fusion")
    window = Window()
    window.show()
    sys.exit(app.exec_())
