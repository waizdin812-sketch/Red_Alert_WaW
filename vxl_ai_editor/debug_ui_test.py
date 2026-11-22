import sys,os,traceback
sys.path.insert(0,'vxl_ai_editor')
from app import QtWidgets, Window
from PyQt5.QtCore import QEventLoop,QTimer
app=QtWidgets.QApplication([]); w=Window(); w.prompt.setPlainText('只回复：界面链路测试成功'); w.key.setText(os.environ['OPENAI_API_KEY']); w.show()
try: w.start()
except: traceback.print_exc(); raise
loop=QEventLoop(); w.proc.completed.connect(lambda code: loop.quit()); QTimer.singleShot(60000,loop.quit); loop.exec_()
print('done',w.feed.count(),w.badge.text())
