"""Read-only MIX resource resolution; no game executable is launched."""
from pathlib import Path
import sys
from launcher_lib.utils.basereader import MixReader
from launcher_lib.utils.formats.ini import parse_ini
from launcher_lib.utils.formats.csf import parse_csf

ROOT = (Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False)
        else Path(__file__).resolve().parents[1])
# Names observed in gamemd_359.exe strings; full load order remains evidence-driven.
NESTED = ('localmd.mix','local.mix','conqmd.mix','conquer.mix','cachemd.mix','cache.mix',
          'cameomd.mix','cameo.mix',
            'generic.mix','genermd.mix','isogen.mix','isogenmd.mix','isotemp.mix','isotempmd.mix','tem.mix','theater.mix','theatermd.mix','ntrlmd.mix','neutral.mix','ecomix.mix','ecomd.mix')

class AssetStore:
    def __init__(self, game_dir=ROOT, load_rules=True):
        self.game_dir = Path(game_dir).resolve()
        self.files = {p.name.lower():p for p in self.game_dir.iterdir() if p.is_file()}
        self.archives = []
        self.warnings = []
        self._cache = {}
        names = [n for n in self.files if n.endswith('.mix') and n != 'music.mix']
        def priority(n):
            return (3 if n.startswith('expandmd') else 2 if n.startswith('expand')
                    else 1 if n in ('langmd.mix','language.mix') else 0, n)
        for name in sorted(names,key=priority,reverse=True):
            try:
                self._mount(MixReader(self.files[name].read_bytes()),name,0)
            except (ValueError,IndexError,KeyError) as exc:
                self.warnings.append(f'{name}: {exc}')
        self.rules = {}; self.art = {}; self.csf = {}; self.heroes = {}
        self.palette = None
        if load_rules:
            self.rules = parse_ini(self.required('rulesmd.ini'))
            self.art = parse_ini(self.required('artmd.ini'))
            self.csf = parse_csf(self.required('ra2md.csf'))
            pal_data = self.read('cameo.pal')
            if pal_data and len(pal_data) >= 768:
                from .shp import load_palette
                self.palette = load_palette(pal_data[:768])
            for uid in self.rules.get('infantrytypes',{}).values():
                info=self.unit(uid)
                if info.get('techlevel', '1') != '-1' and info.get('owner'):
                    art=self.art.get(info.get('image',uid),{})
                    card = {'ID':uid,'name':self.name(uid),'cameo':art.get('cameo','')}
                    weapon = self.rules.get((info.get('primary') or '').lower(), {})
                    card['hp'] = int(self._num(info.get('strength'), 100, 1))
                    card['ini_cost'] = self._num(info.get('cost'), 1000, 0)
                    card['cost'] = int(card['ini_cost'])
                    card['speed'] = self._num(info.get('speed'), 5, 0, 100)
                    card['ini_strength'] = info.get('strength')
                    card['ini_speed'] = info.get('speed')
                    card['ini_primary'] = info.get('primary', '')
                    card['ini_armor'] = info.get('armor', '')
                    card['ini_owner'] = info.get('owner', '')
                    card['damage'] = self._num(weapon.get('damage'), 10, 0)
                    card['range'] = self._num(weapon.get('range'), 3, 0.5, 30)
                    card['cooldown'] = max(0.1, self._num(weapon.get('rof'), 10, 0) / 60.0)
                    self.heroes[uid] = card
            for uid in self.rules.get('vehicletypes', {}).values():
                info = self.unit(uid)
                image = info.get('image', uid)
                weapon = self.rules.get(info.get('primary', ''), {})
                if (weapon and info.get('naval') != 'yes'
                        and info.get('locomotor') != '{4a582746-9839-11d1-b709-00a024ddafd1}'
                        and self.art.get(image, {}).get('voxel') == 'yes'):
                    self.heroes[uid] = dict(ID=uid, name=self.name(uid),
                        cameo=self.art.get(image, {}).get('cameo', ''), kind='vehicle',
                        hp=int(self._num(info.get('strength'), 100, 1)),
                        cost=int(self._num(info.get('cost'), 1000)),
                        speed=self._num(info.get('speed'), 5),
                        damage=self._num(weapon.get('damage'), 10),
                        range=self._num(weapon.get('range'), 3, .5, 30),
                        cooldown=max(.1, self._num(weapon.get('rof'), 60)/60))
                    self.heroes[uid]['ini_strength'] = info.get('strength')
                    self.heroes[uid]['ini_cost'] = self._num(info.get('cost'), 1000, 0)
                    self.heroes[uid]['ini_speed'] = info.get('speed')
                    self.heroes[uid]['ini_primary'] = info.get('primary', '')
                    self.heroes[uid]['ini_armor'] = info.get('armor', '')
                    self.heroes[uid]['ini_owner'] = info.get('owner', '')
            for uid, card in self.heroes.items():
                from .weapons import compile_weapons, compile_gattling
                unit_image = self.unit(uid).get('image', uid)
                card['gattling'] = compile_gattling(self.unit(uid))
                card['weapon_index'] = (0 if self._num(self.unit(uid).get('turretcount'), 0) > 0
                                        and not card['gattling'] else None)
                card['armor'] = self.unit(uid).get('armor', 'none')
                card.setdefault('kind', 'infantry')
                owners = self.unit(uid).get('owner', '')
                card['faction'] = str(owners).split(',')[0].strip().lower() if owners else 'neutral'
                primary = (self.unit(uid).get('primary') or '').lower()
                role_name = str(uid).lower()
                card['role'] = ('support' if any(token in role_name for token in
                                               ('engineer', 'repairman', 'medic', 'hosp')) else
                                'assault' if any(token in role_name for token in
                                                ('dog', 'terror', 'tany', 'spy', 'ninja', 'jumpjet')) else
                                'armor' if card['kind'] == 'vehicle' else
                                'support' if any(token in primary for token in ('repair', 'heal')) else
                                'firepower' if any(token in primary for token in ('tesla', 'prism', 'rocket', 'v3')) else
                                'infantry')
                # Keep the simulation readable, but derive a small signature
                # ability from the actual RA2 unit identity and weapon data.
                # This avoids assigning every tank the same generic shield.
                key = str(uid).lower()
                primary_key = primary.lower()
                if any(token in key for token in ('engineer', 'medic', 'repair')):
                    ability = 'repair'
                elif any(token in key for token in ('tesla', 'magnetron', 'magnet')) or 'tesla' in primary_key:
                    ability = 'emp'
                elif any(token in key for token in ('v3', 'smerch', 'nuke', 'catapult')):
                    ability = 'barrage'
                elif any(token in key for token in ('prism', 'mirage', 'ivan')) or 'prism' in primary_key:
                    ability = 'volley'
                elif any(token in key for token in ('tanya', 'boris', 'seal', 'deso', 'yuri')):
                    ability = 'assault'
                elif card['role'] == 'armor':
                    ability = 'shield'
                elif card['role'] == 'firepower':
                    ability = 'volley'
                elif card['role'] == 'support':
                    ability = 'repair'
                else:
                    ability = ''
                card['ability'] = ability
                card.setdefault('kind', 'infantry')
                card['turret'] = (card['kind'] == 'vehicle' and
                                  self.unit(uid).get('turret', '') in ('yes', 'true', '1'))
                if card['kind'] == 'vehicle':
                    from .weapons import number
                    card['rot'] = int(number(self.unit(uid).get('rot')))
                    turret_rot = int(number(self.unit(uid).get('turretrot'), -1)) & 255
                    card['turret_rot'] = card['rot'] if turret_rot == 255 else turret_rot
                card['weapons'] = compile_weapons(self, uid)
                card['original'] = {
                    'unit': dict(self.unit(uid)),
                    'weapons': [dict(weapon.get('raw', {}).get('weapon', {}))
                                for weapon in card['weapons']],
                    'rules_source': self.source('rulesmd.ini'),
                    'art_source': self.source(unit_image + '.shp') or self.source(unit_image + '.vxl'),
                }
                card['weapon'] = next((weapon for weapon in card['weapons']
                                       if weapon['slot'] == ('weapon1' if card['weapon_index'] is not None
                                                              else 'primary')), {})
                if card['weapon_index'] is not None and card['weapon']:
                    card['damage'] = card['weapon']['damage']
                    card['range'] = card['weapon']['range']
                    card['cooldown'] = card['weapon']['rof_frames']/60

    @staticmethod
    def _num(value, default, lo=0.0, hi=100000.0):
        try:
            n = float(value)
        except (TypeError, ValueError):
            return default
        return max(lo, min(hi, n))

    def cameo_qimage(self, uid):
        from .shp import qimage_from_store
        info = self.heroes.get(uid) or self.heroes.get(str(uid).lower())
        if not info or not info.get('cameo'):
            return None
        return qimage_from_store(self, info['cameo'] + '.shp')

    def _mount(self, archive, source, depth):
        self.archives.append((source,archive))
        if depth >= 4: return
        for name in NESTED:
            child=archive.findmix(name)
            if child is not None: self._mount(child,source+'/'+name,depth+1)

    def source(self,name):
        name=name.lower()
        if name in self.files: return str(self.files[name])
        for source,archive in self.archives:
            if archive.filename_to_key(name) in archive.hash_map: return source
        return None

    def read(self,name):
        name=name.lower()
        if name in self._cache: return self._cache[name]
        data=None
        if name in self.files: data=self.files[name].read_bytes()
        else:
            for _,archive in self.archives:
                entry=archive.hash_map.get(archive.filename_to_key(name))
                if entry is not None:
                    data=archive.read(entry);break
        self._cache[name]=data
        return data

    def required(self,name):
        data=self.read(name)
        if data is None: raise FileNotFoundError(f'Missing game resource: {name} in {self.game_dir}')
        return data

    def unit(self,uid): return self.rules.get(uid.lower(),{})

    def name(self,uid):
        key=self.unit(uid).get('uiname','').lower()
        return self.csf.get(key,{}).get('text',uid)

    def cameo_bytes(self,uid):
        info=self.unit(uid);art=self.art.get(info.get('image',uid),{})
        cameo=art.get('cameo')
        return self.read(cameo+'.shp') if cameo else None

    def summary(self):
        return {'heroes':len(self.heroes),'archives':[s for s,_ in self.archives],
                'rules_source':self.source('rulesmd.ini'),'warnings':self.warnings,
                'cameo_palette':self.source('cameo.pal'),'unit_palette':self.source('unittem.pal'),
                'voxel_palette':self.source('voxels.vpl'),
                'vehicle_models': sum(1 for uid, card in self.heroes.items()
                                      if card.get('kind') == 'vehicle'
                                      and self.read(self.unit(uid).get('image', uid)+'.vxl')),
                'infantry_sprites': sum(1 for uid, card in self.heroes.items()
                                        if card.get('kind') != 'vehicle'
                                        and self.read(self.unit(uid).get('image', uid)+'.shp'))}
