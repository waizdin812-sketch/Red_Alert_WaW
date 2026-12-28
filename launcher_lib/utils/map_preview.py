"""
地图预览公共工具模块

提供地图预览图的解析、解压和位置标记绘制功能。
供单人游戏窗口和多人游戏窗口共用，避免代码冗余。
"""

import base64
import logging
import math
import os
import shutil
import tempfile
import zipfile
from urllib.request import urlretrieve
from launcher_lib.core.mix_access import run_renderer

from PyQt5 import QtCore
from PyQt5 import QtWidgets
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QImage, QPixmap, QColor, QPainter, QPen, QBrush, QFont, QIcon
import PyQt5.QtGui as QtGui


def _renderer_executable(renderer_dir):
    for root, _, files in os.walk(renderer_dir):
        if 'CNCMaps.Renderer.exe' in files:
            return os.path.join(root, 'CNCMaps.Renderer.exe')
    return None


def render_map_thumbnail(map_data, map_ext, section_name, preview_size,
                         mix_dir, renderer_url):
    """Read the shared disk cache before rendering a map preview."""
    from .map_cache import cached_preview
    return cached_preview(map_data, map_ext, section_name, preview_size,
                          mix_dir, renderer_url, _render_map_thumbnail)


def _render_map_thumbnail(map_data, map_ext, section_name, preview_size,
                          mix_dir, renderer_url):
    """Render a map-sized PNG thumbnail with CNCMaps.Renderer."""
    renderer_dir = os.path.abspath(os.path.join(mix_dir, '.temp', 'renderer'))
    os.makedirs(renderer_dir, exist_ok=True)
    exe = _renderer_executable(renderer_dir)
    if exe is None:
        archive = os.path.join(renderer_dir, 'CNCMaps.Renderer.zip.part')
        try:
            urlretrieve(renderer_url, archive)
            with zipfile.ZipFile(archive) as zf:
                root = os.path.abspath(renderer_dir)
                for member in zf.infolist():
                    target = os.path.abspath(os.path.join(renderer_dir, member.filename))
                    if os.path.commonpath([root, target]) != root:
                        raise zipfile.BadZipFile('renderer archive contains an unsafe path')
                zf.extractall(renderer_dir)
        finally:
            try:
                os.remove(archive)
            except OSError:
                pass
        exe = _renderer_executable(renderer_dir)
    if exe is None:
        raise FileNotFoundError('CNCMaps.Renderer.exe not found')
    tmp_dir = tempfile.mkdtemp(prefix='waw_map_thumb_')
    try:
        map_path = os.path.join(tmp_dir, section_name + map_ext)
        with open(map_path, 'wb') as stream:
            stream.write(map_data)
        cmd = build_map_thumbnail_command(exe, map_path, section_name,
                                          tmp_dir, os.path.abspath(mix_dir),
                                          preview_size)
        result = run_renderer(cmd)
        output = os.path.join(tmp_dir, 'thumb_' + section_name + '.png')
        if result.returncode != 0 or not os.path.isfile(output):
            diagnostic = (result.stderr or result.stdout).decode(errors='replace').strip()
            diagnostic = next((line for line in diagnostic.splitlines() if '[Error]' in line),
                              diagnostic)
            raise RuntimeError(diagnostic[-1000:] or f'renderer exited with {result.returncode}')
        image = QImage(output)
        if image.isNull():
            raise ValueError('renderer produced an invalid PNG')
        return image, parse_map_data(map_data)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def minilzo_decompress(src, output_size):
    """
    纯 Python 实现的 MiniLZO (LZO1X) 解压算法。
    用于在 python-lzo 库不可用时作为后备方案。
    参考 ccmaps-net 的 MiniLZO.cs 实现。
    """
    out = bytearray(output_size)
    ip = 0
    op = 0
    ip_end = len(src)

    if ip >= ip_end:
        return bytes(out[:op])

    t = src[ip]
    ip += 1

    if t > 17:
        t -= 17
        out[op:op+t] = src[ip:ip+t]
        op += t
        ip += t
        t = src[ip] if ip < ip_end else 0
        ip += 1
        if t < 16:
            m_pos = op - 1 - 0x0800 - (t >> 2) - ((src[ip] if ip < ip_end else 0) << 2)
            ip += 1
            out[op] = out[m_pos] if m_pos >= 0 else 0
            out[op+1] = out[m_pos+1] if m_pos+1 >= 0 else 0
            out[op+2] = out[m_pos+2] if m_pos+2 >= 0 else 0
            op += 3
            t = src[ip-2] & 3
            if t == 0:
                t = src[ip] if ip < ip_end else 0
                ip += 1

    while ip < ip_end:
        if t >= 64:
            m_len = 2 + (t >> 5)
            m_off = 1 + ((t & 0x1f) << 3) + (src[ip] >> 2)
            ip += 1
            m_pos = op - m_off
        elif t >= 32:
            m_len = (t & 31)
            if m_len == 0:
                while ip < ip_end and src[ip] == 0:
                    m_len += 255
                    ip += 1
                m_len += 31 + src[ip]
                ip += 1
            m_len += 2
            m_off = 1 + ((src[ip] + (src[ip+1] << 8)) >> 2)
            ip += 2
            m_pos = op - m_off
        elif t >= 16:
            m_off = (t & 8) << 11
            m_len = (t & 7)
            if m_len == 0:
                while ip < ip_end and src[ip] == 0:
                    m_len += 255
                    ip += 1
                m_len += 7 + src[ip]
                ip += 1
            m_len += 2
            m_off += 1 + ((src[ip] + (src[ip+1] << 8)) >> 2)
            ip += 2
            if m_off == 0:
                break
            m_pos = op - m_off
        else:
            m_len = t
            if m_len == 0:
                while ip < ip_end and src[ip] == 0:
                    m_len += 255
                    ip += 1
                m_len += 15 + src[ip]
                ip += 1
            m_len += 3
            out[op:op+m_len] = src[ip:ip+m_len]
            op += m_len
            ip += m_len
            t = src[ip] if ip < ip_end else 0
            ip += 1
            if t < 16:
                m_pos = op - 1 - 0x0800 - (t >> 2) - ((src[ip] if ip < ip_end else 0) << 2)
                ip += 1
                out[op] = out[m_pos] if m_pos >= 0 else 0
                out[op+1] = out[m_pos+1] if m_pos+1 >= 0 else 0
                out[op+2] = out[m_pos+2] if m_pos+2 >= 0 else 0
                op += 3
                t = src[ip-2] & 3
                if t == 0:
                    t = src[ip] if ip < ip_end else 0
                    ip += 1
            continue

        # copy match
        if m_pos >= 0 and m_pos < op:
            for i in range(m_len):
                out[op + i] = out[m_pos + i] if (m_pos + i) < len(out) else 0
        op += m_len

        t = src[ip - 2] & 3 if ip >= 2 else 0
        if t == 0:
            t = src[ip] if ip < ip_end else 0
            ip += 1
            continue
        for i in range(t):
            if ip < ip_end and op < output_size:
                out[op] = src[ip]
                op += 1
                ip += 1
        t = src[ip] if ip < ip_end else 0
        ip += 1

    return bytes(out[:op])


def decode_format5(data, expected_size):
    """
    解码 Format5 (LZO分块) 压缩数据。
    格式：循环读取 [2字节size_in][2字节size_out][size_in字节LZO压缩数据]
    直到 size_in==0 或 size_out==0 或数据耗尽。
    """
    try:
        import lzo as _lzo
        _has_lzo = True
    except ImportError:
        _has_lzo = False

    result = bytearray()
    offset = 0
    data_len = len(data)

    while offset + 4 <= data_len:
        size_in = int.from_bytes(data[offset:offset+2], 'little')
        size_out = int.from_bytes(data[offset+2:offset+4], 'little')
        offset += 4

        if size_in == 0 or size_out == 0:
            break

        if offset + size_in > data_len:
            break

        chunk = data[offset:offset+size_in]
        offset += size_in

        try:
            if _has_lzo:
                decompressed = _lzo.decompress(chunk, False, size_out)
            else:
                decompressed = minilzo_decompress(chunk, size_out)
            result.extend(decompressed)
        except Exception:
            try:
                decompressed = minilzo_decompress(chunk, size_out)
                result.extend(decompressed)
            except Exception:
                break

        if len(result) >= expected_size:
            break

    return bytes(result)


def parse_map_data(map_data):
    """
    解析地图文件数据，提取预览图信息和位置信息。
    
    参数:
        map_data: bytes, 地图文件的原始字节数据
    
    返回:
        dict: {
            'preview_size': (width, height) or None,
            'preview_pack_lines': [str, ...],
            'waypoints_section': {0: cell_number, 1: cell_number, ...},
            'num_starting_points': int,
            'map_width': int,
            'map_height': int,
        }
    """
    text = map_data.decode('utf-8', errors='ignore')
    preview_size = None
    preview_pack_lines = []
    current_section = None
    num_starting_points = 0
    map_width = 0
    map_height = 0
    waypoints_section = {}

    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(';'):
            continue
        if stripped.startswith('[') and stripped.endswith(']'):
            current_section = stripped[1:-1].strip()
            continue
        if current_section == 'Map':
            if '=' in stripped:
                k, v = stripped.split('=', 1)
                k = k.strip()
                v = v.strip()
                if k == 'Size':
                    # Size=left,top,width,height
                    parts = v.split(',')
                    if len(parts) >= 4:
                        try:
                            map_width = int(parts[2])
                            map_height = int(parts[3])
                        except:
                            pass
        elif current_section == 'Header':
            if '=' in stripped:
                k, v = stripped.split('=', 1)
                k = k.strip()
                v = v.strip()
                if k == 'NumberStartingPoints':
                    try: num_starting_points = int(v)
                    except: pass
        elif current_section == 'Preview':
            if '=' in stripped:
                k, v = stripped.split('=', 1)
                if k.strip().lower() == 'size':
                    dims = v.strip().split(',')
                    if len(dims) >= 4:
                        try:
                            preview_size = (int(dims[2]), int(dims[3]))
                        except Exception:
                            pass
        elif current_section == 'PreviewPack':
            if '=' in stripped:
                parts = stripped.split('=', 1)
                if len(parts) == 2:
                    preview_pack_lines.append(parts[1].strip())
            elif stripped and not stripped.startswith(';'):
                preview_pack_lines.append(stripped)
        elif current_section == 'Waypoints':
            if '=' in stripped:
                k, v = stripped.split('=', 1)
                try:
                    wp_idx = int(k.strip())
                    cell = int(v.strip())
                    waypoints_section[wp_idx] = cell
                except:
                    pass

    return {
        'preview_size': preview_size,
        'preview_pack_lines': preview_pack_lines,
        'waypoints_section': waypoints_section,
        'num_starting_points': num_starting_points,
        'map_width': map_width,
        'map_height': map_height,
    }


def build_map_thumbnail_command(renderer_exe, map_path, output_name,
                                output_dir, mix_dir, preview_size):
    """Build a PNG thumbnail at twice the map's declared preview dimensions."""
    width, height = preview_size
    if width <= 0 or height <= 0:
        raise ValueError('preview dimensions must be positive')
    return [
        renderer_exe, '-i', map_path, '-o', output_name, '-d', output_dir,
        '-Y', '-m', mix_dir, '-n', '-z', f'({width * 2},{height * 2})',
        '--thumb-png',
    ]


def build_preview_pixmap(preview_size, preview_pack_lines, as_image=False):
    """
    从预览数据构建 QPixmap。
    
    参数:
        preview_size: (width, height)
        preview_pack_lines: base64编码的预览数据行列表
    
    返回:
        QPixmap or None
    """
    if not preview_size or not preview_pack_lines:
        return None

    width, height = preview_size
    if width <= 0 or height <= 0:
        return None

    # base64 解码
    b64_str = ''.join(preview_pack_lines)
    compressed = base64.b64decode(b64_str)

    # Format5 解压
    expected_size = width * height * 3
    pixel_data = decode_format5(compressed, expected_size)
    if not pixel_data or len(pixel_data) < expected_size:
        return None

    # 构建 QImage（数据为 RGB 顺序存储）
    img = QImage(bytes(pixel_data), width, height, width * 3, QImage.Format_RGB888).copy()
    return img if as_image else QPixmap.fromImage(img)


def map_tile_to_preview_pixel(tile_x, tile_y, map_width, map_height, preview_width, preview_height):
    """
    将等距坐标系中的 tile(X, Y) 映射到预览图像素坐标 (px, py)。

    坐标系规则（以 Size=0,0,W,H 为例，map_width=W, map_height=H）：
      地图四角 tile 坐标（坐标从1开始）：
        左上角 (1,   W)   → v = 1+W,   h = 1-W
        右上角 (W,   1)   → v = W+1,   h = W-1
        左下角 (H+1, W+H) → v = W+2H+1, h = H+1-W-H = 1-W  (不对，重新算)
        右下角 (W+H, H+1) → v = W+2H+1, h = W+H-H-1 = W-1

      水平分量 h = X - Y，范围：
        最小值 h_min = 1 - W（左上角/左下角）
        最大值 h_max = W - 1（右上角/右下角）

      垂直分量 v = X + Y，范围：
        最小值 v_min = 1 + W（左上角/右上角，即地图顶部）
        最大值 v_max = W + 2*H + 1（左下角/右下角，即地图底部）

    参数:
        tile_x, tile_y: int, 等距坐标
        map_width, map_height: int, 来自 [Map] Size 第3、4个值
        preview_width, preview_height: int, 预览图像素尺寸

    返回:
        (px, py): tuple[int, int], 预览图像素坐标（未做边界裁剪）
    """
    h = tile_x - tile_y
    v = tile_x + tile_y

    h_min = 1 - map_width       # 左上角/左下角的 h 值
    h_max = map_width - 1       # 右上角/右下角的 h 值
    v_min = 1 + map_width       # 左上角/右上角的 v 值（地图顶部）
    v_max = map_width + 2 * map_height + 1  # 左下角/右下角的 v 值（地图底部）

    h_span = max(h_max - h_min, 1)
    v_span = max(v_max - v_min, 1)

    px = int((h - h_min) / h_span * preview_width)
    py = int((v - v_min) / v_span * preview_height)

    return px, py


def draw_waypoints_on_preview(pixmap, waypoints_section,
                               num_starting_points, map_width, map_height):
    """
    在预览图上绘制玩家起始位置标记。

    坐标解码：cell = Y * 1000 + X（高位是Y，低3位是X）
    坐标映射：调用 map_tile_to_preview_pixel() 完成等距坐标 → 像素坐标转换。

    绘制方式：黑色圆圈，中间白色数字（1, 2, 3...）

    参数:
        pixmap: QPixmap, 预览图
        waypoints_section: dict, {0: cell_number, ...}  编码：Y*1000+X
        num_starting_points: int, 起始点数量（取前 N 个 waypoint）
        map_width: int, 地图宽度（来自 [Map] Size 第3个值）
        map_height: int, 地图高度（来自 [Map] Size 第4个值）

    返回:
        QPixmap, 带有位置标记的预览图
    """
    if pixmap is None or pixmap.isNull():
        return pixmap

    if not waypoints_section:
        return pixmap

    if num_starting_points <= 0:
        num_starting_points = min(8, len(waypoints_section))
    if num_starting_points <= 0:
        return pixmap

    preview_width = pixmap.width()
    preview_height = pixmap.height()

    # 解码 waypoints：取前 num_starting_points 个（按索引 0, 1, 2...顺序）
    # 编码规则：cell = Y * 1000 + X
    positions = []  # [(player_num, tile_x, tile_y), ...]
    for i in range(num_starting_points):
        if i in waypoints_section:
            cell = waypoints_section[i]
            tile_x = cell % 1000   # 低3位是X
            tile_y = cell // 1000  # 高位是Y
            positions.append((i + 1, tile_x, tile_y))

    if not positions:
        return pixmap

    # 若地图尺寸未知，从 waypoint 坐标估算
    if map_width <= 0 or map_height <= 0:
        all_x = [p[1] for p in positions]
        all_y = [p[2] for p in positions]
        map_width = max(all_x) + 10
        map_height = max(all_y) + 10

    # 绘制位置标记
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing, True)

    circle_radius = max(7, min(preview_width, preview_height) * 3 // 60)
    font = QFont('Arial', circle_radius - 2, QFont.Bold)
    painter.setFont(font)

    for player_num, tile_x, tile_y in positions:
        px, py = map_tile_to_preview_pixel(
            tile_x, tile_y, map_width, map_height, preview_width, preview_height
        )

        # 确保不超出预览图边界
        px = max(circle_radius, min(preview_width - circle_radius, px))
        py = max(circle_radius, min(preview_height - circle_radius, py))

        # 绘制黑色圆圈
        painter.setPen(QPen(QColor(0, 0, 0), 2))
        painter.setBrush(QBrush(QColor(0, 0, 0, 180)))
        painter.drawEllipse(px - circle_radius, py - circle_radius,
                          circle_radius * 2, circle_radius * 2)

        # 绘制白色数字
        painter.setPen(QPen(QColor(255, 255, 255)))
        painter.drawText(
            QtCore.QRect(px - circle_radius, py - circle_radius,
                       circle_radius * 2, circle_radius * 2),
            Qt.AlignCenter,
            str(player_num)
        )

    painter.end()
    return pixmap


class MapPreviewWidget(QtWidgets.QLabel):
    """Scales the rendered base image first, then paints animated spawn markers."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._source = QPixmap()
        self._info = None
        self._phase = 0.0
        self._animation_clock = QtCore.QElapsedTimer()
        self._animation_clock.start()
        self._timer = QtCore.QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._scaled_key = None
        self._marker_region = None

    def showEvent(self, event):
        super().showEvent(event)
        self._sync_animation()

    def hideEvent(self, event):
        self._timer.stop()
        super().hideEvent(event)

    def _sync_animation(self):
        if self.isVisible() and not self._source.isNull() and self._info and _waypoint_positions(self._info):
            self._timer.start(50)
        else:
            self._timer.stop()

    def set_preview(self, pixmap, info=None):
        self._marker_region = None
        self._source = pixmap or QPixmap()
        self._info = info
        self._sync_animation()
        self.update()

    def _animate(self):
        # Complete one continuous clockwise turn every four seconds.
        self._phase = (self._animation_clock.elapsed() % 4000) / 4000 * 2 * math.pi
        if self._source and not self._source.isNull():
            if self._marker_region is None:
                self.update()
            else:
                self.update(self._marker_region)

    def paintEvent(self, event):
        if self._source.isNull():
            super().paintEvent(event)
            return
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
            painter.setRenderHint(QPainter.Antialiasing, True)
            painter.fillRect(self.rect(), QColor(26, 26, 46, 0))
            size = self.contentsRect().size()
            key = (self._source.cacheKey(), size.width(), size.height())
            if key != self._scaled_key:
                self._marker_region = None
                self._scaled_target = self._source.scaled(size, Qt.KeepAspectRatio,
                                                         Qt.SmoothTransformation)
                self._scaled_key = key
            target = self._scaled_target
            x = (self.width() - target.width()) // 2
            y = (self.height() - target.height()) // 2
            painter.drawPixmap(x, y, target)
            info = self._info or {}
            w, h = target.width(), target.height()
            region = QtGui.QRegion() if self._marker_region is None else None
            for number, tx, ty in _waypoint_positions(info):
                px, py = map_tile_to_preview_pixel(tx, ty, info.get('map_width', 0),
                                                   info.get('map_height', 0), w, h)
                px += x; py += y
                radius = max(8, min(w, h) * 0.045)
                r = radius
                if region is not None:
                    # Allow for the stroke, rounded caps and antialiasing.
                    pad = math.ceil(r) + 4
                    region |= QtGui.QRegion(px - pad, py - pad, 2 * pad + 1, 2 * pad + 1)
                # Keep the backing and number stationary; rotate only the two arcs.
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(QColor(0, 0, 0, 190)))
                painter.drawEllipse(QtCore.QPointF(px, py), r, r)
                painter.save()
                painter.translate(px, py)
                painter.rotate(math.degrees(self._phase))
                pen = QPen(QColor(255, 210, 40, 220), 3)
                pen.setCapStyle(Qt.RoundCap)
                painter.setPen(pen)
                painter.setBrush(Qt.NoBrush)
                arc_rect = QtCore.QRectF(-r, -r, 2*r, 2*r)
                # 40-degree gaps at the top and bottom form two opposing C arcs.
                painter.drawArc(arc_rect, -70 * 16, 140 * 16)
                painter.drawArc(arc_rect, 110 * 16, 140 * 16)
                painter.restore()
                painter.setPen(QPen(Qt.white))
                painter.setFont(QFont('Arial', max(8, int(radius * .9)), QFont.Bold))
                painter.drawText(QtCore.QRectF(px-r, py-r, 2*r, 2*r), Qt.AlignCenter, str(number))
            if region is not None:
                self._marker_region = region
        finally:
            painter.end()


def _waypoint_positions(info):
    points = info.get('waypoints_section') or {}
    count = info.get('num_starting_points') or min(8, len(points))
    return [(i + 1, points[i] % 1000, points[i] // 1000)
            for i in range(count) if i in points]


def get_map_preview_with_positions(mix_reader, section_name, as_image=False):
    """
    从 mix 文件中读取地图，提取预览图并绘制位置标记。
    这是一个高层封装函数，供单人和多人窗口直接调用。
    
    参数:
        mix_reader: MixReader 实例（expandmd96.mix）
        section_name: str, 地图的 section 名称（不含扩展名）
    
    返回:
        QPixmap or None, 带有位置标记的预览图
    """
    if not mix_reader:
        return None

    # 尝试从 mix 中读取地图文件（尝试 .yrm 和 .map 两种后缀）
    map_data = None
    for ext in ('.yrm', '.map'):
        filename = section_name + ext
        try:
            key = mix_reader.filename_to_key(filename)
            if key in mix_reader.hash_map:
                entry = mix_reader.hash_map[key]
                map_data = mix_reader.read(entry)
                break
        except Exception:
            continue

    if not map_data:
        return None

    try:
        # 解析地图文件
        info = parse_map_data(map_data)

        # 构建预览图
        pixmap = build_preview_pixmap(info['preview_size'], info['preview_pack_lines'],
                                      as_image=as_image)
        if pixmap is None:
            return None

        # 等比缩放到统一标准尺寸，确保路径点圆圈大小一致
        # 标准尺寸 400×300（4:3），等比缩放直到顶格（宽或高达到上限）
        STANDARD_W, STANDARD_H = 400, 300
        pixmap = pixmap.scaled(
            STANDARD_W, STANDARD_H,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )

        # 在统一尺寸的预览图上绘制位置标记
        pixmap = draw_waypoints_on_preview(
            pixmap,
            info['waypoints_section'],
            info['num_starting_points'],
            info['map_width'],
            info['map_height']
        )

        return pixmap

    except Exception as e:
        logging.error(f'[map_preview] 解析地图预览失败 ({section_name}): {e}')
        return None


def draw_waypoints_on_full_map(pixmap, mix_reader, section_name):
    """
    在细节大图（外部渲染器生成的 PNG 或其他高清图）上绘制玩家起始位置标记。
    从 mix 中读取地图文件，解析 Waypoints 和地图尺寸，然后按大图实际尺寸绘制圆圈。

    参数:
        pixmap: QPixmap, 细节大图（任意尺寸）
        mix_reader: MixReader 实例，用于读取地图文件
        section_name: str, 地图 section 名称（不含扩展名）

    返回:
        QPixmap, 带有位置标记的大图（若解析失败则返回原 pixmap）
    """
    if pixmap is None or pixmap.isNull():
        return pixmap
    if not mix_reader or not section_name:
        return pixmap

    # 从 mix 中读取地图文件
    map_data = None
    for ext in ('.yrm', '.map'):
        filename = section_name + ext
        try:
            key = mix_reader.filename_to_key(filename)
            if key in mix_reader.hash_map:
                entry = mix_reader.hash_map[key]
                map_data = mix_reader.read(entry)
                break
        except Exception:
            continue

    if not map_data:
        return pixmap

    try:
        info = parse_map_data(map_data)
        return draw_waypoints_on_preview(
            pixmap,
            info['waypoints_section'],
            info['num_starting_points'],
            info['map_width'],
            info['map_height'],
        )
    except Exception as e:
        logging.warning(f'[map_preview] 细节图路径点绘制失败 ({section_name}): {e}')
        return pixmap
