"""Start with python -m fps from the WaW installation."""
import sys
import time
from pathlib import Path

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QImage, QPixmap, QCursor
from PyQt5.QtWidgets import (QApplication, QComboBox, QFormLayout, QLabel,
                             QMessageBox, QPushButton, QStackedWidget, QWidget)

from fps.battle import Battle
from fps.content import Scenario
from launcher_lib.utils.basereader import MixReader


class Game(QStackedWidget):
    def __init__(self, root):
        super().__init__()
        self.root = root
        self.setWindowTitle('世界战火 · 第一人称')
        self.resize(960, 600)
        self.menu = QWidget()
        form = QFormLayout(self.menu)
        self.maps, self.infantry = QComboBox(), QComboBox()
        for path in sorted((root/'maps').glob('*')):
            if path.suffix.lower() in {'.map', '.mpr', '.yrm'}:
                self.maps.addItem(path.stem, path)
        self.names = MixReader((root/'langmd.mix').read_bytes()).findcsf('ra2md.csf')
        form.addRow('地图', self.maps)
        form.addRow('步兵', self.infantry)
        self.start = QPushButton('进入战场')
        form.addRow(self.start)
        self.note = QLabel()
        form.addRow(self.note)
        self.addWidget(self.menu)
        self.screen = QLabel()
        self.screen.setScaledContents(True)
        self.addWidget(self.screen)
        self.keys = set()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.maps.currentIndexChanged.connect(self.load)
        self.start.clicked.connect(self.play)
        self.load()

    def load(self):
        self.infantry.clear()
        try:
            self.scene = Scenario(self.root, self.maps.currentData())
            for unit in self.scene.infantry:
                if unit not in self.scene.rules:
                    continue
                key = self.scene.rules[unit].get('uiname', '')
                name = self.names.get(key, {}).get('text') or unit.upper()
                self.infantry.addItem(f'{name}  [{unit.upper()}]', unit)
            self.note.setText('WASD 移动 · 鼠标转向 · 左键射击 · 狙击手右键开镜 · Esc 返回')
            self.start.setEnabled(self.infantry.count() > 0)
        except (ValueError, OSError, KeyError, TypeError) as error:
            self.start.setEnabled(False)
            self.note.setText(str(error))

    def play(self):
        self.battle = Battle(self.scene, self.infantry.currentData())
        self.keys.clear()
        self.firing = False
        self.setCurrentWidget(self.screen)
        self.screen.setCursor(Qt.BlankCursor)
        self.setFocus()
        QCursor.setPos(self.screen.mapToGlobal(self.screen.rect().center()))
        self.last = time.monotonic()
        self.timer.start(16)

    def leave(self):
        self.timer.stop()
        self.keys.clear()
        self.setCurrentWidget(self.menu)

    def tick(self):
        now = time.monotonic()
        if self.isActiveWindow():
            center = self.screen.mapToGlobal(self.screen.rect().center())
            delta = QCursor.pos() - center
            sensitivity = 0.001 if self.battle.scope else 0.0025
            self.battle.yaw += delta.x()*sensitivity
            self.battle.pitch = max(-0.95, min(0.95, self.battle.pitch-delta.y()*sensitivity))
            QCursor.setPos(center)
        self.battle.move(int(Qt.Key_W in self.keys)-int(Qt.Key_S in self.keys),
                         int(Qt.Key_D in self.keys)-int(Qt.Key_A in self.keys), min(now-self.last, 0.15))
        self.last = now
        w = 480
        rgb, target, distance = self.battle.frame(w, max(1, int(w*self.height()/max(1,self.width()))))
        if self.firing:
            self.battle.shoot(target, distance)
        self.setWindowTitle(f'世界战火 · {self.battle.weapon_id.upper()} · 剩余目标 {self.battle.remaining}')
        self.screen.setPixmap(QPixmap.fromImage(QImage(rgb.data, w, len(rgb), rgb.strides[0], QImage.Format_RGB888)))
        if self.scene.units and not self.battle.remaining:
            self.leave()
            QMessageBox.information(self, '战斗结束', '目标已全部清除')

    def mousePressEvent(self, event):
        if self.currentWidget() is self.screen:
            if event.button() == Qt.LeftButton:
                self.firing = True
            elif event.button() == Qt.RightButton and self.battle.infantry == 'snipe':
                self.battle.scope = not self.battle.scope
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.firing = False
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.leave()
        else:
            self.keys.add(event.key())

    def keyReleaseEvent(self, event):
        self.keys.discard(event.key())


if __name__ == '__main__':
    app = QApplication(sys.argv)
    root = Path(__file__).resolve().parents[1]
    game = Game(root)
    game.show()
    sys.exit(app.exec_())
