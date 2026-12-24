# -*- coding: utf-8 -*-
"""
游戏大厅玩家发现模块（仅负责 UDP 19852 玩家发现）

接收端：捕获 lan_packets 方式 —— 直接从原始数据偏移24提取玩家名字
        不依赖 Command 解析，gamemd.exe 的各种包都能识别
发送端：使用 CommHeader + GlobalPacketType 协议（兼容 gamemd.exe）

房间发现由 mp_network.RoomDiscovery (UDP 19850) 独立负责，
进入房间后的通信由 mp_network.RoomServer/RoomClient (TCP 19851) 负责。
"""

import socket
import struct
import time
import threading
import logging

from launcher_lib.core.moderation import blocked, visible_name

from PyQt5.QtCore import QThread, pyqtSignal

# ============================================================
# 协议常量
# ============================================================

COMM_HEADER_SIZE = 20
GLOBAL_PACKET_MAX_SIZE = 455
MAX_PACKET_SIZE = COMM_HEADER_SIZE + GLOBAL_PACKET_MAX_SIZE

CMD_ANSWER_GAME = 2
CMD_QUERY_GAME = 3
CMD_ANSWER_PLAYER = 4
CMD_CHAT = 5
CMD_MESSAGE = 6
CMD_SIGN_OFF = 7
CMD_SIGN_OFF_EX = 8
CMD_PLAYER_HERE = 10
CMD_GAME_OPTIONS = 11
CMD_QUERY_PLAYER = 12

CMD_NAMES = {
    2: "ANSWER_GAME", 3: "QUERY_GAME", 4: "ANSWER_PLAYER",
    5: "CHAT", 6: "MESSAGE", 7: "SIGN_OFF", 8: "SIGN_OFF_EX",
    10: "PLAYER_HERE", 11: "GAME_OPTIONS", 12: "QUERY_PLAYER",
}

COMM_MAGIC = 0xAAAA
# Keep the launcher discovery socket separate from the original YURI lobby,
# which owns UDP 5000.
DEFAULT_PORT = 19852
AVATAR_PACKET_PREFIX = b'WAW-LOBBY-AVATAR\x01'
MAX_LOBBY_AVATAR_BYTES = 4 * 1024


class CommHeader:
    """通信头部（20字节）"""
    def __init__(self):
        self.magic = COMM_MAGIC
        self.code = 1
        self.packet_id = 0
        self._raw_extra = b'\x00' * 13

    @classmethod
    def from_bytes(cls, data):
        if len(data) < COMM_HEADER_SIZE:
            return None
        hdr = cls()
        hdr.magic = struct.unpack_from('<H', data, 0)[0]
        hdr.code = data[2]
        hdr.packet_id = struct.unpack_from('<I', data, 3)[0]
        hdr._raw_extra = data[7:20]
        return hdr

    def to_bytes(self):
        buf = bytearray(COMM_HEADER_SIZE)
        struct.pack_into('<H', buf, 0, self.magic)
        buf[2] = self.code
        struct.pack_into('<I', buf, 3, self.packet_id)
        buf[7:20] = self._raw_extra
        return bytes(buf)


class GlobalPacket:
    """全局数据包"""
    def __init__(self, command=0, name=""):
        self.command = command
        self.name = name
        name_len = len(name.encode('utf-8'))
        self.extra_data = b'\x00' * (GLOBAL_PACKET_MAX_SIZE - 4 - name_len - 1)

    @classmethod
    def from_bytes(cls, data):
        if len(data) < 4:
            return None
        pkt = cls()
        pkt.command = struct.unpack_from('<I', data, 0)[0]
        name_data = data[4:]
        null_pos = name_data.find(b'\x00')
        if null_pos >= 0:
            pkt.name = name_data[:null_pos].decode('utf-8', errors='replace')
        else:
            pkt.name = name_data.decode('utf-8', errors='replace')
        pkt.extra_data = data[4:]
        return pkt

    def to_bytes(self):
        buf = bytearray(GLOBAL_PACKET_MAX_SIZE)
        struct.pack_into('<I', buf, 0, self.command)
        name_bytes = self.name.encode('utf-8')
        name_bytes = name_bytes[:GLOBAL_PACKET_MAX_SIZE - 5].decode(
            'utf-8', errors='ignore').encode('utf-8')
        buf[4:4 + len(name_bytes)] = name_bytes
        return bytes(buf)


def build_packet(command, name, packet_id=0):
    """构建完整的 CommHeader + GlobalPacketType 网络包"""
    hdr = CommHeader()
    hdr.packet_id = packet_id
    pkt = GlobalPacket(command, name)
    return hdr.to_bytes() + pkt.to_bytes()


def parse_packet(data):
    """解析收到的网络包（辅助用，用于 Command 分类）"""
    if len(data) < COMM_HEADER_SIZE + 4:
        return None, None
    hdr = CommHeader.from_bytes(data[:COMM_HEADER_SIZE])
    pkt = GlobalPacket.from_bytes(data[COMM_HEADER_SIZE:])
    return hdr, pkt


# Command 类型中，偏移24是玩家名的命令集合
# CMD_ANSWER_GAME(2) 和 CMD_GAME_OPTIONS(11) 偏移24是房间名，不能当玩家名
_PLAYER_NAME_COMMANDS = {CMD_PLAYER_HERE, CMD_ANSWER_PLAYER, CMD_CHAT,
                         CMD_QUERY_PLAYER, CMD_SIGN_OFF, CMD_SIGN_OFF_EX}


def extract_name_offset24(data):
    """
    从原始字节偏移24处提取玩家名字。

    gamemd.exe 广播包结构：
      offset 0-19:  CommHeader (20字节)
      offset 20-23: Command DWORD (4字节, LE)
      offset 24+:   玩家名字 (UTF-8, null 结尾)

    注意：只有特定 Command 类型偏移24才是玩家名；
    CMD_ANSWER_GAME(2) / CMD_GAME_OPTIONS(11) 偏移24是房间名，需过滤。
    同时过滤掉非启动器协议的原版 RA2/YR IPX-over-UDP 包（magic 不匹配）。
    """
    if len(data) < 25:
        return ""
    # 检查 CommHeader magic（前2字节应为 0xAAAA LE = AA AA）
    magic = struct.unpack_from('<H', data, 0)[0]
    if magic != COMM_MAGIC:
        return ""  # 原版 RA2/YR IPX 包，不是启动器协议，跳过
    # 检查 Command 类型（偏移20-23）
    if len(data) >= 24:
        command = struct.unpack_from('<I', data, 20)[0]
        if command not in _PLAYER_NAME_COMMANDS:
            return ""  # 房间名包（ANSWER_GAME/GAME_OPTIONS），跳过
    name_bytes = data[24:].split(b'\x00', 1)[0]
    try:
        name = name_bytes.decode('utf-8', errors='strict')
    except UnicodeDecodeError:
        return ''
    return name if name and all(char.isprintable() for char in name) else ''


# ============================================================
# 大厅玩家发现线程（仅玩家发现，房间发现由 RoomDiscovery 独立负责）
# ============================================================

class GameLobbyDiscovery(QThread):
    """
    游戏大厅玩家发现线程

    接收端（捕获 lan_packets 方式）：
    - 从偏移24直接提取玩家名字，不依赖 Command 解析
    - 任何 UDP 19852 上收到带名字的包，该 IP 即视为在线玩家

    发送端（协议方式）：
    - 定时广播 PLAYER_HERE (Command=10)
    - 使用 CommHeader + GlobalPacketType 格式，保证 gamemd.exe 兼容

    信号：
    - lobby_players_updated(dict): 大厅在线玩家 {ip: {'name': str, 'last_seen': float}}
    """

    lobby_players_updated = pyqtSignal(dict)
    lobby_chat_received = pyqtSignal(str, str)   # (player_name, text)
    debug_packet = pyqtSignal(str, str, str)
    lobby_avatar_received = pyqtSignal(str, bytes)

    def __init__(self, port=DEFAULT_PORT, my_name="WAW_Launcher",
                 bind_addr='0.0.0.0', my_ip=None, broadcast_addr='255.255.255.255',
                 parent=None, avatar_data=b''):
        """
        :param my_ip: 本实例的 n2n 虚拟 IP（用于精确自我排除 + 绑定发送网卡）。
                      同机多实例时，必须传入各自的虚拟IP，否则发包源IP会错乱。
                      接收端始终监听 0.0.0.0，以接收发往子网广播地址的数据包。
        :param broadcast_addr: UDP 广播目标地址。
                               默认 255.255.255.255（全局广播），
                               同机双开时应设为子网广播如 10.140.162.255。
        """
        super().__init__(parent)
        self.port = port
        self.my_name = visible_name(my_name) or "玩家"
        # bind_addr 保留用于兼容旧调用；接收端必须使用通配地址。
        self.bind_addr = my_ip if my_ip else bind_addr
        self.my_ip = my_ip
        self.broadcast_addr = broadcast_addr
        self.avatar_data = bytes(avatar_data or b'')[:MAX_LOBBY_AVATAR_BYTES]
        self._avatar_sent_to = set()
        self._running = False
        self._sock = None       # 接收：监听所有网卡上的 UDP 19852 广播
        self._send_sock = None  # 发送：绑定本实例选择的 n2n 虚拟 IP
        self._packet_id_counter = 1
        self.debug = False

        self._lobby_players = {}
        self._peer_endpoints = {}
        self._recent_packets = {}
        self._lock = threading.Lock()

    def run(self):
        self._running = True

        # 广播接收必须绑定通配地址。Windows 不会可靠地把发往子网广播地址的
        # 数据包投递给仅绑定某个单播 IP 的 socket。
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        # SO_REUSEPORT (Linux 3.9+) 允许多个 socket 绑定同一端口
        try:
            self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
            logging.info('[GameLobbyDiscovery] SO_REUSEPORT 已启用（支持同机多实例）')
        except (AttributeError, OSError):
            logging.debug('[GameLobbyDiscovery] SO_REUSEPORT 不可用（可能不是 Linux 3.9+）')

        try:
            self._sock.bind(('', self.port))
        except OSError as e:
            logging.error(f'[GameLobbyDiscovery] 绑定端口 {self.port} 失败: {e}')
            self._sock.close()
            self._sock = None
            return

        # 发送使用独立 socket，并绑定所选虚拟 IP，确保同机多开时每个实例
        # 的心跳和聊天都有正确的源 IP。
        self._send_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._send_sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        if self.my_ip:
            try:
                self._send_sock.bind((self.my_ip, 0))
            except OSError as e:
                logging.warning('[GameLobbyDiscovery] 发送 socket 绑定虚拟 IP %s 失败: %s',
                                self.my_ip, e)

        self._sock.settimeout(0.2)
        self._send_sock.setblocking(False)
        logging.info('[GameLobbyDiscovery] 接收监听 0.0.0.0:%s，发送网卡 %s',
                     self.port, self.my_ip or '系统默认')

        # 心跳发送线程
        if self.avatar_data:
            self._send_avatar_broadcast()

        heartbeat_thread = threading.Thread(target=self._heartbeat_loop, daemon=True)
        heartbeat_thread.start()

        # 清理线程
        cleanup_thread = threading.Thread(target=self._cleanup_loop, daemon=True)
        cleanup_thread.start()

        # ======== 主接收循环（捕获 lan_packets 方式） ========
        while self._running:
            received = None
            try:
                received = self._sock.recvfrom(65535)
            except socket.timeout:
                pass
            except OSError:
                if self._running:
                    continue
                break

            if received:
                self._process_datagram(*received)
            self._drain_direct_packets()

        # 清理
        if self._sock:
            self._sock.close()
            self._sock = None
        if self._send_sock:
            self._send_sock.close()
            self._send_sock = None
        logging.info('[GameLobbyDiscovery] 线程已停止')

    def _drain_direct_packets(self):
        """读取发送 socket 收到的定向回应，避免同机端口复用丢包。"""
        if not self._send_sock:
            return
        while self._running:
            try:
                data, addr = self._send_sock.recvfrom(65535)
            except (BlockingIOError, socket.timeout):
                break
            except OSError:
                break
            self._process_datagram(data, addr)

    def _process_datagram(self, data, addr):
        """解析广播或定向数据包，并在收到心跳时直接回应发送端。"""
        src_ip, src_port = addr

        if data == b'WAW_PROFILE_REFRESH_V1':
            self._send_player_here()
            self._send_avatar_broadcast()
            if self._send_sock:
                try:
                    self._send_sock.sendto(build_packet(CMD_ANSWER_PLAYER, self.my_name,
                                                       self._next_packet_id()), addr)
                    self._send_avatar(self.my_name, self.avatar_data, addr)
                except OSError:
                    pass
            return

        if data.startswith(AVATAR_PACKET_PREFIX):
            self._handle_avatar_packet(data)
            return

        # 跳过自己发的包。不能排除全部本机 IP，否则同机双开会互相过滤。
        if src_ip == '127.0.0.1' or (self.my_ip and src_ip == self.my_ip):
            return

        # 校验 CommHeader magic，过滤原版 RA2/YR IPX-over-UDP 包。
        if len(data) < 2 or struct.unpack_from('<H', data, 0)[0] != COMM_MAGIC:
            return

        simple_name = extract_name_offset24(data)

        hdr, pkt = parse_packet(data)
        command = CMD_PLAYER_HERE
        name = simple_name
        if pkt is not None:
            command = pkt.command
            pkt_name = pkt.name.strip() if pkt.name else ""
            if pkt_name and len(pkt_name) > len(simple_name.strip()):
                name = pkt_name

        if name and name == self.my_name and not self.my_ip:
            return
        if self._is_duplicate_packet(src_ip, hdr, command):
            return

        if command in _PLAYER_NAME_COMMANDS and command not in (CMD_SIGN_OFF, CMD_SIGN_OFF_EX):
            if len(name) > 64 or (name and not visible_name(name)):
                return
            if command == CMD_CHAT and len(data) > MAX_PACKET_SIZE:
                return
        if self.debug:
            cmd_name = CMD_NAMES.get(command, f"UNKNOWN({command})")
            self.debug_packet.emit(src_ip, cmd_name, name)

        if name and command not in (CMD_SIGN_OFF, CMD_SIGN_OFF_EX):
            with self._lock:
                self._peer_endpoints[src_ip] = (src_ip, src_port)

        if command == CMD_CHAT:
            self._handle_chat_packet(data, src_ip)
            if name:
                self._update_state(src_ip, name, command)
            return

        if name:
            self._update_state(src_ip, name, command)

        # Windows 可能只把共享端口上的广播交给一个进程。接收者直接回应
        # 心跳的源端点，使另一个实例能从自己独占的发送 socket 收到在线信息。
        if command in (CMD_PLAYER_HERE, CMD_QUERY_PLAYER) and self._send_sock:
            reply = build_packet(
                CMD_ANSWER_PLAYER,
                self.my_name,
                self._next_packet_id(),
            )
            try:
                self._send_sock.sendto(reply, (src_ip, src_port))
                if command == CMD_QUERY_PLAYER or src_ip not in self._avatar_sent_to:
                    self._avatar_sent_to.add(src_ip)
                    self._send_avatar(self.my_name, self.avatar_data, (src_ip, src_port))
            except OSError as e:
                logging.debug('[GameLobbyDiscovery] 定向在线回应失败: %s', e)

    def _send_avatar(self, name, image_data, endpoint):
        if not self._send_sock or len(image_data) > MAX_LOBBY_AVATAR_BYTES:
            return
        name_data = str(name).encode('utf-8', errors='replace')[:64]
        packet = (AVATAR_PACKET_PREFIX + struct.pack('<BH', len(name_data), len(image_data))
                  + name_data + image_data)
        try:
            self._send_sock.sendto(packet, endpoint)
        except OSError as exc:
            logging.debug('[GameLobbyDiscovery] avatar send failed: %s', exc)

    def _send_avatar_broadcast(self):
        if not self._send_sock:
            return
        name_data = self.my_name.encode('utf-8', errors='replace')[:64]
        packet = (AVATAR_PACKET_PREFIX + struct.pack('<BH', len(name_data), len(self.avatar_data))
                  + name_data + self.avatar_data)
        try:
            self._send_sock.sendto(packet, (self.broadcast_addr, self.port))
        except OSError as exc:
            logging.debug('[GameLobbyDiscovery] avatar broadcast failed: %s', exc)

    def _handle_avatar_packet(self, data):
        offset = len(AVATAR_PACKET_PREFIX)
        if len(data) < offset + 3:
            return
        name_len, image_len = struct.unpack_from('<BH', data, offset)
        offset += 3
        if not name_len or image_len > MAX_LOBBY_AVATAR_BYTES:
            return
        if len(data) != offset + name_len + image_len:
            return
        try:
            name = data[offset:offset + name_len].decode('utf-8', errors='strict')
        except UnicodeDecodeError:
            return
        if visible_name(name):
            self.lobby_avatar_received.emit(name, data[offset + name_len:])

    def _is_duplicate_packet(self, src_ip, header, command):
        """仅过滤聊天经广播和定向通道重复到达的情况。"""
        if command != CMD_CHAT:
            return False
        packet_id = header.packet_id if header else 0
        if not packet_id:
            return False
        now = time.monotonic()
        key = (src_ip, packet_id, command)
        with self._lock:
            duplicate = key in self._recent_packets
            self._recent_packets[key] = now
            stale = [item for item, seen_at in self._recent_packets.items()
                     if now - seen_at > 10.0]
            for item in stale:
                self._recent_packets.pop(item, None)
        return duplicate

    def _handle_chat_packet(self, data, src_ip):
        """解析聊天包并发射信号

        聊天包 payload（偏移24起）格式：
          <name>\x00<text>\x00
        """
        if len(data) < 25:
            return
        payload = data[24:]
        null_pos = payload.find(b'\x00')
        if null_pos < 0:
            return
        try:
            sender_name = payload[:null_pos].decode('utf-8', errors='replace')
            text_data = payload[null_pos + 1:]
            text_null = text_data.find(b'\x00')
            if text_null >= 0:
                text = text_data[:text_null].decode('utf-8', errors='replace')
            else:
                text = text_data.decode('utf-8', errors='replace')
            if visible_name(sender_name) and text and not blocked(text):
                self.lobby_chat_received.emit(sender_name, text)
        except Exception as e:
            logging.debug(f'[GameLobbyDiscovery] 解析聊天包失败: {e}')

    def send_lobby_chat(self, text):
        """向大厅广播聊天消息"""
        if not self._send_sock or not text or not visible_name(self.my_name) or blocked(text):
            return
        try:
            name_bytes = self.my_name.encode('utf-8', errors='replace')
            text_bytes = text.encode('utf-8', errors='replace')
            max_text_bytes = GLOBAL_PACKET_MAX_SIZE - 4 - len(name_bytes) - 2
            text_bytes = text_bytes[:max(0, max_text_bytes)]
            # Avoid ending the fixed-size packet with a partial UTF-8 sequence.
            text_bytes = text_bytes.decode('utf-8', errors='ignore').encode('utf-8')
            # payload: command(4) + name + \x00 + text + \x00
            payload = bytearray(GLOBAL_PACKET_MAX_SIZE)
            struct.pack_into('<I', payload, 0, CMD_CHAT)
            offset = 4
            payload[offset:offset + len(name_bytes)] = name_bytes
            offset += len(name_bytes)
            payload[offset] = 0
            offset += 1
            payload[offset:offset + len(text_bytes)] = text_bytes
            offset += len(text_bytes)
            payload[offset] = 0
            hdr = CommHeader()
            hdr.packet_id = self._next_packet_id()
            full_pkt = hdr.to_bytes() + bytes(payload)
            self._send_sock.sendto(full_pkt, (self.broadcast_addr, self.port))
            with self._lock:
                peer_endpoints = list(self._peer_endpoints.values())
            for endpoint in peer_endpoints:
                try:
                    self._send_sock.sendto(full_pkt, endpoint)
                except OSError as e:
                    logging.debug('[GameLobbyDiscovery] 定向聊天发送失败: %s', e)
        except Exception as e:
            logging.debug(f'[GameLobbyDiscovery] 发送聊天失败: {e}')

    def _update_state(self, ip, name, command):
        """只要有名字就加入在线玩家列表"""
        with self._lock:
            now = time.time()
            self._lobby_players[ip] = {
                'name': name,
                'last_seen': now,
            }
            # 处理下线通知
            if command == CMD_SIGN_OFF or command == CMD_SIGN_OFF_EX:
                self._lobby_players.pop(ip, None)
        self._emit()

    def _heartbeat_loop(self):
        """纯心跳：每 3 秒发一次 PLAYER_HERE"""
        while self._running:
            self._send_player_here()
            time.sleep(3.0)

    def _cleanup_loop(self):
        """清理超时（15 秒未收到心跳视为离线）"""
        while self._running:
            with self._lock:
                now = time.time()
                timeout = 15.0
                stale = [ip for ip, info in self._lobby_players.items()
                         if now - info['last_seen'] > timeout]
                for ip in stale:
                    del self._lobby_players[ip]
                    self._peer_endpoints.pop(ip, None)
            self._emit()
            time.sleep(5.0)

    def _next_packet_id(self):
        pid = self._packet_id_counter
        self._packet_id_counter += 1
        return pid

    def _send_broadcast(self, data):
        if not self._send_sock:
            return
        try:
            self._send_sock.sendto(data, (self.broadcast_addr, self.port))
        except Exception as e:
            if self.debug:
                logging.debug(f'[GameLobbyDiscovery] 广播失败({self.broadcast_addr}): {e}')

    def _send_player_here(self):
        pkt_data = build_packet(CMD_PLAYER_HERE, self.my_name, self._next_packet_id())
        self._send_broadcast(pkt_data)

    def _send_sign_off(self):
        pkt_data = build_packet(CMD_SIGN_OFF, self.my_name, self._next_packet_id())
        self._send_broadcast(pkt_data)

    def _emit(self):
        with self._lock:
            snapshot = dict(self._lobby_players)
        self.lobby_players_updated.emit(snapshot)

    def set_my_name(self, name):
        self.update_profile(name, self.avatar_data)

    def update_profile(self, name, avatar_data):
        if not visible_name(name):
            return
        with self._lock:
            self.my_name = str(name)
            self.avatar_data = bytes(avatar_data or b'')[:MAX_LOBBY_AVATAR_BYTES]
            self._avatar_sent_to.clear()
        self._send_player_here()
        self._send_avatar_broadcast()

    def refresh_profiles(self):
        self._send_broadcast(b'WAW_PROFILE_REFRESH_V1')
        self._send_player_here()
        self._send_avatar_broadcast()
        with self._lock:
            endpoints = list(self._peer_endpoints.values())
        for endpoint in endpoints:
            if self._send_sock:
                try:
                    self._send_sock.sendto(b'WAW_PROFILE_REFRESH_V1', endpoint)
                except OSError:
                    pass
        self._emit()

    def stop(self):
        self._running = False
        if self._send_sock:
            try:
                self._send_sign_off()
            except Exception:
                pass
