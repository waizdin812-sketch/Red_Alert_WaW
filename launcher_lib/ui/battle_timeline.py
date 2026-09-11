import hashlib
from collections import Counter, defaultdict

from PyQt5.QtCore import QPoint, QPointF, QRectF, QTimer, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QFontMetrics, QImage, QPainter, QPen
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
from launcher_lib.ui.metrics_widgets import apply_control_metrics, append_metric_stylesheet
from launcher_lib.ui.wrapping_layout import WrappingLayout
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale
from launcher_lib.core.config import TIMELINE_PAGE_BASE_WIDTH, TIMELINE_PAGE_BASE_HEIGHT


GAME_FPS = 60.0
TIMELINE_BLOCK_SECONDS = 5
TIMELINE_BLOCK_FRAMES = int(GAME_FPS * TIMELINE_BLOCK_SECONDS)
TIMELINE_MIN_ICON_WIDTH = 60.0
TIMELINE_MIN_ICON_HEIGHT = 48.0
TIMELINE_COLUMN_GAP = 140.0
TIMELINE_LANE_PITCH = 80.0
TIMELINE_AXIS_BASE = 150.0
TIMELINE_CANVAS_MIN_HEIGHT = 480.0
TIMELINE_DEFAULT_ZOOM = 0.15
ECONOMY_CHART_TOP = 60.0
ECONOMY_CHART_HEIGHT = 110.0
ECONOMY_CHART_GAP = 24.0
SCORE_CHART_TOP = ECONOMY_CHART_TOP + ECONOMY_CHART_HEIGHT + ECONOMY_CHART_GAP
SCORE_CHART_HEIGHT = 110.0
SCORE_CHART_GAP = 24.0
EFFICIENCY_CHART_HEIGHT = 110.0
EFFICIENCY_CHART_GAP = 24.0
EFFICIENCY_BOTTOM_PADDING = 40.0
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


def _unit_cost(unit_data):
    """Read a unit cost from recorded data, tolerating INI-style values."""
    if not isinstance(unit_data, dict):
        return 0
    raw_cost = unit_data.get(
        'cost', unit_data.get('Cost', unit_data.get('value', unit_data.get('Value', 0)))
    )
    try:
        return max(0, int(float(str(raw_cost).split(';', 1)[0].strip() or 0)))
    except (TypeError, ValueError):
        return 0


def _rulesmd_unit_cost(unit_id, rulesmd_value):
    if not isinstance(rulesmd_value, dict) or not unit_id:
        return 0
    unit_key = str(unit_id)
    candidates = [unit_key, unit_key.lower()]
    if unit_key.lower().endswith('ai'):
        candidates.extend((unit_key[:-2], unit_key[:-2].lower()))
    section = next((rulesmd_value.get(key) for key in candidates if key in rulesmd_value), None)
    if section is None:
        lowered = {str(key).lower(): value for key, value in rulesmd_value.items()}
        section = next((lowered.get(key.lower()) for key in candidates if key.lower() in lowered), None)
    if section is None:
        # Keep this fallback for unusual mapping objects with non-string keys.
        lowered = unit_key.lower()
        section = next(
            (value for key, value in rulesmd_value.items()
             if str(key).lower() == lowered),
            None,
        )
    return _unit_cost(section)


def _death_candidates(data, rulesmd_value=None):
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
                                'value': _unit_cost(unit_data) or _rulesmd_unit_cost(unit_id, rulesmd_value),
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
        player_type = str(record.get('player_type') or '').strip().casefold()
        if player_type not in ('computer', '<human player>'):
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
        # AI names are difficulty labels in player_name; country is the
        # meaningful per-player identity and is already localized in newer
        # records. Prefer it for AI players to avoid repeated labels. The
        # role remains internal for default selection and sorting only.
        name = str((record.get('country') or record.get('player_name') or key)
                   if player_type == 'computer'
                   else (record.get('player_name') or record.get('country') or key))
        options.append({'key': key, 'label': name, 'role': role})
    options.sort(key=lambda item: (0 if item['role'] == '玩家自己' else 1 if item['role'] == '队友' else 2, item['label']))
    return options


def _aggregate_timeline_events(
    events,
    start_time,
    end_time,
    block_frames=TIMELINE_BLOCK_FRAMES,
    icon_key_fn=None,
):
    """Collapse events into time blocks and unit types.

    The timeline is intentionally coarse: the exact death/build frame is kept
    in each item's details, while the marker itself represents a five-second
    block.  The block size is adjustable for zoomed-out views, preventing a
    large battle from producing dozens of overlapping markers at virtually
    the same timestamp.
    """
    groups = {}
    block_frames = max(1.0, float(block_frames))
    for event in events:
        if not isinstance(event, dict):
            continue
        try:
            frame_time = float(event.get('time'))
        except (TypeError, ValueError):
            continue
        duration = end_time - start_time
        relative_time = max(0.0, min(frame_time - start_time, duration - 1e-6))
        block_index = int(relative_time // block_frames)
        block_start = start_time + block_index * block_frames
        block_end = min(end_time, block_start + block_frames)
        kind = str(event.get('kind') or '')
        icon_id = str(event.get('icon_id') or '').lower()
        unit_key = str(event.get('unit_key') or icon_id or event.get('label') or '').lower()
        # Fake units often have distinct IDs but intentionally reuse one cameo.
        # The canvas can provide a rendered-icon key so those IDs share a lane.
        icon_key = unit_key
        if icon_key_fn is not None and icon_id:
            try:
                icon_key = icon_key_fn(icon_id) or unit_key
            except Exception:
                icon_key = unit_key
        key = (block_index, kind, icon_key)
        group = groups.get(key)
        if group is None:
            group = dict(event)
            group['time'] = block_start + (block_end - block_start) / 2.0
            group['block_start'] = block_start
            group['block_end'] = block_end
            group['count'] = 0
            group['value'] = 0
            group['_details'] = []
            groups[key] = group
        group['count'] += int(event.get('count', 1) or 1)
        try:
            group['value'] += int(round(float(event.get('value', event.get('kill_value', 0)) or 0)))
        except (TypeError, ValueError):
            pass
        detail = str(event.get('tooltip') or event.get('label') or '')
        if detail:
            group['_details'].append(detail)

    result = []
    for group in groups.values():
        count = group['count']
        base_label = str(group.get('label') or '')
        group['label'] = base_label
        details = group.pop('_details', [])
        if details:
            # Keep tooltips useful without allowing a mass battle to create a
            # huge tooltip string.
            unique_details = list(dict.fromkeys(details))
            tooltip = '\n'.join(unique_details[:12])
            if len(unique_details) > 12:
                tooltip += f'\n另有 {len(unique_details) - 12} 条记录'
            if count > 1:
                tooltip = f'数量：x{count}\n{tooltip}'
            group['tooltip'] = tooltip
        result.append(group)
    return sorted(result, key=lambda item: (item['time'], item.get('kind', ''), item.get('icon_id', '')))


def _step_series_average(trend, start_time, end_time, block_frames):
    """对阶梯式趋势按时间块做时长加权平均，返回每块的平均值。

    trend 只在值变化时记录一个 ``[时间, 值]`` 点，相邻点之间保持不变。
    这里把序列展开成阶梯段，对每个时间块做时长加权平均，从而正确覆盖
    “块内没有变化点”的情况（此时沿用上一段的金钱值）。
    """
    if not trend:
        return []
    points = []
    for point in trend:
        if not isinstance(point, (list, tuple)) or len(point) < 2:
            continue
        try:
            points.append((float(point[0]), float(point[1])))
        except (TypeError, ValueError):
            continue
    points.sort()
    if not points or end_time <= start_time:
        return []

    # 阶梯段列表：(段起点, 段终点, 值)，覆盖整个 [start_time, end_time]
    segments = []
    if points[0][0] > start_time:
        segments.append((start_time, points[0][0], points[0][1]))
    for index in range(len(points) - 1):
        segments.append((points[index][0], points[index + 1][0], points[index][1]))
    segments.append((points[-1][0], end_time, points[-1][1]))

    bars = []
    block_frames = max(1.0, float(block_frames))
    block_index = 0
    while True:
        block_start = start_time + block_index * block_frames
        if block_start >= end_time:
            break
        block_end = min(end_time, block_start + block_frames)
        total_value = 0.0
        total_length = 0.0
        for seg_start, seg_end, value in segments:
            overlap_start = max(seg_start, block_start)
            overlap_end = min(seg_end, block_end)
            if overlap_start < overlap_end:
                length = overlap_end - overlap_start
                total_value += value * length
                total_length += length
        center = block_start + (block_end - block_start) / 2.0
        average = total_value / total_length if total_length > 0 else 0.0
        bars.append({
            'block_start': block_start,
            'block_end': block_end,
            'center': center,
            'value': average,
        })
        block_index += 1
    return bars


def _aggregate_economy_bars(money_trend, start_time, end_time, block_frames=TIMELINE_BLOCK_FRAMES):
    """将阶梯式经济趋势按时间块聚合为每块的平均经济。"""
    return _step_series_average(money_trend, start_time, end_time, block_frames)


def _aggregate_efficiency_bars(economy_bars, start_time):
    """由平均经济计算经济获取效率：平均经济 ÷ 块中心相对开局的秒数。"""
    efficiency_bars = []
    for bar in economy_bars:
        elapsed_seconds = max(1.0, (bar['center'] - start_time) / GAME_FPS)
        efficiency_bars.append({
            'block_start': bar['block_start'],
            'block_end': bar['block_end'],
            'center': bar['center'],
            'value': bar['value'] / elapsed_seconds,
        })
    return efficiency_bars


def _aggregate_score_bars(score_breakdown, start_time, end_time, block_frames=TIMELINE_BLOCK_FRAMES):
    """将分数拆解趋势聚合为每块的平均击杀/采矿/总分。

    score_breakdown 形如 ``{'kill': [], 'mining': [], 'other': [], 'total': []}``，
    每个列表都是阶梯式 ``[时间, 值]`` 序列。这里对 kill/mining/total 三条
    序列分别做时长加权平均，再按块合并，供两色堆叠柱使用。
    """
    if not isinstance(score_breakdown, dict):
        return []
    total_bars = _step_series_average(score_breakdown.get('total'), start_time, end_time, block_frames)
    if not total_bars:
        return []
    kill_bars = _step_series_average(score_breakdown.get('kill'), start_time, end_time, block_frames)
    mining_bars = _step_series_average(score_breakdown.get('mining'), start_time, end_time, block_frames)
    kill_map = {bar['block_start']: bar['value'] for bar in kill_bars}
    mining_map = {bar['block_start']: bar['value'] for bar in mining_bars}
    result = []
    for total_bar in total_bars:
        block_start = total_bar['block_start']
        result.append({
            'block_start': block_start,
            'block_end': total_bar['block_end'],
            'center': total_bar['center'],
            'kill': kill_map.get(block_start, 0.0),
            'mining': mining_map.get(block_start, 0.0),
            'total': total_bar['value'],
        })
    return result


def _aggregate_score_efficiency_bars(score_bars, start_time):
    """得分效率：累计总分 ÷ 块中心相对开局秒数。"""
    efficiency_bars = []
    for bar in score_bars:
        elapsed_seconds = max(1.0, (bar['center'] - start_time) / GAME_FPS)
        efficiency_bars.append({
            'block_start': bar['block_start'],
            'block_end': bar['block_end'],
            'center': bar['center'],
            'value': bar['total'] / elapsed_seconds,
        })
    return efficiency_bars


def build_timeline_model(data, player_key=None, view_mode='build_loss', rulesmd_value=None):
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
            data['kill_events'] = selected_player.get('kill_events') or []
    try:
        start_time = float(data.get('start_time', 0) or 0)
        end_time = float(data.get('end_time', start_time) or start_time)
    except (TypeError, ValueError):
        return None
    if end_time <= start_time:
        return None

    events = []
    build_groups = defaultdict(lambda: {'count': 0, 'value': 0, 'name': '', 'time': 0.0})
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
                group['value'] += (
                    _unit_cost(unit_data)
                    or _rulesmd_unit_cost(unit_id, rulesmd_value)
                )
                group['name'] = display_name
                group['time'] = frame_time

    for (_, unit_id), group in build_groups.items():
        label = group['name']
        is_initial = group['time'] <= start_time + GAME_FPS * 2
        event_label = f'初始：{label}' if is_initial else label
        events.append({
            'kind': 'build',
            'time': group['time'],
            'icon_id': unit_id,
            'label': event_label,
            'count': group['count'],
            'value': group['value'],
            'tooltip': f'初始拥有：{label}' if is_initial else f'建造完成：{label}',
        })

    # Losses are derived from the selected player's per-instance health
    # history. A transition from positive health to zero is the death frame.
    loss_source = selected_player if isinstance(selected_player, dict) else data
    loss_candidates = _death_candidates(loss_source, rulesmd_value)
    loss_groups = defaultdict(lambda: {'count': 0, 'value': 0, 'name': '', 'time': 0.0})
    for frame_time, candidates in loss_candidates.items():
        for candidate in candidates:
            unit_id = str(candidate.get('id') or '').lower()
            if not unit_id:
                continue
            sample = int(round(float(frame_time) / 30.0))
            group = loss_groups[(sample, unit_id)]
            group['count'] += 1
            group['value'] += int(candidate.get('value', 0) or 0)
            group['name'] = str(candidate.get('name') or unit_id)
            group['time'] = float(frame_time)
    for (_, unit_id), group in loss_groups.items():
        label = group['name']
        events.append({
            'kind': 'loss',
            'time': group['time'],
            'icon_id': unit_id,
            'count': group['count'],
            'value': group['value'],
            'label': f'损失 {label}',
            'tooltip': f'损失：{label}',
        })

    exact_kills = data.get('kill_events') or []
    death_candidates = _death_candidates(data, rulesmd_value)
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
            'unit_key': victim_id or victim_name.lower(),
            'value': kill_value,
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
                            'value': int(delta),
                            'label': f'击杀 +${int(delta):,}',
                            'tooltip': f'{attacker_name} 产生击杀\n击杀价值增加：${int(delta):,}\n旧战绩未记录被击杀单位名称',
                        })

    raw_events = list(events)
    events = _aggregate_timeline_events(raw_events, start_time, end_time)
    money_source = selected_player if isinstance(selected_player, dict) else data
    money_trend = money_source.get('money_trend') or []
    economy_bars = _aggregate_economy_bars(money_trend, start_time, end_time)
    efficiency_bars = _aggregate_efficiency_bars(economy_bars, start_time)
    score_breakdown = money_source.get('score_breakdown') or {}
    # Older battle records only have the cumulative score trend. Keep those
    # records usable in the dedicated score view as a single total series.
    if not isinstance(score_breakdown, dict) or not score_breakdown.get('total'):
        score_breakdown = {
            'kill': [],
            'mining': [],
            'other': [],
            'total': money_source.get('score_trend') or money_source.get('score') or [],
        }
    score_total = list(score_breakdown.get('total') or [])
    gameover_info = data.get('gameover_player_info') or {}
    player_name = money_source.get('player_name') or money_source.get('country')
    if not player_name:
        player_name = next(
            (record.get('player_name') for record in (data.get('player_records') or {}).values()
             if isinstance(record, dict) and record.get('is_current_player_controlled')),
            None,
        )
    final_score = (gameover_info.get(player_name, {}) or {}).get('score') if player_name else None
    if final_score is not None:
        try:
            final_score = float(final_score)
            last_score = _number_points(score_total)
            if not last_score or last_score[-1][1] != final_score:
                score_total.append([end_time, final_score])
                score_breakdown = dict(score_breakdown)
                score_breakdown['total'] = score_total
        except (TypeError, ValueError):
            pass
    score_bars = _aggregate_score_bars(score_breakdown, start_time, end_time)
    score_efficiency_bars = _aggregate_score_efficiency_bars(score_bars, start_time)
    legacy_money = [tuple(point[:2]) for point in money_trend
                    if isinstance(point, (list, tuple)) and len(point) >= 2]
    legacy_score = [tuple(point[:2]) for point in (score_breakdown.get('total') or [])
                    if isinstance(point, (list, tuple)) and len(point) >= 2]
    return {
        'start_time': start_time,
        'end_time': end_time,
        'events': events,
        'raw_events': raw_events,
        'money_trend': money_trend,
        'money': legacy_money,
        'economy_bars': economy_bars,
        'efficiency_bars': efficiency_bars,
        'score_breakdown': score_breakdown,
        'score': legacy_score,
        'score_bars': score_bars,
        'score_efficiency_bars': score_efficiency_bars,
        'view_mode': view_mode if view_mode in ('build_loss', 'kills', 'economy', 'score') else 'build_loss',
    }


class TimelineCanvas(QWidget):
    zoom_changed = pyqtSignal(int)

    def __init__(self, icon_provider, parent=None):
        super().__init__(parent)
        self.setAutoFillBackground(False)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self._icon_provider = icon_provider
        self._model = None
        self._money_trend = []
        self._score_breakdown = {}
        self._icon_group_keys = {}
        self._zoom = TIMELINE_DEFAULT_ZOOM
        self._ui_scale = 1.0
        self._base_width = 1400
        self._event_hits = []
        self._hover_x = None
        self._drag_origin = None
        self._scroll_origin = None
        self._scroll_area = None
        self.setMouseTracking(True)
        self.setCursor(Qt.OpenHandCursor)
        self.setFixedHeight(420)
        self._resize_for_zoom()

    def set_scroll_area(self, scroll_area):
        self._scroll_area = scroll_area

    def set_ui_scale(self, factor):
        if abs(self._ui_scale - factor) < 0.0001:
            return
        self._ui_scale = factor
        self._resize_for_zoom()
        self.update()

    def _design_width(self):
        return self.width() / self._ui_scale

    def set_model(self, model):
        self._model = model
        self._icon_group_keys = {}
        self._money_trend = list((model or {}).get('money_trend') or [])
        self._score_breakdown = dict((model or {}).get('score_breakdown') or {})
        self._base_events = list((model or {}).get('raw_events') or (model or {}).get('events') or [])
        if model:
            duration = model['end_time'] - model['start_time']
            block_count = max(
                1,
                int((duration + TIMELINE_BLOCK_FRAMES - 1) // TIMELINE_BLOCK_FRAMES),
            )
            # Give each block a stable horizontal column at the default zoom.
            self._base_width = max(1400, min(60000, block_count * 64 + 180))
        else:
            self._base_width = 1400
        self._zoom = TIMELINE_DEFAULT_ZOOM
        self._apply_zoom_grouping()
        self._resize_for_zoom()
        self.zoom_changed.emit(round(self._zoom * 100))
        self.update()

    def set_zoom(self, zoom):
        zoom = max(0.15, min(4.0, float(zoom)))
        if abs(zoom - self._zoom) < 0.001:
            return
        self._zoom = zoom
        self._apply_zoom_grouping()
        self._resize_for_zoom()
        self.zoom_changed.emit(round(self._zoom * 100))
        self.update()

    def zoom(self):
        return self._zoom

    @staticmethod
    def _text_width(metrics, text):
        """Support both Qt5 bindings that expose width or horizontalAdvance."""
        advance = getattr(metrics, 'horizontalAdvance', None)
        return advance(text) if advance is not None else metrics.width(text)

    def _axis_y(self, top_lanes=0):
        """所有视图共用一条位于画布中部的时间轴。"""
        return float(self.height()) / self._ui_scale / 2.0

    def _resize_for_zoom(self):
        self.setFixedWidth(round(max(600, self._base_width * self._zoom) * self._ui_scale))
        mode = (self._model or {}).get('view_mode', 'build_loss')
        if mode in ('economy', 'score'):
            self.setFixedHeight(round(TIMELINE_CANVAS_MIN_HEIGHT * self._ui_scale))
            return
        _, top_lanes, lower_lanes = self._placed_events()
        # Keep the axis centered while allowing arbitrarily many event lanes.
        lane_count = max(1, top_lanes, lower_lanes)
        half_height = max(180.0, lane_count * TIMELINE_LANE_PITCH + 105.0)
        self.setFixedHeight(round(half_height * 2.0 * self._ui_scale))

    def _block_frames_for_zoom(self):
        """Use wider aggregation windows as the timeline is compressed."""
        # Five seconds is the normal granularity. At 15% zoom, events are
        # grouped into roughly 60-second windows so markers retain room to
        # render. Enlarging the window is capped to avoid losing too much
        # temporal context on very long battles.
        block_seconds = max(
            5.0,
            min(60.0, TIMELINE_BLOCK_SECONDS / (self._zoom ** 1.31)),
        )
        return block_seconds * GAME_FPS

    def _icon_group_key(self, icon_id):
        """Return a stable key for visually identical unit icons.

        The icon provider accepts unit IDs, while fake units may point to the
        same cameo under different IDs. Hashing the rendered pixels avoids
        relying on rules/art lookup details that are not present in the
        timeline record.
        """
        icon_id = str(icon_id or '').lower()
        if not icon_id:
            return None
        if icon_id in self._icon_group_keys:
            return self._icon_group_keys[icon_id]
        try:
            pixmap = self._icon_provider(icon_id) if self._icon_provider else None
        except Exception:
            pixmap = None
        if pixmap is None or pixmap.isNull():
            self._icon_group_keys[icon_id] = None
            return None
        image = pixmap.toImage().convertToFormat(QImage.Format_RGBA8888)
        bits = image.bits()
        try:
            bits.setsize(image.byteCount())
            payload = bytes(bits)
        except (AttributeError, TypeError):
            payload = bytes(image.bits())
        key = (
            image.width(),
            image.height(),
            hashlib.sha1(payload).hexdigest(),
        )
        self._icon_group_keys[icon_id] = key
        return key

    def _apply_zoom_grouping(self):
        if not self._model:
            return
        block_frames = self._block_frames_for_zoom()
        self._model['events'] = _aggregate_timeline_events(
            self._base_events,
            self._model['start_time'],
            self._model['end_time'],
            block_frames,
            self._icon_group_key,
        )
        if self._money_trend:
            self._model['economy_bars'] = _aggregate_economy_bars(
                self._money_trend,
                self._model['start_time'],
                self._model['end_time'],
                block_frames,
            )
            self._model['efficiency_bars'] = _aggregate_efficiency_bars(
                self._model['economy_bars'],
                self._model['start_time'],
            )
        if self._score_breakdown:
            self._model['score_bars'] = _aggregate_score_bars(
                self._score_breakdown,
                self._model['start_time'],
                self._model['end_time'],
                block_frames,
            )
            self._model['score_efficiency_bars'] = _aggregate_score_efficiency_bars(
                self._model['score_bars'],
                self._model['start_time'],
            )

    def _draw_bar_chart(self, painter, bars, top, height, color, title, value_format, baseline=None):
        """绘制一组等宽条形统计图。

        bars 中的每项包含 block_start/block_end/value。条形高度按当前组内
        最大值归一化，标题与最大值标签左右分布在同一行。
        """
        if not bars or not self._model:
            return
        left, right = 90.0, self._design_width() - 70
        max_value = max((float(bar.get('value', 0) or 0) for bar in bars), default=0.0)
        baseline = top + height if baseline is None else float(baseline)
        painter.setFont(QFont('Microsoft YaHei', 8, QFont.Bold))
        painter.setPen(color)
        painter.drawText(int(left), int(top - 16), title)
        painter.setFont(QFont('Microsoft YaHei', 8))
        painter.setPen(QColor('#aeb4c2'))
        max_text = value_format.format(max_value)
        fm = QFontMetrics(painter.font())
        painter.drawText(int(right - self._text_width(fm, max_text)), int(top - 16), max_text)
        if max_value <= 0:
            return
        for bar in bars:
            value = float(bar.get('value', 0) or 0)
            x0 = self._time_x(bar['block_start'])
            x1 = self._time_x(bar['block_end'])
            bar_width = max(2.0, (x1 - x0) - 1.0)
            bar_height = (value / max_value) * height
            rect = QRectF(x0, baseline - bar_height, bar_width, bar_height)
            painter.setPen(Qt.NoPen)
            painter.setBrush(color)
            painter.drawRoundedRect(rect, 2, 2)
        painter.setPen(QPen(QColor('#5c6373'), 1))
        painter.drawLine(int(left), int(baseline), int(right), int(baseline))

    def _draw_score_bar_chart(self, painter, bars, top, height, baseline=None):
        """绘制按来源堆叠的分数条形图，始终显示总分高度。"""
        if not bars or not self._model:
            return
        left, right = 90.0, self._design_width() - 70
        max_total = max((float(bar.get('total', 0) or 0) for bar in bars), default=0.0)
        baseline = top + height if baseline is None else float(baseline)
        kill_color = QColor('#ff5c6c')
        mining_color = QColor('#34d399')
        other_color = QColor('#8b9cf6')

        painter.setFont(QFont('Microsoft YaHei', 8, QFont.Bold))
        painter.setPen(QColor('#e1e5ee'))
        painter.drawText(int(left), int(top - 16), '总分构成')

        painter.setFont(QFont('Microsoft YaHei', 8))
        metrics = QFontMetrics(painter.font())
        legend_x = left + 80
        painter.setPen(Qt.NoPen)
        painter.setBrush(kill_color)
        painter.drawRect(int(legend_x), int(top - 13), 10, 10)
        painter.setPen(QColor('#aeb4c2'))
        painter.drawText(int(legend_x + 14), int(top - 4), '击杀')
        legend_x += 14 + self._text_width(metrics, '击杀') + 14
        painter.setPen(Qt.NoPen)
        painter.setBrush(mining_color)
        painter.drawRect(int(legend_x), int(top - 13), 10, 10)
        painter.setPen(QColor('#aeb4c2'))
        painter.drawText(int(legend_x + 14), int(top - 4), '采矿')
        legend_x += 14 + self._text_width(metrics, '采矿') + 14
        painter.setPen(Qt.NoPen)
        painter.setBrush(other_color)
        painter.drawRect(int(legend_x), int(top - 13), 10, 10)
        painter.setPen(QColor('#aeb4c2'))
        painter.drawText(int(legend_x + 14), int(top - 4), '其他')

        max_text = '{:,.0f}'.format(max_total)
        painter.setPen(QColor('#aeb4c2'))
        painter.drawText(int(right - self._text_width(metrics, max_text)), int(top - 16), max_text)

        if max_total <= 0:
            return
        for bar in bars:
            total = float(bar.get('total', 0) or 0)
            # Keep stacked components inside the total even when an older
            # record contains slightly inconsistent cumulative counters.
            kill = max(0.0, min(total, float(bar.get('kill', 0) or 0)))
            mining = max(0.0, min(total - kill, float(bar.get('mining', 0) or 0)))
            other = max(0.0, total - kill - mining)
            x0 = self._time_x(bar['block_start'])
            x1 = self._time_x(bar['block_end'])
            bar_width = max(2.0, (x1 - x0) - 1.0)
            kill_height = (kill / max_total) * height
            mining_height = (mining / max_total) * height
            other_height = (other / max_total) * height
            painter.setPen(Qt.NoPen)
            if other_height > 0:
                painter.setBrush(other_color)
                other_rect = QRectF(x0, baseline - other_height, bar_width, other_height)
                painter.drawRoundedRect(other_rect, 2, 2)
            if mining_height > 0:
                painter.setBrush(mining_color)
                mining_rect = QRectF(
                    x0, baseline - other_height - mining_height, bar_width, mining_height
                )
                painter.drawRoundedRect(mining_rect, 2, 2)
            if kill_height > 0:
                painter.setBrush(kill_color)
                kill_rect = QRectF(
                    x0, baseline - other_height - mining_height - kill_height,
                    bar_width, kill_height,
                )
                painter.drawRoundedRect(kill_rect, 2, 2)
        painter.setPen(QPen(QColor('#5c6373'), 1))
        painter.drawLine(int(left), int(baseline), int(right), int(baseline))

    def _visible_events(self):
        if not self._model:
            return []
        view_mode = self._model.get('view_mode', 'build_loss')
        if view_mode == 'kills':
            return [item for item in self._model['events'] if item['kind'] == 'kill']
        if view_mode in ('economy', 'score'):
            return []
        return [item for item in self._model['events'] if item['kind'] in ('build', 'loss')]

    def _placed_events(self):
        """Place events in independent per-time-block columns.

        Lane allocation used to be global: a dense earlier column could force
        every following column to start above its highest icon, creating a
        staircase and an unnecessarily tall canvas. Each time block now
        starts at lane zero, while distinct icons in that same block still
        stack without hiding any event.
        """
        if not self._model:
            return [], 0, 0
        column_lanes = defaultdict(int)
        max_lanes = {'build': 0, 'lower': 0}
        placed = []
        for item in self._visible_events():
            x = self._time_x(item['time'])
            side = 'build' if item['kind'] == 'build' else 'lower'
            column_key = (side, item.get('block_start', item.get('time', x)))
            lane = column_lanes[column_key]
            column_lanes[column_key] += 1
            max_lanes[side] = max(max_lanes[side], lane + 1)
            placed.append((item, x, lane))
        return placed, max_lanes['build'], max_lanes['lower']

    def _icon_rect(self, pixmap, center_x, top_y):
        """Return a proportional icon rectangle for the current zoom level.

        Cameos are not guaranteed to be square. Drawing into a fixed square
        previously stretched wide icons and made the timeline hard to scan.
        The provider already returns a bounded pixmap, so scale its actual
        dimensions while capping the visual size at 1.3x the source image.
        """
        if pixmap is None or pixmap.isNull():
            width = max(TIMELINE_MIN_ICON_WIDTH, 60.0 * min(1.3, max(0.65, self._zoom)))
            height = max(TIMELINE_MIN_ICON_HEIGHT, 48.0 * min(1.3, max(0.65, self._zoom)))
            return QRectF(center_x - width / 2.0, top_y, width, height)
        scale = min(1.3, max(0.65, self._zoom))
        scale = max(
            scale,
            TIMELINE_MIN_ICON_WIDTH / max(1.0, float(pixmap.width())),
            TIMELINE_MIN_ICON_HEIGHT / max(1.0, float(pixmap.height())),
        )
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
        position = QPointF(event.pos()) / self._ui_scale
        tooltip = next(
            (text for rect, text in reversed(self._event_hits) if rect.contains(position)),
            '',
        )
        if not tooltip and self._model and 90 <= position.x() <= self._design_width() - 70:
            frame_time = self._frame_at_x(position.x())
            elapsed = (frame_time - self._model['start_time']) / GAME_FPS
            values = [self._format_time(elapsed)]
            tooltip = '\n'.join(values)
            self._hover_x = position.x()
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
        left, right = 90.0, self._design_width() - 70
        duration = max(1, self._model['end_time'] - self._model['start_time'])
        ratio = (float(frame_time) - self._model['start_time']) / duration
        return left + max(0.0, min(1.0, ratio)) * (right - left)

    def _frame_at_x(self, x):
        left, right = 90.0, self._design_width() - 70
        ratio = max(0.0, min(1.0, (float(x) - left) / max(1.0, right - left)))
        return self._model['start_time'] + ratio * (self._model['end_time'] - self._model['start_time'])

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        # Keep the timeline legible without hiding the record page's MIX
        # background beneath this large canvas.
        painter.fillRect(self.rect(), QColor(16, 19, 26, 112))
        self._event_hits = []
        if not self._model:
            painter.setPen(QColor('#aeb4c2'))
            font = QFont('Microsoft YaHei')
            font.setPointSizeF(14 * self._ui_scale)
            painter.setFont(font)
            painter.drawText(self.rect(), Qt.AlignCenter, '当前对局没有可显示的时间线数据')
            return

        painter.scale(self._ui_scale, self._ui_scale)
        model = self._model
        left, right = 90, int(self._design_width() - 70)
        painter.setPen(QColor('#8f96a8'))
        painter.setFont(QFont('Microsoft YaHei', 9))
        view_mode = model.get('view_mode', 'build_loss')
        show_build_loss = view_mode == 'build_loss'
        if view_mode == 'economy':
            painter.drawText(left, 30, '经济趋势')
        elif view_mode == 'score':
            painter.drawText(left, 30, '分数趋势')
        else:
            painter.drawText(left, 30, '建造与损失事件' if show_build_loss else '击杀事件')
        painter.setPen(Qt.NoPen)
        if show_build_loss:
            painter.setBrush(QColor('#2ec4b6'))
            painter.drawEllipse(left + 112, 21, 9, 9)
            painter.setPen(QColor('#aeb4c2'))
            painter.drawText(left + 128, 30, '建造完成')
            painter.setBrush(QColor('#f5b642'))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(left + 205, 21, 9, 9)
            painter.setPen(QColor('#aeb4c2'))
            painter.drawText(left + 221, 30, '损失')
        elif view_mode == 'kills':
            painter.setBrush(QColor('#ff5c6c'))
            painter.drawEllipse(left + 112, 21, 9, 9)
            painter.setPen(QColor('#aeb4c2'))
            painter.drawText(left + 128, 30, '击杀')

        # Events have already been grouped by time block and unit type. The
        # lane allocator grows without a fixed cap, so every distinct victim
        # type remains visible during a large simultaneous kill.
        placed, top_lanes, _ = self._placed_events()
        axis_y = self._axis_y(top_lanes)
        rendered_events = []

        # 经济和分数是独立视图：只绘制所选指标的柱状图，时间轴仍保持在中部。
        if view_mode == 'economy':
            self._draw_bar_chart(
                painter, model.get('economy_bars') or [], axis_y - 150.0, 150.0,
                QColor('#34d399'), '平均经济', '${:,.0f}', baseline=axis_y,
            )
        elif view_mode == 'score':
            self._draw_score_bar_chart(
                painter, model.get('score_bars') or [], axis_y - 150.0, 150.0,
                baseline=axis_y,
            )

        painter.setPen(QPen(QColor('#5c6373'), 2))
        painter.drawLine(left, axis_y, right, axis_y)
        for item, x, lane in placed:
            if item['kind'] == 'build':
                color = QColor('#2ec4b6')
            elif item['kind'] == 'loss':
                color = QColor('#f5b642')
            else:
                color = QColor('#ff5c6c')
            pixmap = self._icon_provider(item.get('icon_id', '')) if item.get('icon_id') else None
            if item['kind'] == 'build':
                # Keep the build total between the axis and the build lanes;
                # the icon/label stack starts farther above it.
                y = axis_y - 108 - lane * TIMELINE_LANE_PITCH
            else:
                # Loss/kill content starts below its total-value label, which
                # remains the closest annotation to the axis.
                y = axis_y + 58 + lane * TIMELINE_LANE_PITCH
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
                placeholder = '击' if item['kind'] == 'kill' else ('损' if item['kind'] == 'loss' else '造')
                painter.drawText(icon_rect, Qt.AlignCenter, placeholder)
            count = int(item.get('count', 1) or 1)
            if count > 1:
                badge_text = f'x{count}'
                painter.setFont(QFont('Microsoft YaHei', 8, QFont.Bold))
                badge_width = max(24, self._text_width(QFontMetrics(painter.font()), badge_text) + 10)
                badge_rect = QRectF(icon_rect.right() - badge_width + 5, icon_rect.top() - 8, badge_width, 18)
                painter.setPen(QPen(QColor('#10131a'), 1))
                painter.setBrush(color)
                painter.drawRoundedRect(badge_rect, 4, 4)
                painter.setPen(QColor('#ffffff'))
                painter.drawText(badge_rect, Qt.AlignCenter, badge_text)
            painter.setFont(QFont('Microsoft YaHei', 8))
            painter.setPen(QColor('#e1e5ee'))
            label = QFontMetrics(painter.font()).elidedText(item['label'], Qt.ElideRight, 96)
            painter.drawText(label_rect, Qt.AlignCenter, label)
            rendered_events.append((item, x, lane, icon_rect, label_rect, count > 1))
            block_start = (item.get('block_start', item['time']) - model['start_time']) / GAME_FPS
            block_end = (item.get('block_end', item['time']) - model['start_time']) / GAME_FPS
            block_text = f'{self._format_time(block_start)} - {self._format_time(block_end)}'
            tooltip = f"{block_text}\n{item['tooltip']}"
            self._event_hits.append((hit_rect, tooltip))

        # Show the total value for each visible block at the outer edge of its
        # lanes. Build totals sit above the highest build icon; loss and kill
        # totals sit below the lowest corresponding icon.
        value_columns = {}
        for item, x, lane, icon_rect, label_rect, has_badge in rendered_events:
            kind = item.get('kind')
            block_start = item.get('block_start', item.get('time', 0))
            key = (kind, block_start)
            column = value_columns.setdefault(
                key,
                {
                    'kind': kind,
                    'block_start': block_start,
                    'x': x,
                    'total': 0,
                    'top': float('inf'),
                    'bottom': float('-inf'),
                },
            )
            column['total'] += int(item.get('value', 0) or 0)
            column['x'] = x
            content_top = min(label_rect.top(), icon_rect.top() - (8 if has_badge else 0))
            content_bottom = max(label_rect.bottom(), icon_rect.bottom())
            column['top'] = min(column['top'], content_top)
            column['bottom'] = max(column['bottom'], content_bottom)
        painter.setFont(QFont('Microsoft YaHei', 8, QFont.Bold))
        running_totals = defaultdict(int)
        ordered_columns = sorted(
            value_columns.values(),
            key=lambda column: (column.get('block_start', 0), column['kind']),
        )
        for column in ordered_columns:
            kind = column['kind']
            running_totals[kind] += column['total']
            display_total = running_totals[kind]
            if kind == 'build':
                color = QColor('#2ec4b6')
                y = column['top'] - 22
            elif kind == 'loss':
                color = QColor('#f5b642')
                y = column['bottom'] + 4
            else:
                color = QColor('#ff5c6c')
                y = column['bottom'] + 4
            value_text = f"${display_total:,}"
            painter.setPen(color)
            painter.drawText(
                QRectF(column['x'] - 60, y, 120, 18),
                Qt.AlignCenter,
                value_text,
            )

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

        if self._hover_x is not None:
            painter.setPen(QPen(QColor(210, 218, 235, 100), 1, Qt.DashLine))
            painter.drawLine(int(self._hover_x), 46, int(self._hover_x), int(self.height() / self._ui_scale) - 24)



class TimelineScrollArea(QScrollArea):
    def __init__(self, canvas, parent=None):
        super().__init__(parent)
        self.setAutoFillBackground(False)
        self.viewport().setAutoFillBackground(False)
        self.viewport().setAttribute(Qt.WA_TranslucentBackground)
        self._canvas = canvas
        self.setWidget(canvas)
        self.setWidgetResizable(False)
        self.setFrameShape(QFrame.NoFrame)
        self.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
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
        self._canvas.set_zoom(viewport_width / max(1, self._canvas._base_width * self._canvas._ui_scale))
        self.horizontalScrollBar().setValue(0)

    def center_on_axis(self):
        """Place the viewport around the timeline axis after layout settles."""
        viewport_height = self.viewport().height()
        if viewport_height <= 0:
            QTimer.singleShot(0, self.center_on_axis)
            return
        axis_y = self._canvas._axis_y() * self._canvas._ui_scale
        target = int(round(axis_y - viewport_height / 2.0))
        bar = self.verticalScrollBar()
        bar.setValue(max(bar.minimum(), min(bar.maximum(), target)))

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self.center_on_axis)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(0, self.center_on_axis)


class BattleTimelinePage(QWidget):
    def apply_visual_metrics(self, metrics):
        self._screen_metrics = metrics
        self.relayout_for_size(self.size())

    def _apply_local_metrics(self, metrics):
        self._theme_metrics = metrics
        self.layout().setContentsMargins(*(metrics.scaled_spacing(v) for v in (16, 14, 16, 14)))
        self.layout().setSpacing(metrics.scaled_spacing(10))
        for widget, height, width in (
            (getattr(self, 'player_combo', None), 34, 160),
            (getattr(self, 'view_combo', None), 34, 120),
        ):
            if widget is not None:
                append_metric_stylesheet(widget, 'timeline-control-metrics',
                    'QComboBox { font-size: %.6fpt; padding: 0px %dpx; min-height: 0px; }' % (
                        metrics.scaled_font(10), metrics.scaled_spacing(4)))
                apply_control_metrics(widget, metrics, base_height=height,
                                      base_font=10, min_width=width)
                widget.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
                widget.setMinimumContentsLength(0)
                widget.setMaximumWidth(metrics.scaled_size(width + 80))
        for button in (getattr(self, 'zoom_out_btn', None),
                       getattr(self, 'zoom_in_btn', None),
                       getattr(self, 'fit_btn', None)):
            if button is not None:
                append_metric_stylesheet(button, 'timeline-control-metrics',
                    'QToolButton { font-size: %.6fpt; padding: %dpx; }' % (
                        metrics.scaled_font(10), metrics.scaled_spacing(3)))
                apply_control_metrics(button, metrics, base_height=34,
                                      base_font=10, min_width=34)
                button.setFixedWidth(max(metrics.scaled_size(34), button.sizeHint().width()))
        control_height = self.zoom_in_btn.height()
        for control in (self.player_combo, self.view_combo,
                        self.zoom_out_btn, self.fit_btn):
            control.setFixedHeight(control_height)
        for label, base_font in (
                (getattr(self, '_title_label', None), 16),
                (getattr(self, 'subtitle', None), 9),
                (getattr(self, '_player_label', None), 10),
                (getattr(self, '_view_label', None), 10),
                (getattr(self, 'zoom_label', None), 10)):
            if label is not None:
                font = label.font()
                font.setPointSizeF(metrics.scaled_font(base_font))
                label.setFont(font)
                label.setProperty('visualMetricsManaged', True)
                append_metric_stylesheet(label, 'timeline-label-metrics',
                    'QLabel { font-size: %.6fpt; }' % metrics.scaled_font(base_font))
                label.setWordWrap(True)
        if hasattr(self, 'zoom_label'):
            self.zoom_label.setFixedWidth(metrics.scaled_size(52))
        self.updateGeometry()

    def relayout_for_size(self, size):
        self.setMinimumSize(0, 0)
        if not hasattr(self, 'player_combo'):
            return
        screen_metrics = getattr(self, '_screen_metrics', None)
        if screen_metrics is None:
            return
        # Available page geometry already reflects the screen's logical size.
        factor = max(0.2, min(size.width() / TIMELINE_PAGE_BASE_WIDTH,
                              size.height() / TIMELINE_PAGE_BASE_HEIGHT))
        metrics = ThemeMetrics(VisualScale(
            1600 / 1.5 * factor, screen_metrics.scale.logical_dpi,
            screen_metrics.scale.dpr))
        self._apply_local_metrics(metrics)
        self.canvas.set_ui_scale(factor)
        toolbar = getattr(self, '_timeline_toolbar', None)
        if toolbar is not None:
            metrics = getattr(self, '_theme_metrics', None)
            toolbar.setSpacing(metrics.scaled_spacing(6) if metrics else 6)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.relayout_for_size(event.size())

    def __init__(self, icon_provider, parent=None, rulesmd_value=None):
        super().__init__(parent)
        self.setAutoFillBackground(False)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self._rulesmd_value = rulesmd_value
        self._model = None
        self._battle_data = None
        self._selected_player_key = None
        self._view_mode = 'build_loss'
        self._battle_name = ''
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        toolbar = QVBoxLayout()
        toolbar.setContentsMargins(0, 0, 0, 0)
        title_box = QVBoxLayout()
        title_box.setSpacing(1)
        self._title_label = QLabel('对局时间线')
        self._title_label.setFont(QFont('Microsoft YaHei', 16, QFont.Bold))
        self._title_label.setStyleSheet('color: #f1f3f8;')
        self.subtitle = QLabel('')
        self.subtitle.setStyleSheet("color: #8f96a8; font: 9pt 'Microsoft YaHei';")
        title_box.addWidget(self._title_label)
        title_box.addWidget(self.subtitle)
        toolbar.addLayout(title_box)

        controls = WrappingLayout(spacing=10)

        self._player_label = QLabel('查看玩家')
        self._player_label.setStyleSheet("color: #c7ccda; font: 10pt 'Microsoft YaHei';")
        controls.addWidget(self._player_label)
        self.player_combo = QComboBox()
        self.player_combo.setMinimumWidth(190)
        self.player_combo.setFixedHeight(34)
        self.player_combo.setToolTip('选择要显示的玩家时间线')
        self.player_combo.currentIndexChanged.connect(self._on_player_changed)
        controls.addWidget(self.player_combo)

        self._view_label = QLabel('时间线')
        self._view_label.setStyleSheet("color: #c7ccda; font: 10pt 'Microsoft YaHei';")
        controls.addWidget(self._view_label)
        self.view_combo = QComboBox()
        self.view_combo.setMinimumWidth(140)
        self.view_combo.setFixedHeight(34)
        self.view_combo.addItem('建造/损失', 'build_loss')
        self.view_combo.addItem('击杀', 'kills')
        self.view_combo.setToolTip('选择时间线内容')
        self.view_combo.currentIndexChanged.connect(self._on_view_changed)
        controls.addWidget(self.view_combo)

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
            controls.addWidget(button)
        controls.addWidget(self.zoom_label)
        toolbar.addLayout(controls)
        self._timeline_toolbar = controls
        root.addLayout(toolbar)

        self.canvas = TimelineCanvas(icon_provider)
        self.scroll = TimelineScrollArea(self.canvas)
        root.addWidget(self.scroll, 1)

        self.zoom_out_btn.clicked.connect(lambda: self.canvas.set_zoom(self.canvas.zoom() / 1.2))
        self.zoom_in_btn.clicked.connect(lambda: self.canvas.set_zoom(self.canvas.zoom() * 1.2))
        self.fit_btn.clicked.connect(self.scroll.fit_width)
        self.canvas.zoom_changed.connect(self._on_zoom_changed)

        self.setStyleSheet("""
            BattleTimelinePage { background: transparent; }
            QScrollArea { background: transparent; border: none; }
            QScrollArea > QWidget > QWidget { background: transparent; }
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
        self._battle_name = battle_name
        self._view_mode = 'build_loss'
        self.view_combo.blockSignals(True)
        self.view_combo.setCurrentIndex(0)
        self.view_combo.blockSignals(False)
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
        self._model = build_timeline_model(
            data, self._selected_player_key, self._view_mode, self._rulesmd_value
        )
        self.canvas.set_model(self._model)
        self.scroll.horizontalScrollBar().setValue(0)
        self.scroll.center_on_axis()
        if not self._model:
            self.subtitle.setText(battle_name)
            return
        duration = (self._model['end_time'] - self._model['start_time']) / GAME_FPS
        duration_text = TimelineCanvas._format_time(duration)
        prefix = f'{battle_name}  ·  ' if battle_name else ''
        self.subtitle.setText(
            f"{prefix}{duration_text}  ·  {self._visible_event_count()} 个事件"
        )

    def _on_player_changed(self, index):
        if index < 0 or self._battle_data is None:
            return
        self._selected_player_key = self.player_combo.itemData(index)
        self._model = build_timeline_model(
            self._battle_data, self._selected_player_key, self._view_mode, self._rulesmd_value
        )
        self.canvas.set_model(self._model)
        self.scroll.horizontalScrollBar().setValue(0)
        self.scroll.center_on_axis()
        if self._model:
            duration = (self._model['end_time'] - self._model['start_time']) / GAME_FPS
            self.subtitle.setText(
                f'{self.player_combo.currentText()}  ·  '
                f'{TimelineCanvas._format_time(duration)}  ·  '
                f'{self._view_summary()}'
            )

    def _on_view_changed(self, index):
        if index < 0 or self._battle_data is None:
            return
        self._view_mode = self.view_combo.itemData(index) or 'build_loss'
        self._model = build_timeline_model(
            self._battle_data, self._selected_player_key, self._view_mode, self._rulesmd_value
        )
        self.canvas.set_model(self._model)
        self.scroll.horizontalScrollBar().setValue(0)
        self.scroll.center_on_axis()
        if self._model:
            duration = (self._model['end_time'] - self._model['start_time']) / GAME_FPS
            visible_kinds = {
                'build_loss': {'build', 'loss'},
                'kills': {'kill'},
            }.get(self._view_mode, set())
            event_count = sum(1 for event in self._model['events']
                              if event.get('kind') in visible_kinds)
            suffix = (f'{event_count} 个事件' if visible_kinds
                      else ('经济条形图' if self._view_mode == 'economy' else '分数条形图'))
            self.subtitle.setText(
                f'{self.player_combo.currentText()}  ·  '
                f'{TimelineCanvas._format_time(duration)}  ·  {suffix}'
            )

    def _on_zoom_changed(self, value):
        self.zoom_label.setText(f'{value}%')
        if not self._model:
            return
        duration = (self._model['end_time'] - self._model['start_time']) / GAME_FPS
        prefix = f'{self._battle_name}  ·  ' if self._battle_name else ''
        self.subtitle.setText(
            f'{prefix}{TimelineCanvas._format_time(duration)}  ·  '
            f'{self._view_summary()}'
        )

    def _view_summary(self):
        if self._view_mode == 'economy':
            return '经济条形图'
        if self._view_mode == 'score':
            return '分数条形图'
        return f'{self._visible_event_count()} 个事件'

    def _visible_event_count(self):
        if not self._model:
            return 0
        visible_kinds = {
            'build_loss': {'build', 'loss'},
            'kills': {'kill'},
        }.get(self._view_mode, set())
        return sum(
            1 for event in self._model.get('events', [])
            if event.get('kind') in visible_kinds
        )
