from pathlib import Path
p=Path('vxl_ai_editor/app.py');s=p.read_text(encoding='utf-8')
a=s.index('    def add_event(self, kind, text):');b=s.index('    def start(self):',a)
r='''    def add_event(self, kind, text):
        if not text:return
        titles={"thinking":"Thinking","action":"Action","command":"Command","file":"File","answer":"Codex","error":"Error","status":"Status","detail":"Output"}
        colors={"thinking":"#8c9bb3","action":"#77a7ff","command":"#85d6c1","file":"#d7b76d","answer":"#8fe0b2","error":"#ff8888","status":"#7f91ae","detail":"#9aa7bb"}
        label=titles.get(kind,"Activity");color=colors.get(kind,"#9aa7bb")
        item=QtWidgets.QListWidgetItem();card=QtWidgets.QWidget();layout=QtWidgets.QVBoxLayout(card)
        layout.setContentsMargins(10,8,10,8);layout.setSpacing(5)
        caption=QtWidgets.QLabel(label);caption.setStyleSheet("color:%s;font-weight:700;font-size:9pt"%color);layout.addWidget(caption)
        content=QtWidgets.QLabel(text);content.setWordWrap(True);content.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse);content.setStyleSheet("color:#d7deea;font-size:9pt");layout.addWidget(content)
        self.feed.addItem(item);self.feed.setItemWidget(item,card);item.setSizeHint(card.sizeHint());self.feed.scrollToBottom()

'''
s=s[:a]+r+s[b:]
p.write_text(s,encoding='utf-8')
