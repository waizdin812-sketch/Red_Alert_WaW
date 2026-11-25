"""Compare the contents of one native SYNC with its matching RE hook snapshot."""
import argparse
from collections import Counter
from datetime import datetime, timedelta
import json
from pathlib import Path
import re
if __package__:
    from .decode_history import expanded_path, history_records, open_debug, parse_frame, unpack_runs
else:
    from decode_history import expanded_path, history_records, open_debug, parse_frame, unpack_runs

UNIT_GROUPS = {'Infantry': 'Infantry CRCs', 'Units': 'Unit CRCs',
               'Buildings': 'Building CRCs', 'Aircraft': 'Aircraft CRCs'}
SETTINGS = {'Average FPS': 'AverageFPS', 'Max MaxAhead': 'MaxAhead',
            'Latency setting': 'Latency', 'Game speed setting': 'GameSpeed',
            'FrameSendRate': 'FrameSendRate'}
PLAYER_FIELDS = ('IsHuman', 'Color', 'ID', 'HouseType', 'Edge', 'Startallies',
                 'Startspot', 'Visionary', 'MapIsClear')
EVENT_FIELDS = ('Type', 'Frame', 'ID', 'CRC', 'CommandCount', 'Delay')
PEER_FIELDS = {'Address': 'Address', 'Max avg round trip': 'MaxAvgRoundTrip',
               'Max round trip': 'MaxRoundTrip', 'Resends': 'Resends', 'Frame sync stalls': 'FrameSyncStalls',
               'Command cound stalls': 'CommandCountStalls', 'Lost': 'Lost', 'Percent lost': 'PercentLost'}


def empty_state():
    return {'frame': None, 'crc': {}, 'layers': {}, 'ring': {}, 'random': None,
            'settings': {}, 'players': {}, 'units': {}, 'event': {}, 'version': {},
            'network': {'local': [], 'peers': []}}


def fields(line, sep):
    return dict(re.findall(r'(\w+)' + re.escape(sep) + r'([^\s]+)', line))


def native(path):
    state = empty_state()
    group = layer = unit_group = None
    reading_event = False
    # Player names in this writer contain the low bytes of UTF-16 code units.
    # splitlines() would also split on several valid bytes inside these names.
    for line in Path(path).read_bytes().decode('latin1').split('\n'):
        line = line.rstrip('\r')
        if match := re.fullmatch(r'Frames:\s*(\d+)', line):
            state['frame'] = int(match[1])
        elif match := re.fullmatch(r'CRC\[(\d+)\]=([\da-fA-F]+)', line):
            state['ring'][int(match[1])] = int(match[2], 16)
        elif match := re.fullmatch(r'\s*Random Number:\s*(-?\d+)', line):
            state['random'] = int(match[1]) & 0xffffffff
        elif match := re.fullmatch(r'\*+\s*([^*]+?)\s*\*+', line):
            group = match[1]
            state['crc'][group] = {}
            layer = unit_group = None
            reading_event = False
        elif group and (match := re.fullmatch(r'\s*(\d+)\s+([\da-fA-F]+)\s*', line)):
            state['crc'][group][int(match[1])] = int(match[2], 16)
        elif match := re.fullmatch(r'>>>> (MAP LAYER (\d+)|LOGIC LAYER) <<<<', line):
            layer = 'MapLayer' + match[2] if match[2] else 'LogicLayer'
            state['layers'][layer] = {}
        elif layer and (match := re.fullmatch(r'Object (\d+):\s*([\da-fA-F]+)\s+(.*?)Owner: (.*)', line)):
            row = {'coord': int(match[2], 16), 'owner': match[4]}
            if detail := re.fullmatch(r'(\w+)\s+\(Type:(-?\d+)(?:\((.*?)\))?\)\s*', match[3]):
                row.update(kind=detail[1], type_index=detail[2])
                if detail[3] is not None:
                    row['type'] = detail[3]
            state['layers'][layer][int(match[1])] = row
        elif match := re.fullmatch(r'-+ (.*?) \((-?\d+)\) (Infantry|Units|Buildings|Aircraft) -+', line):
            unit_group = (int(match[2]), match[3])
            state['units'][unit_group] = []
        elif unit_group and line.startswith('COORD:'):
            state['units'][unit_group].append(fields(line, ':'))
        elif match := re.fullmatch(r'(.*?): IsHuman:.*', line):
            values = fields(line[line.index(': IsHuman:') + 2:], ':')
            state['players'][int(values['ID'])] = {'name': match[1], **values}
        elif line == 'Offending event:':
            reading_event = True
        elif reading_event and (match := re.fullmatch(r'(\w+):\s+(\S+)', line)):
            if match[1] in EVENT_FIELDS:
                val = int(match[2], 16 if match[1] in ('CRC', 'ID') else 10)
                state['event'][match[1]] = val-2**32 if match[1]=='ID' and val>=2**31 else val
        elif match := re.fullmatch(r'(Version|Short Version): (.*)', line):
            state['version'][match[1]] = match[2]
        elif match := re.fullmatch(r'Release Build: (\d+) by (.*?) - (.*)', line):
            state['version'].update(build=int(match[1]), author=match[2], time=match[3])
        elif match := re.fullmatch(r'CPU (.*?), MMX (.*?), Vendor: (.*?)\s*', line):
            state['version'].update(cpu=match[1], mmx=match[2] == 'Yes', vendor=match[3])
        else:
            key, _, value = line.partition(': ')
            if key in SETTINGS:
                state['settings'][SETTINGS[key]] = int(value)
            elif key == 'Local address':
                state['network']['local'].append(value)
            elif key == 'Name':
                state['network']['peers'].append({'peer': value})
            elif key in PEER_FIELDS and state['network']['peers']:
                state['network']['peers'][-1][PEER_FIELDS[key]] = value
    if (len(state['crc']) != 43 or len(state['layers']) != 6 or
            len(state['ring']) != 256 or state['random'] is None or state['frame'] is None):
        raise ValueError('incomplete or different native report format')
    return state


def captured(path, frame):
    state = None
    event = {}
    reason = None
    members, units = {}, {}
    with open_debug(path,encoding='utf8', errors='replace') as stream:
        for line in stream:
            if line.startswith('[Fuck_RE] HISTORY_BEGIN '):
                reason = fields(line, '=').get('reason')
                event = {}
            elif line.startswith('[Fuck_RE] OffendingEvent Type='):
                values = fields(line, '=')
                event = {k: int(values[k], 16 if k == 'CRC' else 10) for k in EVENT_FIELDS}
            elif line.startswith('[Fuck_RE] TRIGGER_SNAPSHOT '):
                header = fields(line, '=')
                if int(header['number']) == frame and reason and reason.startswith('SYNC'):
                    if int(header['issues']):
                        raise ValueError('incomplete trigger capture')
                    state = empty_state()
                    state.update(frame=frame, event=event)
                    members, units = {}, {}
                else:
                    state = None
            elif state is None:
                continue
            elif line.startswith('[Fuck_RE] TRIGGER_END'):
                if len(members) != 55 or fields(line, '=').get('missing_cumulative_crc') != '0':
                    raise ValueError('incomplete archived membership or checksums')
                for owner in state['players']:
                    for kind, group in UNIT_GROUPS.items():
                        rows = []
                        for address in members[group]:
                            obj = units.get(address)
                            if obj and obj.get('owner_index') == str(owner):
                                rows.append(unit_row(kind, obj))
                        state['units'][owner, kind] = rows
                return state
            elif match := re.match(r'\[Fuck_RE\] members group="([^"]+)" count=(\d+) addresses=(.*)', line):
                name = match[1]
                members[name] = [int(a, 16) for a in match[3].strip().split(',') if a]
                if len(members[name]) != int(match[2]):
                    raise ValueError('incomplete member list: ' + name)
                if name.startswith(('MapLayer', 'LogicLayer')):
                    state['layers'][name] = {}
                elif name.endswith('CRCs') or name == "Bullet Type's":
                    state['crc'][name] = {}
            elif match := re.match(r'\[Fuck_RE\] native_crc group="([^"]+)" index=(\d+) (?:value=([0-9a-f]+)|status=unavailable)', line):
                state['crc'][match[1]][int(match[2])] = int(match[3], 16) if match[3] else None
            elif line.startswith('[Fuck_RE] layer='):
                values = fields(line, '=')
                owner = values.get('owner_country', 'unavailable')
                if values['layer'] == 'LogicLayer':
                    owner = re.sub(r'\(\d+\)$', '', owner)
                row = dict(coord=int(values['coord'], 16), owner=owner,
                           kind=values.get('class'), type=values['type'],
                           type_index=values.get('type_index'))
                state['layers'][values['layer']][int(values['index'])] = row
            elif match := re.match(r'\[Fuck_RE\] CRC\[(\d+)\]=([0-9a-f]+)', line):
                state['ring'][int(match[1])] = int(match[2], 16)
            elif match := re.match(r'\[Fuck_RE\] RandomNumber=(-?\d+)', line):
                state['random'] = int(match[1]) & 0xffffffff
            elif line.startswith('[Fuck_RE] globals '):
                state['settings'] = {k: int(v) for k, v in fields(line, '=').items()}
            elif line.startswith('[Fuck_RE] local_address='):
                state['network']['local'].append(line.strip().split('=',1)[1])
            elif line.startswith('[Fuck_RE] peer='):
                name, _, stats = line.rstrip().partition(' Address=')
                state['network']['peers'].append({'peer':name.split('=',1)[1], **fields('Address='+stats,'=')})
            elif line.startswith('[Fuck_RE] snapshot ') and ' player=' in line:
                values = fields(line, '=')
                name = line.split(' player=', 1)[1].split(' IsHuman=', 1)[0]
                # Reproduce the native writer's lossy display for this comparison.
                native_name = name.encode('utf-16-le')[::2].split(b'\0', 1)[0].decode('latin1')
                state['players'][int(values['ID'])] = {
                    'name': native_name, **{k: values[k] for k in PLAYER_FIELDS}}
            elif line.startswith('[Fuck_RE] snapshot ') and ' sync_mission=' in line:
                values = fields(line, '=')
                units[int(values['object'], 16)] = values
            elif line.startswith('[Fuck_RE] Version='):
                match = re.match(r'\[Fuck_RE\] Version=(.*?) ShortVersion=(.*?) build=(\d+) author=(.*?) build_filetime=(\w+) CPU_vendor=(\S+) CPUID=\w+ MMX=(\d+)(?: CPU=(.*?))?\s*$', line)
                if not match:
                    raise ValueError('incomplete build or CPU metadata')
                moment = datetime(1601, 1, 1) + timedelta(microseconds=int(match[5], 16) // 10)
                state['version'].update({'Version': match[1], 'Short Version': match[2],
                    'build': int(match[3]), 'author': match[4], 'time': moment.strftime('%m/%d/%Y - %H:%M:%S'),
                    'cpu': match[8], 'vendor': match[6], 'mmx': match[7] == '1'})
    raise ValueError(f'no complete RE snapshot for native frame {frame}')


def unit_row(kind, obj):
    pos = ','.join(obj['pos'].split(',')[:2])
    if kind == 'Buildings':
        pos = obj['COORD'].partition('(')[2].rstrip(')')
    row = {'COORD': pos, 'Facing': obj['facing256'], 'Mission': obj['sync_mission'],
           'Type': obj['type_index'] + '(' + obj['type'] + ')', 'TarCom': obj['TarCom']}
    if kind in ('Units', 'Infantry'):
        row['NavCom'] = obj['NavCom']
    if kind == 'Units':
        row.update(Facing2=obj['turret256'], **{k: obj[k] for k in ('TrkNum', 'TrkInd', 'SpdAcc')})
    if kind == 'Infantry':
        row['Speed'] = obj['Speed']
    return row


def compact_trigger(path, frame, layout):
    # Extract only the independent key at this trigger, even in large logs.
    selected = False
    reason = None
    with open_debug(path,'rb') as stream:
        for line in stream:
            if line.startswith(b'[Fuck_RE] HISTORY_BEGIN '):
                reason = fields(line.decode(), '=').get('reason')
            elif line.startswith(b'[Fuck_RE] TRIGGER_SNAPSHOT '):
                hdr = fields(line.decode(), '=')
                selected = reason=='SYNC-MPDEBUG' and int(hdr['number'])==frame
                if selected:
                    if int(hdr['issues']):
                        raise ValueError('incomplete MPDEBUG trigger capture')
                    packed = bytearray()
            elif selected and line.startswith(b'[Fuck_RE] DATA '):
                packed.extend(bytes.fromhex(line[len(b'[Fuck_RE] DATA '):].decode()))
            elif selected:
                if len(packed)!=int(hdr['packed']):
                    raise ValueError('incomplete MPDEBUG trigger data')
                return parse_frame(unpack_runs(packed,b'',int(hdr['raw'])),layout)
    raise ValueError('MPDEBUG trigger not found')


def compact_lines(slot, class_names):
    players = {p['id']:p for p in slot['players']}
    for p in players.values():
        yield (f"{p['name']}: IsHuman:{int(p['human'])} Color:{p['color']} "
               f"ID:{p['id']} HouseType:{p['house_type']}")
    # The native per-House loop uses the last valid player ID as an exclusive bound.
    for name, heading in [('Infantry','Infantry'), ('Unit','Units'), ('Aircraft','Aircraft'), ('Building','Buildings')]:
        for owner in range(next(reversed(players),0)):
            if owner not in players:
                continue
            yield f"-------------------- {players[owner]['name']} {heading} -------------------"
            for r in slot['groups'][name]:
                if r['owner']!=owner:
                    continue
                row = [f"COORD:{int(r['coord'],16):x}", f"Facing:{r['facing']}"]
                if name=='Unit':
                    row.append(f"Facing2:{r['turret_facing']}")
                row.extend([f"Mission:{r['mission']}", f"Type:{r['type_index']}({r['type']})",
                            f"Tgt:{r['target']}({r['target_index']})"])
                if name=='Infantry':
                    row.append(f"Speed:{r['speed']}")
                if name!='Building':
                    row.append(f"NavCom:{r['navigation']}({r['navigation_index']})")
                if name=='Unit':
                    row.extend([f"TrkNum:{r['track_number']}", f"TrkInd:{r['track_index']}", f"SpdAc:{r['speed_accum']}"])
                yield ' '.join(row)
    for group in [*(f'MapLayer{i}' for i in range(5)), 'LogicLayer']:
        title = 'LOGIC LAYER' if group=='LogicLayer' else 'MAP LAYER '+group[-1]
        yield f'>>>> {title} <<<<'
        for i,r in enumerate(slot['groups'][group]):
            kind = class_names[r['rtti']]
            typ = '0' if r['rtti'] in (19,43) else f"{r['type_index']}({r['type']})"
            owner = 'None' if r['owner']==-1 else players[r['owner']]['name']
            yield f"Object {i}: {int(r['coord'],16):x} {kind} (Type:{typ}) Owner: {owner}"
    yield f"Random Number:{slot['random_number']}"


def compare_compact(debug, sync, text, *, trigger=None, historical=None, quiet=False):
    def integer(label):
        return int(re.search(r'^'+label+r': *(\d+) *$',text,re.M)[1])
    frame,number,index = (integer(k) for k in ('Frames','Frame','Slot'))
    layout = json.loads(Path(__file__).with_name('layout.json').read_text())
    data = trigger if trigger is not None else compact_trigger(debug,frame,layout)
    if data['frame']!=frame:raise ValueError('wrong trigger frame')
    slot = historical if historical is not None else data['mpdebug_slot']
    if not slot or not slot['present'] or slot['frame']!=number or slot['index']!=index:
        raise ValueError('wrong or unavailable compact slot')
    ring = re.findall(r'^CRC\[(\d+)\]=([0-9a-fA-F]+)( *\*+)? *$',text,re.M)
    if (len(ring)!=256 or [int(i) for i,_,star in ring if star]!=[index] or
            any(data['native_globals']['crc_history'][int(i)]!=int(value,16) for i,value,_ in ring)):
        raise ValueError('MPDEBUG CRC history mismatch')
    body = text.split('CRC[255]=',1)[1].split('\n',1)[1].split('Offending event:',1)[0]
    native_rows = [' '.join(line.split()) for line in body.split('\n') if line.strip()]
    rows = list(compact_lines(slot,layout['class_names']))
    if native_rows!=rows:
        for i,(left,right) in enumerate(zip(native_rows,rows)):
            if left!=right:
                print('First compact difference at row',i,repr(left),repr(right))
                break
        print('Native and archive row counts',len(native_rows),len(rows))
        return False
    if not quiet:
        print('Frame',frame,'MPDEBUG slot',index,'historical frame',number,'compared',len(rows),'report rows and 256 CRC slots')
    return True


def compare_window(debug, directory):
    paths=sorted(Path(directory).glob('SYNC?_[0-9][0-9][0-9].TXT'))
    if not paths:raise ValueError('no native MPDEBUG slot files')
    reports={}
    trigger_frames=set()
    for path in paths:
        text=path.read_bytes().decode('latin1').replace('\r','')
        number=int(re.search(r'^Frame: (\d+)$',text,re.M)[1])
        trigger_frames.add(int(re.search(r'^Frames: (\d+)$',text,re.M)[1]))
        if number in reports:raise ValueError('duplicate history frame; select one client')
        reports[number]=(path,text)
    if len(trigger_frames)!=1:raise ValueError('select one native export')
    layout=json.loads(Path(__file__).with_name('layout.json').read_text())
    trigger_frame=trigger_frames.pop()
    trigger=compact_trigger(debug,trigger_frame,layout)
    pending=set(reports)
    eligible=False
    for kind,record in history_records(debug,layout):
        if kind=='begin':
            values=fields(record,'=')
            eligible=int(values['trigger']) in (trigger_frame-1,trigger_frame) and values['reason'].startswith('SYNC')
        if not eligible or kind!='frame' or record['frame'] not in pending:continue
        number=record['frame']
        slot=record.get('mpdebug_slot')
        if record['issues'] or not slot:raise ValueError(f'incomplete ordinary frame {number}')
        path,text=reports[number]
        if not compare_compact(debug,path,text,trigger=trigger,historical=slot,quiet=True):return False
        pending.remove(number)
        if not pending:break
    if pending:raise ValueError(f'missing ordinary frames {sorted(pending)}')
    print('Verified',len(reports),'ordinary historical frames',min(reports),'through',max(reports),'against native MPDEBUG files')
    return True


def compare(debug, sync):
    text = Path(sync).read_bytes().decode('latin1').replace('\r','')
    if re.search(r'^Slot: *\d+ *$',text,re.M):
        return compare_compact(debug,sync,text)
    expected = native(sync)
    actual = captured(debug, expected['frame'])
    differences = []
    for field in ('frame', 'random'):
        if expected[field]!=actual[field]:
            differences.append((field, expected[field], actual[field]))
    for field in ('ring', 'settings', 'version', 'event', 'players', 'units', 'network'):
        for key in expected[field].keys() | actual[field].keys():
            left = expected[field].get(key)
            right = actual[field].get(key)
            if left != right:
                differences.append((field, key, str(left)[:240], str(right)[:240]))
    for field in ('crc', 'layers'):
        for group in expected[field].keys() | actual[field].keys():
            left = expected[field].get(group)
            right = actual[field].get(group)
            if left is None or right is None:
                differences.append((group, 'missing section'))
                continue
            for i in left.keys() | right.keys():
                a, b = left.get(i), right.get(i)
                if field == 'layers' and a and b:
                    # The native logic section omits the class for some RTTIs.
                    b = {k: b[k] for k in a}
                if a != b:
                    differences.append((group, i, a, b))
    print('Frame', expected['frame'], 'compared', sum(map(len, expected['crc'].values())),
          'object CRCs in', len(expected['crc']), 'sections,', sum(map(len, expected['layers'].values())),
          'layer entries,', len(expected['players']), 'players and', sum(map(len, expected['units'].values())),
          'unit/building detail rows')
    if differences:
        print('Mismatches:', dict(Counter(d[0] for d in differences)))
        for item in differences[:15]:
            print(*item)
    return not differences


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('debug', type=Path)
    source=parser.add_mutually_exclusive_group(required=True)
    source.add_argument('sync', type=Path, nargs='?')
    source.add_argument('--history-slots', type=Path, metavar='DIR', help='compare ordinary archived frames with a directory of native slot reports from one client')
    args = parser.parse_args()
    with expanded_path(args.debug) as path:
        ok=compare_window(path,args.history_slots) if args.history_slots else compare(path,args.sync)
    raise SystemExit(0 if ok else 1)
