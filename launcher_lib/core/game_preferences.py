"""Game-local preferences; preserve unrelated INI bytes and comments."""
from pathlib import Path
import os
import re
import tempfile

COMMANDS = dict(CenterView='视图居中', Options='游戏选项', CenterOnRadarEvent='定位雷达事件',
    ToggleAlliance='结盟', PlaceBeacon='放置信标', AllToCheer='全体欢呼', DeployObject='部署单位',
    InfantryTab='步兵建造栏', Follow='跟随目标', GuardObject='警戒', CenterBase='定位基地',
    ToggleRepair='维修模式', ToggleSell='出售模式', PreviousObject='上一个单位', NextObject='下一个单位',
    CombatantSelect='选择作战单位', StructureTab='建筑建造栏', UnitTab='载具建造栏', StopObject='停止',
    TypeSelect='选择同类型单位', HealthNav='按生命值选择', DefenseTab='防御建造栏', ScatterObject='分散',
    VeterancyNav='按等级选择', PlanningMode='路径规划模式', SidebarUp='建造栏向上滚动',
    SidebarDown='建造栏向下滚动', Delete='删除路径点', ScreenCapture='截图')


def command_name(key):
    normalized = key.lower()
    for prefix, label in [('TeamSelect_', '选择编队'), ('TeamAddSelect_', '追加选择编队'),
                          ('TeamCreate_', '创建编队'), ('TeamCenter_', '定位编队'),
                          ('SetView', '设置书签'), ('View', '跳转书签'), ('Taunt_', '嘲讽语音')]:
        if normalized.startswith(prefix.lower()) and key[len(prefix):].isdigit():
            return label + ' ' + key[len(prefix):]
    return next((label for name, label in COMMANDS.items() if name.lower() == normalized),
                '扩展命令（' + key + '）')


KEY_NAMES = {8:'退格',9:'Tab',12:'小键盘 5（清除）',13:'Enter',19:'暂停',20:'Caps Lock',
    27:'Esc',32:'空格',33:'Page Up',34:'Page Down',35:'End',36:'Home',37:'←',38:'↑',39:'→',40:'↓',
    45:'Insert',46:'Delete',106:'小键盘 *',107:'小键盘 +',109:'小键盘 -',110:'小键盘 .',111:'小键盘 /',
    186:';',187:'=',188:',',189:'-',190:'.',191:'/',192:'反引号',219:'[',220:'反斜杠',221:']',222:"'"}


def hotkey_name(code):
    code = int(code)
    if not code:
        return '未设置'
    vk = code & 255
    base = KEY_NAMES.get(vk)
    if base is None:
        base = (chr(vk) if 48 <= vk <= 57 or 65 <= vk <= 90 else '小键盘 ' + str(vk-96) if 96 <= vk <= 105
                else 'F' + str(vk-111) if 112 <= vk <= 135 else '未知按键 ' + str(vk))
    return ''.join(label + '+' for mask, label in [(512,'Ctrl'),(1024,'Alt'),(256,'Shift')] if code & mask) + base


def _lines(path):
    path = Path(path)
    return path.read_bytes().splitlines(keepends=True) if path.exists() else []


def read_section(path, section):
    result, active = {}, False
    for index, raw in enumerate(_lines(path)):
        if index == 0:
            raw = raw.removeprefix(b'\xef\xbb\xbf')
        line = raw.decode('latin1').strip()
        if line.startswith('['):
            active = line.split(']',1)[0][1:].lower() == section.lower()
        elif active and '=' in line and not line.startswith((';','#')):
            key, value = line.split('=',1)
            result[key.strip()] = re.split('[;#]',value,1)[0].strip()
    return result


def write_setting(path, section, key, value):
    path = Path(path)
    lines = _lines(path)
    newline = b'\r\n' if any(x.endswith(b'\r\n') for x in lines) else b'\n'
    active, found, replaced, insert = False, False, False, len(lines)
    for i, raw in enumerate(lines):
        stripped = (raw.removeprefix(b'\xef\xbb\xbf') if i == 0 else raw).strip()
        if stripped.startswith(b'['):
            if active:
                insert = i
                break
            active = stripped.split(b']', 1)[0][1:].lower() == section.encode().lower()
            found |= active
        elif active and b'=' in raw and not stripped.startswith((b';', b'#')):
            before, after = raw.split(b'=', 1)
            if before.strip().lower() == key.encode().lower():
                match = re.match(rb'(\s*)[^;#\r\n]*?(\s*(?:[;#].*)?)(\r?\n)?$', after)
                lines[i] = before + b'=' + match[1] + str(value).encode('ascii') + match[2] + (match[3] or b'')
                replaced = True
                break
    if not replaced:
        if not found:
            if lines and not lines[-1].endswith(b'\n'):
                lines[-1] += newline
            lines.append(b'[' + section.encode() + b']' + newline)
            insert = len(lines)
        elif insert and not lines[insert-1].endswith(b'\n'):
            lines[insert-1] += newline
        lines.insert(insert, key.encode() + b'=' + str(value).encode('ascii') + newline)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        # Replace only after the complete new file is written successfully.
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=path.name + '.',
                                         suffix='.tmp', delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(b''.join(lines))
            stream.flush()
            os.fsync(stream.fileno())
        if path.exists():
            os.chmod(temporary, path.stat().st_mode & 0o777)
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
