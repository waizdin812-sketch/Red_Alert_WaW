"""Original development campaign. Never recreates the deleted borrowed-terrain drafts."""
import argparse
import hashlib
import json
import random
from map_format import ROOT, read_ini, write_ini, encode_tiles, waypoint_name
from terrain import Terrain


def act(kind, value=0, mode=0, wp='A'):
    return f'{kind},{mode},{value},0,0,0,0,{wp}'


class Mission:
    def __init__(self, solo=False):
        self.solo = solo
        self.terrain = Terrain().build()
        self.rules = read_ini(ROOT / '.temp/south_cross/source_audit/rulesmd.ini')
        self.s = {name: {} for name in ('Header', 'Basic', 'Map', 'Lighting', 'Houses',
            'InfantryTypes', 'BuildingTypes', 'Infantry', 'Units', 'Structures', 'Terrain',
            'Waypoints', 'VariableNames', 'Triggers', 'Events', 'Actions', 'Tags',
            'TaskForces', 'ScriptTypes', 'TeamTypes')}
        self.flags, self.types, self.counters = {}, {}, {}
        self.gates, self.objects = [], []
        self.players = ['Australasia'] * 2 if solo else ['<Player @ A>', '<Player @ B>']
        self.enemy = 'YuriCountry' if solo else '<Player @ C>'
        self.s['Map'] = self.terrain.section()
        self.s['Header'] = dict(StartX=4, StartY=6, Width=88, Height=100,
            NumberStartingPoints=3, NumCoopHumanStartSpots=2,
            Waypoint1='97,99', Waypoint2='103,95', Waypoint3='137,145')
        self.s['Basic'] = dict(Name='Southern Cross - development ' + ('solo' if solo else 'coop'),
            NewINIFormat=4, Percent=0, Player='Australasia', MultiplayerOnly='no' if solo else 'yes',
            IsCoopMission='no' if solo else 'yes', MaxPlayer=3, MinPlayer=2, EndOfGame='yes',
            SkipScore='no', Official='no', FreeRadar='yes', TrainCrate='no', TruckCrate='no',
            OneTimeOnly='no', IgnoreGlobalAITriggers='yes', TiberiumGrowthEnabled='no', IceGrowthEnabled='no')
        self.s['Lighting'] = dict(Ambient=0.80, Red=0.91, Green=0.98, Blue=1.06, Level=0.025, Ground=0)
        for i, (house, color) in enumerate((('Australasia','DarkSky'), ('Americans','Gold'),
                                           ('YuriCountry','Purple'), ('Neutral','Grey'), ('Special','Grey'))):
            self.s['Houses'][str(i)] = house
            self.s[house] = dict(Country=house, Color=color, IQ=0, Credits=0, TechLevel=0,
                NodeCount=0, PercentBuilt=100, PlayerControl='yes' if solo and i == 0 else 'no',
                Allies='Australasia,Americans' if i < 2 else house, Edge='South' if i == 2 else 'North')
        for i, (x, y) in enumerate(((97,99), (103,95), (137,145), (76,79),
                                    (109,130), (128,119), (96,101), (72,129), (118,137))):
            self.s['Waypoints'][str(i)] = y * 1000 + x

    def uid(self, prefix):
        n = self.counters.get(prefix, 0)
        self.counters[prefix] = n + 1
        return f'{prefix}{n:05d}'

    def flag(self, name):
        if name not in self.flags:
            self.flags[name] = len(self.flags)
            self.s['VariableNames'][str(self.flags[name])] = name + ',0'
        return self.flags[name]

    def trigger(self, name, events, actions, disabled=False):
        tid, tag = self.uid('SC'), self.uid('ST')
        self.s['Triggers'][tid] = f'{self.players[0]},<none>,{name},{int(disabled)},1,1,1,0'
        self.s['Events'][tid] = str(len(events)) + ',' + ','.join(events)
        self.s['Actions'][tid] = str(len(actions)) + ',' + ','.join(actions)
        self.s['Tags'][tag] = f'0,{name},{tid}'
        return tid, tag

    def latch(self, name, event):
        return self.trigger(name, [event], [act(56, self.flag(name))])[1]

    def gate(self, name, needs, actions=()):
        needs = list(needs)
        # The engine supports two event slots, so fold larger conjunctions.
        while len(needs) > 2:
            folded = f'{name}_join_{len(needs)}'
            self.gate(folded, needs[:2])
            needs = [folded] + needs[2:]
        self.gates.append({'name': name, 'needs': needs})
        return self.trigger(name, [f'36,0,{self.flag(n)}' for n in needs],
                            [act(56, self.flag(name)), *actions])

    @staticmethod
    def message(text):
        label = 'NOSTR:' + text
        if len(label) > 31 or ',' in label:
            raise ValueError(label)
        return act(11, label, 4)

    def clone(self, base, name, label):
        table = 'InfantryTypes' if base in self.rules['InfantryTypes'].values() else 'BuildingTypes'
        index = max(int(k) for k in self.rules[table] if k.isdigit()) + 1 + len(self.s[table])
        self.s[table][str(index)] = name
        definition = {k: v.split(';')[0].strip() for k, v in self.rules[base].items()}
        definition.update(Image=definition.get('Image', base), Name=name, UIName='NOSTR:' + label, TechLevel='-1')
        self.s[name] = definition
        self.types[name] = {'base': base, 'table': table, 'index': index}
        return name, index

    def lose(self):
        return [self.message('Mission failed'), act(2, 0 if self.solo else 4475)] + ([] if self.solo else [act(2,4476)])

    def building(self, base, name, xy, owner, objective=None, critical=False):
        kind, index = self.clone(base, name, name[2:][:24])
        player, tag = owner, 'None'
        if not self.solo:
            number = {'<Player @ A>':4475, '<Player @ B>':4476, '<Player @ C>':4477}[owner]
            tag = self.trigger('give_' + name, ['13,0,0'], [act(14, number)])[1]
            player = 'Neutral'
        key = str(len(self.s['Structures']))
        x, y = xy
        self.s['Structures'][key] = f'{player},{kind},256,{x},{y},0,{tag},0,0,1,0,0,None,None,None,0,0'
        self.objects.append({'section':'Structures', 'key':key, 'type':kind, 'x':x, 'y':y})
        for dx in range(-2,6):
            for dy in range(-2,6):
                p = x + dx, y + dy
                self.terrain.reserved.add(p)
                if p in self.terrain.tiles:
                    old = self.terrain.tiles[p]
                    self.terrain.tiles[p] = 534, 0, old[2], 0
        if objective:
            self.latch(objective, f'61,2,{index},{kind}')
        if critical:
            self.trigger(name + '_lost', [f'61,2,{index},{kind}'], self.lose())

    def team(self, name, units, house, wp, tag='None', route=None):
        task, script, team = self.uid('SF'), self.uid('SS'), self.uid('SM')
        for table, key in (('TaskForces',task), ('ScriptTypes',script), ('TeamTypes',team)):
            self.s[table][str(len(self.s[table]))] = key
        self.s[task] = {'Name':name, 'Group':-1, **{str(i):f'{n},{kind}' for i,(n,kind) in enumerate(units)}}
        self.s[script] = {'Name':name}
        if route:
            self.s[script].update({str(i):f'3,{p}' for i,p in enumerate(route)})
            self.s[script][str(len(route))] = '0,1'
        else:
            self.s[script]['0'] = '5,1'
        self.s[team] = dict(Name=name, House=house, TaskForce=task, Script=script,
            Waypoint=waypoint_name(wp), Tag=tag, Max=1, Full='no', Group=-1, VeteranLevel=1,
            Priority=7, TechLevel=0, Autocreate='no', Prebuild='no', Reinforce='no', Recruiter='no',
            LooseRecruit='no', Aggressive='yes' if route else 'no', Suicide='no', Loadable='no',
            OnTransOnly='no', AvoidThreats='no', AreTeamMembersRecruitable='no', OnlyTargetHouseEnemy='yes')
        result = [act(7, team, 1)]
        if not route:
            release = self.trigger('release_' + name, ['13,0,1'], [act(5,team,1)], disabled=True)[0]
            result.append(act(53,release,2))
        return result

    def wave(self, name, kinds, wp, route):
        actions, flags = [], []
        # One member per tag avoids ambiguous any/all attached-object semantics.
        for i,kind in enumerate(kinds):
            flag = f'{name}_{i}_dead'
            tag = self.latch(flag, '48,0,0')
            actions += self.team(flag, [(1,kind)], self.enemy, wp, tag, route)
            flags.append(flag)
        self.gate(name + '_cleared', flags)
        return actions

    def build(self):
        heroes = [self.clone('ARCH','SCARCH','Southern Cross')[0], self.clone('CROSS','SCCROSS','Aurora')[0]]
        start = [self.message('1 Hold the third line'), act(17,wp='A'), act(17,wp='B')]
        for i,kind in enumerate(heroes):
            tag = self.trigger('hero_lost_' + str(i), ['48,0,0'], self.lose())[1]
            start += self.team(kind, [(1,kind)], self.players[i], i, tag)
            start += self.team('line_' + str(i), [(5,'COWBOY'), (4,'HTHUNTER')], self.players[i], i)
        for base,name,p,owner,flag,critical in (
            ('GAPILE','SCBARRACKS',(94,91),self.players[0],None,False),
            ('GAPOWR','SCPOWER',(105,88),self.players[1],None,False),
            ('GAEAST','SCTOWERE',(79,78),self.players[0],None,True),
            ('GAEAST','SCTOWERW',(69,80),self.players[1],None,True),
            ('YAPSYT','SCSIGNAL',(115,119),self.enemy,'signal_destroyed',False),
            ('YABRCK','SCFORWARD',(105,133),self.enemy,'forward_destroyed',False),
            ('YAPOWR','SCDEPOTE',(127,133),self.enemy,'depot_e_destroyed',False),
            ('YAPOWR','SCDEPOTW',(113,144),self.enemy,'depot_w_destroyed',False),
            ('YACNST','SCHQ',(134,148),self.enemy,'hq_destroyed',False),
            ('YAWEAP','SCFACTORY',(126,152),self.enemy,'factory_destroyed',False)):
            self.building(base,name,p,owner,flag,critical)
        start += self.team('survivors', [(1,'HTHUNTER')], self.players[1], 4,
                           self.latch('survivors_safe','34,0,6'))
        start += self.wave('pursuit', ['INIT'] * 5 + ['LTNK'] * 2, 8, [4,6])
        self.trigger('start', ['13,0,0'], start)
        relief = [self.message('2 Break the signal post'), act(17,wp='E')]
        relief += self.team('special_ops', [(1,'BOND'), (1,'TANY')], self.players[1], 7)
        relief += self.team('US_support', [(3,'T110E3'), (1,'BFRT')], self.players[0], 0)
        self.gate('phase1', ['survivors_safe','pursuit_cleared'], relief)
        rescued = [self.message('Kohila joins your forces')]
        rescued += self.team('Kohila', [(1,'VIRUS')], self.players[1], 4)
        self.gate('signal_rescue', ['phase1','signal_destroyed'], rescued)
        retreat = [self.message('3 Escort crews north'), act(17,wp='D')]
        for i in range(2):
            tag = self.latch('crew_' + str(i) + '_safe', '34,0,3')
            retreat += self.team('crew_' + str(i), [(3,'WITCH')], self.players[i], i, tag)
        retreat += self.wave('rearguard', ['LTNK'] * 3 + ['INIT'] * 4, 4, [6,3])
        self.gate('phase2', ['signal_rescue','forward_destroyed'], retreat)
        assault = [self.message('4 Charge BOTH towers'), self.message('Keep US armor clear')]
        assault += self.wave('crossfire', ['MENTNK'] * 2 + ['YLTNK'] * 2 + ['LTNK'] * 4 + ['INIT'] * 6, 5, [1,3])
        self.gate('phase3', ['phase2','crew_0_safe','crew_1_safe','rearguard_cleared'], assault)
        self.gate('phase4', ['phase3','crossfire_cleared'], [self.message('5 Destroy Yuri command'), act(17,wp='C')])
        victory = [self.message('Island command defeated'), act(1,0 if self.solo else 4475)]
        if not self.solo:
            victory.append(act(1,4476))
        self.gate('phase5', ['phase4','hq_destroyed','factory_destroyed','depot_e_destroyed','depot_w_destroyed'], victory)
        rng = random.Random(19720214)
        for x,y in sorted(self.terrain.tiles):
            if self.terrain.tiles[x,y][0] not in (0,131) or (x,y) in self.terrain.reserved:
                continue
            if any(abs(x-o['x']) < 7 and abs(y-o['y']) < 7 for o in self.objects):
                continue
            density = 0.09 if (x-69)**2 + (y-119)**2 < 300 else 0.024
            if rng.random() < density:
                self.s['Terrain'][str(y*1000+x)] = rng.choice(['TREE01','TREE02','TREE03'])
        self.s['IsoMapPack5'] = encode_tiles(self.terrain.tiles)
        return self


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--solo', action='store_true')
    args = parser.parse_args()
    mission = Mission(args.solo).build()
    name = 'south_cross_star_solo' if args.solo else 'south_cross_star'
    output = ROOT / 'maps' / (name + '.map')
    write_ini(output, mission.s)
    (ROOT / '.temp/south_cross' / (name + '_model.json')).write_text(json.dumps({
        'map':str(output.relative_to(ROOT)), 'sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
        'status':'development; runtime unverified', 'flags':mission.flags, 'gates':mission.gates,
        'objects':mission.objects, 'types':mission.types, 'tile_count':len(mission.terrain.tiles)
    }, indent=2), encoding='utf-8')
    print(f'{output}: {len(mission.terrain.tiles)} original cells; {len(mission.s["Triggers"])} triggers')


if __name__ == '__main__':
    main()
