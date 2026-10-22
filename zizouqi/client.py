"""Qt WebSocket client: sends commands, renders authoritative snapshots only."""
import copy
import json
from urllib.parse import urlparse

from PyQt5.QtCore import QObject, QTimer, QUrl, pyqtSignal
from PyQt5.QtNetwork import QAbstractSocket
from PyQt5.QtWebSockets import QWebSocket
from .catalog import PROTOCOL, manifest


class Client(QObject):
    changed = pyqtSignal()
    status = pyqtSignal(str)
    failed = pyqtSignal(str)

    def __init__(self, store, parent=None):
        super().__init__(parent)
        self.digest = manifest(store)['digest']
        self.socket = QWebSocket()
        self.socket.setParent(self)
        self.socket.textMessageReceived.connect(self._message)
        self.socket.disconnected.connect(self._disconnected)
        self.socket.error.connect(lambda error: self.status.emit(self.socket.errorString()))
        self.retry = QTimer(self)
        self.retry.setInterval(1500)
        self.retry.timeout.connect(self._retry)
        self.code, self.token, self.slot = '', '', 0
        self.seq = 0
        self.state = None
        self.stopped = True
        self.online = False

    def open(self, url, code=''):
        parsed = urlparse(url)
        if (parsed.scheme not in ('ws', 'wss') or not parsed.hostname
                or (parsed.scheme == 'ws' and parsed.hostname not in ('127.0.0.1', 'localhost', '::1'))):
            raise ValueError('公网服务器必须使用 wss://；本机调试可用 ws://127.0.0.1')
        self.url, self.join_code = url, code.strip().upper()
        self.stopped = False
        self.socket.open(QUrl(url))
        self.status.emit('正在连接服务器')

    def close(self):
        self.stopped = True
        self.online = False
        self.retry.stop()
        self.socket.close()

    def _retry(self):
        if self.socket.state() == QAbstractSocket.UnconnectedState:
            self.socket.open(QUrl(self.url))

    def _disconnected(self):
        self.online = False
        if not self.stopped:
            self.status.emit('连接断开，正在恢复席位')
            self.retry.start()
        self.changed.emit()

    def _send(self, message):
        self.socket.sendTextMessage(json.dumps(dict(version=PROTOCOL, **message)))

    def _message(self, text):
        try:
            message = json.loads(text)
            kind = message.get('type')
            if kind == 'hello':
                if message.get('version') != PROTOCOL or message.get('digest') != self.digest:
                    self.failed.emit('服务器规则或素材与本机不一致')
                    self.close()
                    return
                if self.token:
                    self._send(dict(type='resume', code=self.code, token=self.token,
                                    digest=self.digest))
                else:
                    self._send(dict(type='join' if self.join_code else 'create',
                                    code=self.join_code, digest=self.digest))
            elif kind == 'room':
                self.code, self.token, self.slot = message['code'], message['token'], message['slot']
                self.seq = message['last_seq']
                self.online = True
                self.retry.stop()
                self.status.emit('房间 ' + self.code + ' · 已连接')
                self.changed.emit()
            elif kind == 'snapshot':
                self.state = message['state']
                others = [player for player in message['players'] if player['slot'] != self.slot]
                opponent = ('等待对手' if not others else
                            '对手在线' if others[0]['connected'] else '对手暂时掉线')
                self.status.emit('房间 ' + self.code + ' · ' + opponent)
                self.changed.emit()
            elif kind == 'error':
                self.failed.emit(message.get('message', 'server error'))
                if not self.online:
                    self.close()
        except (ValueError, TypeError, KeyError) as exc:
            self.failed.emit(str(exc))
            self.close()

    def command(self, kind, **fields):
        if not self.online or self.state is None:
            raise ValueError('服务器尚未连接')
        self.seq += 1
        self._send(dict(type=kind, seq=self.seq, round=self.state['round'],
                        phase=self.state['phase'], **fields))


class RemoteGame:
    """Read-only local projection; slot 1 sees its army on the left as well."""
    def __init__(self, client):
        self.client = client
        self.budget = 3
        self.max_rounds = 18
        self.phase = 'waiting'
        self.round = 1
        self.remaining = 0
        self.ready = {0: False, 1: False}
        self.gold = {0: 12500, 1: None}
        self.rosters = {0: [], 1: []}
        self.library = {0: {}, 1: {}}
        self.shop = {0: [], 1: []}
        self.base_hp = {0: 40, 1: 40}
        self.streak = {0: 0, 1: 0}
        self.level = {0: 1, 1: 1}
        self.xp = {0: 0, 1: 0}
        self.shop_locked = {0: False, 1: False}
        self.tactics = {0: 1, 1: 1}
        self.country = {0: 'americans', 1: 'americans'}
        self.country_options = ['americans']
        self.stats = {0: {}, 1: {}}
        self.scout = []
        self.state = dict(phase='waiting', round=1, scores={0:0,1:0}, winner=None,
                          remaining=0, gold=self.gold, ready=self.ready,
                          library=self.library, shop=self.shop,
                          base_hp=self.base_hp, streak=self.streak, level=self.level,
                          xp=self.xp, shop_locked=self.shop_locked,
                          tactics=self.tactics,
                          stats=self.stats,
                          scout=self.scout,
                          battle=dict(time=0, done=False, winner=None, units=[], events=[]))
        client.changed.connect(self.update)

    def update(self):
        if self.client.state is None:
            return
        state = copy.deepcopy(self.client.state)
        slot = self.client.slot
        for side in state.get('library', {}):
            state['library'][side] = {
                tuple(int(part) if part.isdigit() else part
                      for part in key.rsplit(':', 1)[::1]): count
                for key, count in state['library'][side].items()}
        for name in ('scores', 'gold', 'ready', 'shop', 'library', 'base_hp', 'streak',
                     'level', 'xp', 'shop_locked', 'tactics', 'stats'):
            state[name] = {0: state[name][str(slot)], 1: state[name][str(1-slot)]}
        countries = state.get('country', {})
        population = state.get('population', {})
        if population:
            state['population'] = {0: population[str(slot)], 1: population[str(1-slot)]}
        self.max_rounds = state.get('max_rounds', 18)
        if countries:
            state['country'] = {0: countries.get(str(slot), countries.get(slot)),
                                1: countries.get(str(1-slot), countries.get(1-slot))}
        for container in (state, state['battle']):
            if container['winner'] is not None:
                container['winner'] = 0 if container['winner'] == slot else 1
        for unit in state['battle']['units']:
            unit['owner'] = 0 if unit['owner'] == slot else 1
            if slot == 1:
                unit['x'], unit['y'] = 24-unit['x'], 16-unit['y']
                unit['facing'] = (unit.get('facing', 0)+4) % 8
                unit['turret_facing'] = (unit.get('turret_facing', unit['facing']-4)+4) % 8
                for angle in ('body_angle', 'turret_angle'):
                    if unit.get(angle) is not None:
                        unit[angle] = (unit[angle]+32768) % 65536
        scout = state.get('scout', [])
        for unit in scout:
            unit['owner'] = 0 if unit['owner'] == slot else 1
            if slot == 1:
                unit['x'], unit['y'] = 24-unit['x'], 16-unit['y']
                unit['facing'] = (unit.get('facing', 0)+4) % 8
        state['scout'] = scout
        if slot == 1:
            for shot in state['battle'].get('projectiles', []):
                x, y, z = shot['position']
                shot['position'] = (24*256-x, 16*256-y, z)
                vx, vy, vz = shot['velocity']
                shot['velocity'] = (-vx, -vy, vz)
                shot['facing'] = (shot.get('facing', 0)+4) % 8
            for event in state['battle']['events']:
                if 'x' in event and 'y' in event:
                    event['x'], event['y'] = 24-event['x'], 16-event['y']
                if 'tx' in event and 'ty' in event:
                    event['tx'], event['ty'] = 24-event['tx'], 16-event['ty']
                if 'facing' in event:
                    event['facing'] = (event.get('facing', 0)+4)%8
                if event.get('muzzle') is not None:
                    x, y, z = event['muzzle']
                    event['muzzle'] = (24*256-x, 16*256-y, z)
        self.state = state
        for name in ('phase', 'round', 'remaining', 'ready', 'gold', 'shop', 'library',
                     'base_hp', 'streak', 'level', 'xp', 'shop_locked', 'tactics', 'stats'):
            setattr(self, name, state[name])
        self.country = state.get('country', self.country)
        self.country_options = list(state.get('country_options', self.country_options))
        self.rosters = {owner: [unit['unit_id'] for unit in state['battle']['units']
                                if unit['owner'] == owner] for owner in (0, 1)}

    def snapshot(self, viewer=None):
        return self.state

    def deploy(self, owner, unit_id, x, y):
        if self.client.slot == 1:
            x, y = 24-x, 16-y
        self.client.command('deploy', unit_id=unit_id, x=x, y=y)

    def buy(self, owner, offer_id):
        self.client.command('buy', offer_id=offer_id)

    def refresh(self, owner):
        self.client.command('refresh')

    def lock_shop(self, owner, locked=True):
        self.client.command('lock', locked=locked)

    def sell(self, owner, unit_id):
        self.client.command('sell', unit_id=unit_id)

    def buy_xp(self, owner):
        self.client.command('xp')

    def use_tactic(self, owner, tactic, uid=None):
        self.client.command('tactic', tactic=tactic, uid=uid)

    def choose_country(self, owner, country):
        self.client.command('country', country=country)

    def withdraw(self, owner, uid):
        self.client.command('withdraw', uid=uid)

    def set_ready(self, owner, ready=True):
        self.client.command('ready', ready=ready)
