import sys,os
sys.path.insert(0,'vxl_ai_editor')
from app import QtWidgets, Window
from PyQt5.QtCore import QEventLoop,QTimer
app=QtWidgets.QApplication([]); w=Window(); w.prompt.setPlainText('只回复：界面链路测试成功'); w.key.setText(os.environ['OPENAI_API_KEY']); w.show(); w.start()
loop=QEventLoop(); w.proc.completed.connect(lambda code: loop.quit()); QTimer.singleShot(60000,loop.quit); loop.exec_()
print('events:',w.feed.count(),'badge:',w.badge.text())
for i in range(w.feed.count()):
 item=w.feed.item(i); card=w.feed.itemWidget(item); print(' | '.join(x.text() for x in card.findChildren(QtWidgets.QLabel)))
assert w.feed.count()>=3 and 'COMPLETED' in w.badge.text(); w.close()
