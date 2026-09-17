"""Read-only AI trigger inspection; IDs are normalized, source values preserved.

Format references: ModEnc AITriggerTypes and ScriptTypes/ScriptActions;
Phobos/YRpp/AITriggerTypeClass.h (operand precedes operator in comparator).
The legacy YRpp condition enum reverses the names of conditions 0 and 1;
the INI format and game data use 0=enemy, 1=owner.
"""

from __future__ import annotations

import csv
import struct
from dataclasses import dataclass


FIELDS = ('名称', '主小队', '所属国家', '科技等级', '条件类型', '条件对象',
          '比较条件（32 字节）', '初始权重', '最小权重', '最大权重',
          '遭遇战可用', '保留字段', '阵营编号', '基地防御标记', '支援小队',
          '简单难度', '中等难度', '困难难度')
CONDITIONS = {-1: '无额外条件', 0: '敌方拥有', 1: '己方拥有', 2: '敌方低电力（黄色）',
              3: '敌方低电力（红色）', 4: '敌方资金', 5: '己方铁幕就绪',
              6: '己方超时空传送就绪', 7: '中立方拥有'}
OPERATORS = {0: '<', 1: '≤', 2: '=', 3: '≥', 4: '>', 5: '≠'}
QUARRIES = {0: '取消攻击', 1: '任意敌人', 2: '建筑', 3: '矿车', 4: '步兵',
            5: '载具', 6: '工厂', 7: '基地防御建筑', 8: '基地威胁',
            9: '电厂', 10: '可驻军建筑', 11: '科技建筑'}
ACTIONS = {0: '攻击目标类别', 1: '攻击路径点', 2: '狂暴（原版废弃）', 3: '移动至路径点',
           4: '移动至单元格', 5: '区域警戒', 6: '跳转脚本行', 7: '所属玩家获胜',
           8: '卸载乘员', 9: '部署', 10: '跟随友军', 11: '切换任务', 12: '设置全局变量',
           13: '播放待机动画', 14: '进入运输工具', 15: '渗透路径点建筑', 16: '巡逻至路径点',
           17: '切换脚本', 18: '切换小队', 19: '惊慌', 20: '改变所属方',
           31: '自毁', 32: '启动风暴', 33: '结束风暴',
           34: '镜头移至小队', 35: '遮蔽地图', 36: '揭示地图', 37: '删除小队成员',
           38: '清除全局变量', 39: '设置局部变量', 40: '清除局部变量', 41: '结束惊慌',
           42: '改变朝向', 43: '等待运输工具满载', 44: '卡车卸货图像', 45: '卡车装货图像',
           46: '攻击敌方指定建筑', 47: '移动至敌方指定建筑', 48: '侦察', 49: '登记小队成功',
           50: '闪烁小队', 51: '播放动画', 52: '显示对话气泡', 53: '在敌方基地附近集结',
           54: '在友方基地重组', 55: '对小队使用铁幕', 56: '超时空传送至指定建筑',
           57: '超时空传送至目标类别', 58: '移动至友方指定建筑', 59: '攻击路径点建筑',
           60: '进入回收站', 61: '进入坦克碉堡', 62: '进入生化反应炉',
           63: '进入己方战斗碉堡', 64: '驻守中立建筑'}
TEAM_LABELS = {'name': '名称', 'house': '所属方', 'script': '行动脚本', 'taskforce': '单位编组',
               'veteranlevel': '初始老兵等级', 'priority': '优先级', 'max': '同时存在上限',
               'techlevel': '科技等级', 'group': '分组', 'autocreate': '自动创建',
               'prebuild': '预先建造', 'reinforce': '补充成员', 'recruiter': '招募现有单位',
               'aggressive': '主动攻击', 'suicide': '自杀式行动', 'isbasedefense': '基地防御',
               'avoidthreats': '规避威胁', 'areteammembersrecruitable': '成员可被其他小队招募',
               'onlytargethouseenemy': '仅针对指定敌对方', 'transportsreturnonunload': '卸载后运输工具返回'}


def parse_ai_ini(data):
    """Preserve names and raw values, including non-UTF8 legacy INI text."""
    try:
        text = data.decode('utf-8-sig')
    except UnicodeDecodeError:
        text = data.decode('gb18030', errors='replace')
    result, current = {}, None
    for line in text.splitlines():
        line = line.split(';', 1)[0].strip()
        if line.startswith('[') and line.endswith(']'):
            current = result.setdefault(line[1:-1].strip().lower(), {})
        elif current is not None and '=' in line:
            key, value = line.split('=', 1)
            current[key.strip().lower()] = value.strip()
    return result


def integer(value, default=None):
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


def enabled(value):
    return str(value).lower() in ('yes', 'true') or (integer(value, 0) != 0)


def numbered(section):
    return sorted(((int(k), v) for k, v in section.items() if k.isdigit()), key=lambda p: p[0])


@dataclass
class AITrigger:
    id: str
    raw: str
    values: list
    enable_value: str | None

    def field(self, index):
        return self.values[index] if index < len(self.values) else ''

    @property
    def name(self):
        return self.field(0) or self.id

    @property
    def active(self):
        return self.enable_value is None or enabled(self.enable_value)

    @property
    def difficulties(self):
        return ' / '.join(name for index, name in ((15, '简单'), (16, '中等'), (17, '困难'))
                          if enabled(self.field(index))) or '无'


class AITriggerModel:
    def __init__(self, ai, rules, csf):
        self.ai, self.rules, self.csf = ai, rules, csf
        flags = ai.get('aitriggertypesenable', {})
        self.triggers = [AITrigger(key, raw, [v.strip() for v in next(csv.reader([raw]))], flags.get(key))
                         for key, raw in ai.get('aitriggertypes', {}).items()]
        self._search_cache = {}

    def unit_name(self, uid):
        uid = str(uid).lower()
        info = self.rules.get(uid, {})
        key = info.get('uiname', '').lower()
        value = self.csf.get(key) or self.csf.get(key.split(':')[-1])
        if isinstance(value, dict):
            value = value.get('text')
        return str(value or info.get('name') or uid)

    def side(self, country):
        country = country.lower()
        for index, (name, members) in enumerate(self.rules.get('sides', {}).items(), 1):
            if country in [part.strip().lower() for part in members.split(',')]:
                return index
        side = self.rules.get(country, {}).get('side', '').lower()
        return next((i for i, name in enumerate(self.rules.get('sides', {}), 1) if name == side), None)

    def for_country(self, country):
        country, side = str(country).lower(), self.side(str(country))
        return [trigger for trigger in self.triggers
                if trigger.field(2).lower() == country
                or (trigger.field(2).lower() == '<all>' and integer(trigger.field(12)) in (0, side))]

    def side_mismatch(self, trigger):
        owner = trigger.field(2).lower()
        return owner != '<all>' and integer(trigger.field(12)) not in (0, self.side(owner))

    def condition(self, trigger):
        kind = integer(trigger.field(4))
        description = CONDITIONS.get(kind, '未知条件 ' + trigger.field(4))
        if kind not in (0, 1, 4, 7):
            return description
        try:
            raw = bytes.fromhex(trigger.field(6))
            if len(raw) != 32:
                raise ValueError()
            count, operator = struct.unpack_from('<iI', raw)
            comparison = f'{OPERATORS.get(operator, "未知比较符 " + str(operator))} {count}'
        except (ValueError, struct.error):
            comparison = '（比较条件格式无效）'
        unit = '' if kind == 4 else f' {self.unit_name(trigger.field(5))} [{trigger.field(5)}] 数量'
        return description + unit + ' ' + comparison

    def section(self, uid):
        return self.ai.get(str(uid).lower(), {})

    def script_step(self, value):
        fields = value.split(',')
        action = integer(fields[0])
        argument = fields[1].strip() if len(fields) > 1 else ''
        number = integer(argument)
        label = ACTIONS.get(action, f'扩展／未知动作 {fields[0]}')
        detail = '参数：' + argument
        if action in (0, 57):
            detail = QUARRIES.get(number, '未知目标类别 ' + argument)
        elif action in (46, 47, 56, 58) and number is not None and number >= 0:
            index, choice = number & 0xffff, number >> 16
            buildings = list(self.rules.get('buildingtypes', {}).values())
            target = buildings[index] if index < len(buildings) else None
            detail = (f'{self.unit_name(target)} [{target}]' if target else f'无效建筑序号 {index}')
            detail += '；' + {0: '威胁最低', 1: '威胁最高', 2: '最近', 3: '最远'}.get(choice, '未知选择方式')
        elif action == 5 and number is not None:
            detail = f'{number} × 6 秒（正常游戏速度）'
        elif action == 6:
            detail = f'跳至行号 {argument}（原始参数；标准格式行号从 1 起）'
        elif action == 8:
            detail = {0: '保留运输工具和乘员', 1: '仅保留运输工具',
                      2: '仅保留乘员', 3: '运输工具和乘员均离队'}.get(number, detail)
        elif action == 11:
            detail = {0: '休眠', 1: '攻击', 2: '移动', 5: '警戒', 6: '原地警戒',
                      11: '区域警戒', 15: '猎杀', 28: '等待'}.get(number, detail)
        elif action in (17, 18) and number is not None:
            section = 'scripttypes' if action == 17 else 'teamtypes'
            ids = list(self.ai.get(section, {}).values())
            if 0 <= number < len(ids):
                uid = ids[number]
                detail = f'{self.section(uid).get("name", uid)} [{uid}]'
        return label, detail

    def search_text(self, trigger):
        if trigger.id not in self._search_cache:
            parts = [trigger.id, trigger.raw, self.condition(trigger), trigger.difficulties]
            for team_id in (trigger.field(1), trigger.field(14)):
                team = self.section(team_id)
                parts.extend(team.values())
                force = self.section(team.get('taskforce', ''))
                parts.extend(force.values())
                for _, entry in numbered(force):
                    fields = entry.split(',')
                    if len(fields) > 1:
                        parts.append(self.unit_name(fields[1].strip()))
                script = self.section(team.get('script', ''))
                parts.extend(script.values())
                for _, entry in numbered(script):
                    parts.extend(self.script_step(entry))
            self._search_cache[trigger.id] = ' '.join(parts).lower()
        return self._search_cache[trigger.id]
