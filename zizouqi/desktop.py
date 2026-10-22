"""Playable Qt desktop with shared match rules and real RA2 action sprites."""
import math
import time
from random import Random

from PyQt5.QtCore import Qt, QTimer, QPointF
from PyQt5.QtGui import QBrush, QColor, QFont, QIcon, QPen, QPixmap, QPolygonF
from PyQt5.QtWidgets import (
    QGraphicsEllipseItem, QGraphicsPixmapItem, QGraphicsRectItem, QGraphicsLineItem,
    QGraphicsPolygonItem, QGraphicsSimpleTextItem,
    QGraphicsScene, QGraphicsView, QGridLayout, QHBoxLayout, QLabel,
    QMainWindow, QPushButton, QScrollArea, QToolButton, QVBoxLayout, QWidget,
    QDialog, QFormLayout, QLineEdit, QTabWidget, QStyle, QComboBox,
)
from .game import Game
from .presentation import Sprites
from .card_ui import UnitCard, grass_background
from .audio import BattleAudio

BOARD_W, BOARD_H, CELL = 24, 16, 32


class WeaponEffect(QGraphicsPixmapItem):
    def __init__(self, event, sprites):
        super().__init__()
        self.event, self.sprites = event, sprites
        self.setZValue(30)

    def advance_effect(self, age):
        from PyQt5.QtGui import QImage, QPainter
        event = self.event
        weapon = event.get('weapon', {})
        travel = event.get('travel', 0)
        impact = event['type'] == 'impact'
        duration = 2 if impact else max(.18, travel)
        if age > duration:
            return False
        image = QImage(BOARD_W*CELL, BOARD_H*CELL, QImage.Format_ARGB32)
        image.fill(0)
        painter = QPainter(image)
        x, y = event['x']*CELL, event['y']*CELL-16
        if event.get('muzzle') is not None:
            mx, my, mz = event['muzzle']
            x, y = mx*CELL/256, (my-mz)*CELL/256
        tx, ty = event['tx']*CELL, event['ty']*CELL-12
        if 'impact_z' in event:
            ty = (event['ty']-event['impact_z'])*CELL
        facing = event.get('facing', 0)

        def sprite(name, px, py, elapsed, projectile=False):
            frame = self.sprites.effect(name, elapsed, facing, projectile) if name else None
            if frame is None:
                return False
            painter.drawImage(int(px-frame.width()/2), int(py-frame.height()/2), frame)
            return True

        if impact:
            names = weapon.get('explosion', [])
            name = names[min(len(names)-1, int(event.get('damage', 0)/50))] if names else ''
            if not sprite(name, tx, ty, age) and age < .25 and (name or not weapon.get('inviso')):
                painter.setPen(QPen(QColor('#ffc660'), 2))
                radius = 3+age*35
                painter.drawEllipse(int(tx-radius), int(ty-radius), int(radius*2), int(radius*2))
        else:
            muzzle = weapon.get('muzzle', [])
            if muzzle and age < .3:
                sprite(muzzle[facing%len(muzzle)], x, y, age)
            if event.get('ballistic'):
                pass
            elif travel:
                progress = min(1, age/travel)
                px, py = x+(tx-x)*progress, y+(ty-y)*progress
                if weapon.get('arcing'):
                    py -= 48*4*progress*(1-progress)
                name = weapon.get('projectile', '')
                if name not in ('', 'none', 'invisible') and not sprite(name, px, py, age, True):
                    painter.setBrush(QColor('#f7d98b'))
                    painter.drawEllipse(int(px)-2, int(py)-2, 4, 4)
            elif age < .15 and weapon.get('beam'):
                painter.setPen(QPen(QColor('#eb526b' if weapon.get('beam') else '#ffd685'),
                                    3 if weapon.get('beam') else 1))
                painter.drawLine(int(x), int(y), int(tx), int(ty))
        painter.end()
        self.setPixmap(QPixmap.fromImage(image))
        return True


class AbilityEffect(QGraphicsEllipseItem):
    """Small readable pulse for abilities whose original art is unavailable."""
    COLORS = {'repair': '#54d38a', 'shield': '#66b9ff', 'emp': '#c078ff',
              'barrage': '#f09a48', 'volley': '#f5d66b', 'assault': '#ef5366'}

    def __init__(self, event):
        super().__init__(-8, -8, 16, 16)
        self.event = event
        self.setZValue(31)
        color = QColor(self.COLORS.get(event.get('ability'), '#e8ce8e'))
        color.setAlpha(190)
        self.setPen(QPen(color, 2))
        color.setAlpha(45)
        self.setBrush(QBrush(color))

    def advance_effect(self, age):
        if age > .55:
            return False
        radius = 8 + age * 48
        self.setRect(-radius, -radius, radius*2, radius*2)
        self.setOpacity(max(0., 1.-age/.55))
        self.setPos(self.event.get('x', 0)*CELL, self.event.get('y', 0)*CELL)
        return True


class BoardView(QGraphicsView):
    def __init__(self, scene, click, parent=None):
        super().__init__(scene, parent)
        self.click = click
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setBackgroundBrush(QColor('#18221b'))
        self.setStyleSheet('border:1px solid #566451;')
        self.setMinimumSize(320, 240)
        self.setMouseTracking(True)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fitInView(self.scene().sceneRect(), Qt.KeepAspectRatio)

    def mousePressEvent(self, event):
        self.click(self.mapToScene(event.pos()), event.button())

    def mouseMoveEvent(self, event):
        host = self.parent()
        while host is not None and not hasattr(host, '_drag_move'):
            host = host.parent()
        if host is not None:
            host._drag_move(self.mapToScene(event.pos()))
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        host = self.parent()
        while host is not None and not hasattr(host, '_end_drag'):
            host = host.parent()
        if host is not None:
            host._end_drag(self.mapToScene(event.pos()))
        super().mouseReleaseEvent(event)


class UnitToken(QGraphicsPixmapItem):
    def __init__(self, unit, sprites, store):
        super().__init__()
        self.unit_id = unit['unit_id']
        self.sprites = sprites
        self.store = store
        self.setZValue(10)
        self.shadow = QGraphicsEllipseItem(-17, -6, 34, 12, self)
        self.shadow.setBrush(QBrush(QColor(0, 0, 0, 105)))
        self.shadow.setPen(QPen(Qt.NoPen))
        self.shadow.setZValue(-3)
        self.ring = QGraphicsEllipseItem(-13, -6, 26, 12, self)
        self.ring.setZValue(-1)
        self.ring.setPen(QPen(QColor('#2584e9' if unit['owner'] == 0 else '#e33d54'), 2))
        self.health_bg = QGraphicsRectItem(-15, -31, 30, 4, self)
        self.health_bg.setBrush(QBrush(QColor('#30383c')))
        self.health_bg.setPen(QPen(Qt.NoPen))
        self.health = QGraphicsRectItem(-15, -31, 30, 4, self)
        self.health.setBrush(QBrush(QColor('#20b96d')))
        self.health.setPen(QPen(Qt.NoPen))
        self.energy_bg = QGraphicsRectItem(-15, -25, 30, 2, self)
        self.energy_bg.setBrush(QBrush(QColor('#27313b')))
        self.energy_bg.setPen(QPen(Qt.NoPen))
        self.energy = QGraphicsRectItem(-15, -25, 0, 2, self)
        self.energy.setBrush(QBrush(QColor('#4ca7ef')))
        self.energy.setPen(QPen(Qt.NoPen))
        self.star_label = QGraphicsSimpleTextItem(self)
        self.star_label.setBrush(QBrush(QColor('#ffd75e')))
        self.star_label.setPos(-14, -48)
        self.update_unit(unit)

    def update_unit(self, unit):
        image = self.sprites.image(self.unit_id, unit.get('action', 'ready'),
                                   unit.get('facing', 2), unit.get('action_time', 0),
                                   unit['owner'], turret_facing=unit.get('turret_facing'),
                                   body_angle=unit.get('body_angle'), turret_angle=unit.get('turret_angle'))
        if image is None:
            image = self.store.cameo_qimage(self.unit_id)
        if image is not None:
            pixmap = QPixmap.fromImage(image)
            self.setPixmap(pixmap)
            self.setOffset(-pixmap.width()/2, -pixmap.height()/2)
        self.setPos(unit['x']*CELL, unit['y']*CELL)
        self.health.setRect(-15, -31, 30*max(0, unit['hp'])/max(1,unit['max_hp']), 4)
        max_energy = max(1, unit.get('max_energy', 100))
        self.energy.setRect(-15, -25, 30*max(0, unit.get('energy', 0))/max_energy, 2)
        self.health.setVisible(unit['alive'])
        self.health_bg.setVisible(unit['alive'])
        self.energy_bg.setVisible(unit['alive'] and max_energy > 1)
        self.energy.setVisible(unit['alive'] and max_energy > 1)
        self.ring.setVisible(unit['alive'])
        self.shadow.setVisible(unit['alive'])
        self.star_label.setText('★' * unit.get('star', 1))
        self.star_label.setVisible(unit['alive'] and unit.get('star', 1) > 1)
        # RA2 death removes the renderable unit when the death animation starts;
        # explosions are separate effect events. Never fade a dead tank into a ghost.
        self.setOpacity(1 if unit['alive'] else 0)
        self.setZValue(10+unit['y']*.01 if unit['alive'] else 1)
        info = self.store.heroes[self.unit_id]
        self.setToolTip(f"{info['name']}\n"
                        f"费用 {info.get('cost', 0)} · {info.get('faction', 'neutral')} / {info.get('role', 'infantry')}\n"
                        f"生命 {round(unit['hp'])} / {round(unit['max_hp'])}\n"
                        f"能量 {round(unit.get('energy', 0))} / {round(unit.get('max_energy', 100))}\n"
                        f"技能 {unit.get('ability') or info.get('ability') or '普通攻击'}")


class DesktopWindow(QMainWindow):
    def __init__(self, store, parent=None):
        super().__init__(parent)
        self.store = store
        self.game = Game(store)
        self.sprites = Sprites(store)
        self.audio = BattleAudio(store, self)
        self.pending = None
        self.tokens = {}
        self.scout_tokens = {}
        self.effects = []
        self.flight_tokens = {}
        self._last_event = 0
        self._display_round = 1
        self._active = False
        self._cards_signature = None
        self._revealed_round = None
        self.remote = None
        self._drag_uid = None
        self._drag_items = []
        self.setWindowTitle('WAW 自走棋')
        self.setFont(QFont('Microsoft YaHei UI', 10))
        self.resize(1160, 960)
        self._build_ui()
        self.timer = QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self._tick)
        self._refresh_cards()
        self._render()
        self.timer.start()

    @property
    def phase(self):
        return self.game.phase

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'shop_buttons'):
            self._layout_cards()

    def _layout_cards(self):
        columns = 10 if self.width() >= 1030 else 5
        for index, button in enumerate(self.shop_buttons.values()):
            self.shop_grid.addWidget(button, index//columns, index % columns)
        for index, button in enumerate(self.card_buttons.values()):
            self.cards.addWidget(button, index//columns, index % columns)
        self.shop_scroll.setFixedHeight(146 if columns == 10 else 272)

    def _build_ui(self):
        central = QWidget(self)
        root = QVBoxLayout(central)
        top = QHBoxLayout()
        title = QLabel('WAW 自走棋', central)
        title.setStyleSheet('font-size:20px;font-weight:600;color:#b72c39;')
        top.addWidget(title)
        top.addStretch()
        self.sound_btn = QToolButton(central)
        self.sound_btn.setCheckable(True)
        self.sound_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaVolume))
        self.sound_btn.setToolTip('静音')
        self.sound_btn.toggled.connect(self._mute)
        top.addWidget(self.sound_btn)
        self.connection = QLabel(central)
        top.addWidget(self.connection)
        top.addWidget(QLabel('军备国家'))
        self.country_box = QComboBox(central)
        self.country_box.addItems(self.game.country_options(0))
        self.country_box.currentTextChanged.connect(self._choose_country)
        top.addWidget(self.country_box)
        self.network_btn = QPushButton('联机房间', central)
        self.network_btn.clicked.connect(self._lobby)
        top.addWidget(self.network_btn)
        self.status = QLabel(central)
        top.addWidget(self.status)
        root.addLayout(top)
        self.shop_host = QWidget(central)
        self.shop_grid = QGridLayout(self.shop_host)
        self.shop_grid.setSpacing(6)
        self.shop_grid.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        self.shop_scroll = QScrollArea(central)
        self.shop_scroll.setWidgetResizable(True)
        self.shop_scroll.setWidget(self.shop_host)
        self.shop_scroll.setFixedHeight(146)
        root.addWidget(self.shop_scroll)
        self.scene = QGraphicsScene(0, 0, BOARD_W*CELL, BOARD_H*CELL, central)
        self._draw_board()
        self.view = BoardView(self.scene, self._board_click, central)
        root.addWidget(self.view, 1)
        bar = QHBoxLayout()
        self.draft_status = QLabel(central)
        bar.addWidget(self.draft_status)
        bar.addStretch()
        self.refresh_btn = QPushButton('刷新商店（200）', central)
        self.refresh_btn.clicked.connect(self._refresh_shop)
        bar.addWidget(self.refresh_btn)
        self.lock_btn = QPushButton('锁定商店', central)
        self.lock_btn.setCheckable(True)
        self.lock_btn.toggled.connect(self._lock_shop)
        bar.addWidget(self.lock_btn)
        self.xp_btn = QPushButton('购买经验（400）', central)
        self.xp_btn.clicked.connect(self._buy_xp)
        bar.addWidget(self.xp_btn)
        self.tactic_btn = QPushButton('空袭', central)
        self.tactic_btn.clicked.connect(lambda: self._use_tactic('airstrike'))
        bar.addWidget(self.tactic_btn)
        self.start_btn = QPushButton('准备就绪', central)
        self.start_btn.clicked.connect(self._start)
        bar.addWidget(self.start_btn)
        self.clear_btn = QPushButton('清空布阵', central)
        self.clear_btn.clicked.connect(self._clear)
        bar.addWidget(self.clear_btn)
        self.reset_btn = QPushButton('新对局', central)
        self.reset_btn.clicked.connect(self._reset)
        bar.addWidget(self.reset_btn)
        root.addLayout(bar)
        self.library_title = QLabel('我的牌库 · 0', central)
        root.addWidget(self.library_title)
        self.battle_stats = QLabel('', central)
        self.battle_stats.setWordWrap(True)
        root.addWidget(self.battle_stats)
        self.cards_host = QWidget(central)
        self.cards = QGridLayout(self.cards_host)
        self.cards.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        scroll = QScrollArea(central)
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.cards_host)
        scroll.setFixedHeight(158)
        root.addWidget(scroll)
        self.setCentralWidget(central)
        self.setStyleSheet('QMainWindow {background:#202729;color:#e6e9dd;}'
                           'QLabel {color:#e6e9dd;}'
                           'QScrollArea {border:0;background:#171d1f;}'
                           'QScrollArea > QWidget > QWidget {background:#171d1f;}'
                           'QToolButton {background:#ffffff;border:1px solid #cbd1d5;border-radius:4px;}'
                           'QToolButton:checked {background:#dceefb;border:2px solid #2584e9;}'
                           'QPushButton {min-height:28px;padding:0 12px;}')

    def _draw_board(self):
        grass = grass_background(self.store, BOARD_W*CELL, BOARD_H*CELL)
        if grass is not None:
            self.scene.addPixmap(QPixmap.fromImage(grass)).setZValue(-10)
        for y in range(BOARD_H):
            for x in range(BOARD_W):
                color = QColor(32, 65, 28, 16) if x < 12 else QColor(100, 35, 25, 23)
                self.scene.addRect(x*CELL,y*CELL,CELL,CELL,
                                   QPen(QColor(225, 237, 192, 35)), QBrush(color))
        self.scene.addLine(12*CELL,0,12*CELL,16*CELL,QPen(QColor('#98a8a1'),2))

    def _begin_drag(self, uid, global_pos=None):
        if (self.phase != 'preparation' or not uid or self.game.ready[0]
                or self.game.library.get(0, {}).get(uid, 0) <= 0):
            return
        self._drag_uid = uid
        self._drag_start = (self.view.mapFromGlobal(global_pos) if global_pos is not None
                            else self.view.mapFromScene(QPointF(0, 0)))
        self._drag_start = self.view.mapToScene(self._drag_start)
        self._drag_items = []
        line = QGraphicsLineItem()
        line.setPen(QPen(QColor(255, 220, 125, 190), 4, Qt.DashLine))
        line.setZValue(80)
        arrow = QGraphicsPolygonItem()
        arrow.setBrush(QBrush(QColor(255, 220, 125, 190)))
        arrow.setPen(QPen(Qt.NoPen))
        arrow.setZValue(81)
        ghost = QGraphicsPixmapItem()
        image = self.sprites.image(uid, 'ready', 2, 0, 0)
        if image is None:
            image = self.store.cameo_qimage(uid)
        if image is not None:
            pixmap = QPixmap.fromImage(image)
            ghost.setPixmap(pixmap)
            ghost.setOffset(-pixmap.width()/2, -pixmap.height()/2)
        ghost.setOpacity(.42)
        ghost.setZValue(82)
        self.scene.addItem(line); self.scene.addItem(arrow); self.scene.addItem(ghost)
        self._drag_items = [line, arrow, ghost]

    def _drag_move(self, pos):
        if not self._drag_uid or not self._drag_items:
            return
        start = self._drag_start
        line, arrow, ghost = self._drag_items
        line.setLine(start.x(), start.y(), pos.x(), pos.y())
        target = QPointF((int(pos.x()//CELL)+.5)*CELL, (int(pos.y()//CELL)+.5)*CELL)
        ghost.setPos(target)
        dx, dy = target.x()-start.x(), target.y()-start.y()
        length = max(1., math.hypot(dx, dy))
        ux, uy = dx/length, dy/length
        px, py = -uy, ux
        tip = target - QPointF(ux*14, uy*14)
        base = tip - QPointF(ux*16, uy*16)
        arrow.setPolygon(QPolygonF([tip, base + QPointF(px*7, py*7), base - QPointF(px*7, py*7)]))

    def _end_drag(self, pos):
        if not self._drag_uid:
            return
        uid = self._drag_uid
        for item in self._drag_items:
            self.scene.removeItem(item)
        self._drag_items = []
        self._drag_uid = None
        if 0 <= pos.x() < 12*CELL and 0 <= pos.y() < 16*CELL:
            self.pending = uid
            self._board_click(pos, Qt.LeftButton)

    def _refresh_cards(self):
        signature = (self.game.round,
                     tuple((offer['id'], offer['unit_id'], offer['purchased'])
                           for offer in self.game.shop[0]),
                     tuple(sorted(self.game.library[0].items())),
                     tuple(sorted(self.game.library[0].items())))
        if signature == self._cards_signature:
            return
        self._cards_signature = signature
        for grid in (self.cards, self.shop_grid):
            while grid.count():
                item = grid.takeAt(0)
                if item.widget():
                    item.widget().hide()
                    item.widget().deleteLater()
        self.card_buttons = {}
        self.shop_buttons = {}

        def make_button(uid, caption, parent):
            info = self.store.heroes[uid]
            image = self.store.cameo_qimage(uid)
            button = UnitCard(info, image, caption, parent)
            button.setToolTip(f"{info['name']} · 原版 Cost {info.get('cost', 0)}\n"
                              f"原版 Strength {info.get('ini_strength', info.get('hp'))} · "
                              f"Speed {info.get('ini_speed', info.get('speed'))}\n"
                              f"Armor {info.get('ini_armor', info.get('armor', ''))} · "
                              f"Primary {info.get('ini_primary', '')}\n"
                              f"战斗基础生命 {info['hp']} · 伤害 {info['damage']}\n"
                              f"射程 {info['range']} · 攻击间隔 {info['cooldown']:.2f}s")
            return button

        for index, offer in enumerate(self.game.shop[0]):
            uid = offer['unit_id']
            caption = '已购入' if offer['purchased'] else str(self.store.heroes[uid]['cost'])+' 金'
            button = make_button(uid, caption, self.shop_host)
            button.clicked.connect(lambda _, offer_id=offer['id']: self._buy(offer_id))
            self.shop_grid.addWidget(button, 0, index)
            if self._revealed_round != self.game.round:
                button.reveal(index*85)
            self.shop_buttons[offer['id']] = button
        for index, ((uid, star), count) in enumerate(
                sorted(self.game.library[0].items(), key=lambda item: (-item[0][1], item[0][0]))):
            button = make_button(uid, f'{"★" * star}  × {count}', self.cards_host)
            button.setCheckable(True)
            button.clicked.connect(lambda _, unit_id=uid: self._pick(unit_id))
            self.cards.addWidget(button, index//10, index%10)
            self.card_buttons[uid] = button
        self.library_title.setText(f'我的牌库 · {sum(self.game.library[0].values())}')
        self._revealed_round = self.game.round
        self._layout_cards()
        self.shop_grid.activate()
        self.cards.activate()
        for button in (*self.shop_buttons.values(), *self.card_buttons.values()):
            button.show()

    def _buy(self, offer_id):
        offer = next((item for item in self.game.shop[0] if item['id'] == offer_id), None)
        if offer is None:
            return
        try:
            self.game.buy(0, offer_id)
            self._active = True
            self.pending = offer['unit_id']
            self._render()
        except ValueError as exc:
            self.status.setText(self._error(exc))

    def _choose_country(self, country):
        if not country or not hasattr(self, 'game'):
            return
        try:
            self.game.choose_country(0, country)
            self._cards_signature = None
            self._render()
        except ValueError as exc:
            self.status.setText(self._error(exc))

    def _refresh_shop(self):
        try:
            self.game.refresh(0)
            self._cards_signature = None
            self._render()
        except ValueError as exc:
            self.status.setText(self._error(exc))

    def _lock_shop(self, locked):
        try:
            self.game.lock_shop(0, locked)
            self._render()
        except ValueError as exc:
            self.status.setText(self._error(exc))

    def _buy_xp(self):
        try:
            self.game.buy_xp(0)
            self._render()
        except ValueError as exc:
            self.status.setText(self._error(exc))

    def _use_tactic(self, tactic):
        try:
            self.game.use_tactic(0, tactic)
            self._render()
        except ValueError as exc:
            self.status.setText(self._error(exc))

    def _pick(self, uid):
        if self.phase != 'preparation' or self.game.ready[0]:
            return
        self.pending = uid
        for key, button in self.card_buttons.items():
            button.setChecked(key == uid)
        self._render()

    def _sell_card(self, uid):
        if uid not in self.game.library.get(0, {}):
            return
        try:
            self.game.sell(0, uid)
            self._cards_signature = None
            self._render()
        except ValueError as exc:
            self.status.setText(self._error(exc))

    def _lobby(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('联机房间')
        layout = QFormLayout(dialog)
        address = QLineEdit('ws://127.0.0.1:8765', dialog)
        address.setMinimumWidth(320)
        code = QLineEdit(dialog)
        layout.addRow('服务器', address)
        layout.addRow('房间码', code)
        actions = QHBoxLayout()
        create = QPushButton('创建房间', dialog)
        join = QPushButton('加入房间', dialog)
        actions.addWidget(create)
        actions.addWidget(join)
        layout.addRow(actions)
        error = QLabel(dialog)
        error.setWordWrap(True)
        layout.addRow(error)

        def connect_to(joining):
            if joining and not code.text().strip():
                error.setText('请输入房间码')
                return
            from .client import Client, RemoteGame
            client = Client(self.store, self)
            try:
                client.open(address.text().strip(), code.text() if joining else '')
            except ValueError as exc:
                error.setText(str(exc))
                client.deleteLater()
                return
            self._reset()
            self.remote = client
            self.game = RemoteGame(client)
            client.changed.connect(self._render)
            client.status.connect(self.connection.setText)
            client.failed.connect(self.connection.setText)
            self.connection.setText('正在连接服务器')
            self.reset_btn.setText('返回单机')
            self.network_btn.setEnabled(False)
            dialog.accept()
        create.clicked.connect(lambda: connect_to(False))
        join.clicked.connect(lambda: connect_to(True))
        dialog.exec_()

    def _board_click(self, pos, button):
        if self.phase != 'preparation' or not (0 <= pos.x() < 12*CELL and 0 <= pos.y() < 16*CELL):
            return
        x, y = int(pos.x()//CELL), int(pos.y()//CELL)
        try:
            if button == Qt.RightButton:
                unit = next((unit for unit in self.game.snapshot(0)['battle']['units']
                             if unit['owner'] == 0 and int(unit['x']) == x and int(unit['y']) == y), None)
                if unit:
                    self.game.withdraw(0, unit['uid'])
            elif button == Qt.LeftButton and self.pending:
                self.game.deploy(0, self.pending, x+.5, y+.5)
                self._active = True
            self._render()
        except ValueError as exc:
            self.status.setText(self._error(exc))

    @staticmethod
    def _error(exc):
        return {'cell occupied': '此格已有单位', 'roster full': '上场人数已满',
                'insufficient credits': '部署预算不足',
                'cancel ready before editing': '请先取消准备',
                'deploy at least one unit': '请先部署至少一个单位'}.get(str(exc), str(exc))

    def _fill_bot(self):
        if self.game.rosters[1]:
            return
        rng = Random(self.game.rng_seed+self.game.round)
        candidates = [uid for (uid, _), count in self.game.library[1].items() for _ in range(count)]
        for offer in sorted(self.game.shop[1], key=lambda item: self.store.heroes[item['unit_id']]['cost']):
            if len(candidates) >= max(1, len(self.game.rosters[0])):
                break
            if not offer['purchased'] and self.store.heroes[offer['unit_id']]['cost'] <= self.game.gold[1]:
                self.game.buy(1, offer['id'])
                candidates.append(offer['unit_id'])
        rng.shuffle(candidates)
        for unit_id in candidates:
            if len(self.game.rosters[1]) >= max(1, len(self.game.rosters[0])):
                break
            i = len(self.game.rosters[1])
            self.game.deploy(1, unit_id, 20.5+(i%2), 2.5+2*i)
        if self.game.rosters[1]:
            self.game.set_ready(1)

    def _start(self):
        if self.phase != 'preparation':
            return
        try:
            if self.game.ready[0]:
                self.game.set_ready(0, False)
            else:
                if not self.remote:
                    self._fill_bot()
                self.game.set_ready(0)
                self._active = True
            self.pending = None
            self._render()
        except ValueError as exc:
            self.status.setText(self._error(exc))

    def _clear(self):
        if self.phase == 'preparation' and not self.game.ready[0]:
            for unit in self.game.snapshot(0)['battle']['units']:
                if unit['owner'] == 0:
                    try:
                        self.game.withdraw(0, unit['uid'])
                    except ValueError as exc:
                        self.status.setText(self._error(exc))
            self._render()

    def _spawn_token(self, unit_id, x, y):
        # Compatibility for local smoke scripts; rendering owns the actual items.
        unit = next((unit for unit in self.game.battle.units
                     if unit.unit_id == unit_id and unit.x == x and unit.y == y), None)
        if unit is None:
            return None
        if unit.uid not in self.tokens:
            item = UnitToken(vars(unit), self.sprites, self.store)
            self.scene.addItem(item)
            self.tokens[unit.uid] = item
        return self.tokens[unit.uid]

    def _tick(self):
        if self._active and not self.remote:
            if self.phase == 'preparation' and self.game.remaining <= .15:
                self._fill_bot()
            self.game.tick(.1)
        self._render()

    def _render(self):
        snapshot = self.game.snapshot(0)
        # The authoritative server may expose a larger country table than the
        # local placeholder used while the lobby is connecting.
        raw_options = getattr(self.game, 'country_options', [])
        options = list(raw_options(0) if callable(raw_options) else raw_options)
        if options and [self.country_box.itemText(i) for i in range(self.country_box.count())] != options:
            self.country_box.blockSignals(True)
            self.country_box.clear()
            self.country_box.addItems(options)
            self.country_box.blockSignals(False)
        selected = getattr(self.game, 'country', {}).get(0)
        if selected and self.country_box.currentText() != selected:
            self.country_box.blockSignals(True)
            self.country_box.setCurrentText(selected)
            self.country_box.blockSignals(False)
        self.country_box.setEnabled(snapshot.get('country_selection_open', False))
        self.country_box.setToolTip('已加入军备：' + '、'.join(snapshot.get('armament_countries', [])))
        self._refresh_cards()
        if self._display_round != snapshot['round']:
            self._display_round = snapshot['round']
            self._last_event = 0
            for item in self.tokens.values():
                self.scene.removeItem(item)
            self.tokens.clear()
        units = snapshot['battle']['units']
        projectiles = snapshot['battle'].get('projectiles', [])
        live_shots = {shot['id'] for shot in projectiles}
        for uid in list(self.flight_tokens):
            if uid not in live_shots:
                self.scene.removeItem(self.flight_tokens.pop(uid))
        for shot in projectiles:
            image = self.sprites.effect(shot['weapon'].get('projectile', ''), 0,
                                        shot['facing'], True)
            if image is None:
                continue
            if shot['id'] not in self.flight_tokens:
                item = QGraphicsPixmapItem()
                item.setZValue(29)
                self.scene.addItem(item)
                self.flight_tokens[shot['id']] = item
            item = self.flight_tokens[shot['id']]
            item.setPixmap(QPixmap.fromImage(image))
            item.setOffset(-image.width()/2, -image.height()/2)
            x, y, z = shot['position']
            item.setPos(x*CELL/256, (y-z)*CELL/256)
        visible = {unit['uid'] for unit in units}
        for uid in list(self.tokens):
            if uid not in visible:
                self.scene.removeItem(self.tokens.pop(uid))
        for unit in units:
            if unit['uid'] not in self.tokens:
                item = UnitToken(unit, self.sprites, self.store)
                self.scene.addItem(item)
                self.tokens[unit['uid']] = item
            self.tokens[unit['uid']].update_unit(unit)
        scout = snapshot.get('scout', []) if snapshot['phase'] == 'preparation' else []
        scout_ids = {unit['uid'] for unit in scout}
        for key in list(self.scout_tokens):
            if key[6:] not in scout_ids:
                self.scene.removeItem(self.scout_tokens.pop(key))
        for unit in scout:
            key = 'scout:'+unit['uid']
            if key not in self.scout_tokens:
                item = UnitToken(unit, self.sprites, self.store)
                item.setOpacity(.24)
                item.setZValue(5)
                self.scene.addItem(item)
                self.scout_tokens[key] = item
            self.scout_tokens[key].update_unit(unit)
            self.scout_tokens[key].setOpacity(.24)
        for effect, created in list(self.effects):
            self.effects.remove((effect, created))
            age = time.monotonic()-created
            if not effect.advance_effect(age):
                self.scene.removeItem(effect)
            else:
                self.effects.append((effect, created))
        for event in snapshot['battle']['events']:
            if event['id'] <= self._last_event:
                continue
            self._last_event = event['id']
            self.audio.consume(event)
            if event['type'] in ('attack', 'impact'):
                effect = WeaponEffect(event, self.sprites)
                self.scene.addItem(effect)
                effect.advance_effect(0)
                self.effects.append((effect, time.monotonic()))
            elif event['type'] == 'death':
                # RA2 removes the unit immediately and renders a separate death
                # animation.  Keep this independent from the unit sprite so a
                # vehicle never fades into a ghost frame.
                kind = self.store.heroes.get(event.get('unit_id'), {}).get('kind', 'infantry')
                # These are the actual animation aliases shipped in
                # artmd.ini.  The old vehdeath/infdeath names do not exist in
                # RA2 and therefore silently fell back to a drawn circle.
                candidates = (['vtexplod', 'vtexplod2', 'vtexplode', 'explolrg']
                              if kind == 'vehicle' else
                              ['gendeath', 'death_a', 'death_b', 'death_c'])
                names = [name for name in candidates
                         if name in self.store.art and self.store.read(
                             self.store.art[name].get('image', name) + '.shp')]
                if not names:
                    names = ['explosml']
                death_event = dict(event, type='impact', tx=event['x'], ty=event['y'],
                                   damage=100, weapon={'explosion': names})
                effect = WeaponEffect(death_event, self.sprites)
                self.scene.addItem(effect)
                effect.advance_effect(0)
                self.effects.append((effect, time.monotonic()))
            elif event['type'] == 'ability':
                effect = AbilityEffect(event)
                self.scene.addItem(effect)
                effect.advance_effect(0)
                self.effects.append((effect, time.monotonic()))
        phase = snapshot['phase']
        labels = {'waiting':'等待对手', 'preparation':'布阵', 'combat':'交战', 'results':'回合结算', 'finished':'对局结束'}
        remaining = math.ceil(snapshot['remaining'])
        detail = str(remaining)+'s' if phase in ('preparation','results') else ''
        if phase in ('results', 'finished'):
            winner = snapshot['winner'] if phase == 'finished' else snapshot['battle']['winner']
            detail = '平局' if winner is None else '胜利' if winner == 0 else '失败'
        hp = snapshot.get('base_hp', {0: 40, 1: 40})
        self.status.setText(f"第 {snapshot['round']} / {self.game.max_rounds} 回合 · "
                            f"基地 {hp.get(0, hp.get('0', 40))} : {hp.get(1, hp.get('1', 40))} · "
                            f"{snapshot['scores'][0]} : {snapshot['scores'][1]} · {labels[phase]} {detail}")
        selected = ' · '+self.store.heroes[self.pending]['name'].split('\n')[0] if self.pending else ''
        population = snapshot.get('population', {}).get(0, self.game.budget)
        self.draft_status.setText(f"上场 {len(self.game.rosters[0])}/{population} · "
                                  f"金币 {self.game.gold[0]}{selected}")
        rows = []
        for uid, row in getattr(self.game, 'stats', {0: {}}).get(0, {}).items():
            name = self.store.heroes.get(uid, {}).get('name', uid).split('\n')[0]
            rows.append(f"{name}: 伤害 {round(row.get('damage', 0))} · 攻击 {row.get('attacks', 0)} · 阵亡 {row.get('deaths', 0)}")
        self.battle_stats.setText('本回合统计：' + ' | '.join(rows) if rows else '')
        faction_counts = {}
        role_counts = {}
        for uid in self.game.rosters.get(0, []):
            info = self.store.heroes.get(uid, {})
            faction = info.get('faction', 'neutral')
            role = info.get('role', 'infantry')
            faction_counts[faction] = faction_counts.get(faction, 0) + 1
            role_counts[role] = role_counts.get(role, 0) + 1
        traits = [f'{key} ×{value}' for key, value in sorted(faction_counts.items()) if value >= 2]
        traits.extend(f'{key} ×{value}' for key, value in sorted(role_counts.items()) if value >= 2)
        if traits:
            self.draft_status.setText(self.draft_status.text() + ' · 羁绊: ' + ' / '.join(traits))
        editable = phase == 'preparation' and not self.game.ready[0]
        if self.remote and not self.remote.online:
            editable = False
        for uid, button in self.card_buttons.items():
            button.setEnabled(editable and self.game.rosters[0].count(uid) < sum(
                count for (unit, _), count in self.game.library[0].items() if unit == uid))
            button.setChecked(self.pending == uid)
        for offer in self.game.shop[0]:
            self.shop_buttons[offer['id']].setEnabled(
                editable and not offer['purchased']
                and self.store.heroes[offer['unit_id']]['cost'] <= self.game.gold[0])
        self.start_btn.setEnabled(phase == 'preparation' and (not self.remote or self.remote.online))
        self.refresh_btn.setEnabled(editable and (not self.remote or self.remote.online))
        self.xp_btn.setEnabled(editable and population < 8
                               and self.game.gold[0] >= 400
                               and (not self.remote or self.remote.online))
        self.lock_btn.setEnabled(editable and (not self.remote or self.remote.online))
        self.lock_btn.blockSignals(True)
        self.lock_btn.setChecked(getattr(self.game, 'shop_locked', {0: False}).get(0, False))
        self.lock_btn.blockSignals(False)
        self.tactic_btn.setEnabled(phase == 'combat' and (not self.remote or self.remote.online)
                                  and getattr(self.game, 'tactics', {0: 0}).get(0, 0) > 0)
        self.start_btn.setText('取消准备' if self.game.ready[0] else '准备就绪')
        self.clear_btn.setEnabled(editable)

    def _mute(self, muted):
        self.audio.set_muted(muted)
        self.sound_btn.setIcon(self.style().standardIcon(
            QStyle.SP_MediaVolumeMuted if muted else QStyle.SP_MediaVolume))
        self.sound_btn.setToolTip('开启声音' if muted else '静音')

    def _reset(self):
        self.audio.stop()
        self._revealed_round = None
        if self.remote:
            self.remote.close()
            self.remote.deleteLater()
            self.remote = None
            self.game = Game(self.store)
            self.network_btn.setEnabled(True)
            self.reset_btn.setText('新对局')
            self.connection.clear()
        self.game.reset()
        self._active = False
        self.pending = None
        self._display_round = 1
        self._last_event = 0
        for effect, _ in self.effects:
            self.scene.removeItem(effect)
        self.effects.clear()
        for item in self.tokens.values():
            self.scene.removeItem(item)
        self.tokens.clear()
        self._render()

    def closeEvent(self, event):
        self.audio.stop()
        self.timer.stop()
        if self.remote:
            self.remote.close()
        super().closeEvent(event)
