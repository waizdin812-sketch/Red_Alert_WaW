from pathlib import Path
p=Path('vxl_ai_editor/app.py');s=p.read_text(encoding='utf-8')
a=s.index('    def set_badge(self, state):');b=s.index('    def add_event(self, kind, text):',a)
r='''    def set_badge(self, state):
        states={"ready":"READY","running":"RUNNING","done":"COMPLETED","error":"ERROR"}
        self.badge.setText("●  "+states[state])
        colors={"ready":"#66d9a3","running":"#9cc0ff","done":"#66d9a3","error":"#ff9999"}
        self.badge.setStyleSheet("color:%s;background:#172746;border:1px solid #35588d;border-radius:14px;padding:8px 14px;font-weight:bold"%colors[state])

    def pick_dir(self):
        directory=QtWidgets.QFileDialog.getExistingDirectory(self,"\\u9009\\u62e9\\u5de5\\u4f5c\\u76ee\\u5f55",self.cwd.text())
        if directory:self.cwd.setText(directory)

'''
s=s[:a]+r+s[b:]
a=s.index('    def add_event(self, kind, text):');b=s.index('    def start(self):',a)
r='''    def add_event(self, kind, text):
        if not text:return
        styles={"thinking":("◌","#8c9bb3","\\u601d\\u8003\\u6458\\u8981"),"action":("⚙","#77a7ff","\\u64cd\\u4f5c"),"command":("›","#85d6c1","\\u6267\\u884c\\u547d\\u4ee4"),"file":("▣","#d7b76d","\\u6587\\u4ef6"),"answer":("✦","#8fe0b2","Codex \\u56de\\u590d"),"error":("!","#ff8888","\\u9519\\u8bef"),"status":("●","#7f91ae","\\u72b6\\u6001"),"detail":("·","#9aa7bb","\\u547d\\u4ee4\\u8f93\\u51fa")}
        icon,color,label=styles.get(kind,("·","#9aa7bb","\\u6d3b\\u52a8")); item=QtWidgets.QListWidgetItem(); card=QtWidgets.QWidget(); layout=QtWidgets.QVBoxLayout(card)
        layout.setContentsMargins(10,8,10,8); layout.setSpacing(5); heading=QtWidgets.QHBoxLayout()
        mark=QtWidgets.QLabel(icon); mark.setStyleSheet("color:%s;font-weight:bold;font-size:12pt"%color); caption=QtWidgets.QLabel(label); caption.setStyleSheet("color:%s;font-weight:700;font-size:9pt"%color)
        heading.addWidget(mark); heading.addWidget(caption); heading.addStretch(); layout.addLayout(heading)
        content=QtWidgets.QLabel(text); content.setWordWrap(True); content.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse); content.setStyleSheet("color:#d7deea;font-size:9pt"); layout.addWidget(content)
        self.feed.addItem(item); self.feed.setItemWidget(item,card); item.setSizeHint(card.sizeHint()); self.feed.scrollToBottom()

'''
s=s[:a]+r+s[b:]
p.write_text(s,encoding='utf-8')
