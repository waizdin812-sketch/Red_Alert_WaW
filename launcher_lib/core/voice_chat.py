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


def decode_audio(data, codec_type):
    """解码音频帧"""
    if codec_type == b'O' and OPUS_AVAILABLE:
        try:
            decoder = _get_opus_decoder()
            return decoder.decode(data, SAMPLES_PER_FRAME)
        except Exception:
            return None
    elif codec_type == b'Z':
        try:
            return zlib.decompress(data)
        except Exception:
            return None
    return None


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
        self._targets = targets or []
        self._player_id = player_id.encode('utf-8')[:32]  # 限制32字节
        self._bind_ip = bind_ip
        self._running = False
        self._muted = True  # 默认静音（需要手动开麦）

    def set_targets(self, targets):
        """更新目标地址列表（线程安全）"""
        self._targets = targets

    def set_muted(self, muted):
        """设置静音状态"""
        self._muted = muted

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
                stream = pa.open(
                    format=pyaudio.paInt16,
                    channels=CHANNELS,
                    rate=SAMPLE_RATE,
                    input=True,
                    frames_per_buffer=SAMPLES_PER_FRAME,
                )
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            if self._bind_ip:
                sock.bind((self._bind_ip, 0))

            logging.info('[VoiceSender] 语音发送线程启动')

            while self._running:
                try:
                    # 读取麦克风数据
                    pcm_data = stream.read(SAMPLES_PER_FRAME, exception_on_overflow=False)

                    # 如果静音，不发送
                    if self._muted:
                        continue

                    # 如果没有目标，不发送
                    if not self._targets:
                        continue

                    # 编码
                    encoded, codec_type = encode_audio(pcm_data)

                    # 构建数据包: MAGIC(5) + CODEC(1) + PLAYER_ID_LEN(1) + PLAYER_ID(N) + DATA
                    pid_bytes = self._player_id
                    packet = VOICE_MAGIC + codec_type + struct.pack('B', len(pid_bytes)) + pid_bytes + encoded

                    # 发送给所有目标
                    for target in self._targets:
                        try:
                            sock.sendto(packet, target)
                        except Exception:
                            pass

                except IOError:
                    # 音频流溢出，跳过
                    continue
                except Exception as e:
                    logging.debug(f'[VoiceSender] 发送异常: {e}')
                    time.sleep(0.01)

        except Exception as e:
            logging.error(f'[VoiceSender] 初始化失败: {e}')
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
        self._muted = False  # 默认开启喇叭，用户可单独关闭接收

    def set_muted(self, muted):
        """设置是否播放收到的语音。"""
        self._muted = muted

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
                    pcm = decode_audio(audio_data, codec_type)
                    if pcm and not self._muted:
                        stream.write(pcm)
                        # 发射说话信号
                        try:
                            self.player_speaking.emit(sender_pid.decode('utf-8'))
                        except Exception:
                            pass

                except socket.timeout:
                    continue
                except Exception as e:
                    logging.debug(f'[VoiceReceiver] 接收异常: {e}')
                    time.sleep(0.01)

        except Exception as e:
            logging.error(f'[VoiceReceiver] 初始化失败: {e}')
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
        self._is_active = False
        self._is_muted = True  # 默认关麦
        self._is_speaker_muted = False  # 默认开喇叭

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

        # 启动接收线程（不传 parent，避免 Qt 跨线程 parent 问题导致主线程卡死）
        self._receiver = VoiceReceiver(my_player_id=self._player_id, bind_ip=self._bind_ip)
        self._receiver.set_muted(self._is_speaker_muted)
        if self._parent and hasattr(self._parent, '_on_voice_error'):
            self._receiver.error_occurred.connect(self._parent._on_voice_error)
        self._receiver.start()

        # 启动发送线程
        self._sender = VoiceSender(
            targets=targets,
            player_id=self._player_id,
            bind_ip=self._bind_ip,
        )
        if self._parent and hasattr(self._parent, '_on_voice_error'):
            self._sender.error_occurred.connect(self._parent._on_voice_error)
        self._sender.set_muted(self._is_muted)
        self._sender.start()

        self._is_active = True
        logging.info(f'[VoiceChatManager] 语音通信已启动, targets={targets}')
        return True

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
        if not muted and self._is_speaker_muted:
            muted = True
        self._is_muted = muted
        if self._sender:
            self._sender.set_muted(muted)

    def toggle_mute(self):
        """切换静音状态，返回新的静音状态"""
        if self._is_muted and self._is_speaker_muted:
            return True
        self._is_muted = not self._is_muted
        if self._sender:
            self._sender.set_muted(self._is_muted)
        return self._is_muted

    @property
    def is_speaker_muted(self):
        return self._is_speaker_muted

    def set_speaker_muted(self, muted):
        """设置是否播放其他玩家的语音。"""
        self._is_speaker_muted = muted
        if self._receiver:
            self._receiver.set_muted(muted)
        if muted:
            self.set_muted(True)

    def toggle_speaker(self):
        """切换喇叭开关，返回新的静音状态。"""
        self.set_speaker_muted(not self._is_speaker_muted)
        return self._is_speaker_muted

    def update_targets(self, targets):
        """更新发送目标列表"""
        if self._sender:
            self._sender.set_targets(targets)

    def set_player_id(self, player_id):
        """更新玩家ID"""
        self._player_id = player_id
        if self._receiver:
            self._receiver.set_my_player_id(player_id)
