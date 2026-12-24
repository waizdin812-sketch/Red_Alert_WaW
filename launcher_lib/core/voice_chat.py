# -*- coding: utf-8 -*-
"""
语音通信模块

使用 PyAudio 采集麦克风音频，通过 UDP 发送给房间内的其他玩家。
音频编码：优先使用 Opus（低码率高质量），不可用时回退到 zlib 压缩的 PCM。

架构：
- VoiceSender: 采集麦克风 → 编码 → UDP 发送
- VoiceReceiver: UDP 接收 → 解码 → 播放
- VoiceChatManager: 统一管理发送和接收
"""

import struct
import socket
import threading
import time
import logging
import zlib
from array import array

from PyQt5.QtCore import QThread, pyqtSignal

# 音频参数（低质量，节省带宽）
SAMPLE_RATE = 16000       # 16kHz 采样率（语音足够）
CHANNELS = 1              # 单声道
FRAME_DURATION_MS = 40    # 每帧 40ms
SAMPLES_PER_FRAME = int(SAMPLE_RATE * FRAME_DURATION_MS / 1000)  # 640 samples
BYTES_PER_SAMPLE = 2      # 16-bit PCM
FRAME_SIZE_BYTES = SAMPLES_PER_FRAME * BYTES_PER_SAMPLE  # 1280 bytes

# 网络参数
VOICE_UDP_PORT = 19853    # 语音 UDP 端口（19852 留给启动器大厅发现）
VOICE_MAGIC = b'VCHAT'    # 语音包魔数（5字节）
MAX_VOICE_PACKET = 4096   # 最大语音包大小

# 尝试导入 PyAudio
try:
    import pyaudio
    PYAUDIO_AVAILABLE = True
except ImportError:
    PYAUDIO_AVAILABLE = False
    logging.warning('[voice_chat] pyaudio 未安装，语音功能不可用')

# 尝试导入 opuslib
try:
    import opuslib
    OPUS_AVAILABLE = True
except ImportError:
    OPUS_AVAILABLE = False
    logging.info('[voice_chat] opuslib 未安装，将使用 zlib 压缩 PCM')


def encode_audio(pcm_data):
    """编码音频帧
    返回: (编码后的字节, 编码类型标记)
    """
    if OPUS_AVAILABLE:
        try:
            encoder = _get_opus_encoder()
            encoded = encoder.encode(pcm_data, SAMPLES_PER_FRAME)
            return encoded, b'O'  # Opus
        except Exception:
            pass
    # 回退到 zlib 压缩
    compressed = zlib.compress(pcm_data, 1)  # 快速压缩
    return compressed, b'Z'  # Zlib


def decode_audio(data, codec_type, decoder=None):
    """解码音频帧"""
    if codec_type == b'O' and OPUS_AVAILABLE:
        try:
            decoder = decoder or _get_opus_decoder()
            return decoder.decode(data, SAMPLES_PER_FRAME)
        except Exception:
            return None
    elif codec_type == b'Z':
        try:
            return zlib.decompress(data)
        except Exception:
            return None
    return None


class VoicePlaybackBuffer:
    """Bounded per-speaker buffers mixed at the output device's clock rate."""

    def __init__(self):
        self._buffers = {}
        self._gains = {}
        self._lock = threading.Lock()

    def clear(self):
        with self._lock:
            self._buffers.clear()

    def set_volume(self, player_id, percent):
        with self._lock:
            self._gains[player_id] = max(0, min(200, int(percent)))

    def push(self, player_id, pcm):
        if len(pcm) != FRAME_SIZE_BYTES:
            return
        with self._lock:
            buffer = self._buffers.setdefault(player_id, bytearray())
            buffer.extend(pcm)
            # Prefer recent speech over an ever-growing delayed backlog.
            del buffer[:-FRAME_SIZE_BYTES * 4]

    def read(self, frame_count):
        mixed = [0] * frame_count
        size = frame_count * BYTES_PER_SAMPLE
        with self._lock:
            for player_id, buffer in list(self._buffers.items()):
                samples = array('h', buffer[:size])
                del buffer[:size]
                gain = self._gains.get(player_id, 100)
                for index, value in enumerate(samples):
                    mixed[index] += value if gain == 100 else round(value * gain / 100)
                if not buffer:
                    del self._buffers[player_id]
        return array('h', (max(-32768, min(32767, value)) for value in mixed)).tobytes()


# Opus 编解码器缓存（线程局部）
_thread_local = threading.local()

# PyAudio 初始化锁：PortAudio 的 Pa_Initialize() 不是线程安全的，必须串行调用
_pyaudio_init_lock = threading.Lock()


def _get_opus_encoder():
    if not hasattr(_thread_local, 'opus_encoder'):
        _thread_local.opus_encoder = opuslib.Encoder(SAMPLE_RATE, CHANNELS, opuslib.APPLICATION_VOIP)
        # 设置低码率
        _thread_local.opus_encoder.bitrate = 16000  # 16kbps
    return _thread_local.opus_encoder


def _get_opus_decoder():
    if not hasattr(_thread_local, 'opus_decoder'):
        _thread_local.opus_decoder = opuslib.Decoder(SAMPLE_RATE, CHANNELS)
    return _thread_local.opus_decoder


class VoiceSender(QThread):
    """麦克风采集 + UDP 发送线程"""

    # 信号：发生错误
    error_occurred = pyqtSignal(str)

    def __init__(self, targets=None, player_id='', bind_ip='', parent=None):
        """
        targets: list of (ip, port) 目标地址列表
        player_id: 本机玩家ID（用于标识语音来源）
        """
        super().__init__(parent)
        self.setTerminationEnabled(True)  # 允许强制终止
        self._targets = list(targets or [])
        self._targets_lock = threading.Lock()
        self._muted_lock = threading.Lock()
        self._player_id = player_id.encode('utf-8')[:32]  # 限制32字节
        self._bind_ip = bind_ip
        self._running = False
        self._muted = True  # 默认静音（需要手动开麦）
        self._sent_packets = 0
        self._last_stats_at = time.monotonic()

    def set_targets(self, targets):
        """更新目标地址列表（线程安全）"""
        with self._targets_lock:
            self._targets = list(targets or [])

    def set_muted(self, muted):
        """设置静音状态"""
        with self._muted_lock:
            self._muted = bool(muted)

    @property
    def is_muted(self):
        return self._muted

    def run(self):
        if not PYAUDIO_AVAILABLE:
            self.error_occurred.emit('PyAudio 未安装，无法使用语音功能')
            return

        self._running = True
        pa = None
        stream = None
        sock = None

        try:
            # PortAudio 初始化不是线程安全的，用全局锁串行化
            with _pyaudio_init_lock:
                pa = pyaudio.PyAudio()
                input_device = pa.get_default_input_device_info()
                stream = pa.open(
                    format=pyaudio.paInt16,
                    channels=CHANNELS,
                    rate=SAMPLE_RATE,
                    input=True,
                    input_device_index=input_device.get('index'),
                    frames_per_buffer=SAMPLES_PER_FRAME,
                )
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            if self._bind_ip:
                sock.bind((self._bind_ip, 0))

            logging.info('[VoiceSender] microphone opened: name=%s index=%s targets=%s',
                         input_device.get('name'), input_device.get('index'), len(self._targets))

            while self._running:
                try:
                    # 读取麦克风数据
                    pcm_data = stream.read(SAMPLES_PER_FRAME, exception_on_overflow=False)

                    # 如果静音，不发送
                    with self._muted_lock:
                        muted = self._muted
                    if muted:
                        continue

                    # 如果没有目标，不发送
                    with self._targets_lock:
                        targets = list(self._targets)
                    if not targets:
                        continue

                    # 编码
                    encoded, codec_type = encode_audio(pcm_data)

                    # 构建数据包: MAGIC(5) + CODEC(1) + PLAYER_ID_LEN(1) + PLAYER_ID(N) + DATA
                    pid_bytes = self._player_id
                    packet = VOICE_MAGIC + codec_type + struct.pack('B', len(pid_bytes)) + pid_bytes + encoded

                    # 发送给所有目标
                    for target in targets:
                        try:
                            sock.sendto(packet, target)
                        except Exception:
                            logging.debug('[VoiceSender] send failed target=%s', target, exc_info=True)
                        else:
                            self._sent_packets += 1

                    now = time.monotonic()
                    if now - self._last_stats_at >= 10:
                        logging.info('[VoiceSender] 10s stats: packets=%s targets=%s muted=%s',
                                     self._sent_packets, len(targets), muted)
                        self._sent_packets = 0
                        self._last_stats_at = now

                except IOError:
                    # 音频流溢出，跳过
                    continue
                except Exception as e:
                    logging.debug(f'[VoiceSender] 发送异常: {e}')
                    time.sleep(0.01)

        except Exception as e:
            logging.exception('[VoiceSender] microphone capture/send failed')
            self.error_occurred.emit(f'麦克风初始化失败: {e}')
        finally:
            if stream:
                try:
                    stream.stop_stream()
                    stream.close()
                except Exception:
                    pass
            if pa:
                try:
                    pa.terminate()
                except Exception:
                    pass
            if sock:
                sock.close()
            logging.info('[VoiceSender] 语音发送线程结束')

    def stop(self):
        self._running = False


class VoiceReceiver(QThread):
    """UDP 接收 + 音频播放线程"""

    # 信号：某玩家正在说话
    player_speaking = pyqtSignal(str)  # player_id
    # 信号：发生错误
    error_occurred = pyqtSignal(str)

    def __init__(self, my_player_id='', bind_ip='', parent=None):
        """
        my_player_id: 本机玩家ID（用于过滤自己的语音包）
        """
        super().__init__(parent)
        self.setTerminationEnabled(True)  # 允许强制终止
        self._my_player_id = my_player_id.encode('utf-8')[:32]
        self._bind_ip = bind_ip
        self._running = False
        self._received_packets = 0
        self._played_packets = 0
        self._decode_failures = 0
        self._playback_failures = 0
        self._last_stats_at = time.monotonic()
        self._muted = True  # 默认关闭，只有用户手动开启才播放
        self._playback = VoicePlaybackBuffer()
        self._decoders = {}

    def set_muted(self, muted):
        """设置是否播放收到的语音。"""
        self._muted = muted
        self._playback.clear()

    def _output_callback(self, in_data, frame_count, time_info, status):
        pcm = (bytes(frame_count * BYTES_PER_SAMPLE) if self._muted
               else self._playback.read(frame_count))
        return pcm, pyaudio.paContinue

    def _decode_packet(self, sender_pid, audio_data, codec_type):
        decoder = None
        if codec_type == b'O' and OPUS_AVAILABLE:
            if sender_pid not in self._decoders:
                self._decoders[sender_pid] = opuslib.Decoder(SAMPLE_RATE, CHANNELS)
            decoder = self._decoders[sender_pid]
        return decode_audio(audio_data, codec_type, decoder=decoder)

    def set_my_player_id(self, player_id):
        self._my_player_id = player_id.encode('utf-8')[:32]

    def run(self):
        if not PYAUDIO_AVAILABLE:
            self.error_occurred.emit('PyAudio 未安装，无法使用语音功能')
            return

        self._running = True
        pa = None
        stream = None
        sock = None

        try:
            # PortAudio 初始化不是线程安全的，用全局锁串行化
            with _pyaudio_init_lock:
                pa = pyaudio.PyAudio()
                stream = pa.open(
                    format=pyaudio.paInt16,
                    channels=CHANNELS,
                    rate=SAMPLE_RATE,
                    output=True,
                    frames_per_buffer=SAMPLES_PER_FRAME,
                    stream_callback=self._output_callback,
                )
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            # SO_REUSEPORT 允许多个实例绑定同一端口（同机多启动器场景）
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
            except (AttributeError, OSError):
                pass
            sock.bind((self._bind_ip, VOICE_UDP_PORT))
            sock.settimeout(0.5)

            logging.info('[VoiceReceiver] 语音接收线程启动')

            while self._running:
                try:
                    data, addr = sock.recvfrom(MAX_VOICE_PACKET)
                    self._received_packets += 1

                    # 验证魔数
                    if len(data) < 8 or data[:5] != VOICE_MAGIC:
                        continue

                    # 解析包头
                    codec_type = data[5:6]
                    pid_len = data[6]
                    if len(data) < 7 + pid_len:
                        continue
                    sender_pid = data[7:7 + pid_len]
                    audio_data = data[7 + pid_len:]

                    # 过滤自己的语音包
                    if sender_pid == self._my_player_id:
                        continue

                    # 解码并播放
                    if self._muted:
                        continue
                    pcm = self._decode_packet(sender_pid, audio_data, codec_type)
                    if not pcm:
                        self._decode_failures += 1
                    elif not self._muted:
                        try:
                            self._playback.push(sender_pid, pcm)
                            self._played_packets += 1
                            self.player_speaking.emit(sender_pid.decode('utf-8'))
                        except Exception:
                            self._playback_failures += 1
                            logging.debug('[VoiceReceiver] playback failed', exc_info=True)


                    now = time.monotonic()
                    if now - self._last_stats_at >= 10:
                        logging.info('[VoiceReceiver] 10s stats: received=%s decoded_failures=%s '
                                     'played=%s playback_failures=%s muted=%s',
                                     self._received_packets, self._decode_failures,
                                     self._played_packets, self._playback_failures, self._muted)
                        self._received_packets = 0
                        self._played_packets = 0
                        self._decode_failures = 0
                        self._playback_failures = 0
                        self._last_stats_at = now
                except socket.timeout:
                    continue
                except Exception as e:
                    logging.debug(f'[VoiceReceiver] 接收异常: {e}')
                    time.sleep(0.01)

        except Exception as e:
            logging.exception('[VoiceReceiver] output initialization/receive failed')
            self.error_occurred.emit(f'音频播放初始化失败: {e}')
        finally:
            if stream:
                try:
                    stream.stop_stream()
                    stream.close()
                except Exception:
                    pass
            if pa:
                try:
                    pa.terminate()
                except Exception:
                    pass
            if sock:
                sock.close()
            logging.info('[VoiceReceiver] 语音接收线程结束')

    def stop(self):
        self._running = False


class VoiceChatManager:
    """语音聊天管理器 - 统一管理发送和接收"""

    def __init__(self, player_id='', bind_ip='', parent=None):
        self._player_id = player_id
        self._parent = parent
        self._bind_ip = bind_ip
        self._sender = None
        self._receiver = None
        self._targets = []
        self._is_active = False
        self._is_muted = True  # 默认关麦
        self._is_speaker_muted = True  # 默认关闭，手动开启

    @property
    def is_available(self):
        """语音功能是否可用"""
        return PYAUDIO_AVAILABLE

    @property
    def is_active(self):
        """语音是否已激活（线程在运行）"""
        return self._is_active

    @property
    def is_muted(self):
        """是否静音（关麦）"""
        return self._is_muted

    def start(self, targets=None):
        """启动语音通信
        targets: list of (ip, port) 目标地址
        """
        if not PYAUDIO_AVAILABLE:
            logging.warning('[VoiceChatManager] PyAudio 不可用，无法启动语音')
            return False

        if self._is_active:
            return True

        targets = targets or []
        self._targets = list(targets)

        # 启动接收线程（不传 parent，避免 Qt 跨线程 parent 问题导致主线程卡死）
        self._receiver = VoiceReceiver(my_player_id=self._player_id, bind_ip=self._bind_ip)
        self._receiver.set_muted(self._is_speaker_muted)
        if self._parent and hasattr(self._parent, '_on_voice_error'):
            self._receiver.error_occurred.connect(self._parent._on_voice_error)
        self._receiver.start()

        # Start playback independently. Defer microphone capture until the user unmutes.
        self._is_active = True
        if not self._is_muted:
            self._ensure_sender()
        logging.info(f'[VoiceChatManager] 语音接收已启动, targets={targets}')
        return True

    def _ensure_sender(self):
        if self._sender is not None and self._sender.isRunning():
            self._sender.set_muted(False)
            return
        self._sender = VoiceSender(
            targets=self._targets,
            player_id=self._player_id,
            bind_ip=self._bind_ip,
        )
        if self._parent and hasattr(self._parent, '_on_voice_error'):
            self._sender.error_occurred.connect(self._parent._on_voice_error)
        self._sender.set_muted(False)
        self._sender.start()
    def stop(self):
        """停止语音通信，并限时等待线程释放音频和 socket 资源。"""
        if self._sender:
            self._sender.stop()
            self._sender.wait(1500)
            self._sender = None

        if self._receiver:
            self._receiver.stop()
            self._receiver.wait(1500)
            self._receiver = None

        self._is_active = False
        logging.info('[VoiceChatManager] 语音通信已停止')

    def set_muted(self, muted):
        """设置静音状态（开/关麦）"""
        self._is_muted = muted
        if not muted and self._is_active:
            self._ensure_sender()
        elif self._sender:
            self._sender.set_muted(True)

    def toggle_mute(self):
        """切换静音状态，返回新的静音状态"""
        self._is_muted = not self._is_muted
        if not self._is_muted and self._is_active:
            self._ensure_sender()
        elif self._sender:
            self._sender.set_muted(True)
        return self._is_muted

    @property
    def is_speaker_muted(self):
        return self._is_speaker_muted

    def set_player_volume(self, player_id, percent):
        if self._receiver:
            self._receiver._playback.set_volume(player_id.encode('utf-8')[:32], percent)

    def set_speaker_muted(self, muted):
        """设置是否播放其他玩家的语音。"""
        self._is_speaker_muted = muted
        if self._receiver:
            self._receiver.set_muted(muted)

    def toggle_speaker(self):
        """切换喇叭开关，返回新的静音状态。"""
        self.set_speaker_muted(not self._is_speaker_muted)
        return self._is_speaker_muted

    def update_targets(self, targets):
        self._targets = list(targets or [])
        if self._sender:
            self._sender.set_targets(self._targets)

    def set_player_id(self, player_id):
        """更新玩家ID"""
        self._player_id = player_id
        if self._receiver:
            self._receiver.set_my_player_id(player_id)
