"""Authoritative WebSocket rooms with bounded commands and resumable seats."""
import asyncio
from collections import deque
from dataclasses import dataclass, field
import json
import secrets
import time

from websockets.exceptions import ConnectionClosed
from websockets.legacy.server import serve
from .catalog import Catalog, PROTOCOL, RULESET, manifest
from .game import Game


@dataclass
class Player:
    token: str
    socket: object
    last_seq: int = 0
    disconnected_at: float = None


@dataclass
class Room:
    code: str
    game: Game
    players: dict = field(default_factory=dict)
    started: bool = False
    touched: float = field(default_factory=time.monotonic)
    finished_at: float = None


class Server:
    def __init__(self, host='0.0.0.0', port=8765, store=None, resume_seconds=60,
                 max_rooms=100, preparation_seconds=30):
        if store is None:
            from .assets import AssetStore
            store = AssetStore()
        self.catalog = store if isinstance(store, Catalog) else Catalog(manifest(store))
        self.host, self.port = host, port
        self.resume_seconds = resume_seconds
        self.max_rooms = max_rooms
        self.preparation_seconds = preparation_seconds
        self.rooms = {}
        self.ticker = None
        self.server = None
        self.tick = 0
        self.connections = set()

    async def _send(self, socket, message):
        await asyncio.wait_for(socket.send(json.dumps(message, ensure_ascii=False,
                                                      allow_nan=False)), timeout=2)

    async def _snapshot(self, room, slot):
        state = room.game.snapshot(slot)
        if not room.started and room.game.phase != 'finished':
            state['phase'] = 'waiting'
        return dict(type='snapshot', code=room.code, slot=slot, tick=self.tick,
                    server_time=time.time(), players=[
                        dict(slot=key, connected=player.socket is not None)
                        for key, player in room.players.items()],
                    last_seq=room.players[slot].last_seq, state=state)

    async def _broadcast(self, room):
        async def send(slot, player):
            socket = player.socket
            if socket is None:
                return
            try:
                await self._send(socket, await self._snapshot(room, slot))
            except (ConnectionClosed, TimeoutError, asyncio.TimeoutError, OSError):
                await socket.close()
        await asyncio.gather(*(send(slot, player)
                               for slot, player in list(room.players.items())))

    def _compatible(self, message):
        if message.get('version') != PROTOCOL or message.get('digest') != self.catalog.digest:
            raise ValueError('incompatible rules or assets')

    async def client(self, socket):
        if len(self.connections) >= self.max_rooms*2+16:
            await socket.close(code=1013, reason='server full')
            return
        self.connections.add(socket)
        room, slot = None, None
        rate = deque()
        try:
            await self._send(socket, dict(type='hello', version=PROTOCOL, ruleset=RULESET,
                                         digest=self.catalog.digest))
            async for raw in socket:
                now = time.monotonic()
                while rate and now-rate[0] > 1:
                    rate.popleft()
                rate.append(now)
                if len(rate) > 30:
                    await socket.close(code=1008, reason='rate limit')
                    break
                message = None
                try:
                    message = json.loads(raw)
                    if not isinstance(message, dict):
                        raise ValueError('object expected')
                    kind = message.get('type')
                    if room is None:
                        self._compatible(message)
                        if kind == 'create':
                            if len(self.rooms) >= self.max_rooms:
                                raise ValueError('server full')
                            code = secrets.token_hex(3).upper()
                            while code in self.rooms:
                                code = secrets.token_hex(3).upper()
                            room = Room(code, Game(self.catalog, seed=secrets.randbits(63),
                                                   preparation_seconds=self.preparation_seconds))
                            self.rooms[code] = room
                            slot = 0
                            room.players[slot] = Player(secrets.token_urlsafe(32), socket)
                        elif kind == 'join':
                            candidate = self.rooms.get(str(message.get('code', '')).upper())
                            if (candidate is None or len(candidate.players) >= 2 or candidate.started
                                    or candidate.game.phase == 'finished'):
                                raise ValueError('room unavailable')
                            room, slot = candidate, 1
                            room.players[slot] = Player(secrets.token_urlsafe(32), socket)
                            room.started = True
                        elif kind == 'resume':
                            candidate = self.rooms.get(str(message.get('code', '')).upper())
                            token = message.get('token')
                            if candidate is None or not isinstance(token, str):
                                raise ValueError('invalid resume token')
                            found = next((key for key, player in candidate.players.items()
                                          if secrets.compare_digest(player.token, token)), None)
                            if found is None:
                                raise ValueError('invalid resume token')
                            player = candidate.players[found]
                            if player.socket is not None:
                                raise ValueError('seat already connected')
                            if (player.disconnected_at is None or
                                    now-player.disconnected_at > self.resume_seconds):
                                raise ValueError('resume expired')
                            room, slot = candidate, found
                            player.socket, player.disconnected_at = socket, None
                        else:
                            raise ValueError('create, join or resume first')
                        room.touched = now
                        await self._send(socket, dict(type='room', code=room.code, slot=slot,
                                                      token=room.players[slot].token,
                                                      last_seq=room.players[slot].last_seq))
                    else:
                        if message.get('version') != PROTOCOL:
                            raise ValueError('protocol mismatch')
                        sequence = message.get('seq')
                        player = room.players[slot]
                        if type(sequence) is not int or not 1 <= sequence <= 2**53:
                            raise ValueError('invalid sequence')
                        if sequence <= player.last_seq:
                            await self._send(socket, dict(type='ack', seq=sequence, duplicate=True))
                            continue
                        if sequence != player.last_seq+1:
                            raise ValueError('out of order sequence')
                        player.last_seq = sequence
                        if not room.started:
                            raise ValueError('waiting for opponent')
                        if (message.get('round') != room.game.round
                                or message.get('phase') != room.game.phase):
                            raise ValueError('stale round or phase')
                        if kind == 'buy':
                            room.game.buy(slot, message.get('offer_id'))
                        elif kind == 'refresh':
                            room.game.refresh(slot)
                        elif kind == 'lock':
                            room.game.lock_shop(slot, message.get('locked', True))
                        elif kind == 'sell':
                            room.game.sell(slot, message.get('unit_id'))
                        elif kind == 'xp':
                            room.game.buy_xp(slot)
                        elif kind == 'tactic':
                            room.game.use_tactic(slot, message.get('tactic'), message.get('uid'))
                        elif kind == 'country':
                            room.game.choose_country(slot, message.get('country'))
                        elif kind == 'deploy':
                            room.game.deploy(slot, message.get('unit_id'),
                                             message.get('x'), message.get('y'))
                        elif kind == 'withdraw':
                            room.game.withdraw(slot, message.get('uid'))
                        elif kind == 'ready':
                            room.game.set_ready(slot, message.get('ready', True))
                        else:
                            raise ValueError('unsupported command')
                        room.touched = now
                        await self._send(socket, dict(type='ack', seq=sequence))
                    await self._broadcast(room)
                except (ValueError, TypeError, KeyError) as exc:
                    await self._send(socket, dict(type='error', message=str(exc),
                                                  seq=message.get('seq') if isinstance(message, dict) else None))
        except (ConnectionClosed, TimeoutError, asyncio.TimeoutError, OSError):
            pass
        finally:
            self.connections.discard(socket)
            if room is not None and room.players.get(slot) is not None:
                player = room.players[slot]
                if player.socket is socket:
                    player.socket = None
                    player.disconnected_at = time.monotonic()

    async def _loop(self):
        while True:
            await asyncio.sleep(.1)
            self.tick += 1
            now = time.monotonic()
            for code, room in list(self.rooms.items()):
                expired = [slot for slot, player in room.players.items()
                           if player.socket is None and player.disconnected_at is not None
                           and now-player.disconnected_at > self.resume_seconds]
                if expired and room.game.phase != 'finished':
                    room.game.phase = 'finished'
                    room.game.winner = 1-expired[0] if len(expired) == 1 and len(room.players) == 2 else None
                    room.game.battle.reason = 'disconnect'
                if room.started:
                    room.game.tick(.1)
                if room.game.phase == 'finished' and room.finished_at is None:
                    room.finished_at = now
                if ((room.finished_at is not None and now-room.finished_at > 120)
                        or (not room.started and now-room.touched > 300)):
                    del self.rooms[code]
                    for player in room.players.values():
                        if player.socket:
                            await player.socket.close(code=1000, reason='room expired')
            await asyncio.gather(*(self._broadcast(room) for room in list(self.rooms.values())))

    async def _health(self, path, headers):
        if path == '/health':
            from http import HTTPStatus
            return HTTPStatus.OK, [('Content-Type', 'application/json')], b'{"status":"ok"}\n'
        return None

    async def run(self, ssl=None):
        self.server = await serve(self.client, self.host, self.port, ssl=ssl,
                                  max_size=16384, max_queue=16, ping_interval=20,
                                  ping_timeout=20, process_request=self._health)
        self.ticker = asyncio.create_task(self._loop())
        return self.server

    async def close(self):
        if self.ticker:
            self.ticker.cancel()
            await asyncio.gather(self.ticker, return_exceptions=True)
        if self.server:
            self.server.close()
            await self.server.wait_closed()
