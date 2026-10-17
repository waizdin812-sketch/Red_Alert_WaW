"""Read-only MIX resource resolution; no game executable is launched."""
from pathlib import Path
from launcher_lib.utils.basereader import MixReader
from launcher_lib.utils.formats.ini import parse_ini
from launcher_lib.utils.formats.csf import parse_csf

ROOT = Path(__file__).resolve().parents[1]
# Names observed in gamemd_359.exe strings; full load order remains evidence-driven.
NESTED = ('localmd.mix','local.mix','conqmd.mix','conquer.mix',
          'cameomd.mix','cameo.mix','cachemd.mix','cache.mix',
          'generic.mix','genermd.mix','isogen.mix','isogenmd.mix','isotemp.mix','isotempmd.mix','tem.mix','theater.mix','theatermd.mix','ntrlmd.mix','neutral.mix')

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
        if load_rules:
            self.rules = parse_ini(self.required('rulesmd.ini'))
            self.art = parse_ini(self.required('artmd.ini'))
            self.csf = parse_csf(self.required('ra2md.csf'))
            for uid in self.rules.get('infantrytypes',{}).values():
                info=self.unit(uid)
                if info.get('armor')=='heroinf':
                    art=self.art.get(info.get('image',uid),{})
                    self.heroes[uid]={'ID':uid,'name':self.name(uid),'cameo':art.get('cameo','')}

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
                'rules_source':self.source('rulesmd.ini'),'warnings':self.warnings}
