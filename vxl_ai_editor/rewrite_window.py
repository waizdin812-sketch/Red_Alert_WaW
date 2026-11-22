from pathlib import Path
p=Path('vxl_ai_editor/app.py')
s=p.read_text(encoding='utf-8')
a=s.index('class Window(QtWidgets.QMainWindow):')
b=s.index('\ndef excepthook',a)
r='''class Window(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("VXL AI Studio")
        self.resize(1280, 850)
        self.setMinimumSize(980, 680)
        self.proc = None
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
        base = QtWidgets.QWidget(); self.setCentralWidget(base); outer = QtWidgets.QVBoxLayout(base)
        outer.setContentsMargins(26,20,26,22); outer.setSpacing(16)
        header = QtWidgets.QHBoxLayout(); brand = QtWidgets.QVBoxLayout()
        title = QtWidgets.QLabel("VXL AI Studio"); title.setObjectName("Title")
        subtitle = QtWidgets.QLabel("Voxel normal workflow · Powered by Codex"); subtitle.setObjectName("Sub")
        brand.addWidget(title); brand.addWidget(subtitle); header.addLayout(brand); header.addStretch()
        self.badge = QtWidgets.QLabel(); self.set_badge("ready"); header.addWidget(self.badge); outer.addLayout(header)
        body = QtWidgets.QHBoxLayout(); body.setSpacing(16); outer.addLayout(body,1)
        scroll = QtWidgets.QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff); scroll.setMinimumWidth(455); scroll.setMaximumWidth(475); body.addWidget(scroll)
        left = QtWidgets.QWidget(); scroll.setWidget(left); left_layout = QtWidgets.QVBoxLayout(left)
        left_layout.setContentsMargins(0,0,5,0); left_layout.setSpacing(14)
        config = self.card(); config_layout = QtWidgets.QVBoxLayout(config); config_layout.setContentsMargins(18,18,18,18); config_layout.setSpacing(12)
        config_layout.addWidget(self.section("工作区设置","建议选择游戏根目录，便于查找原版素材"))
        self.cwd = QtWidgets.QLineEdit(str(ROOT.parent)); self.cwd.setMinimumHeight(42)
        browse = QtWidgets.QPushButton("浏览文件夹"); browse.setMinimumHeight(42); browse.clicked.connect(self.pick_dir)
        config_layout.addWidget(self.label("游戏/项目根目录")); path_row=QtWidgets.QHBoxLayout(); path_row.setSpacing(8); path_row.addWidget(self.cwd,1); path_row.addWidget(browse); config_layout.addLayout(path_row)
        hint=QtWidgets.QLabel("选择包含 ra2.mix / ra2md.mix 或素材资源与工具的目录。Codex 会从这里查找原版 VXL、palette、VPL 和处理脚本。若目标素材在别处，也可直接选素材目录。")
        hint.setWordWrap(True); hint.setMinimumHeight(82); hint.setStyleSheet("color:#a4b2c7;font-size:9pt"); config_layout.addWidget(hint)
        config_layout.addWidget(self.label("OpenAI API Key")); self.key=QtWidgets.QLineEdit(); self.key.setMinimumHeight(42); self.key.setEchoMode(QtWidgets.QLineEdit.Password); self.key.setPlaceholderText("粘贴 sk-... API Key"); config_layout.addWidget(self.key)
        note=QtWidgets.QLabel("密钥仅用于当前会话，不会保存到配置文件。"); note.setWordWrap(True); note.setMinimumHeight(28); note.setStyleSheet("color:#91a0b8;font-size:9pt"); config_layout.addWidget(note); left_layout.addWidget(config)
        task=self.card(); task_layout=QtWidgets.QVBoxLayout(task); task_layout.setContentsMargins(18,18,18,18); task_layout.setSpacing(12)
        task_layout.addWidget(self.section("任务描述","用自然语言告诉 AI 你希望完成什么"))
        self.prompt=QtWidgets.QPlainTextEdit(); self.prompt.setMinimumHeight(200); self.prompt.setPlaceholderText("例如：\\n处理 D:/mods/nordic 下所有 VXL，参考官方光棱坦克的法线风格。请输出修正后的模型、八方向前后对比图和处理报告。")
        task_layout.addWidget(self.prompt); buttons=QtWidgets.QHBoxLayout()
        self.run_button=QtWidgets.QPushButton("✦  开始处理"); self.run_button.setMinimumHeight(46); self.run_button.setObjectName("Primary"); self.run_button.clicked.connect(self.start)
        self.stop_button=QtWidgets.QPushButton("停止"); self.stop_button.setMinimumHeight(46); self.stop_button.setObjectName("Stop"); self.stop_button.setEnabled(False); self.stop_button.clicked.connect(self.stop)
        buttons.addWidget(self.run_button,1); buttons.addWidget(self.stop_button); task_layout.addLayout(buttons); left_layout.addWidget(task)
        panel=self.card(); body.addWidget(panel,1); panel_layout=QtWidgets.QVBoxLayout(panel); panel_layout.setContentsMargins(18,16,18,16); panel_layout.setSpacing(10)
        panel_header=QtWidgets.QHBoxLayout(); panel_header.addWidget(self.section("任务活动","AI 进度、执行动作与交付信息")); panel_header.addStretch()
        clear=QtWidgets.QPushButton("清空记录"); clear.clicked.connect(lambda: self.feed.clear()); panel_header.addWidget(clear); panel_layout.addLayout(panel_header)
        self.feed=QtWidgets.QListWidget(); self.feed.setFrameShape(QtWidgets.QFrame.NoFrame); self.feed.setSpacing(8)
        self.feed.setStyleSheet("QListWidget{background:#0d1423;border:1px solid #202c40;border-radius:10px;padding:10px} QListWidget::item{border:0;padding:0}"); panel_layout.addWidget(self.feed,1)
        footer=QtWidgets.QLabel("内置技能  vxl-normal-reset  ·  Codex runtime bundled"); footer.setStyleSheet("color:#64748b;font-size:9pt"); outer.addWidget(footer)

    def set_badge(self, state):
        values={"ready":("●  READY","#66d9a3","#102a27","#205146"),"running":("●  RUNNING","#9cc0ff","#172746","#35588d"),"done":("●  COMPLETED","#66d9a3","#102a27","#205146"),"error":("●  ERROR","#ff9999","#301c24","#693544")}
        text,color,bg,border=values[state]; self.badge.setText(text); self.badge.setStyleSheet("color:%s;background:%s;border:1px solid %s;border-radius:14px;padding:8px 14px;font-weight:bold"%(color,bg,border))

    def pick_dir(self):
        directory=QtWidgets.QFileDialog.getExistingDirectory(self,"选择工作目录",self.cwd.text())
        if directory:self.cwd.setText(directory)

    def add_event(self, kind, text):
        if not text:return
        styles={"thinking":("◌","#8c9bb3","思考摘要"),"action":("⚙","#77a7ff","操作"),"command":("›","#85d6c1","执行命令"),"file":("▣","#d7b76d","文件"),"answer":("✦","#8fe0b2","Codex 回复"),"error":("!","#ff8888","错误"),"status":("●","#7f91ae","状态"),"detail":("·","#9aa7bb","命令输出")}
        icon,color,label=styles.get(kind,("·","#9aa7bb","活动")); item=QtWidgets.QListWidgetItem(); card=QtWidgets.QWidget(); layout=QtWidgets.QVBoxLayout(card)
        layout.setContentsMargins(10,8,10,8); layout.setSpacing(5); heading=QtWidgets.QHBoxLayout()
        mark=QtWidgets.QLabel(icon); mark.setStyleSheet("color:%s;font-weight:bold;font-size:12pt"%color); caption=QtWidgets.QLabel(label); caption.setStyleSheet("color:%s;font-weight:700;font-size:9pt"%color)
        heading.addWidget(mark); heading.addWidget(caption); heading.addStretch(); layout.addLayout(heading)
        content=QtWidgets.QLabel(text); content.setWordWrap(True); content.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse); content.setStyleSheet("color:#d7deea;font-size:9pt"); layout.addWidget(content)
        self.feed.addItem(item); self.feed.setItemWidget(item,card); item.setSizeHint(card.sizeHint()); self.feed.scrollToBottom()

    def start(self):
        text=self.prompt.toPlainText().strip()
        if not text:self.add_event("error","请先写下任务描述。"); return
        if not self.key.text().strip():self.add_event("error","请先输入 OpenAI API Key。"); return
        if not SKILL.exists():self.add_event("error","找不到内置 skill："+str(SKILL)); return
        cwd=str(Path(self.cwd.text()).expanduser().resolve())
        prompt=("你正在使用 VXL AI Studio。请先读取并遵循内置 skill 文件："+str(SKILL)+"。按用户要求实际完成任务。用简短中文提供进度说明。完成后明确列出输出 VXL、八方向图、对比图和 report.json 的绝对路径。\\n\\n用户任务：\\n"+text)
        self.add_event("status","任务已提交 · 工作目录："+cwd); self.set_badge("running"); self.run_button.setEnabled(False); self.stop_button.setEnabled(True)
        self.proc=CodexProcess(prompt,cwd,self.key.text().strip(),self)
        self.proc.event.connect(lambda event:self.add_event(event.get("kind","status"),event.get("text","")))
        self.proc.completed.connect(self.on_codex_finished); self.proc.proc.started.connect(self.proc.send_prompt); self.proc.start()

    def on_codex_finished(self, code):
        self.set_badge("done" if code==0 else "error"); self.add_event("status","Codex 进程结束，退出码 "+str(code))
        self.run_button.setEnabled(True); self.stop_button.setEnabled(False); self.proc=None

    def stop(self):
        if self.proc:self.proc.stop(); self.add_event("status","已请求停止 Codex 任务")

    def closeEvent(self, event):
        if self.proc:self.proc.stop()
        event.accept()

'''
s=s[:a]+r+s[b:]
p.write_text(s,encoding='utf-8')
