"""Remove the old electric passenger-fire workaround in an explicit MIX."""
import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from launcher_lib.utils.basereader import MixReader
from NP2_compiler.tools.install_infantry_shield_resources import pack_members, set_keys

WEAPONS = ('TankBolt', 'TankBoltE', 'SuperTeslaTankBolt', 'SuperTeslaTankBoltE', 'AssaultBoltTank')


def install(archive):
    original = archive.read_bytes()
    rules = MixReader(original).extract_raw('rulesmd.ini')
    if rules is None:
        raise ValueError('MIX has no rulesmd.ini')
    for weapon in WEAPONS:
        if ('[' + weapon + ']').lower().encode() not in rules.lower():
            raise ValueError('Missing weapon section: ' + weapon)
        rules = set_keys(rules, weapon, {'FireInTransport': 'yes'})
    updated = pack_members(original, {'rulesmd.ini': rules})
    if updated == original:
        return {'changed': False}
    backup = ROOT / '.temp/tesla-transport' / ('resources-backup-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    backup.mkdir(parents=True)
    (backup / archive.name).write_bytes(original)
    from NP2_compiler.patch.patch_io import replace_verified
    replace_verified(archive, updated, lambda p, strict=False: Path(p).read_bytes() == updated)
    result = dict(changed=True, archive=str(archive), backup=str(backup), sha256=hashlib.sha256(updated).hexdigest())
    (backup / 'manifest.json').write_text(json.dumps(result, indent=2), encoding='utf8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    args = parser.parse_args()
    print(json.dumps(install(args.archive.resolve()), indent=2))
