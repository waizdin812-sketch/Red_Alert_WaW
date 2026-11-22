import sys
sys.path.insert(0,'vxl_ai_editor')
from app import *
a=QtWidgets.QApplication([]);w=Window();w.prompt.setPlainText('test');w.show();w.start();a.processEvents();print(w.feed.count(),w.badge.text(),w.proc)
for i in range(w.feed.count()):print(w.feed.itemWidget(w.feed.item(i)).findChildren(QtWidgets.QLabel)[-1].text())
