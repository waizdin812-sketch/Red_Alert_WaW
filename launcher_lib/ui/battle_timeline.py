from collections import Counter, defaultdict

from PyQt5.QtCore import QPoint, QRectF, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import (
    QFrame,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QStyle,
    QToolButton,
    QToolTip,
    QVBoxLayout,
    QWidget,
)


GAME_FPS = 60.0
UNIT_CATEGORIES = ('infantry', 'vehicle', 'aircraft', 'building')


def _number_points(points):
    result = []
    for point in points or []:
        if not isinstance(point, (list, tuple)) or len(point) < 2:
            continue
        try:
            result.append((float(point[0]), float(point[1])))
        except (TypeError, ValueError):
            continue
    return sorted(result)


def _final_player_score(data, selected_player=None):
    gameover = data.get('gameover_player_info') or {}
    if not gameover:
        return None

    player_name = str((selected_player or {}).get('player_name', ''))
    if not player_name:
        for player in (data.get('player_records') or {}).values():
            if player.get('is_current_player_controlled'):
                player_name = str(player.get('player_name', ''))
                break
    if player_name and player_name in gameover:
        return gameover[player_name].get('score')
    if selected_player is not None:
        return None
    for stats in gameover.values():
        if isinstance(stats, dict) and stats.get('score') is not None:
            return stats.get('score')
    return None


def _death_candidates(data):
    """Collect unit IDs whose recorded health reached zero at each frame."""
    sources = data.get('player_records') or {}
    if not sources:
        sources = {'current': data}
    candidates = defaultdict(list)
    for player_data in sources.values():
        if not isinstance(player_data, dict):
            continue
        for category in UNIT_CATEGORIES:
            units = player_data.get(category) or {}
            if not isinstance(units, dict):
                continue
            for unit_id, unit_data in units.items():
                if not isinstance(unit_data, dict):
                    continue
                display_name = str(unit_data.get('name') or unit_id)
                instances = unit_data.get('all_keys') or {}
                if not isinstance(instances, dict):
                    continue
                for trends in instances.values():
                    if not isinstance(trends, dict):
                        continue
                    health = _number_points(trends.get('health_trend'))
                    previous = None
                    for frame_time, value in health:
                        if previous is not None and previous > 0 and value <= 0:
                            candidates[int(round(frame_time))].append({
                                'id': str(unit_id).lower(),
                                'name': display_name,
                            })
                            break
                        previous = value
    return candidates


def _timeline_player_options(data):
    """Return stable player choices for the timeline selector."""
    records = data.get('player_records') or {}
    if not isinstance(records, dict):
        return []
    current_key = next(
        (key for key, value in records.items()
         if isinstance(value, dict) and value.get('is_current_player_controlled')),
        None,
    )
    current_team = records.get(current_key, {}).get('team') if current_key else None
    options = []
    for key, record in records.items():
        if not isinstance(record, dict):
            continue
        is_current = key == current_key or bool(record.get('is_current_player_controlled'))
        if is_current:
            role = '玩家自己'
        elif record.get('role') == 'teammate' or (
                current_team is not None and record.get('team') == current_team):
            role = '队友'
        else:
            # Older records do not contain alliance/team metadata. They can
            # still be selected individually, but cannot safely be called an ally.
            role = '对手'
        name = str(record.get('player_name') or record.get('country') or key)
        options.append({'key': key, 'label': f'{role} · {name}', 'role': role})
    options.sort(key=lambda item: (0 if item['role'] == '玩家自己' else 1 if item['role'] == '队友' else 2, item['label']))
    return options


def build_timeline_model(data, player_key=None):
    if not isinstance(data, dict) or data.get('_is_slim'):
        return None
    selected_player = None
    if player_key is not None:
        selected_player = (data.get('player_records') or {}).get(player_key)
        if isinstance(selected_player, dict):
            # Keep player_records intact for death-candidate matching, while
            # switching all player-owned lanes to the selected player's data.
            data = dict(data)
            for category in UNIT_CATEGORIES:
                data[category] = selected_player.get(category) or {}
            data['money_trend'] = selected_player.get('money_trend') or []
            data['score_trend'] = selected_player.get('score_trend') or []
            data['kill_events'] = selected_player.get('kill_events') or []
    try:
        start_time = float(data.get('start_time', 0) or 0)
        end_time = float(data.get('end_time', start_time) or start_time)
    except (TypeError, ValueError):
        return None
    if end_time <= start_time:
        return None

    events = []
    build_groups = defaultdict(lambda: {'count': 0, 'name': '', 'time': 0.0})
    for category in UNIT_CATEGORIES:
        units = data.get(category) or {}
        if not isinstance(units, dict):
            continue
        for unit_id, unit_data in units.items():
            if not isinstance(unit_data, dict):
                continue
            display_name = str(unit_data.get('name') or unit_id)
            instances = unit_data.get('all_keys') or {}
            if not isinstance(instances, dict):
                continue
            for trends in instances.values():
                if not isinstance(trends, dict):
                    continue
                health = _number_points(trends.get('health_trend'))
                first_alive = next((point for point in health if point[1] > 0), None)
                if first_alive is None:
                    continue
                frame_time = first_alive[0]
                # Samples are taken every 0.5 seconds. Group equal units seen
                # in the same sample into one readable event.
                sample = int(round(frame_time / 30.0))
                group = build_groups[(sample, str(unit_id).lower())]
                group['count'] += 1
                group['name'] = display_name
                group['time'] = frame_time

    for (_, unit_id), group in build_groups.items():
        count_text = f" x{group['count']}" if group['count'] > 1 else ''
        label = f"{group['name']}{count_text}"
        is_initial = group['time'] <= start_time + GAME_FPS * 2
        event_label = f'初始：{label}' if is_initial else label
        events.append({
            'kind': 'build',
            'time': group['time'],
            'icon_id': unit_id,
            'label': event_label,
            'tooltip': f'初始拥有：{label}' if is_initial else f'建造完成：{label}',
        })

    exact_kills = data.get('kill_events') or []
    death_candidates = _death_candidates(data)
    unresolved_kill_counts = Counter(
        int(round(float(kill.get('time'))))
        for kill in exact_kills
        if isinstance(kill, dict) and not kill.get('victim_id')
    )
    for kill in exact_kills:
        if not isinstance(kill, dict):
            continue
        try:
            frame_time = float(kill.get('time'))
        except (TypeError, ValueError):
            continue
        victim_id = str(kill.get('victim_id') or '').lower()
        victim_name = str(kill.get('victim_name') or '')
        if not victim_id:
            # Older records omitted the victim address/ID. A same-frame
            # health transition is the strongest information still available
            # in those files, so consume each candidate only once.
            frame_key = int(round(frame_time))
            candidates = death_candidates.get(frame_key, [])
            if len(candidates) == 1 and unresolved_kill_counts[frame_key] == 1:
                candidate = candidates.pop(0)
                victim_id = candidate['id']
                victim_name = candidate['name']
        if not victim_name:
            victim_name = '未知单位'
        attacker_name = str(kill.get('attacker_name') or '未知单位')
        kill_value = int(round(float(kill.get('kill_value', 0) or 0)))
        events.append({
            'kind': 'kill',
            'time': frame_time,
            # A kill marker represents the destroyed unit. Never substitute
            # the attacker's cameo when victim resolution is unavailable.
            'icon_id': victim_id,
            'label': f'击杀 {victim_name}',
            'tooltip': f'{attacker_name} 击杀 {victim_name}\n击杀价值：${kill_value:,}',
        })

    # Old records only contain cumulative kill value per unit instance. They
    # can still show the time and value delta, but not the victim identity.
    if not exact_kills:
        for category in ('infantry', 'vehicle'):
            for unit_id, unit_data in (data.get(category) or {}).items():
                if not isinstance(unit_data, dict):
                    continue
                attacker_name = str(unit_data.get('name') or unit_id)
                for trends in (unit_data.get('all_keys') or {}).values():
                    if not isinstance(trends, dict):
                        continue
                    points = _number_points(trends.get('kill_trend'))
                    previous = points[0][1] if points else 0.0
                    for frame_time, value in points[1:]:
                        delta = value - previous
                        previous = value
                        if delta <= 0:
                            continue
                        events.append({
                            'kind': 'kill',
                            'time': frame_time,
                            # Legacy records only identify the attacker, so
                            # showing its icon as the victim would be wrong.
                            'icon_id': '',
                            'label': f'击杀 +${int(delta):,}',
                            'tooltip': f'{attacker_name} 产生击杀\n击杀价值增加：${int(delta):,}\n旧战绩未记录被击杀单位名称',
                        })

    money = _number_points(data.get('money_trend'))
    score = _number_points(data.get('score_trend'))
    final_score = _final_player_score(data, selected_player)
    if final_score is not None and (not score or score[-1][0] < end_time):
        try:
            score.append((end_time, float(final_score)))
        except (TypeError, ValueError):
            pass

    return {
        'start_time': start_time,
        'end_time': end_time,
        'events': sorted(events, key=lambda item: item['time']),
        'money': money,
        'score': score,
    }


class TimelineCanvas(QWidget):
    zoom_changed = pyqtSignal(int)

    def __init__(self, icon_provider, parent=None):
        super().__init__(parent)
        self._icon_provider = icon_provider
        self._model = None
        self._zoom = 1.0
        self._base_width = 1400
        self._event_hits = []
        self._hover_x = None
        self._drag_origin = None
        self._scroll_origin = None
        self._scroll_area = None
        self.setMouseTracking(True)
        self.setCursor(Qt.OpenHandCursor)
        # The lower event lanes need room above the economic/score graphs.
        self.setFixedHeight(930)
        self._resize_for_zoom()

    def set_scroll_area(self, scroll_area):
        self._scroll_area = scroll_area

    def set_model(self, model):
        self._model = model
        if model:
            duration_min = max(1.0, (model['end_time'] - model['start_time']) / GAME_FPS / 60.0)
            self._base_width = max(1400, min(30000, int(duration_min * 220 + 180)))
        else:
            self._base_width = 1400
        self._zoom = 1.0
        self._resize_for_zoom()
        self.zoom_changed.emit(100)
        self.update()

    def set_zoom(self, zoom):
        zoom = max(0.15, min(4.0, float(zoom)))
        if abs(zoom - self._zoom) < 0.001:
            return
        self._zoom = zoom
        self._resize_for_zoom()
        self.zoom_changed.emit(round(self._zoom * 100))
        self.update()

    def zoom(self):
        return self._zoom

    def _resize_for_zoom(self):
        self.setFixedWidth(max(600, int(self._base_width * self._zoom)))

    def _icon_rect(self, pixmap, center_x, top_y):
        """Return a proportional icon rectangle for the current zoom level.

        Cameos are not guaranteed to be square. Drawing into a fixed square
        previously stretched wide icons and made the timeline hard to scan.
        The provider already returns a bounded pixmap, so scale its actual
        dimensions while capping the visual size at 1.3x the source image.
        """
        if pixmap is None or pixmap.isNull():
            size = 36.0 * min(1.3, max(0.15, self._zoom))
            return QRectF(center_x - size / 2.0, top_y, size, size)
        scale = min(1.3, max(0.15, self._zoom))
        width = float(pixmap.width()) * scale
        height = float(pixmap.height()) * scale
        return QRectF(center_x - width / 2.0, top_y, width, height)

    def wheelEvent(self, event):
        if self._scroll_area is not None:
            pixel_delta = event.pixelDelta()
            angle_delta = event.angleDelta()
            # Touchpads report pixel deltas (and, on some platforms, a
            # non-zero scroll phase). Treat those as direct scrolling so a
            # two-finger horizontal gesture moves the timeline instead of
            # changing its zoom level.
            try:
                is_gesture = event.phase() != Qt.NoScrollPhase
            except AttributeError:
                is_gesture = False
            if not pixel_delta.isNull() or is_gesture:
                dx = pixel_delta.x() or angle_delta.x()
                dy = pixel_delta.y() or angle_delta.y()
                self._scroll_area.scroll_by(dx, dy)
                event.accept()
                return
            # A horizontal wheel/trackpad delta is scrolling, even when the
            # platform does not expose pixelDelta or a scroll phase.
            if angle_delta.x():
                self._scroll_area.scroll_by(angle_delta.x(), angle_delta.y())
                event.accept()
                return
            self._scroll_area.zoom_at(event.pos().x(), event.angleDelta().y())
            event.accept()
            return
        super().wheelEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self._scroll_area is not None:
            self._drag_origin = event.globalPos()
            self._scroll_origin = (
                self._scroll_area.horizontalScrollBar().value(),
                self._scroll_area.verticalScrollBar().value(),
            )
            self.setCursor(Qt.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_origin is not None and self._scroll_area is not None:
            delta = event.globalPos() - self._drag_origin
            self._scroll_area.horizontalScrollBar().setValue(self._scroll_origin[0] - delta.x())
            self._scroll_area.verticalScrollBar().setValue(self._scroll_origin[1] - delta.y())
            QToolTip.hideText()
            event.accept()
            return
        tooltip = next(
            (text for rect, text in reversed(self._event_hits) if rect.contains(event.pos())),
            '',
        )
        if not tooltip and self._model and 90 <= event.pos().x() <= self.width() - 70:
            frame_time = self._frame_at_x(event.pos().x())
            elapsed = (frame_time - self._model['start_time']) / GAME_FPS
            money = self._value_at(self._model['money'], frame_time)
            score = self._value_at(self._model['score'], frame_time)
            values = [self._format_time(elapsed)]
            if money is not None:
                values.append(f'经济：${int(money):,}')
            if score is not None:
                values.append(f'得分：{int(score):,}')
            tooltip = '\n'.join(values)
            self._hover_x = event.pos().x()
            self.update()
        elif tooltip and self._hover_x is not None:
            self._hover_x = None
            self.update()
        elif not tooltip and self._hover_x is not None:
            self._hover_x = None
            self.update()
        if tooltip:
            QToolTip.showText(event.globalPos(), tooltip, self)
        else:
            QToolTip.hideText()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self._drag_origin is not None:
            self._drag_origin = None
            self._scroll_origin = None
            self.setCursor(Qt.OpenHandCursor)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def leaveEvent(self, event):
        if self._drag_origin is None:
            QToolTip.hideText()
        self._hover_x = None
        self.update()
        super().leaveEvent(event)

    @staticmethod
    def _format_time(seconds):
        seconds = max(0, int(round(seconds)))
        return f'{seconds // 60:02d}:{seconds % 60:02d}'

    def _time_x(self, frame_time):
        left, right = 90.0, float(self.width() - 70)
        duration = max(1, self._model['end_time'] - self._model['start_time'])
        ratio = (float(frame_time) - self._model['start_time']) / duration
        return left + max(0.0, min(1.0, ratio)) * (right - left)

    def _frame_at_x(self, x):
        left, right = 90.0, float(self.width() - 70)
        ratio = max(0.0, min(1.0, (float(x) - left) / max(1.0, right - left)))
        return self._model['start_time'] + ratio * (self._model['end_time'] - self._model['start_time'])

    @staticmethod
    def _value_at(points, frame_time):
        value = None
        for point_time, point_value in points:
            if point_time > frame_time:
                break
            value = point_value
        return value

    def _draw_graph(self, painter, title, points, top, bottom, color, value_prefix=''):
        painter.setFont(QFont('Microsoft YaHei', 10, QFont.Bold))
        painter.setPen(QColor('#d9dde8'))
        painter.drawText(90, top - 12, title)
        left, right = 90, self.width() - 70
        painter.setPen(QPen(QColor('#343947'), 1))
        painter.drawLine(left, bottom, right, bottom)
        if not points:
            painter.setPen(QColor('#777d8d'))
            painter.drawText(left, (top + bottom) // 2, '无可用数据')
            return
        values = [float(point[1]) for point in points]
        low, high = min(values), max(values)
        if high <= low:
            high = low + 1.0
        path = QPainterPath()
        plotted = []
        for index, (frame_time, value) in enumerate(points):
            x = self._time_x(frame_time)
            y = bottom - (float(value) - low) / (high - low) * (bottom - top)
            if index == 0:
                path.moveTo(x, y)
            else:
                path.lineTo(x, plotted[-1][1])
                path.lineTo(x, y)
            plotted.append((x, y, value))
        painter.setPen(QPen(color, 2.4))
        painter.drawPath(path)
        for x, y, value in (plotted[0], plotted[-1]):
            painter.setBrush(color)
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPoint(int(x), int(y)), 4, 4)
            painter.setPen(QColor('#cbd0dc'))
            painter.setFont(QFont('Microsoft YaHei', 8))
            painter.drawText(
                QRectF(x - 45, y - 24, 90, 18),
                Qt.AlignCenter,
                f'{value_prefix}{int(value):,}',
            )

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.fillRect(self.rect(), QColor('#10131a'))
        self._event_hits = []
        if not self._model:
            painter.setPen(QColor('#aeb4c2'))
            painter.setFont(QFont('Microsoft YaHei', 14))
            painter.drawText(self.rect(), Qt.AlignCenter, '当前对局没有可显示的时间线数据')
            return

        model = self._model
        axis_y = 300
        left, right = 90, self.width() - 70
        painter.setPen(QColor('#8f96a8'))
        painter.setFont(QFont('Microsoft YaHei', 9))
        painter.drawText(left, 30, '建造与击杀事件')
        painter.setBrush(QColor('#2ec4b6'))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(left + 112, 21, 9, 9)
        painter.setPen(QColor('#aeb4c2'))
        painter.drawText(left + 128, 30, '建造完成')
        painter.setBrush(QColor('#ff5c6c'))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(left + 205, 21, 9, 9)
        painter.setPen(QColor('#aeb4c2'))
        painter.drawText(left + 221, 30, '击杀')

        display_events = []
        kill_bins = {}
        for item in model['events']:
            if item['kind'] != 'kill':
                display_events.append(item)
                continue
            bucket = int(self._time_x(item['time']) / 34.0)
            grouped = kill_bins.get(bucket)
            if grouped is None:
                grouped = dict(item)
                grouped['_group_items'] = [item]
                kill_bins[bucket] = grouped
                display_events.append(grouped)
            else:
                grouped['_group_items'].append(item)
                grouped['time'] = sum(value['time'] for value in grouped['_group_items']) / len(grouped['_group_items'])
        for item in display_events:
            grouped_items = item.get('_group_items', [])
            if len(grouped_items) > 1:
                item['label'] = f'{len(grouped_items)} 次击杀'
                details = '\n'.join(value['tooltip'].split('\n')[0] for value in grouped_items[:8])
                if len(grouped_items) > 8:
                    details += f'\n另有 {len(grouped_items) - 8} 次'
                item['tooltip'] = details

        # Build events occupy lanes above the axis; kills occupy independent
        # lanes below it so the two event types never cross each other.
        build_lane_right = [-10000.0] * 5
        kill_lane_right = [-10000.0] * 5
        placed = []
        for item in display_events:
            x = self._time_x(item['time'])
            lane_right = build_lane_right if item['kind'] == 'build' else kill_lane_right
            lane = next((idx for idx, last_x in enumerate(lane_right) if x - last_x >= 105), None)
            if lane is None:
                lane = min(range(len(lane_right)), key=lambda idx: lane_right[idx])
            lane_right[lane] = x
            placed.append((item, x, lane))

        painter.setPen(QPen(QColor('#5c6373'), 2))
        painter.drawLine(left, axis_y, right, axis_y)
        for item, x, lane in placed:
            color = QColor('#ff5c6c') if item['kind'] == 'kill' else QColor('#2ec4b6')
            pixmap = self._icon_provider(item.get('icon_id', '')) if item.get('icon_id') else None
            if item['kind'] == 'build':
                y = axis_y - 62 - lane * 52
            else:
                y = axis_y + 32 + lane * 52
            icon_rect = self._icon_rect(pixmap, x, y)
            painter.setPen(QPen(QColor(color.red(), color.green(), color.blue(), 115), 1))
            if item['kind'] == 'build':
                line_start, line_end = axis_y - 3, icon_rect.bottom()
                label_rect = QRectF(x - 50, icon_rect.top() - 20, 100, 18)
                hit_rect = QRectF(x - 52, icon_rect.top() - 23, 104, max(62, icon_rect.height() + 28))
            else:
                line_start, line_end = axis_y + 3, icon_rect.top()
                label_rect = QRectF(x - 50, icon_rect.bottom() + 4, 100, 18)
                hit_rect = QRectF(x - 52, icon_rect.top() - 5, 104, max(62, icon_rect.height() + 30))
            painter.drawLine(int(x), int(line_start), int(x), int(line_end))
            painter.setPen(Qt.NoPen)
            painter.setBrush(color)
            painter.drawEllipse(QPoint(int(x), axis_y), 5, 5)
            if pixmap is not None and not pixmap.isNull():
                painter.drawPixmap(icon_rect.toRect(), pixmap)
            else:
                painter.setBrush(QColor('#252a35'))
                painter.setPen(QPen(color, 1))
                painter.drawRoundedRect(icon_rect, 4, 4)
                painter.setPen(color)
                painter.setFont(QFont('Microsoft YaHei', 9, QFont.Bold))
                painter.drawText(icon_rect, Qt.AlignCenter, '击' if item['kind'] == 'kill' else '造')
            painter.setFont(QFont('Microsoft YaHei', 8))
            painter.setPen(QColor('#e1e5ee'))
            label = QFontMetrics(painter.font()).elidedText(item['label'], Qt.ElideRight, 96)
            painter.drawText(label_rect, Qt.AlignCenter, label)
            tooltip = f"{self._format_time((item['time'] - model['start_time']) / GAME_FPS)}\n{item['tooltip']}"
            self._event_hits.append((hit_rect, tooltip))

        duration_seconds = max(1.0, (model['end_time'] - model['start_time']) / GAME_FPS)
        pixels_per_second = max(0.01, (right - left) / duration_seconds)
        tick_step = next(
            (step for step in (5, 10, 15, 30, 60, 120, 300, 600) if step * pixels_per_second >= 70),
            600,
        )
        tick = 0
        painter.setFont(QFont('Microsoft YaHei', 8))
        while tick <= duration_seconds + 0.1:
            x = self._time_x(model['start_time'] + tick * GAME_FPS)
            painter.setPen(QPen(QColor('#697184'), 1))
            painter.drawLine(int(x), axis_y, int(x), axis_y + 8)
            painter.setPen(QColor('#9ea5b5'))
            painter.drawText(QRectF(x - 28, axis_y + 10, 56, 20), Qt.AlignCenter, self._format_time(tick))
            tick += tick_step

        self._draw_graph(painter, '经济', model['money'], 650, 735, QColor('#f5b642'), '$')
        self._draw_graph(painter, '得分', model['score'], 805, 890, QColor('#5aa9ff'))
        if self._hover_x is not None:
            painter.setPen(QPen(QColor(210, 218, 235, 100), 1, Qt.DashLine))
            painter.drawLine(int(self._hover_x), axis_y, int(self._hover_x), 890)


class TimelineScrollArea(QScrollArea):
    def __init__(self, canvas, parent=None):
        super().__init__(parent)
        self._canvas = canvas
        self.setWidget(canvas)
        self.setWidgetResizable(False)
        self.setFrameShape(QFrame.NoFrame)
        self.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        canvas.set_scroll_area(self)

    def scroll_by(self, dx=0, dy=0):
        """Scroll by a touchpad/wheel delta in content coordinates."""
        if dx:
            bar = self.horizontalScrollBar()
            bar.setValue(bar.value() - int(dx))
        if dy:
            bar = self.verticalScrollBar()
            bar.setValue(bar.value() - int(dy))

    def zoom_at(self, canvas_x, wheel_delta):
        if wheel_delta == 0:
            return
        old_width = max(1, self._canvas.width())
        old_scroll = self.horizontalScrollBar().value()
        viewport_x = canvas_x - old_scroll
        factor = 1.16 if wheel_delta > 0 else 1.0 / 1.16
        self._canvas.set_zoom(self._canvas.zoom() * factor)
        width_ratio = self._canvas.width() / old_width
        self.horizontalScrollBar().setValue(int(canvas_x * width_ratio - viewport_x))

    def fit_width(self):
        viewport_width = max(1, self.viewport().width() - 8)
        self._canvas.set_zoom(viewport_width / max(1, self._canvas._base_width))
        self.horizontalScrollBar().setValue(0)


class BattleTimelinePage(QWidget):
    def __init__(self, icon_provider, parent=None):
        super().__init__(parent)
        self._model = None
        self._battle_data = None
        self._selected_player_key = None
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        toolbar = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(1)
        title = QLabel('对局时间线')
        title.setFont(QFont('Microsoft YaHei', 16, QFont.Bold))
        title.setStyleSheet('color: #f1f3f8;')
        self.subtitle = QLabel('')
        self.subtitle.setStyleSheet("color: #8f96a8; font: 9pt 'Microsoft YaHei';")
        title_box.addWidget(title)
        title_box.addWidget(self.subtitle)
        toolbar.addLayout(title_box)
        toolbar.addStretch()

        player_label = QLabel('查看玩家')
        player_label.setStyleSheet("color: #c7ccda; font: 10pt 'Microsoft YaHei';")
        toolbar.addWidget(player_label)
        self.player_combo = QComboBox()
        self.player_combo.setMinimumWidth(190)
        self.player_combo.setFixedHeight(34)
        self.player_combo.setToolTip('选择要显示的玩家时间线')
        self.player_combo.currentIndexChanged.connect(self._on_player_changed)
        toolbar.addWidget(self.player_combo)

        self.zoom_out_btn = QToolButton()
        self.zoom_out_btn.setText('-')
        self.zoom_out_btn.setToolTip('缩小时间尺度')
        self.zoom_in_btn = QToolButton()
        self.zoom_in_btn.setText('+')
        self.zoom_in_btn.setToolTip('放大时间尺度')
        self.fit_btn = QToolButton()
        self.fit_btn.setText('↔')
        self.fit_btn.setToolTip('适应窗口宽度')
        self.zoom_label = QLabel('100%')
        self.zoom_label.setFixedWidth(52)
        self.zoom_label.setAlignment(Qt.AlignCenter)
        for button in (self.zoom_out_btn, self.zoom_in_btn, self.fit_btn):
            button.setFixedSize(34, 34)
            toolbar.addWidget(button)
        toolbar.addWidget(self.zoom_label)
        root.addLayout(toolbar)

        self.canvas = TimelineCanvas(icon_provider)
        self.scroll = TimelineScrollArea(self.canvas)
        root.addWidget(self.scroll, 1)

        self.zoom_out_btn.clicked.connect(lambda: self.canvas.set_zoom(self.canvas.zoom() / 1.2))
        self.zoom_in_btn.clicked.connect(lambda: self.canvas.set_zoom(self.canvas.zoom() * 1.2))
        self.fit_btn.clicked.connect(self.scroll.fit_width)
        self.canvas.zoom_changed.connect(lambda value: self.zoom_label.setText(f'{value}%'))

        self.setStyleSheet("""
            BattleTimelinePage { background: #0d1016; }
            QPushButton, QToolButton, QComboBox {
                background: #202530; color: #e8ebf2;
                border: 1px solid #3a4150; border-radius: 5px;
                padding: 5px 10px; font: 10pt 'Microsoft YaHei';
            }
            QPushButton:hover, QToolButton:hover, QComboBox:hover { background: #303746; border-color: #68738a; }
            QComboBox QAbstractItemView { background: #202530; color: #e8ebf2; selection-background-color: #3d4960; }
            QScrollBar:horizontal { height: 14px; background: #151922; }
            QScrollBar::handle:horizontal { background: #4b5568; min-width: 50px; border-radius: 5px; }
        """)

    def set_battle(self, data, battle_name=''):
        self._battle_data = data
        self.player_combo.blockSignals(True)
        self.player_combo.clear()
        options = _timeline_player_options(data or {})
        for option in options:
            self.player_combo.addItem(option['label'], option['key'])
        self.player_combo.blockSignals(False)
        if options:
            current_index = next(
                (index for index, option in enumerate(options)
                 if option['role'] == '玩家自己'),
                0,
            )
            self.player_combo.setCurrentIndex(current_index)
            self._selected_player_key = options[current_index]['key']
        else:
            self._selected_player_key = None
        self._model = build_timeline_model(data, self._selected_player_key)
        self.canvas.set_model(self._model)
        self.scroll.horizontalScrollBar().setValue(0)
        if not self._model:
            self.subtitle.setText(battle_name)
            return
        duration = (self._model['end_time'] - self._model['start_time']) / GAME_FPS
        duration_text = TimelineCanvas._format_time(duration)
        prefix = f'{battle_name}  ·  ' if battle_name else ''
        self.subtitle.setText(f"{prefix}{duration_text}  ·  {len(self._model['events'])} 个事件")

    def _on_player_changed(self, index):
        if index < 0 or self._battle_data is None:
            return
        self._selected_player_key = self.player_combo.itemData(index)
        self._model = build_timeline_model(self._battle_data, self._selected_player_key)
        self.canvas.set_model(self._model)
        self.scroll.horizontalScrollBar().setValue(0)
        if self._model:
            duration = (self._model['end_time'] - self._model['start_time']) / GAME_FPS
            self.subtitle.setText(
                f'{self.player_combo.currentText()}  ·  '
                f'{TimelineCanvas._format_time(duration)}  ·  '
                f"{len(self._model['events'])} 个事件"
            )
