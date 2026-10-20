"""Portable server rules and a digest of the client assets actually used."""
import hashlib
import json
from pathlib import Path

PROTOCOL = 1
RULESET = 'waw-autochess-18'


def manifest(store):
    names = {'rulesmd.ini', 'artmd.ini', 'ra2md.csf', 'cameo.pal', 'unittem.pal',
             'clear01.tem', 'isotem.pal', 'soundmd.ini'}
    for uid, card in store.heroes.items():
        image = store.unit(uid).get('image', uid)
        for suffix in ('', 'tur', 'barl'):
            for ext in ('.vxl', '.hva'):
                names.add(image + suffix + ext)
        for weapon in card.get('weapons', [card.get('weapon', {})]):
            for effect in [weapon.get('projectile', '')] + weapon.get('muzzle', []) + weapon.get('explosion', []):
                if effect:
                    names.add(store.art.get(effect, {}).get('image', effect) + '.shp')
        names.add(store.unit(uid).get('image', uid) + '.shp')
        if card.get('cameo'):
            names.add(card['cameo'] + '.shp')
    names.update(('voxels.vpl', 'anim.pal'))
    digest = hashlib.sha256(RULESET.encode('ascii'))
    for name in sorted(names):
        data = store.read(name)
        digest.update(name.encode('utf-8') + b'\0')
        digest.update(hashlib.sha256(data if data is not None else b'<missing>').digest())
    return dict(ruleset=RULESET, digest=digest.hexdigest(), heroes=store.heroes,
                rules={'countries': dict(store.rules.get('countries', {})),
                       'owners': {uid: store.unit(uid).get('owner', '')
                                  for uid in store.heroes}})


class Catalog:
    def __init__(self, data):
        if data.get('ruleset') != RULESET or not data.get('heroes') or not data.get('digest'):
            raise ValueError('incompatible server catalog')
        self.heroes = data['heroes']
        self.rules = data.get('rules', {})
        if not self.rules:
            self.rules = {'countries': {'0': 'americans'}}
        self._owners = self.rules.get('owners', {})
        self.digest = data['digest']

    def unit(self, uid):
        return {'owner': self._owners.get(uid, self.heroes.get(uid, {}).get('ini_owner', ''))}

    @classmethod
    def load(cls, path):
        return cls(json.loads(Path(path).read_text(encoding='utf-8')))


def export(store, path):
    Path(path).write_text(json.dumps(manifest(store), ensure_ascii=False, indent=2),
                          encoding='utf-8')
