# -*- coding: utf-8 -*-
"""
多人游戏网络通信模块

通信架构：
- 房间发现：UDP 广播（端口 19850）
- 房间内通信：TCP 点对点（端口 19851）
- 消息格式：JSON + 长度前缀（4字节大端）

协议消息类型：
- room_info: 房间广播信息
- join_request: 加入房间请求
- join_response: 加入房间响应
- player_update: 玩家配置更新
- settings_sync: 房主设置同步
- ready_state: 准备状态变更
- game_prepare: 准备游戏（附带 spawn.ini 和地图指令）
- game_ready/game_prepare_failed: 客户端准备结果
- re_evidence_ready/re_evidence_request: RE 证据元数据与收集请求
- re_evidence_upload_begin/chunk/end/result: 有界分块传包与房主校验结果
- game_launch/game_cancel: 房主统一启动或取消
- chat_message: 聊天消息
- player_left: 玩家离开
- kick_player: 踢出玩家
"""

import json
import struct
import socket
import threading
import time
import logging
import ipaddress
import re
import base64
import hashlib
import os
import tempfile
import uuid

from launcher_lib.core.moderation import nickname_error, visible_name
from pathlib import Path

from PyQt5.QtCore import QThread, pyqtSignal, QTimer


# ============================================================
# 常量定义
# ============================================================

UDP_BROADCAST_PORT = 19850  # 房间发现广播端口
TCP_ROOM_PORT = 19851       # 房间内 TCP 通信端口
BROADCAST_INTERVAL = 1.0    # 广播间隔（秒）
HEARTBEAT_INTERVAL = 3.0    # 心跳间隔（秒）
HEARTBEAT_TIMEOUT = 30.0    # 心跳超时（秒）
# A custom YRM map is carried in the preparation message as base64.  Maps are
# commonly larger than the old 64 KiB control-message limit.
MAX_MSG_SIZE = 16 * 1024 * 1024
MAX_RE_EVIDENCE_BYTES = 256 * 1024 * 1024
RE_EVIDENCE_CHUNK_BYTES = 32 * 1024
RE_EVIDENCE_TERMINAL_STATUSES = frozenset({
    'mismatch-frozen', 'stopped', 'size-limit', 'detached-incomplete', 'failed',
})
ROOM_PROTOCOL_VERSION = 3


# ============================================================
# 消息编解码
# ============================================================

def encode_message(msg_dict):
    """将消息字典编码为 [4字节长度前缀] + [JSON字节]"""
    data = json.dumps(msg_dict, ensure_ascii=False).encode('utf-8')
    if len(data) > MAX_MSG_SIZE:
        raise ValueError('消息超过允许大小')
    length = struct.pack('>I', len(data))
    return length + data


def decode_message(data):
    """从字节数据解码消息字典"""
    return json.loads(data.decode('utf-8'))


def recv_message(sock, timeout=10.0):
    """从 TCP socket 接收一条完整消息，返回字典或 None。

    timeout 仅用于等待第一个字节，读取消息头和消息体时单次等待上限为 30 秒。
    返回 None 有两种情况：
      - timed_out=True：等待超时，连接本身正常（调用方可继续等待/发心跳）
      - timed_out=False（连接断开/解析失败）：调用方应断线处理
    为区分两种情况，返回 (None, True) 或 (None, False)，成功时返回 (dict, False)。
    """
    import select as _select
    try:
        # 用 select 等待可读，不修改 socket 全局 timeout
        ready = _select.select([sock], [], [], timeout)
        if not ready[0]:
            # 超时，连接正常，只是没有新消息
            return None, True
        # 读取4字节长度前缀（socket 已有数据，设短超时防止卡死）
        if sock.gettimeout() != 30.0:
            sock.settimeout(30.0)
        header = b''
        while len(header) < 4:
            chunk = sock.recv(4 - len(header))
            if not chunk:
                return None, False  # 连接断开
            header += chunk
        msg_len = struct.unpack('>I', header)[0]
        if msg_len > MAX_MSG_SIZE:
            # 消息过大：必须消费掉数据体，否则后续消息全部错位
            remaining = msg_len
            while remaining > 0:
                chunk = sock.recv(min(4096, remaining))
                if not chunk:
                    return None, False
                remaining -= len(chunk)
            logging.warning(f'[recv_message] 丢弃超大消息: {msg_len} bytes')
            return None, True  # 视为超时（消息丢弃，连接正常）
        # 读取消息体
        body = bytearray()
        while len(body) < msg_len:
            chunk = sock.recv(min(65536, msg_len - len(body)))
            if not chunk:
                return None, False  # 连接断开
            body += chunk
        return decode_message(body), False
    except (ConnectionError, OSError) as e:
        logging.warning('[recv_message] 连接错误: %s', e)
        return None, False
    except Exception as e:
        logging.warning('[recv_message] 解析错误: %s', e)
        return None, False


def send_message(sock, msg_dict):
    """通过 TCP socket 发送一条消息"""
    try:
        data = encode_message(msg_dict)
        sock.sendall(data)
        return True
    except (ConnectionError, OSError) as e:
        logging.debug(f'[send_message] 发送失败: {e}')
        return False


# ============================================================
# UDP 房间广播器（房主使用）
# ============================================================

class RoomBroadcaster(QThread):
    """房主定期 UDP 广播房间信息，供其他玩家发现"""

    def __init__(self, room_info, broadcast_addr='255.255.255.255', my_ip=None, parent=None):
        """
        room_info: dict, 包含 room_name, host_name, map_name, mode_name,
                   current_players, max_players, host_ip, host_port
        broadcast_addr: 广播地址（虚拟子网的广播地址）
        my_ip: 本实例的 n2n 虚拟 IP，用于绑定发包网卡，确保广播源IP正确。
               同机双开时必须传入，否则两个实例的广播包源IP会混淆。
        """
        super().__init__(parent)
        self.room_info = room_info
        self.broadcast_addr = broadcast_addr
        self.my_ip = my_ip  # 绑定发包网卡用的虚拟IP
        self._running = False
        self._sock = None
        self._room_lock = threading.Lock()

    def update_room_info(self, room_info):
        """更新房间信息（线程安全）"""
        with self._room_lock:
            self.room_info = {**self.room_info, **room_info}

    def run(self):
        self._running = True
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock = sock
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.settimeout(1.0)
        # 绑定到虚拟IP网卡，确保广播包源IP是虚拟IP而非物理IP
        # 同机双开时两个实例各自绑定自己的虚拟IP，广播包源IP不会混淆
        if self.my_ip:
            try:
                sock.bind((self.my_ip, 0))
            except OSError as e:
                logging.warning(f'[RoomBroadcaster] 绑定虚拟IP {self.my_ip} 失败，使用默认网卡: {e}')

        while self._running:
            try:
                with self._room_lock:
                    room_info = dict(self.room_info)
                msg = {
                    'type': 'room_info',
                    'data': room_info,
                    'timestamp': time.time(),
                }
                data = json.dumps(msg, ensure_ascii=False).encode('utf-8')
                sock.sendto(data, (self.broadcast_addr, UDP_BROADCAST_PORT))
            except Exception as e:
                logging.debug(f'[RoomBroadcaster] 广播失败: {e}')
            # 等待间隔
            for _ in range(int(BROADCAST_INTERVAL * 10)):
                if not self._running:
                    break
                time.sleep(0.1)

        sock.close()
        self._sock = None

    def stop(self):
        sock = self._sock
        if sock:
            try:
                with self._room_lock:
                    room_info = dict(self.room_info)
                closed_msg = {
                    'type': 'room_closed',
                    'data': {
                        'host_ip': room_info.get('host_ip'),
                        'room_id': room_info.get('room_id'),
                    },
                    'timestamp': time.time(),
                }
                data = json.dumps(closed_msg, ensure_ascii=False).encode('utf-8')
                sock.sendto(data, (self.broadcast_addr, UDP_BROADCAST_PORT))
            except Exception as e:
                logging.debug(f'[RoomBroadcaster] 发送房间关闭通知失败: {e}')
        self._running = False


# ============================================================
# UDP 房间发现监听器（客户端使用）
# ============================================================

def _lobby_name(name):
    if isinstance(name, str) and len(name) <= 64 and visible_name(name):
        return name
    return '匿名玩家'


class RoomDiscovery(QThread):
    """监听 UDP 广播，发现可用房间"""

    # 信号：发现/更新房间列表 {host_ip: room_info_dict}
    rooms_updated = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._running = False
        self._rooms = {}  # {host_ip: {'info': dict, 'last_seen': float}}
        self._sock = None

    def process_message(self, msg, addr):
        """处理一条房间生命周期消息，返回房间集合是否发生变化。"""
        if not isinstance(msg, dict):
            return False
        msg_type = msg.get('type')
        room_data = msg.get('data', {})
        if not isinstance(room_data, dict):
            return False
        host_ip = room_data.get('host_ip') or addr[0]
        try:
            ipaddress.ip_address(host_ip)
        except (ValueError, TypeError):
            return False

        if msg_type == 'room_closed':
            existing = self._rooms.get(host_ip)
            if not existing:
                return False
            existing_id = existing['info'].get('room_id')
            closed_id = room_data.get('room_id')
            if existing_id and closed_id != existing_id:
                return False
            del self._rooms[host_ip]
            return True

        if msg_type != 'room_info':
            return False
        # Keep legacy rooms discoverable even when a nickname must be hidden.
        room_data = room_data.copy()
        if 'host_name' in room_data:
            room_data['host_name'] = _lobby_name(room_data['host_name'])
        if 'players' in room_data:
            players = room_data['players'] or []
            if not isinstance(players, list):
                return False
            room_data['players'] = [
                dict(p, name=_lobby_name(p.get('name'))) if isinstance(p, dict)
                else _lobby_name(p) for p in players
            ]
        try:
            host_port = int(room_data.get('host_port', TCP_ROOM_PORT))
            if not 1 <= host_port <= 65535:
                return False
        except (ValueError, TypeError):
            return False
        room_data['host_ip'] = host_ip
        self._rooms[host_ip] = {
            'info': room_data,
            'last_seen': time.time(),
        }
        return True

    def run(self):
        self._running = True
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock = sock
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        # SO_REUSEPORT 允许多个进程绑定同一端口，实现同机多实例
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
        except (AttributeError, OSError):
            pass
        try:
            sock.bind(('', UDP_BROADCAST_PORT))
        except OSError as e:
            logging.error(f'[RoomDiscovery] 绑定端口失败: {e}')
            sock.close()
            if self._sock is sock:
                self._sock = None
            return
        sock.settimeout(1.0)

        while self._running:
            try:
                data, addr = sock.recvfrom(4096)
                msg = json.loads(data.decode('utf-8'))
                self.process_message(msg, addr)
            except socket.timeout:
                pass
            except Exception as e:
                logging.debug(f'[RoomDiscovery] 接收错误: {e}')

            # 给虚拟网络短暂抖动留出余量，避免房间列表闪烁。
            now = time.time()
            expired = [k for k, v in self._rooms.items() if now - v['last_seen'] > 10.0]
            for k in expired:
                del self._rooms[k]

            # 发射信号
            rooms_dict = {k: v['info'] for k, v in self._rooms.items()}
            self.rooms_updated.emit(rooms_dict)

        try:
            sock.close()
        finally:
            if self._sock is sock:
                self._sock = None

    def stop(self):
        self._running = False
        # Closing the socket wakes recvfrom() immediately instead of waiting
        # for its one-second timeout during application shutdown.
        sock = self._sock
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass


# ============================================================
# TCP 房间服务端（房主使用）
# ============================================================

class RoomServer(QThread):
    """房主的 TCP 服务端，接受客户端连接，处理消息"""

    # 信号
    player_joined = pyqtSignal(dict)      # 新玩家加入 {'player_id', 'player_name', 'ip'}
    player_left = pyqtSignal(str)         # 玩家离开 (player_id)
    player_config_updated = pyqtSignal(str, dict)  # 玩家配置更新 (player_id, config)
    player_ready_changed = pyqtSignal(str, bool)   # 玩家准备状态变更 (player_id, ready)
    chat_received = pyqtSignal(str, str)  # 聊天消息 (player_name, message)
    game_ready = pyqtSignal(str, str)     # (player_id, game_id)
    game_prepare_failed = pyqtSignal(str, str, str)  # (player_id, game_id, reason)
    re_evidence_ready = pyqtSignal(str, dict)  # (player_id, validated metadata)
    re_evidence_received = pyqtSignal(str, dict, str)  # (player_id, metadata, bundle path)
    re_evidence_rejected = pyqtSignal(str, str)  # (player_id, reason)
    server_started = pyqtSignal()
    server_failed = pyqtSignal(str)

    def __init__(self, host_ip='0.0.0.0', port=TCP_ROOM_PORT, max_players=8, password='', parent=None, game_version='', evidence_root=None):
        super().__init__(parent)
        self.host_ip = host_ip
        self.port = port
        self.max_players = max_players
        self.password = password or ''
        self.game_version = str(game_version or '').strip()
        self._running = False
        self._clients = {}  # {player_id: {'sock': socket, 'name': str, 'ip': str, 'ready': bool}}
        self._lock = threading.Lock()
        self._send_locks = {}
        self.evidence_root = Path(evidence_root or (Path.cwd() / 'doc' / 're-captures' / 'received')).resolve()
        self._re_evidence_metadata = {}
        self._re_evidence_requests = {}
        self._re_evidence_uploads = {}
        self._ai_count = 0
        self._game_status = 'waiting'

    def set_game_status(self, status):
        """更新房间加入状态；gaming 状态拒绝新的加入请求。"""
        with self._lock:
            self._game_status = status

    def accepts_room_updates(self):
        with self._lock:
            return self._game_status == 'waiting'

    def can_accept_player_config(self, player_id):
        """Only unprepared players may change their own match settings."""
        with self._lock:
            return (
                self._game_status == 'waiting'
                and player_id in self._clients
                and not self._clients[player_id].get('ready', False)
            )

    def reset_ready_states(self):
        """Clear server-side readiness when a persistent room returns to waiting."""
        with self._lock:
            for info in self._clients.values():
                info['ready'] = False

    def set_ai_count(self, count):
        # The networking thread must never query Qt widgets while holding this lock.
        with self._lock:
            self._ai_count = int(count)

    def _join_rejection_reason_locked(self, player_id):
        if self._game_status == 'gaming':
            return '房间正在进行中'
        occupied = len(self._clients) + self._ai_count + 1  # 客户端 + AI + 房主
        if occupied >= self.max_players:
            return '房间已满'
        if player_id in self._clients:
            return '玩家身份已在房间中'
        return None

    def join_rejection_reason(self, player_id):
        """返回拒绝加入的原因；允许加入时返回 None。"""
        with self._lock:
            return self._join_rejection_reason_locked(player_id)

    def run(self):
        self._running = True
        self._server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            self._server_sock.bind((self.host_ip, self.port))
            self._server_sock.listen(8)
            self._server_sock.settimeout(1.0)
        except OSError as e:
            logging.error(f'[RoomServer] 绑定失败: {e}')
            self.server_failed.emit(str(e))
            return

        logging.info(f'[RoomServer] 服务端启动，监听 {self.host_ip}:{self.port}')
        self.server_started.emit()

        while self._running:
            try:
                client_sock, addr = self._server_sock.accept()
                client_sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                # 为每个客户端启动一个处理线程
                t = threading.Thread(target=self._handle_client, args=(client_sock, addr), daemon=True)
                t.start()
            except socket.timeout:
                continue
            except OSError:
                break

        # 关闭所有客户端连接
        with self._lock:
            for pid, info in self._clients.items():
                try:
                    info['sock'].close()
                except Exception:
                    pass
            self._clients.clear()
            self._send_locks.clear()
        self._server_sock.close()
        logging.info('[RoomServer] 服务端已关闭')

    def _handle_client(self, sock, addr):
        """处理单个客户端连接"""
        player_id = None
        try:
            # 等待 join_request
            msg, timed_out = recv_message(sock, timeout=10.0)
            if not msg or msg.get('type') != 'join_request':
                sock.close()
                return

            player_id = msg.get('player_id', f'player_{addr[0]}')
            player_name = msg.get('player_name', '未知玩家')
            request_error = self._join_request_error(msg)
            if request_error:
                send_message(sock, {
                    'type': 'join_response', 'success': False, 'reason': request_error})
                sock.close()
                return
            if self.game_version and msg.get('game_version') != self.game_version:
                reason = '游戏版本不一致：房主 %s，您的版本 %s' % (
                    self.game_version, msg.get('game_version') or '未知')
                logging.warning('[MP][JOIN_VERSION] player=%s reason=%s', player_name, reason)
                send_message(sock, {'type': 'join_response', 'success': False, 'reason': reason})
                sock.close()
                return
            if self.password and msg.get('room_password', '') != self.password:
                send_message(sock, {'type': 'join_response', 'success': False, 'reason': '房间密码错误'})
                sock.close()
                return
            # 优先使用客户端主动上报的虚拟IP，回退到 TCP 连接源地址
            # 客户端上报的虚拟IP更可靠，TCP 源地址在同机双开时可能不是虚拟IP
            client_ip = addr[0]
            reported_ip = msg.get('my_ip')
            try:
                if reported_ip and ipaddress.ip_address(reported_ip).version == 4:
                    client_ip = reported_ip
            except ValueError:
                pass

            # 检查人数（真人客户端 + AI占位 + 房主 = 总占位）
            with self._lock:
                rejection_reason = self._join_rejection_reason_locked(player_id)
                if rejection_reason:
                    send_message(sock, {'type': 'join_response', 'success': False,
                                         'reason': rejection_reason})
                    sock.close()
                    return
                # 注册客户端
                self._clients[player_id] = {
                    'sock': sock,
                    'name': player_name,
                    'ip': client_ip,
                    'ready': False,
                }
                self._send_locks[player_id] = threading.Lock()

            # 从注册开始，所有对该 socket 的写入都经过同一把锁。
            self._send(player_id, sock, {
                'type': 'join_response', 'success': True, 'player_id': player_id})
            self.player_joined.emit({'player_id': player_id, 'player_name': player_name,
                                     'ip': client_ip, 'cpu_score': msg.get('cpu_score', 0)})

            # 持续接收消息
            while self._running:
                msg, timed_out = recv_message(sock, timeout=HEARTBEAT_TIMEOUT)
                if msg is None:
                    if not timed_out:
                        break  # 连接真正断开
                    # 超时但连接正常，继续等待
                    continue

                msg_type = msg.get('type')
                if msg_type == 'player_update':
                    if not self.can_accept_player_config(player_id):
                        continue
                    config = msg.get('config', {})
                    if not self._valid_player_config(config):
                        continue
                    self.player_config_updated.emit(player_id, config)
                elif msg_type == 'cpu_score':
                    try:
                        score = max(0, int(msg.get('score', 0)))
                    except (TypeError, ValueError):
                        continue
                    with self._lock:
                        if player_id in self._clients:
                            self._clients[player_id]['cpu_score'] = score
                    self.player_config_updated.emit(player_id, {'cpu_score': score})
                elif msg_type == 'ready_state':
                    if not self.accepts_room_updates():
                        logging.warning('[MP][READY][SERVER_DROP] player_id=%s reason=room_not_waiting', player_id)
                        continue
                    ready = msg.get('ready', False)
                    if not self._valid_ready_state(ready):
                        logging.warning('[MP][READY][SERVER_DROP] player_id=%s reason=invalid_value value=%r', player_id, ready)
                        continue
                    with self._lock:
                        if player_id in self._clients:
                            self._clients[player_id]['ready'] = ready
                        else:
                            logging.warning('[MP][READY][SERVER_DROP] player_id=%s reason=unknown_client', player_id)
                            continue
                        ready_snapshot = {
                            pid: info.get('ready', False)
                            for pid, info in self._clients.items()
                        }
                    logging.info('[MP][READY][SERVER_RECEIVE] player_id=%s ready=%s clients=%s',
                                 player_id, ready, ready_snapshot)
                    self.player_ready_changed.emit(player_id, ready)
                elif msg_type == 'chat_message':
                    text = msg.get('text', '')
                    if not isinstance(text, str) or len(text) > 1000:
                        continue
                    self.chat_received.emit(player_name, text)
                elif msg_type == 'profile_update':
                    name = msg.get('name', '')
                    if isinstance(name, str) and not nickname_error(name):
                        player_name = name
                        with self._lock:
                            if player_id in self._clients:
                                self._clients[player_id]['name'] = name
                        self.player_config_updated.emit(player_id, {'_profile_name': name})
                elif msg_type == 'heartbeat':
                    self._send(player_id, sock, {'type': 'heartbeat_ack'})
                elif msg_type == 'game_ready':
                    self.game_ready.emit(player_id, msg.get('game_id', ''))
                elif msg_type == 'game_prepare_failed':
                    self.game_prepare_failed.emit(player_id, msg.get('game_id', ''), msg.get('reason', '客户端准备失败'))
                elif msg_type == 're_evidence_ready':
                    metadata = msg.get('metadata', {})
                    if (self._valid_re_evidence_metadata(metadata) and
                            metadata.get('client_id') == player_id):
                        with self._lock:
                            self._re_evidence_metadata[(player_id, metadata['match_id'])] = dict(metadata)
                        self.re_evidence_ready.emit(player_id, metadata)
                    else:
                        logging.warning('[MP][RE_EVIDENCE_DROP] player_id=%s reason=invalid_or_unbound_metadata', player_id)
                elif msg_type in ('re_evidence_upload_begin', 're_evidence_upload_chunk',
                                  're_evidence_upload_end'):
                    self._handle_re_evidence_upload(player_id, sock, msg)

        except Exception as e:
            logging.debug(f'[RoomServer] 客户端处理异常: {e}')
        finally:
            # 清理
            if player_id:
                with self._lock:
                    current = self._clients.get(player_id)
                    removed = current is not None and current.get('sock') is sock
                    if removed:
                        self._clients.pop(player_id, None)
                        self._send_locks.pop(player_id, None)
                if removed:
                    self._clear_re_evidence_player(player_id)
                    self.player_left.emit(player_id)
            try:
                sock.close()
            except Exception:
                pass

    def broadcast_to_all(self, msg_dict):
        """向所有已连接客户端广播消息"""
        with self._lock:
            clients = list(self._clients.items())
        failed = []
        for pid, info in clients:
            if not self._send(pid, info['sock'], msg_dict):
                failed.append((pid, info['sock']))
        for pid, sock in failed:
            try:
                sock.close()
            except Exception:
                pass

    def send_to_player(self, player_id, msg_dict):
        """向指定玩家发送消息"""
        with self._lock:
            info = self._clients.get(player_id)
            sock = info['sock'] if info else None
        if sock:
            return self._send(player_id, sock, msg_dict)
        return False

    def request_re_evidence(self, player_id, match_id):
        """Request a bounded, hash-checked upload for previously announced evidence."""
        if not isinstance(match_id, str) or not match_id.strip():
            return False
        with self._lock:
            metadata = self._re_evidence_metadata.get((player_id, match_id.strip()))
            if (not metadata or metadata.get('match_id') != match_id.strip() or
                    metadata.get('status') not in RE_EVIDENCE_TERMINAL_STATUSES or
                    player_id not in self._clients):
                return False
            if player_id in self._re_evidence_requests or player_id in self._re_evidence_uploads:
                return False  # A new match must not replace an in-flight request.
            request_id = uuid.uuid4().hex
            self._re_evidence_requests[player_id] = {
                'match_id': match_id.strip(), 'request_id': request_id,
                'metadata': dict(metadata),
            }
        sent = self.send_to_player(player_id, {
            'type': 're_evidence_request', 'match_id': match_id.strip()[:128],
            'request_id': request_id, 'bytes': metadata['bytes'],
            'bundle_sha256': metadata['bundle_sha256']})
        if not sent:
            with self._lock:
                self._re_evidence_requests.pop(player_id, None)
        return sent

    def _clear_re_evidence_player(self, player_id):
        with self._lock:
            for key in list(self._re_evidence_metadata):
                if key[0] == player_id:
                    self._re_evidence_metadata.pop(key, None)
            self._re_evidence_requests.pop(player_id, None)
            state = self._re_evidence_uploads.pop(player_id, None)
        if state:
            try:
                state['stream'].close()
            except Exception:
                pass
            try:
                state['part_path'].unlink()
            except OSError:
                pass

    def _handle_re_evidence_upload(self, player_id, sock, message):
        kind = message.get('type')
        reason = None
        if kind == 're_evidence_upload_begin':
            with self._lock:
                request = self._re_evidence_requests.get(player_id)
                existing = self._re_evidence_uploads.get(player_id)
            if not request or existing:
                reason = 'no_active_request_or_upload'
            elif (message.get('match_id') != request['match_id'] or
                  message.get('request_id') != request['request_id']):
                reason = 'request_identity_mismatch'
            else:
                metadata = request['metadata']
                size, digest = message.get('bytes'), message.get('bundle_sha256')
                if (type(size) is not int or size <= 0 or
                        size != metadata.get('bytes') or size > MAX_RE_EVIDENCE_BYTES or
                        digest != metadata.get('bundle_sha256')):
                    reason = 'declared_bundle_mismatch_or_too_large'
                else:
                    match_dir = self.evidence_root / hashlib.sha256(
                        request['match_id'].encode('utf-8')).hexdigest()[:32]
                    match_dir.mkdir(parents=True, exist_ok=True)
                    part_path = match_dir / ('.' + player_id + '.' + request['request_id'] + '.part')
                    try:
                        stream = part_path.open('xb')
                        state = dict(request_id=request['request_id'], match_id=request['match_id'],
                                     metadata=metadata, size=size, expected_sha256=digest,
                                     part_path=part_path, stream=stream, received=0, next_index=0,
                                     digest=hashlib.sha256())
                        with self._lock:
                            self._re_evidence_uploads[player_id] = state
                    except OSError as exc:
                        reason = 'cannot_create_upload_file:' + str(exc)
        else:
            with self._lock:
                state = self._re_evidence_uploads.get(player_id)
            if not state or message.get('request_id') != state['request_id']:
                reason = 'upload_state_missing_or_request_mismatch'
            elif kind == 're_evidence_upload_chunk':
                index, encoded = message.get('index'), message.get('data')
                if type(index) is not int or index != state['next_index'] or not isinstance(encoded, str):
                    reason = 'chunk_order_or_format_invalid'
                else:
                    try:
                        chunk = base64.b64decode(encoded, validate=True)
                    except (ValueError, base64.binascii.Error):
                        chunk = b''
                        reason = 'chunk_base64_invalid'
                    if reason is None and (not chunk or len(chunk) > RE_EVIDENCE_CHUNK_BYTES or
                                           state['received'] + len(chunk) > state['size']):
                        reason = 'chunk_size_invalid'
                    if reason is None:
                        state['stream'].write(chunk)
                        state['digest'].update(chunk)
                        state['received'] += len(chunk)
                        state['next_index'] += 1
            elif kind == 're_evidence_upload_end':
                if (message.get('match_id') != state['match_id'] or
                        type(message.get('chunks')) is not int or
                        message['chunks'] != state['next_index'] or
                        message.get('bytes') != state['received'] or
                        state['received'] != state['size'] or
                        state['digest'].hexdigest() != state['expected_sha256']):
                    reason = 'final_size_chunk_count_or_hash_mismatch'
                else:
                    state['stream'].flush()
                    os.fsync(state['stream'].fileno())
                    state['stream'].close()
                    reason = self._validate_and_publish_re_evidence(player_id, state)
                    if reason is None:
                        with self._lock:
                            self._re_evidence_uploads.pop(player_id, None)
                            self._re_evidence_requests.pop(player_id, None)
                        self.re_evidence_received.emit(player_id, dict(state['metadata']),
                                                       str(state['final_path']))
                        return True
            else:
                reason = 'unknown_upload_message'

        if reason is not None:
            logging.warning('[MP][RE_EVIDENCE_REJECT] player_id=%s reason=%s', player_id, reason)
            self._clear_re_evidence_player_upload(player_id)
            self.re_evidence_rejected.emit(player_id, reason)
            return False
        return True

    def _validate_and_publish_re_evidence(self, player_id, state):
        from launcher_lib.tools.re_case_bundle import import_bundle, load_client
        part_path = state['part_path']
        metadata = state['metadata']
        match_dir = part_path.parent
        final_path = match_dir / (player_id + '.zip')
        if final_path.exists():
            return 'bundle_already_received'
        try:
            with tempfile.TemporaryDirectory(prefix='.validate-', dir=match_dir) as temporary:
                staged = Path(temporary) / 'bundle'
                import_bundle(part_path, staged, max_bytes=MAX_RE_EVIDENCE_BYTES)
                clients = sorted((staged / 'clients').iterdir())
                if len(clients) != 1:
                    return 'expected_one_player_per_upload'
                actual = load_client(clients[0])
                if (actual['client_id'] != player_id or actual['match_id'] != state['match_id'] or
                        actual['status'] != metadata.get('status') or
                        actual['status'] not in RE_EVIDENCE_TERMINAL_STATUSES or
                        actual['manifest_sha256'] != metadata.get('manifest_sha256') or
                        actual['events_sha256'] != metadata.get('events_sha256')):
                    return 'bundle_manifest_identity_or_hash_mismatch'
            os.replace(part_path, final_path)
            state['final_path'] = final_path
            return None
        except Exception as exc:
            logging.exception('[MP][RE_EVIDENCE_VALIDATE] player_id=%s', player_id)
            return 'bundle_validation_failed:' + str(exc)[:200]

    def _clear_re_evidence_player_upload(self, player_id):
        with self._lock:
            state = self._re_evidence_uploads.pop(player_id, None)
            self._re_evidence_requests.pop(player_id, None)
        if state:
            try:
                state['stream'].close()
            except Exception:
                pass
            try:
                state['part_path'].unlink()
            except OSError:
                pass

    def announce_re_evidence(self, player_id, metadata):
        """Host-side registration for the local player's completed bundle."""
        if (not self._valid_re_evidence_metadata(metadata) or
                metadata.get('client_id') != player_id):
            return False
        with self._lock:
            self._re_evidence_metadata[(player_id, metadata['match_id'])] = dict(metadata)
        return True

    @staticmethod
    def _valid_re_evidence_metadata(metadata):
        if not isinstance(metadata, dict):
            return False
        allowed = {'match_id', 'client_id', 'status', 'directory_name',
                   'bytes', 'bundle_sha256', 'manifest_sha256', 'events_sha256', 'files'}
        if set(metadata) - allowed:
            return False
        for key in ('match_id', 'client_id', 'status', 'directory_name'):
            value = metadata.get(key)
            if value is not None and (not isinstance(value, str) or len(value) > 128):
                return False
        if type(metadata.get('bytes')) is not int or not 0 < metadata['bytes'] <= MAX_RE_EVIDENCE_BYTES:
            return False
        if metadata.get('status') not in RE_EVIDENCE_TERMINAL_STATUSES:
            return False
        for key in ('bundle_sha256', 'manifest_sha256', 'events_sha256'):
            if (not isinstance(metadata.get(key), str) or
                    re.fullmatch(r'[0-9a-f]{64}', metadata[key]) is None):
                return False
        files = metadata.get('files')
        if files is not None and (not isinstance(files, list) or len(files) > 4096):
            return False
        match_id, client_id = metadata.get('match_id'), metadata.get('client_id')
        return bool(isinstance(match_id, str) and match_id and match_id == match_id.strip() and
                    isinstance(client_id, str) and re.fullmatch(r'[A-Za-z0-9_-]{1,80}', client_id))

    @staticmethod
    def _valid_player_config(config):
        if not isinstance(config, dict) or set(config) - {'country', 'color', 'team', 'position', 'is_spectator'}:
            return False
        for key, value in config.items():
            if key == 'is_spectator':
                if not isinstance(value, bool):
                    return False
                continue
            if not isinstance(value, str) or len(value) > 64:
                return False
            if key == 'team' and value not in {'无', '随机', 'A', 'B', 'C', 'D'}:
                return False
            if key == 'position' and value != '随机' and (not value.isdigit() or not 1 <= int(value) <= 8):
                return False
        return True

    @staticmethod
    def _valid_ready_state(ready):
        return isinstance(ready, bool)

    @staticmethod
    def _join_request_error(message):
        if message.get('protocol_version') != ROOM_PROTOCOL_VERSION:
            return '联机协议版本不一致，请将双方启动器更新到相同版本'
        player_id = message.get('player_id', '')
        if not isinstance(player_id, str) or not re.fullmatch(r'client_[0-9a-f]{32}', player_id):
            return '玩家身份无效'
        name = message.get('player_name', '')
        if not isinstance(name, str):
            return '玩家昵称无效，请先设置有效昵称'
        return nickname_error(name) or None

    def _send(self, player_id, sock, msg_dict):
        with self._lock:
            lock = self._send_locks.get(player_id)
        if lock is None:
            return False
        with lock:
            return send_message(sock, msg_dict)

    def get_connected_players(self):
        """获取当前已连接的玩家列表"""
        with self._lock:
            return {pid: {'name': info['name'], 'ip': info['ip'], 'ready': info['ready']}
                    for pid, info in self._clients.items()}

    def kick_player(self, player_id):
        """踢出指定玩家"""
        with self._lock:
            info = self._clients.pop(player_id, None)
            send_lock = self._send_locks.pop(player_id, None)
        if info:
            if send_lock:
                with send_lock:
                    send_message(info['sock'], {'type': 'kicked', 'reason': '被房主踢出'})
            try:
                info['sock'].close()
            except Exception:
                pass
            self.player_left.emit(player_id)

    def stop(self):
        self._running = False
        server_sock = getattr(self, '_server_sock', None)
        if server_sock:
            try:
                server_sock.close()
            except Exception:
                pass


# ============================================================
# TCP 房间客户端（加入者使用）
# ============================================================

class RoomClient(QThread):
    """客户端连接到房主的 TCP 服务端"""

    # 信号
    connected = pyqtSignal(str)            # 连接成功 (player_id)
    connection_failed = pyqtSignal(str)    # 连接失败 (原因)
    disconnected = pyqtSignal()            # 断开连接
    settings_received = pyqtSignal(dict)   # 收到房主设置同步
    # Payload is normally the legacy player list; newer servers send a
    # snapshot dict containing players plus authoritative room slot settings.
    player_list_updated = pyqtSignal(object) # 收到玩家列表更新
    game_preparing = pyqtSignal(str, str, dict)
    game_countdown = pyqtSignal(str, float)
    game_launching = pyqtSignal(str)
    game_cancelled = pyqtSignal(str, str)
    room_waiting = pyqtSignal()
    chat_received = pyqtSignal(str, str)   # 聊天消息 (player_name, message)
    kicked = pyqtSignal(str)               # 被踢出 (原因)
    ready_state_updated = pyqtSignal(str, bool)  # 其他玩家准备状态变更
    ready_prompt_received = pyqtSignal(str)      # 房主提醒客户端准备
    network_warning_received = pyqtSignal(str)
    re_evidence_requested = pyqtSignal(dict)     # 房主请求上传指定 match 的证据
    re_evidence_upload_finished = pyqtSignal(str, bool, str)

    def __init__(self, host_ip, host_port=TCP_ROOM_PORT, player_id='', player_name='', my_ip='', room_password='', parent=None, game_version=''):
        super().__init__(parent)
        self.host_ip = host_ip
        self.host_port = host_port
        self.player_id = player_id
        self.player_name = player_name
        self.my_ip = my_ip  # 本客户端的 n2n 虚拟 IP，主动上报给房主，避免依赖 TCP 源地址
        self.room_password = room_password or ''
        self.game_version = str(game_version or '').strip()
        self._running = False
        self._sock = None
        self._connected_ok = False
        self._game_start_ids = set()
        self._send_lock = threading.Lock()
        self._upload_lock = threading.Lock()

    def run(self):
        self._running = True
        try:
            self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            self._sock.settimeout(5.0)
            self._sock.connect((self.host_ip, self.host_port))

            # 发送加入请求（主动上报自己的虚拟IP，避免房主依赖 TCP 源地址）
            join_msg = {
                'type': 'join_request',
                'protocol_version': ROOM_PROTOCOL_VERSION,
                'player_id': self.player_id,
                'player_name': self.player_name,
                'my_ip': self.my_ip,  # 客户端主动上报虚拟IP
                'room_password': self.room_password,
                'game_version': self.game_version,
                'cpu_score': getattr(self, 'cpu_score', 0),
            }
            send_message(self._sock, join_msg)

            # 等待响应
            resp, _ = recv_message(self._sock, timeout=10.0)
            if not resp or not resp.get('success'):
                reason = resp.get('reason', '连接被拒绝') if resp else '连接超时'
                self.connection_failed.emit(reason)
                self._sock.close()
                return

            self.player_id = resp.get('player_id', self.player_id)
            self.connected.emit(self.player_id)
            self._connected_ok = True

            # 持续接收消息
            last_heartbeat = time.monotonic()

            while self._running:
                msg, timed_out = recv_message(self._sock, timeout=HEARTBEAT_INTERVAL)
                if msg is None:
                    if not timed_out:
                        # 连接真正断开（recv 返回空/OSError）
                        break
                    # 超时：连接正常，只是没有新消息，发送心跳保活
                    if time.monotonic() - last_heartbeat > HEARTBEAT_TIMEOUT:
                        logging.warning('[RoomClient] 心跳超时，断开连接')
                        break
                    if not self._send({'type': 'heartbeat'}):
                        break
                    continue

                last_heartbeat = time.monotonic()
                msg_type = msg.get('type')

                if msg_type == 'settings_sync':
                    self.settings_received.emit(msg.get('settings', {}))
                elif msg_type == 'player_list':
                    if 'ai_slots' in msg or 'maxplayers' in msg:
                        self.player_list_updated.emit({
                            'players': msg.get('players', []),
                            'ai_slots': msg.get('ai_slots', []),
                            'maxplayers': msg.get('maxplayers'),
                        })
                    else:
                        self.player_list_updated.emit(msg.get('players', []))
                elif msg_type == 'game_prepare':
                    self._dispatch_message(msg)
                elif msg_type == 'game_launch':
                    self._dispatch_message(msg)
                elif msg_type == 'game_countdown':
                    self._dispatch_message(msg)
                elif msg_type == 'game_cancel':
                    self._dispatch_message(msg)
                elif msg_type == 'room_waiting':
                    self.room_waiting.emit()
                elif msg_type == 'chat_broadcast':
                    self.chat_received.emit(msg.get('player_name', ''), msg.get('text', ''))
                elif msg_type == 'kicked':
                    self.kicked.emit(msg.get('reason', '被踢出'))
                    break
                elif msg_type == 'ready_broadcast':
                    self.ready_state_updated.emit(msg.get('player_id', ''), msg.get('ready', False))
                elif msg_type == 'ready_prompt':
                    self.ready_prompt_received.emit(msg.get('message', '房主提醒您准备'))
                elif msg_type == 'network_warning':
                    self.network_warning_received.emit(msg.get('message', ''))
                elif msg_type == 're_evidence_request':
                    match_id = msg.get('match_id', '')
                    if (isinstance(match_id, str) and match_id.strip() and
                            isinstance(msg.get('request_id'), str) and
                            type(msg.get('bytes')) is int and
                            0 < msg['bytes'] <= MAX_RE_EVIDENCE_BYTES and
                            isinstance(msg.get('bundle_sha256'), str)):
                        self.re_evidence_requested.emit(dict(msg))
                elif msg_type == 'heartbeat_ack':
                    pass

        except Exception as e:
            if self._connected_ok:
                logging.warning('[RoomClient] 房间连接异常: %s', e, exc_info=True)
            elif self._running:
                if isinstance(e, socket.timeout):
                    self.connection_failed.emit('连接超时')
                elif isinstance(e, ConnectionRefusedError):
                    self.connection_failed.emit('连接被拒绝（房间可能已关闭）')
                else:
                    self.connection_failed.emit(f'连接错误: {e}')
        finally:
            notify_disconnect = self._running and self._connected_ok
            self._running = False
            if self._sock:
                try:
                    self._sock.close()
                except Exception:
                    pass
            if notify_disconnect:
                self.disconnected.emit()

    def _dispatch_message(self, msg):
        """Dispatch one already-decoded message; used by the receive loop and tests."""
        msg_type = msg.get('type')
        if msg_type == 'game_prepare':
            game_id = msg.get('game_id', '')
            if game_id and game_id in self._game_start_ids:
                return
            if game_id:
                self._game_start_ids.add(game_id)
            self.game_preparing.emit(game_id, msg.get('spawn_ini', ''), msg.get('map_directives', {}))
        elif msg_type == 'game_launch':
            game_id = msg.get('game_id', '')
            if game_id:
                self.game_launching.emit(game_id)
        elif msg_type == 'game_countdown':
            self.game_countdown.emit(msg.get('game_id', ''), msg.get('start_at', 0))
        elif msg_type == 'game_cancel':
            game_id = msg.get('game_id', '')
            if game_id:
                self._game_start_ids.discard(game_id)
                self.game_cancelled.emit(game_id, msg.get('reason', '启动已取消'))

    def send_config_update(self, config):
        """发送自己的配置更新给房主"""
        if self._sock:
            self._send({'type': 'player_update', 'config': config})

    def send_cpu_score(self, score):
        if self._sock:
            self._send({'type': 'cpu_score', 'score': int(score)})

    def send_ready_state(self, ready):
        """发送准备状态"""
        if self._sock:
            sent = self._send({'type': 'ready_state', 'ready': ready})
            logging.info('[MP][READY][CLIENT_RESULT] player_id=%s ready=%s sent=%s',
                         self.player_id, ready, sent)
            return sent
        else:
            logging.warning('[MP][READY][CLIENT_DROP] player_id=%s reason=no_socket ready=%s',
                            self.player_id, ready)
            return False

    def send_chat(self, text):
        """发送聊天消息"""
        if self._sock:
            self._send({'type': 'chat_message', 'text': text})

    def send_game_ready(self, game_id):
        if self._sock:
            self._send({'type': 'game_ready', 'game_id': game_id})

    def send_game_prepare_failed(self, game_id, reason):
        if self._sock:
            self._send({'type': 'game_prepare_failed', 'game_id': game_id, 'reason': str(reason)[:256]})

    def send_re_evidence_ready(self, metadata):
        """Announce a sealed bundle; transfer starts only upon the host's request."""
        if not RoomServer._valid_re_evidence_metadata(metadata):
            return False
        if self._sock:
            return self._send({'type': 're_evidence_ready', 'metadata': dict(metadata)})
        return False

    def upload_re_evidence(self, request, bundle_path):
        """Send one announced bundle in bounded chunks without blocking Qt."""
        if not isinstance(request, dict) or not self._sock:
            return False
        path = Path(bundle_path)
        if not path.is_file():
            self.re_evidence_upload_finished.emit(
                str(request.get('match_id', '')), False, 'bundle_missing')
            return False
        worker = threading.Thread(target=self._upload_re_evidence_worker,
                                  args=(dict(request), path),
                                  name='WAWREUpload', daemon=True)
        worker.start()
        return True

    def _upload_re_evidence_worker(self, request, path):
        match_id = request.get('match_id', '')
        request_id = request.get('request_id', '')
        size = path.stat().st_size
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(chunk)
        actual_hash = digest.hexdigest()
        if (size != request.get('bytes') or size > MAX_RE_EVIDENCE_BYTES or
                actual_hash != request.get('bundle_sha256')):
            self.re_evidence_upload_finished.emit(match_id, False, 'bundle_size_or_hash_changed')
            return
        count = 0
        try:
            with self._upload_lock:
                sent = self._send({
                    'type': 're_evidence_upload_begin', 'match_id': match_id,
                    'request_id': request_id, 'bytes': size, 'bundle_sha256': actual_hash,
                })
                if not sent:
                    raise ConnectionError('begin_send_failed')
                with path.open('rb') as stream:
                    for chunk in iter(lambda: stream.read(RE_EVIDENCE_CHUNK_BYTES), b''):
                        if not self._send({
                                'type': 're_evidence_upload_chunk',
                                'request_id': request_id, 'index': count,
                                'data': base64.b64encode(chunk).decode('ascii')}):
                            raise ConnectionError('chunk_send_failed')
                        count += 1
                if not self._send({
                        'type': 're_evidence_upload_end', 'match_id': match_id,
                        'request_id': request_id, 'chunks': count, 'bytes': size}):
                    raise ConnectionError('end_send_failed')
        except Exception as exc:
            self.re_evidence_upload_finished.emit(match_id, False, str(exc)[:200])
            return
        self.re_evidence_upload_finished.emit(match_id, True, 'sent; awaiting host validation')

    def _send(self, msg):
        with self._send_lock:
            return send_message(self._sock, msg)

    def stop(self):
        self._running = False
        if self._sock:
            try:
                self._sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            # The receiving thread owns close() in its finally block.
