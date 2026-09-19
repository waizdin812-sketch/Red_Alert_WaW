"""Build the first runnable Southern Cross mission variants from a valid FA2 map container."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'maps/jueying_test.yrm'
AI_SRC = ROOT / 'maps/c1a01md.map'
OUT = ROOT / 'maps'

def replace_section(text, name, body):
    pattern = rf'(?ms)^\[{re.escape(name)}\]\r?\n.*?(?=^\[|\Z)'
    replacement = f'[{name}]\n{body.rstrip()}\n\n'
    if re.search(pattern, text):
        return re.sub(pattern, replacement, text, count=1)
    return text.rstrip() + '\n\n' + replacement

def sections(text):
    return {m.group(1): m.group(0).rstrip() for m in re.finditer(
        r'(?ms)^\[([^\]]+)\]\r?\n.*?(?=^\[|\Z)', text)}

def add_reference_ai(text):
    """Import the official mission's production schema and its referenced records."""
    source = sections(AI_SRC.read_text(encoding='latin1'))
    current = sections(text)
    wanted = {'TaskForces', 'TeamTypes', 'AITriggerTypes', 'AITriggerTypesEnable'}
    queue = list(wanted)
    while queue:
        name = queue.pop()
        if name not in source or name in current:
            continue
        body = source[name]
        current[name] = body
        # IDs in TeamTypes point to script/task-force sections. Pull only
        # referenced opaque records, keeping the map's own terrain untouched.
        for ref in re.findall(r'(?m)^(?:\d+|[0-9A-Fa-f-]+)=([^,\r\n]+)', body):
            ref = ref.strip()
            if ref in source and ref not in current:
                queue.append(ref)
    # Replace the four top-level production tables and append dependencies.
    for name in wanted:
        if name in source:
            text = replace_section(text, name, source[name].split('\n', 1)[1])
    current_text = sections(text)
    for name, body in current.items():
        if name in wanted or name in sections(text) or name in ('Map', 'IsoMapPack5'):
            continue
        text += '\n' + body + '\n'
    return text

def base(single=False):
    text = SRC.read_text(encoding='latin1')
    text = re.sub(r'^; Map created.*$', '; Map created for Southern Cross campaign', text, count=1, flags=re.M)
    header = '''StartX=10
StartY=10
Width=114
Height=70
NumberStartingPoints=2
NumCoopHumanStartSpots=2
Waypoint1=18,55
Waypoint2=28,55
Waypoint3=56,42
Waypoint4=65,42
Waypoint5=92,28
Waypoint6=98,30
Waypoint7=104,18
Waypoint8=108,20'''
    text = replace_section(text, 'Header', header)
    mode_name = 'single' if single else 'coop'
    basic = '''Name=southern-cross-{mode_name}
Percent=0
GameMode=standard
HomeCell=6270
InitTime=10000
Official=no
EndOfGame=yes
FreeRadar=no
MaxPlayer=2
MinPlayer=2
SkipScore=no
TrainCrate=no
TruckCrate=no
OneTimeOnly=no
CarryOverCap=0
NewINIFormat=4
MultiplayerOnly=no
IceGrowthEnabled=no
VeinGrowthEnabled=no
TiberiumGrowthEnabled=yes
IgnoreGlobalAITriggers=no
TiberiumDeathToVisceroid=yes
IsCoopMission=yes
AllyHouse0=12,0,1
AllyHouse1=28,0,1
EnemyHouse0=9,2,3
EnemyHouse1=10,2,3
EnemyHouse2=11,2,3
HumanPlayersOnly=no'''.format(mode_name=mode_name)
    text = replace_section(text, 'Basic', basic)
    vars_body = '''0=ThirdLineHeld,0
1=SignalRecovered,0
2=HighGroundHeld,0
3=WeatherCrossfire,0
4=YuriBaseDestroyed,0'''
    text = replace_section(text, 'VariableNames', vars_body)
    houses = '''0=Americans
1=Alliance
2=Australasia
3=British
4=Brasil
5=Laplata
6=YuriCountry
7=YuriGuard
8=YuriMoon
9=Neutral
10=Special'''
    text = replace_section(text, 'Houses', houses)
    text = replace_section(text, 'Americans', f'''IQ=5
Edge=South
Color=Gold
Allies=Australasia,Americans
Country=Americans
Credits=10000
NodeCount=0
TechLevel=10
PercentBuilt=100
PlayerControl={'yes' if single else 'no'}''')
    text = replace_section(text, 'Australasia', '''IQ=5
Edge=South
Color=DarkSky
Allies=Australasia,Americans
Country=Australasia
Credits=10000
NodeCount=0
TechLevel=10
PercentBuilt=100
PlayerControl=no''')
    for house in ('British', 'Brasil', 'Laplata'):
        text = replace_section(text, house, f'''IQ=5\nEdge=South\nColor=Gold\nAllies={house}\nCountry={house}\nCredits=0\nNodeCount=0\nTechLevel=10\nPercentBuilt=100\nPlayerControl=no''')
    for house in ('YuriCountry', 'YuriGuard', 'YuriMoon'):
        text = replace_section(text, house, f'''IQ=5\nEdge=North\nColor=Purple\nAllies={house}\nCountry={house}\nCredits=30000\nNodeCount=0\nTechLevel=10\nPercentBuilt=100\nPlayerControl=no''')
    # Retain the known-good map's packed terrain and object syntax. Replace its
    # old trigger chain with five readable, ordered mission phases.
    triggers = '''SC0001=Americans,<none>,Hold the Third Line,0,1,1,1,0
SC0002=Americans,SC0001,Recover Survivors and Signal,0,1,1,1,0
SC0003=Americans,SC0002,Seize the High Ground,0,1,1,1,0
SC0004=Americans,SC0003,Activate the Crossfire,0,1,1,1,0
SC0005=Americans,SC0004,Destroy the Yuri Base,0,1,1,1,0'''
    events = '''SC0001=1,8,0,0
SC0002=1,13,0,600
SC0003=1,13,0,1200
SC0004=1,13,0,1800
SC0005=1,13,0,2400'''
    actions = '''SC0001=2,21,6,SC_BRIEF_1,0,0,0,0,A,14,0,6270,0,0,0,0,A
SC0002=2,21,6,SC_BRIEF_2,0,0,0,0,A,14,0,6330,0,0,0,0,A
SC0003=2,21,6,SC_BRIEF_3,0,0,0,0,A,14,0,4850,0,0,0,0,A
SC0004=2,21,6,SC_BRIEF_4,0,0,0,0,A,14,0,3820,0,0,0,0,A
SC0005=2,21,6,SC_BRIEF_5,0,0,0,0,A,11,0,0,0,0,0,0,A'''
    tags = '''SC1001=0,0 Hold the Third Line,SC0001
SC1002=0,0 Recover Survivors and Signal,SC0002
SC1003=0,0 Seize the High Ground,SC0003
SC1004=0,0 Activate the Crossfire,SC0004
SC1005=0,0 Destroy the Yuri Base,SC0005'''
    text = replace_section(text, 'Triggers', triggers)
    text = replace_section(text, 'Events', events)
    text = replace_section(text, 'Actions', actions)
    text = replace_section(text, 'Tags', tags)
    text = add_reference_ai(text)
    # Explicit briefing labels are resolved by the mission's CSF; the trigger
    # chain remains valid if a language pack has no custom text yet.
    return text

def main():
    for name, single in (('southern_cross_coop.map', False), ('southern_cross_single.map', True)):
        # The source map contains a few editor mojibake characters outside
        # ANSI; discard those comments while preserving all packed map bytes.
        data = base(single)
        if single:
            # The solo mirror keeps the same mission chain but folds every
            # allied controllable object into the first player's house.
            data = re.sub(r'(?m)^(\d+=)(?:Australasia|British|Brasil|Laplata),', r'\1Americans,', data)
        OUT.joinpath(name).write_bytes(data.encode('latin1', errors='ignore'))
    print('wrote southern_cross_coop.map and southern_cross_single.map')

if __name__ == '__main__':
    main()


